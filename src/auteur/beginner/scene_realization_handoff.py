"""Source-bound handoff from accepted Beginner Chapter prose to Layer 3."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

import yaml

from auteur.host_agent import (
    HostAgentResponse,
    build_host_agent_request,
    load_host_agent_request,
    model_output_contract,
    validate_host_agent_response,
    write_host_agent_request,
    write_host_agent_response,
)
from auteur.narrative_realization.schema.scene_outline import SceneOutline, SceneStatus
from auteur.narrative_realization.validator.knowledge_validator import KnowledgeValidator
from auteur.project import resolve_chapter_directory
from auteur.provenance import ArtifactMetadata, ArtifactStore, DependencyKind, DependencySource, DependencySpec, Lifecycle

from .application import BeginnerWorkspaceApplication
from .post_draft import project_draft_review


def _json_hash(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _safe_command_id(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", value):
        raise ValueError("command_id must be a non-empty path-safe identifier")
    return value


def _safe_scene_id(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"scene_\d{2}_\d{2}", value):
        raise ValueError("scene_id must be a canonical Scene identifier")
    return value


def _project_path(root: Path, path: Path, label: str) -> Path:
    resolved_root = root.resolve()
    if path.is_symlink() or not path.resolve().is_relative_to(resolved_root):
        raise ValueError(f"{label} must be a project-local file")
    return path


def _accepted_prose(root: Path, chapter_index: int) -> tuple[Path, bytes, str]:
    chapter_dir = resolve_chapter_directory(root, chapter_index)
    final_path = _project_path(root, chapter_dir / "final.md", "accepted Chapter prose")
    if not final_path.is_file():
        raise FileNotFoundError(f"accepted Chapter {chapter_index} prose is missing")
    review = project_draft_review(root, chapter_index)
    if not review.accepted:
        raise ValueError(f"Chapter {chapter_index} prose must be accepted before Scene Realization")
    content = final_path.read_bytes()
    content_hash = hashlib.sha256(content).hexdigest()
    receipt_root = root / ".auteur" / "beginner" / "acceptance"
    matching_receipt = False
    for receipt_path in receipt_root.glob(f"{chapter_index}-*.json") if receipt_root.is_dir() else ():
        try:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if (
            isinstance(receipt, dict)
            and receipt.get("status") == "complete"
            and receipt.get("chapter_index") == chapter_index
            and receipt.get("candidate_sha256") == content_hash
        ):
            matching_receipt = True
            break
    if not matching_receipt:
        bible_path = root / "bible.json"
        try:
            bible = json.loads(bible_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            bible = {}
        events = bible.get("events", []) if isinstance(bible, dict) else []
        if isinstance(events, list):
            accepted_hash = f"sha256:{content_hash}"
            matching_receipt = any(
                isinstance(event, dict)
                and event.get("chapter_index") == chapter_index
                and isinstance(event.get("deltas"), dict)
                and event["deltas"].get("manually_accepted") is True
                and event.get("accepted_content_sha256") == accepted_hash
                for event in events
            )
    if not matching_receipt:
        raise ValueError("Chapter prose has no matching acceptance record from the existing Chapter owner")
    return final_path, content, content_hash


def _current_source(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str | None = None,
    source_excerpt: str | None = None,
) -> dict[str, Any]:
    if type(chapter_index) is not int or chapter_index < 1:
        raise ValueError("chapter_index must be a positive integer")
    root = app.session_store.workspace_root.resolve()
    chapter_dir = resolve_chapter_directory(root, chapter_index)
    outline_path = _project_path(root, chapter_dir / "outline.yaml", "accepted Chapter plan projection")
    if not outline_path.is_file():
        raise FileNotFoundError("project the accepted Chapter and Scene plans before Scene Realization")
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    if not isinstance(outline, dict) or outline.get("chapter_index") != chapter_index:
        raise ValueError("Chapter plan projection belongs to a different Chapter")
    provenance = outline.get("source_provenance")
    direct_chapter_one = chapter_index == 1 and not (
        isinstance(provenance, dict)
        and provenance.get("kind") == "beginner_accepted_continuation"
    )

    if chapter_index == 1 and not direct_chapter_one:
        session = app.session_store.load()
        current_index, accepted_plan, planning_source = app._chapter_generation_inputs(session)
        if current_index != chapter_index:
            raise ValueError("accepted Beginner plan belongs to a different Chapter")
        for key in (
            "kind",
            "workspace_id",
            "handoff_source_fingerprint",
            "continuation_fingerprint",
            "accepted_inputs",
            "accepted_milestones",
        ):
            if provenance.get(key) != planning_source.get(key):
                raise ValueError("accepted Scene Plan projection is stale; refresh it through the Chapter owner")
        expected_scenes = accepted_plan.get("scenes")
        projected_scenes = outline.get("scenes")
        scene_id_map = provenance.get("scene_id_map")
        if (
            not isinstance(expected_scenes, list)
            or not expected_scenes
            or not isinstance(projected_scenes, list)
            or len(expected_scenes) != len(projected_scenes)
            or not isinstance(scene_id_map, dict)
        ):
            raise ValueError("accepted Scene Plan projection does not match the current plan")
    elif direct_chapter_one:
        from auteur.cartographer_outline import CartographerOutline

        from .chapter_generation import (
            _canonical_scene_id,
            _has_identity_and_blueprint_plan_dependencies,
        )

        if provenance is not None:
            raise ValueError(
                "direct Chapter 1 Scene Realization requires an accepted Chapter plan "
                "without Beginner continuation provenance"
            )
        store = ArtifactStore(root)
        plan_status = store.status(outline_path, "chapter_outline")
        if (
            plan_status.lifecycle is not Lifecycle.ACCEPTED
            or plan_status.health != "valid"
            or plan_status.freshness != "fresh"
            or plan_status.content_hash != store.content_hash(outline_path)
        ):
            raise ValueError("Chapter 1 Scene Realization requires a current accepted Chapter plan")
        if not _has_identity_and_blueprint_plan_dependencies(root, plan_status):
            raise ValueError(
                "accepted Chapter 1 plan must depend on the current Story Identity and Blueprint"
            )
        plan_model = CartographerOutline.model_validate(outline)
        if plan_model.scope not in (None, "chapter"):
            raise ValueError("accepted Chapter 1 plan has a different scope")
        expected_scenes = outline.get("scenes")
        if not isinstance(expected_scenes, list) or not expected_scenes:
            raise ValueError("accepted Chapter 1 plan contains no Scene Plans")
        scene_id_map = {}
        projected_scenes = []
        plan_hash = store.content_hash(outline_path)
        for position, expected in enumerate(expected_scenes, start=1):
            if not isinstance(expected, dict):
                raise ValueError("accepted Chapter 1 plan contains an invalid Scene Plan")
            source_id = expected.get("scene_id")
            if not isinstance(source_id, str) or not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9._-]*", source_id
            ):
                raise ValueError("accepted Chapter 1 plan Scene has an invalid source ID")
            canonical_id = _canonical_scene_id(source_id, chapter_index, position=position)
            if source_id in scene_id_map or canonical_id in scene_id_map.values():
                raise ValueError("accepted Chapter 1 plan contains duplicate Scene IDs")
            scene_id_map[source_id] = canonical_id
            projected_scenes.append({"source_scene_id": source_id, "id": canonical_id})

            scene_path = _project_path(
                root,
                chapter_dir / "scenes" / f"{source_id}.yaml",
                "projected Scene Realization",
            )
            if not scene_path.is_file():
                raise FileNotFoundError(f"projected Scene Realization is missing for {canonical_id}")
            raw_scene = yaml.safe_load(scene_path.read_text(encoding="utf-8"))
            if not isinstance(raw_scene, dict):
                raise ValueError("projected Scene Realization is malformed")
            projected_scene = SceneOutline.model_validate(raw_scene)
            if (
                projected_scene.id != canonical_id
                or projected_scene.chapter_id != f"chapter_{chapter_index:02d}"
            ):
                raise ValueError("projected Scene Realization belongs to a different Scene or Chapter")
            if store.status(scene_path, "scene_realization").lifecycle is Lifecycle.ACCEPTED:
                continue
            prefix = "Working Scene projection from the accepted Chapter 1 plan."
            if not isinstance(projected_scene.notes, str) or not projected_scene.notes.startswith(prefix):
                raise ValueError("Scene projection is not owned by the accepted Chapter 1 plan")
            source = yaml.safe_load(projected_scene.notes.partition("\n")[2])
            if (
                not isinstance(source, dict)
                or source.get("kind") != "accepted_chapter_one_plan"
                or source.get("source_scene_id") != source_id
                or source.get("canonical_scene_id") != canonical_id
                or source.get("accepted_plan_path") != outline_path.relative_to(root).as_posix()
                or source.get("accepted_plan_artifact_id") != plan_status.artifact_id
                or source.get("accepted_plan_revision") != plan_status.revision
                or source.get("accepted_plan_content_hash") != plan_hash
                or source.get("plan_request_sha256") is not None
                or source.get("scene_plan") != expected
            ):
                raise ValueError("Scene projection is stale; refresh it through the Chapter owner")
        planning_source = {
            "kind": "accepted_chapter_one_plan",
            "accepted_plan_path": outline_path.relative_to(root).as_posix(),
            "accepted_plan_artifact_id": plan_status.artifact_id,
            "accepted_plan_revision": plan_status.revision,
            "accepted_plan_content_hash": plan_hash,
        }
        accepted_plan = outline
    else:
        if not isinstance(provenance, dict):
            raise ValueError("Chapter plan projection has no accepted-plan provenance")
        from .chapter_generation import _canonical_scene_id
        from .chapter_planning import ensure_chapter_plan_current_for_drafting

        if provenance.get("kind") != "accepted_prior_chapter_context":
            raise ValueError("Chapter-N Scene Realization requires an accepted prior-context Chapter plan")
        ensure_chapter_plan_current_for_drafting(root, chapter_index)
        plan_status = ArtifactStore(root).status(outline_path, "chapter_outline")
        if (
            plan_status.lifecycle is not Lifecycle.ACCEPTED
            or plan_status.health != "valid"
            or plan_status.freshness != "fresh"
        ):
            raise ValueError("Chapter-N Scene Realization requires a current accepted Chapter plan")
        expected_scenes = outline.get("scenes")
        if not isinstance(expected_scenes, list) or not expected_scenes:
            raise ValueError("accepted Chapter plan contains no Scene Plans")
        scene_id_map = {}
        projected_scenes = []
        for position, expected in enumerate(expected_scenes, start=1):
            if not isinstance(expected, dict):
                raise ValueError("accepted Chapter plan contains an invalid Scene Plan")
            source_id = expected.get("scene_id")
            if not isinstance(source_id, str):
                raise ValueError("accepted Chapter plan Scene has no source ID")
            canonical_id = _canonical_scene_id(source_id, chapter_index, position=position)
            if source_id in scene_id_map or canonical_id in scene_id_map.values():
                raise ValueError("accepted Chapter plan contains duplicate Scene IDs")
            scene_id_map[source_id] = canonical_id
            projected_scenes.append({"source_scene_id": source_id, "id": canonical_id})
        planning_source = provenance
        accepted_plan = outline

    plans: list[dict[str, Any]] = []
    for expected, projected in zip(expected_scenes, projected_scenes, strict=True):
        if not isinstance(expected, dict) or not isinstance(projected, dict):
            raise ValueError("accepted Scene Plan contains an invalid Scene")
        source_id = expected.get("scene_id")
        canonical_id = scene_id_map.get(source_id) if isinstance(source_id, str) else None
        if (
            not isinstance(source_id, str)
            or not isinstance(canonical_id, str)
            or projected.get("source_scene_id") != source_id
            or projected.get("id") != canonical_id
            or (
                chapter_index == 1 and not direct_chapter_one
                and any(projected.get(key) != value for key, value in expected.items() if key != "scene_id")
            )
        ):
            raise ValueError("accepted Scene Plan projection is stale; refresh it through the Chapter owner")
        plans.append(
            {
                "scene_id": canonical_id,
                "source_scene_id": source_id,
                "projection_scene_id": (
                    source_id if direct_chapter_one else canonical_id if chapter_index == 1 else source_id
                ),
                "plan": expected,
            }
        )

    if scene_id is not None and not any(item["scene_id"] == scene_id for item in plans):
        raise ValueError("scene_id must identify a Scene in the current accepted plan")
    selected = next((item for item in plans if item["scene_id"] == scene_id), None) if scene_id else None

    outline_hash = ArtifactStore(root).content_hash(outline_path)
    final_path, prose_bytes, prose_hash = _accepted_prose(root, chapter_index)
    prose = prose_bytes.decode("utf-8")
    if direct_chapter_one:
        required = {
            ("chapter_outline", outline_path.relative_to(root).as_posix()),
            ("accepted_chapter_prose", final_path.relative_to(root).as_posix()),
        }
        store = ArtifactStore(root)
        for item in plans:
            scene_path = chapter_dir / "scenes" / f"{item['projection_scene_id']}.yaml"
            scene_status = store.status(scene_path, "scene_realization")
            if scene_status.lifecycle is Lifecycle.ACCEPTED:
                dependencies = {
                    (dependency.artifact_type, Path(dependency.path).as_posix())
                    for dependency in scene_status.dependencies
                }
                if not required.issubset(dependencies):
                    raise ValueError(
                        "accepted Scene Realization is not bound to the current Chapter plan and prose"
                    )
    if source_excerpt is None:
        if scene_id is not None and len(plans) != 1:
            raise ValueError("select the exact accepted-prose passage for a Chapter with multiple planned Scenes")
        excerpt = prose if len(plans) == 1 else ""
    else:
        if not isinstance(source_excerpt, str) or not source_excerpt.strip():
            raise ValueError("source_excerpt must be non-empty text from the accepted Chapter")
        if source_excerpt not in prose:
            raise ValueError("source_excerpt is stale; it must match a contiguous passage in accepted Chapter prose")
        excerpt = source_excerpt

    scene_path: Path | None = None
    projected_scene: SceneOutline | None = None
    if selected is not None:
        scene_path = _project_path(
            root,
            chapter_dir / "scenes" / f"{selected['projection_scene_id']}.yaml",
            "projected Scene Realization",
        )
        if not scene_path.is_file():
            raise FileNotFoundError(f"projected Scene Realization is missing for {selected['scene_id']}")
        raw_scene = yaml.safe_load(scene_path.read_text(encoding="utf-8"))
        if not isinstance(raw_scene, dict):
            raise ValueError("projected Scene Realization is malformed")
        projected_scene = SceneOutline.model_validate(raw_scene)
        if (
            projected_scene.id != selected["scene_id"]
            or projected_scene.chapter_id != f"chapter_{chapter_index:02d}"
        ):
            raise ValueError("projected Scene Realization belongs to a different Scene or Chapter")
        if chapter_index > 1:
            scene_status = ArtifactStore(root).status(scene_path, "scene_realization")
            if scene_status.lifecycle is Lifecycle.ACCEPTED:
                dependencies = {
                    (item.artifact_type, Path(item.path).as_posix())
                    for item in scene_status.dependencies
                }
                required = {
                    ("chapter_outline", outline_path.relative_to(root).as_posix()),
                    (
                        "accepted_chapter_prose",
                        final_path.relative_to(root).as_posix(),
                    ),
                }
                if not required.issubset(dependencies):
                    raise ValueError("accepted Scene Realization is not bound to the current Chapter plan and prose")
            else:
                prefix = "Working Scene projection from the accepted Chapter-N plan."
                if not isinstance(projected_scene.notes, str) or not projected_scene.notes.startswith(prefix):
                    raise ValueError("Scene projection is not owned by the accepted Chapter-N plan")
                source = yaml.safe_load(projected_scene.notes.partition("\n")[2])
                if (
                    not isinstance(source, dict)
                    or source.get("source_scene_id") != selected["source_scene_id"]
                    or source.get("canonical_scene_id") != selected["scene_id"]
                    or source.get("accepted_plan_path") != outline_path.relative_to(root).as_posix()
                    or source.get("accepted_plan_artifact_id") != plan_status.artifact_id
                    or source.get("accepted_plan_revision") != plan_status.revision
                    or source.get("accepted_plan_content_hash") != ArtifactStore(root).content_hash(outline_path)
                    or source.get("plan_request_sha256") != provenance.get("request_sha256")
                    or source.get("scene_plan") != selected["plan"]
                ):
                    raise ValueError("Scene projection is stale; refresh it through the Chapter owner")

    return {
        "root": root,
        "chapter_dir": chapter_dir,
        "chapter_index": chapter_index,
        "outline_path": outline_path,
        "outline": outline,
        "outline_hash": outline_hash,
        "planning_source": planning_source,
        "plans": plans,
        "selected": selected,
        "scene_path": scene_path,
        "projected_scene": projected_scene,
        "final_path": final_path,
        "prose": prose,
        "prose_hash": prose_hash,
        "source_excerpt": excerpt,
        "source_excerpt_hash": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
    }


def _operation_dir(source: dict[str, Any], scene_id: str) -> Path:
    return (
        source["root"]
        / ".auteur"
        / "beginner"
        / "scene_realization"
        / f"chapter-{source['chapter_index']:02d}"
        / scene_id
    )


def _artifact_paths(directory: Path, command_id: str) -> dict[str, Path]:
    return {
        "request": directory / f"{command_id}.request.json",
        "response": directory / f"{command_id}.response.json",
        "candidate": directory / f"{command_id}.candidate.yaml",
        "receipt": directory / f"{command_id}.receipt.json",
        "latest": directory / "latest.json",
    }


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _write_bytes_atomic(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _load_receipt(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Scene Realization receipt is invalid") from exc
    if not isinstance(value, dict):
        raise ValueError("Scene Realization receipt is invalid")
    return value


def _load_candidate(path: Path) -> SceneOutline:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError("Scene Realization candidate is invalid") from exc
    if not isinstance(raw, dict):
        raise ValueError("Scene Realization candidate is invalid")
    return SceneOutline.model_validate(raw)


def _current_receipt(source: dict[str, Any], scene_id: str) -> dict[str, Any] | None:
    paths = _artifact_paths(_operation_dir(source, scene_id), "placeholder")
    latest_path = paths["latest"]
    if not latest_path.is_file():
        return None
    latest = _load_receipt(latest_path)
    command_id = latest.get("command_id")
    if not isinstance(command_id, str):
        raise ValueError("Scene Realization latest pointer is invalid")
    receipt = _load_receipt(_artifact_paths(latest_path.parent, command_id)["receipt"])
    if receipt.get("command_id") != command_id or receipt.get("scene_id") != scene_id:
        raise ValueError("Scene Realization latest pointer does not match its receipt")
    return receipt


def _candidate_projection(source: dict[str, Any], scene_id: str) -> dict[str, Any] | None:
    receipt = _current_receipt(source, scene_id)
    if receipt is None or receipt.get("status") not in {"completed", "accepted"}:
        return None
    command_id = receipt["command_id"]
    paths = _artifact_paths(_operation_dir(source, scene_id), command_id)
    candidate = _load_candidate(paths["candidate"])
    source_current = (
        receipt.get("outline_sha256") == source["outline_hash"]
        and receipt.get("chapter_sha256") == source["prose_hash"]
        and isinstance(receipt.get("source_excerpt"), str)
        and receipt["source_excerpt"] in source["prose"]
        and hashlib.sha256(receipt["source_excerpt"].encode("utf-8")).hexdigest()
        == receipt.get("excerpt_sha256")
    )
    return {
        "command_id": command_id,
        "candidate": candidate.model_dump(mode="json"),
        "candidate_status": (
            "stale"
            if not source_current
            else "accepted"
            if receipt.get("status") == "accepted"
            else "awaiting_author_acceptance"
            if candidate.status is SceneStatus.READY
            else "needs_author_revision"
        ),
        "request_id": receipt.get("request_id"),
        "request_sha256": receipt.get("request_sha256"),
        "outline_sha256": receipt.get("outline_sha256"),
        "chapter_sha256": receipt.get("chapter_sha256"),
        "excerpt_sha256": receipt.get("excerpt_sha256"),
    }


def project_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
) -> dict[str, Any]:
    source = _current_source(app, chapter_index=chapter_index)
    store = ArtifactStore(source["root"])
    scenes = []
    for item in source["plans"]:
        scene_path = _project_path(
            source["root"],
            source["chapter_dir"] / "scenes" / f"{item['projection_scene_id']}.yaml",
            "projected Scene Realization",
        )
        scene_status = store.status(scene_path, "scene_realization")
        scene_model = SceneOutline.model_validate(
            yaml.safe_load(scene_path.read_text(encoding="utf-8"))
        )
        scenes.append(
            {
                **item,
                "status": scene_status.lifecycle.value,
                "scene_status": scene_model.status.value,
                "health": scene_status.health,
                "freshness": scene_status.freshness,
                "candidate": _candidate_projection(source, item["scene_id"]),
            }
        )
    return {
        "chapter_index": chapter_index,
        "chapter_accepted": True,
        "outline_sha256": source["outline_hash"],
        "chapter_sha256": source["prose_hash"],
        "scenes": scenes,
        "author_acceptance_required": True,
    }


def prepare_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str,
    command_id: str,
    source_excerpt: str | None = None,
    instruction: str = "",
) -> dict[str, Any]:
    command_id = _safe_command_id(command_id)
    scene_id = _safe_scene_id(scene_id)
    if not isinstance(instruction, str) or len(instruction) > 4000:
        raise ValueError("instruction must be text no longer than 4000 characters")
    source = _current_source(
        app,
        chapter_index=chapter_index,
        scene_id=scene_id,
        source_excerpt=source_excerpt,
    )
    directory = _operation_dir(source, scene_id)
    paths = _artifact_paths(directory, command_id)
    if paths["receipt"].exists():
        receipt = _load_receipt(paths["receipt"])
        if (
            receipt.get("scene_id") != scene_id
            or receipt.get("outline_sha256") != source["outline_hash"]
            or receipt.get("chapter_sha256") != source["prose_hash"]
            or receipt.get("excerpt_sha256") != source["source_excerpt_hash"]
        ):
            raise ValueError("Scene Realization request sources changed; prepare a new request")
        request = load_host_agent_request(paths["request"])
    else:
        previous = _candidate_projection(source, scene_id)
        if previous is not None and previous["candidate_status"] == "stale":
            previous = None
        previous_candidate = previous["candidate"] if previous else None
        system = (
            "You propose one Chapter-scoped Layer 3 Scene Realization for author review. "
            "The accepted Scene Plan is structural intention; the accepted prose is evidence of what happened. "
            "Do not let prose silently revise the plan or invent unsupported times, choices, turns, knowledge, "
            "or state changes. Preserve uncertainty in notes. Return a SceneOutline JSON object matching the "
            "provided output contract. Use status 'ready' only when the prose supports every required field; "
            "otherwise return a structurally valid 'incomplete' SceneOutline. This is a working proposal and "
            "must not be treated as accepted canon."
        )
        user = "\n\n".join(
            [
                f"Chapter: {chapter_index:02d}; canonical Scene ID: {scene_id}.",
                f"Accepted Scene Plan SHA-256: {source['outline_hash']}",
                f"Accepted Chapter prose SHA-256: {source['prose_hash']}",
                "Accepted Scene Plan (planning intent):\n" + json.dumps(source["selected"]["plan"], ensure_ascii=False, indent=2),
                "Exact passage selected from accepted Chapter prose:\n" + source["source_excerpt"],
                (
                    "Author's revision instruction:\n" + instruction
                    if instruction
                    else "No additional revision instruction was supplied."
                ),
                (
                    "Previous unaccepted Scene Realization candidate:\n"
                    + json.dumps(previous_candidate, ensure_ascii=False, indent=2)
                    if previous_candidate is not None
                    else "There is no previous Scene Realization candidate."
                ),
                "Return the SceneOutline JSON object only. Do not return prose or a second Scene.",
            ]
        )
        request = build_host_agent_request(
            candidate_id=f"{scene_id}-{command_id}",
            role="scene_realization",
            system=system,
            user=user,
            settings={"temperature": 0.2, "max_tokens": 6000},
            output_contract=model_output_contract(SceneOutline, title="Layer 3 Scene Realization"),
        )
        write_host_agent_request(paths["request"], request)
        _write_json_atomic(
            paths["receipt"],
            {
                "schema": "auteur_beginner_scene_realization_handoff_v1",
                "status": "awaiting_host_agent",
                "workspace_id": app.workspace_id,
                "chapter_index": chapter_index,
                "scene_id": scene_id,
                "command_id": command_id,
                "request_id": request.request_id,
                "request_sha256": request.request_sha256,
                "outline_sha256": source["outline_hash"],
                "chapter_sha256": source["prose_hash"],
                "excerpt_sha256": source["source_excerpt_hash"],
                "source_excerpt": source["source_excerpt"],
                "request_file": paths["request"].name,
                "response_file": paths["response"].name,
                "candidate_file": paths["candidate"].name,
            },
        )
    _write_json_atomic(paths["latest"], {"command_id": command_id})
    return {
        "chapter_index": chapter_index,
        "scene_id": scene_id,
        "command_id": command_id,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "request_path": paths["request"].resolve().relative_to(source["root"]).as_posix(),
        "response_path": paths["response"].resolve().relative_to(source["root"]).as_posix(),
        "agent_message": (
            f"Develop a reviewable Layer 3 Scene Realization for {scene_id} from the exact request at "
            f"{paths['request'].resolve().relative_to(source['root']).as_posix()}. Return one HostAgentResponse "
            "bound to the request id and SHA. Do not accept the Scene; Auteur will show the candidate for author review."
        ),
    }


def complete_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str,
    command_id: str,
    response_payload: HostAgentResponse | dict[str, Any],
) -> dict[str, Any]:
    command_id = _safe_command_id(command_id)
    scene_id = _safe_scene_id(scene_id)
    root = app.session_store.workspace_root.resolve()
    receipt_path = _artifact_paths(
        root / ".auteur" / "beginner" / "scene_realization" / f"chapter-{chapter_index:02d}" / scene_id,
        command_id,
    )["receipt"]
    receipt = _load_receipt(receipt_path)
    source = _current_source(
        app,
        chapter_index=chapter_index,
        scene_id=scene_id,
        source_excerpt=receipt.get("source_excerpt"),
    )
    paths = _artifact_paths(_operation_dir(source, scene_id), command_id)
    if (
        receipt.get("outline_sha256") != source["outline_hash"]
        or receipt.get("chapter_sha256") != source["prose_hash"]
        or receipt.get("excerpt_sha256") != source["source_excerpt_hash"]
    ):
        raise ValueError("accepted Scene Plan or Chapter prose changed; Scene Realization response is stale")
    request = load_host_agent_request(paths["request"])
    response = validate_host_agent_response(request, response_payload)
    candidate = SceneOutline.model_validate_json(response.text)
    if candidate.id != scene_id or candidate.chapter_id != f"chapter_{chapter_index:02d}":
        raise ValueError("Scene Realization response belongs to a different Scene or Chapter")
    if candidate.status not in {SceneStatus.INCOMPLETE, SceneStatus.READY}:
        raise ValueError("Scene Realization response must be incomplete or ready")

    response_sha256 = _json_hash(response.model_dump())
    candidate_content = yaml.safe_dump(
        candidate.model_dump(mode="json", exclude_none=False),
        sort_keys=False,
        allow_unicode=True,
    ).encode("utf-8")
    candidate_sha256 = hashlib.sha256(candidate_content).hexdigest()
    if receipt.get("status") in {"completed", "accepted"}:
        if (
            receipt.get("candidate_sha256") != candidate_sha256
            or receipt.get("response_sha256") != response_sha256
        ):
            raise ValueError("Scene Realization request already completed with a different response")
        return {
            "chapter_index": chapter_index,
            "scene_id": scene_id,
            "command_id": command_id,
            "candidate": candidate.model_dump(mode="json"),
            "candidate_status": (
                "accepted"
                if receipt.get("status") == "accepted"
                else "awaiting_author_acceptance"
                if candidate.status is SceneStatus.READY
                else "needs_author_revision"
            ),
            "candidate_sha256": candidate_sha256,
            "replayed": True,
        }

    write_host_agent_response(paths["response"], response)
    _write_bytes_atomic(paths["candidate"], candidate_content)
    receipt.update(
        {
            "status": "completed",
            "response_sha256": response_sha256,
            "candidate_sha256": candidate_sha256,
            "candidate_status": candidate.status.value,
        }
    )
    _write_json_atomic(paths["receipt"], receipt)
    return {
        "chapter_index": chapter_index,
        "scene_id": scene_id,
        "command_id": command_id,
        "candidate": candidate.model_dump(mode="json"),
        "candidate_status": "awaiting_author_acceptance" if candidate.status is SceneStatus.READY else "needs_author_revision",
        "candidate_sha256": candidate_sha256,
        "replayed": False,
    }


def accept_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str,
    command_id: str,
) -> dict[str, Any]:
    command_id = _safe_command_id(command_id)
    scene_id = _safe_scene_id(scene_id)
    root = app.session_store.workspace_root.resolve()
    receipt_path = _artifact_paths(
        root / ".auteur" / "beginner" / "scene_realization" / f"chapter-{chapter_index:02d}" / scene_id,
        command_id,
    )["receipt"]
    receipt = _load_receipt(receipt_path)
    source = _current_source(
        app,
        chapter_index=chapter_index,
        scene_id=scene_id,
        source_excerpt=receipt.get("source_excerpt"),
    )
    paths = _artifact_paths(_operation_dir(source, scene_id), command_id)
    if receipt.get("status") == "accepted":
        current = ArtifactStore(source["root"]).status(source["scene_path"], "scene_realization")
        if (
            current.lifecycle is Lifecycle.ACCEPTED
            and current.content_hash == receipt.get("accepted_content_hash")
            and current.freshness == "fresh"
        ):
            return {
                "chapter_index": chapter_index,
                "scene_id": scene_id,
                "accepted": True,
                "replayed": True,
                "revision": current.revision,
                "content_hash": current.content_hash,
                "freshness": current.freshness,
            }
    if (
        receipt.get("status") != "completed"
        or receipt.get("outline_sha256") != source["outline_hash"]
        or receipt.get("chapter_sha256") != source["prose_hash"]
        or receipt.get("excerpt_sha256") != source["source_excerpt_hash"]
    ):
        raise ValueError("Scene Realization candidate is missing, stale, or not ready for author review")
    candidate = _load_candidate(paths["candidate"])
    if candidate.id != scene_id or candidate.chapter_id != f"chapter_{chapter_index:02d}":
        raise ValueError("Scene Realization candidate belongs to a different Scene or Chapter")
    if candidate.status is not SceneStatus.READY:
        raise ValueError("Scene Realization must be ready before the author can accept it")
    candidate_content = paths["candidate"].read_bytes()
    candidate_hash = hashlib.sha256(candidate_content).hexdigest()
    if candidate_hash != receipt.get("candidate_sha256"):
        raise ValueError("Scene Realization candidate changed after author review")
    validation = KnowledgeValidator().validate_scene(candidate)
    if not validation.is_valid:
        raise ValueError("Scene Realization failed Layer 3 knowledge validation")

    scene_path = source["scene_path"]
    if scene_path is None:
        raise ValueError("Scene Realization target is missing")
    store = ArtifactStore(source["root"])
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{scene_id}-preflight-",
        suffix=".yaml",
        dir=scene_path.parent,
    )
    os.close(descriptor)
    preflight_path = Path(temporary_name)
    try:
        preflight_path.write_bytes(candidate_content)
        dependencies = [
            dependency
            for dependency in store._infer_dependencies(preflight_path, "scene_realization")
            if dependency.artifact_type != "chapter_outline"
        ]
        dependencies.append(
            DependencySpec(
                artifact_id=store.artifact_id_for(source["outline_path"]),
                artifact_type="chapter_outline",
                path=source["outline_path"],
                kind=DependencyKind.STRUCTURAL,
                source=DependencySource.DECLARED,
            )
        )
        dependencies.append(
            DependencySpec(
                artifact_id=f"chapter_{chapter_index:02d}_accepted_prose",
                artifact_type="accepted_chapter_prose",
                path=source["final_path"],
                kind=DependencyKind.SEMANTIC,
                source=DependencySource.DECLARED,
            )
        )
        preflight = ArtifactMetadata(
            artifact_id=store.artifact_id_for(scene_path),
            artifact_type="scene_realization",
            content_hash=store.content_hash(preflight_path),
            dependencies=store._records(dependencies),
        )
        invalid_reasons = store._knowledge_invalid(preflight_path, preflight)
        if invalid_reasons:
            raise ValueError(
                "Scene Realization failed Layer 3 knowledge validation: "
                + "; ".join(invalid_reasons)
            )
    finally:
        preflight_path.unlink(missing_ok=True)

    _write_bytes_atomic(scene_path, candidate_content)
    metadata = store.accept(
        scene_path,
        "scene_realization",
        dependencies=dependencies,
        accepted_by="author",
        rationale="Accepted after review in the Beginner Scene Realization handoff.",
        record_accepted_at=True,
    )
    if metadata is None:
        raise ValueError("archived Scene Realization cannot be accepted")
    status = store.status(scene_path, "scene_realization")
    if status.health != "valid" or status.freshness != "fresh":
        raise ValueError("accepted Scene Realization did not retain valid, fresh source state")
    receipt.update(
        {
            "status": "accepted",
            "accepted_content_hash": status.content_hash,
            "accepted_revision": status.revision,
        }
    )
    _write_json_atomic(paths["receipt"], receipt)
    return {
        "chapter_index": chapter_index,
        "scene_id": scene_id,
        "accepted": True,
        "replayed": False,
        "revision": status.revision,
        "content_hash": status.content_hash,
        "health": status.health,
        "freshness": status.freshness,
    }


__all__ = [
    "accept_scene_realization_handoff",
    "complete_scene_realization_handoff",
    "prepare_scene_realization_handoff",
    "project_scene_realization_handoff",
]
