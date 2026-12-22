"""Backend-neutral Chapter-N generation orchestration with fail-closed freshness."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from auteur.bard import MAX_TOKENS, TEMPERATURE, postprocess_draft, render_bard_prompt
from auteur.cartographer_outline import CartographerOutline
from auteur.host_agent import (
    HostAgentResponse,
    build_host_agent_request,
    load_host_agent_request,
    validate_host_agent_response,
    write_host_agent_request,
    write_host_agent_response,
)
from auteur.expression.composition import ChapterExpressionStore
from auteur.narrative_realization.schema.scene_action import Goal, Opposition, Outcome
from auteur.narrative_realization.schema.scene_outline import SceneOutline, SceneStatus
from auteur.project import Project, resolve_chapter_directory
from auteur.provenance import ArtifactStore, Lifecycle

from .continuation import build_contextual_chapter_plan
from .persistence import _FilesystemLock


@dataclass(frozen=True)
class PreparedChapterGeneration:
    chapter_index: int
    request_id: str
    request_sha256: str
    source_fingerprint: str
    request_path: Path
    receipt_path: Path


@dataclass(frozen=True)
class CompletedChapterGeneration:
    chapter_index: int
    draft_version: int
    draft_path: Path
    metadata_path: Path
    response_path: Path
    candidate_sha256: str
    provider: str
    elapsed_seconds: float | None


@dataclass(frozen=True)
class PreparedChapterStructure:
    chapter_index: int
    chapter_outline_path: Path
    scene_paths: tuple[Path, ...]
    scene_id_map: dict[str, str]
    continuation_fingerprint: str


def _safe_command_id(command_id: str) -> str:
    value = command_id.strip()
    if not value or not re.fullmatch(r"[A-Za-z0-9._-]+", value):
        raise ValueError("command_id must be a non-empty path-safe identifier")
    return value


def _chapter_dir(root: Path, chapter_index: int) -> Path:
    return resolve_chapter_directory(root, chapter_index)


def _generation_dir(root: Path, chapter_index: int) -> Path:
    return root / ".auteur" / "beginner" / "chapter_generation" / f"chapter-{chapter_index:02d}"


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid Chapter generation artifact: {path.name}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"invalid Chapter generation artifact: {path.name}")
    return value


def _json_fingerprint(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def assert_import_source_current(
    project_root: Path,
    import_source: dict[str, Any],
    candidate_sha256: str,
) -> None:
    """Reject imported Chapter candidates whose exact source or content identity changed."""
    root = Path(project_root).resolve()
    source_ref = import_source.get("source_ref")
    source_sha256 = import_source.get("source_sha256")
    imported_sha256 = import_source.get("imported_content_sha256")
    if (not isinstance(source_ref, str)
            or not isinstance(source_sha256, str)
            or not isinstance(imported_sha256, str)
            or imported_sha256 != candidate_sha256
            or not re.fullmatch(r"[0-9a-f]{64}", source_sha256)):
        raise ValueError("import source identity metadata is invalid")
    source_path = Path(source_ref)
    if source_path.is_absolute():
        resolved_source = source_path.resolve()
    else:
        resolved_source = (root / source_path).resolve()
        if not resolved_source.is_relative_to(root):
            raise ValueError("import source reference escapes its Project")
    if (not resolved_source.is_file()
            or hashlib.sha256(resolved_source.read_bytes()).hexdigest() != source_sha256):
        raise ValueError("import source changed after the import was prepared")


def stage_imported_chapter_revision(
    project_root: Path,
    chapter_index: int,
    prose: str,
    *,
    import_run_id: str,
    source_ref: str,
    source_sha256: str,
    imported_content_sha256: str,
    extra_import_source: dict[str, Any] | None = None,
    planning_fingerprint: str | None = None,
) -> Path:
    """Stage a source-bound import as a Working Chapter candidate for existing review."""
    root = Path(project_root).resolve()
    if type(chapter_index) is not int or chapter_index < 1:
        raise ValueError("chapter_index must be positive")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", import_run_id):
        raise ValueError("import run ID is invalid")
    for name, value in (("source", source_sha256), ("candidate", imported_content_sha256)):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError(f"{name} must have a valid SHA-256 digest")
    candidate_bytes = prose.encode("utf-8")
    if hashlib.sha256(candidate_bytes).hexdigest() != imported_content_sha256:
        raise ValueError("imported candidate identity does not match its content")
    if extra_import_source is not None and not isinstance(extra_import_source, dict):
        raise ValueError("extra_import_source must be an object")
    extra = dict(extra_import_source or {})
    reserved = {"run_id", "source_ref", "source_sha256", "imported_content_sha256"}
    if reserved.intersection(extra):
        raise ValueError("extra import source metadata cannot replace reserved fields")
    if planning_fingerprint is not None and (
        not isinstance(planning_fingerprint, str) or not planning_fingerprint
    ):
        raise ValueError("planning_fingerprint must be a non-empty string")

    from .post_draft import chapter_review_upstream_fingerprint

    import_lock = root / ".auteur" / "beginner" / f"chapter-import-{hashlib.sha256(import_run_id.encode()).hexdigest()}.lock"
    with _FilesystemLock(import_lock), _FilesystemLock(
        root / ".auteur" / "beginner" / "chapter-review.lock"
    ):
        assert_import_source_current(
            root,
            {
                "source_ref": source_ref,
                "source_sha256": source_sha256,
                "imported_content_sha256": imported_content_sha256,
            },
            imported_content_sha256,
        )

        project = Project.load(root)
        chapter_dir = project.chapter_dir(chapter_index)
        import_source = {
            "run_id": import_run_id,
            "source_ref": source_ref,
            "source_sha256": source_sha256,
            "imported_content_sha256": imported_content_sha256,
            **extra,
        }
        for metadata_path in chapter_dir.glob("draft_v*.meta.json"):
            try:
                metadata = _read_json(metadata_path)
            except ValueError:
                continue
            if metadata.get("import_source") != import_source:
                continue
            if planning_fingerprint is not None and metadata.get("planning_fingerprint") != planning_fingerprint:
                raise ValueError("previously promoted import has a different planning identity")
            existing = metadata_path.with_name(metadata_path.name.removesuffix(".meta.json") + ".md")
            if not existing.is_file() or hashlib.sha256(existing.read_bytes()).hexdigest() != imported_content_sha256:
                raise RuntimeError("previously promoted import no longer matches its recorded candidate")
            latest = max(
                chapter_dir.glob("draft_v*.md"),
                key=lambda path: int(path.stem.removeprefix("draft_v")),
                default=None,
            )
            if latest != existing:
                raise ValueError("previously promoted import was superseded by a newer Chapter draft")
            return existing

        version = project.next_draft_version(chapter_index)
        draft_path = project.write_draft(chapter_index, version, prose)
        metadata = {
            "chapter_index": chapter_index,
            "draft_version": version,
            "status": "working",
            "candidate_sha256": imported_content_sha256,
            "upstream_fingerprint": chapter_review_upstream_fingerprint(root, chapter_index),
            "import_source": import_source,
            **({"planning_fingerprint": planning_fingerprint}
               if planning_fingerprint is not None else {}),
        }
        _write_json(draft_path.with_suffix(".meta.json"), metadata)
        return draft_path


def _load_outline(root: Path, chapter_index: int) -> dict[str, Any]:
    path = _chapter_dir(root, chapter_index) / "outline.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Chapter {chapter_index} outline is required before drafting")
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Chapter {chapter_index} outline must be a mapping")
    existing = value.get("chapter_index")
    if existing is not None and existing != chapter_index:
        raise ValueError("Chapter outline belongs to a different Chapter")
    scenes = value.get("scenes", [])
    if not isinstance(scenes, list):
        raise ValueError(f"Chapter {chapter_index} outline scenes must be a list")
    resolved_scenes: list[dict[str, Any]] = []
    artifact_store = ArtifactStore(root)
    expected_chapter_id = ChapterExpressionStore(root).chapter_id(chapter_index)
    chapter_dir = _chapter_dir(root, chapter_index)
    for scene in scenes:
        if isinstance(scene, dict):
            resolved_scenes.append(scene)
            continue
        if not isinstance(scene, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", scene):
            raise ValueError(f"Chapter {chapter_index} outline contains an invalid Scene reference")
        scene_path = chapter_dir / "scenes" / f"{scene}.yaml"
        if scene_path.is_symlink() or not scene_path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Chapter {chapter_index} Scene references must stay inside the project")
        if not scene_path.is_file():
            raise FileNotFoundError(f"Chapter {chapter_index} outline references missing Scene {scene}")
        metadata = artifact_store.status(scene_path, "scene_realization")
        if (
            metadata.artifact_type != "scene_realization"
            or metadata.lifecycle is not Lifecycle.ACCEPTED
            or metadata.health != "valid"
            or metadata.freshness != "fresh"
            or metadata.content_hash != artifact_store.content_hash(scene_path)
        ):
            raise ValueError(f"Chapter {chapter_index} outline reference {scene} is not an accepted Scene")
        scene_data = yaml.safe_load(scene_path.read_text(encoding="utf-8"))
        if not isinstance(scene_data, dict) or scene_data.get("id") != scene:
            raise ValueError(f"Chapter {chapter_index} outline reference {scene} has invalid Scene data")
        if scene_data.get("chapter_id") != expected_chapter_id:
            raise ValueError(
                f"Chapter {chapter_index} outline reference {scene} belongs to "
                f"{scene_data.get('chapter_id')!r}, not {expected_chapter_id!r}"
            )
        resolved_scenes.append(scene_data)
    return {
        **value,
        "scenes": resolved_scenes,
        "scope": value.get("scope", "chapter"),
        "chapter_index": chapter_index,
    }


def _projected_outline(value: dict[str, Any], chapter_index: int) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("accepted Chapter outline must be a mapping")
    existing = value.get("chapter_index")
    if existing is not None and existing != chapter_index:
        raise ValueError("accepted Chapter outline belongs to a different Chapter")
    scenes = value.get("scenes", [])
    if not isinstance(scenes, list) or any(not isinstance(scene, dict) for scene in scenes):
        raise ValueError("accepted Chapter outline scenes must be inline mappings")
    return {
        **value,
        "scenes": scenes,
        "scope": value.get("scope", "chapter"),
        "chapter_index": chapter_index,
    }


def _canonical_scene_id(
    value: str,
    chapter_index: int,
    *,
    position: int | None = None,
) -> str:
    match = re.fullmatch(r"scene[-_]([0-9]{2})[-_]([0-9]{2})", value.strip())
    if match is not None and int(match.group(1)) != chapter_index:
        raise ValueError(
            f"accepted Scene Plan ID {value!r} cannot be mapped to Chapter {chapter_index}"
        )
    if match is not None:
        return f"scene_{int(match.group(1)):02d}_{int(match.group(2)):02d}"
    if position is not None and 1 <= position <= 99:
        return f"scene_{chapter_index:02d}_{position:02d}"
    raise ValueError(
        f"accepted Scene Plan ID {value!r} cannot be mapped to Chapter {chapter_index}"
    )


def _scene_structure_projection(
    raw: dict[str, Any],
    *,
    chapter_index: int,
    position: int,
    source_scene_id: str,
    planning_source: dict[str, Any],
) -> SceneOutline:
    def required_text(name: str) -> str:
        value = raw.get(name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"accepted Scene Plan is missing {name}")
        return value.strip()

    pov = required_text("pov_character")
    actor_id = re.sub(r"[^A-Za-z0-9_]+", "_", pov).strip("_").lower()
    if not actor_id:
        raise ValueError("accepted Scene Plan POV cannot be mapped to a Scene participant")
    purpose = required_text("summary")
    immediate_goal = required_text("immediate_goal")
    conflict = required_text("conflict")
    ending_state = required_text("emotional_tone")
    continuity = raw.get("continuity_constraints", [])
    events = raw.get("key_events", [])
    plan_notes = {
        "source_scene_id": source_scene_id,
        "workspace_id": planning_source["workspace_id"],
        "continuation_fingerprint": planning_source["continuation_fingerprint"],
        "handoff_source_fingerprint": planning_source["handoff_source_fingerprint"],
        "purpose": purpose,
        "pov": pov,
        "entry_state": raw.get("entry_state"),
        "important_change": events,
        "ending_state": ending_state,
        "continuity_constraints": continuity,
        "outcome_result_basis": (
            "partial is a provisional projection: the accepted plan describes a changed immediate state "
            "without claiming the whole-story question is resolved"
        ),
    }
    return SceneOutline(
        id=_canonical_scene_id(
            source_scene_id,
            chapter_index,
            position=position,
        ),
        chapter_id=f"chapter_{chapter_index:02d}",
        status=SceneStatus.INCOMPLETE,
        narrative_position=position,
        pov_character_id=actor_id,
        participants=[actor_id],
        goal=Goal(actor_id=actor_id, objective=immediate_goal, rationale=purpose),
        opposition=Opposition(
            source_id="external",
            pressure=conflict,
            rationale="Projected from the accepted Scene Plan conflict.",
        ),
        outcome=Outcome(result="partial", consequences=[ending_state]),
        notes="Projected from the accepted Beginner Scene Plan:\n" + yaml.safe_dump(
            plan_notes, sort_keys=False, allow_unicode=True
        ).rstrip(),
    )


def prepare_chapter_structure_projection(
    project_root: Path,
    chapter_index: int,
    *,
    planning_outline: dict[str, Any],
    planning_source: dict[str, Any],
) -> PreparedChapterStructure:
    """Write draft Chapter/Scene structure projections from accepted Beginner plans.

    These artifacts remain unaccepted for the existing Story Structure owners.
    The source Scene ID mapping and acceptance provenance are retained in the
    projected Chapter outline and each Scene's notes.
    """
    root = Path(project_root).resolve()
    if chapter_index != 1 or planning_outline.get("chapter_index") != chapter_index:
        raise ValueError("the accepted Beginner continuation currently projects Chapter 1")
    if (
        planning_source.get("kind") != "beginner_accepted_continuation"
        or not planning_source.get("workspace_id")
        or not planning_source.get("continuation_fingerprint")
        or not planning_source.get("handoff_source_fingerprint")
    ):
        raise ValueError("accepted Beginner continuation provenance is incomplete")
    raw_scenes = planning_outline.get("scenes")
    if not isinstance(raw_scenes, list) or not raw_scenes:
        raise ValueError("accepted Chapter plan contains no Scene Plans")

    projected_scenes: list[dict[str, Any]] = []
    scene_models: list[SceneOutline] = []
    scene_id_map: dict[str, str] = {}
    for position, raw in enumerate(raw_scenes, start=1):
        if not isinstance(raw, dict):
            raise ValueError("accepted Scene Plan must be a mapping")
        source_scene_id = raw.get("scene_id")
        if not isinstance(source_scene_id, str) or not source_scene_id.strip():
            raise ValueError("accepted Scene Plan has no Scene ID")
        canonical_id = _canonical_scene_id(
            source_scene_id,
            chapter_index,
            position=position,
        )
        if canonical_id in scene_id_map.values():
            raise ValueError("accepted Scene Plans map to duplicate canonical Scene IDs")
        scene_id_map[source_scene_id] = canonical_id
        scene_models.append(
            _scene_structure_projection(
                raw,
                chapter_index=chapter_index,
                position=position,
                source_scene_id=source_scene_id,
                planning_source=planning_source,
            )
        )
        projected_scenes.append(
            {
                **raw,
                "id": canonical_id,
                "scene_id": canonical_id,
                "source_scene_id": source_scene_id,
            }
        )

    chapter_outline = {
        **planning_outline,
        "id": f"chapter_{chapter_index:02d}",
        "chapter_id": f"chapter_{chapter_index:02d}",
        "scenes": projected_scenes,
        "source_provenance": {
            "kind": planning_source["kind"],
            "workspace_id": planning_source["workspace_id"],
            "continuation_fingerprint": planning_source["continuation_fingerprint"],
            "handoff_source_fingerprint": planning_source["handoff_source_fingerprint"],
            "accepted_inputs": planning_source.get("accepted_inputs", []),
            "accepted_milestones": planning_source.get("accepted_milestones", []),
            "scene_id_map": scene_id_map,
            "transformation": {
                "id": "beginner.project_accepted_continuation_to_chapter_structure",
                "version": 1,
            },
        },
    }
    source_cartographer_outline = planning_source.get("source_cartographer_outline")
    if isinstance(source_cartographer_outline, dict):
        source_json = json.dumps(
            source_cartographer_outline,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        chapter_outline["source_provenance"]["cartographer_outline_ref"] = (
            f"cartographer_outline.yaml#chapter-{chapter_index}"
        )
        chapter_outline["source_provenance"]["cartographer_outline_sha256"] = (
            hashlib.sha256(source_json).hexdigest()
        )
    outline_path = _chapter_dir(root, chapter_index) / "outline.yaml"
    scene_paths = tuple(
        _chapter_dir(root, chapter_index) / "scenes" / f"{scene.id}.yaml"
        for scene in scene_models
    )
    outputs = [
        (outline_path, yaml.safe_dump(chapter_outline, sort_keys=False, allow_unicode=True)),
        *(
            (
                path,
                yaml.safe_dump(
                    scene.model_dump(mode="json", exclude_none=False),
                    sort_keys=False,
                    allow_unicode=True,
                    default_flow_style=False,
                ),
            )
            for path, scene in zip(scene_paths, scene_models, strict=True)
        ),
    ]
    split_cartographer_bytes: bytes | None = None
    for path, content in outputs:
        if not path.exists():
            continue
        existing_bytes = path.read_bytes()
        if existing_bytes.decode("utf-8") == content:
            continue
        if path == outline_path and isinstance(source_cartographer_outline, dict):
            try:
                existing_outline = yaml.safe_load(existing_bytes.decode("utf-8"))
            except yaml.YAMLError:
                existing_outline = None
            if existing_outline == source_cartographer_outline:
                split_cartographer_bytes = existing_bytes
                continue
        raise FileExistsError(f"Chapter Structure projection target already exists: {path}")

    if split_cartographer_bytes is not None:
        preserved_path = outline_path.with_name("cartographer_outline.yaml")
        if preserved_path.exists():
            if preserved_path.read_bytes() != split_cartographer_bytes:
                raise FileExistsError(
                    f"Cartographer outline preservation target already exists: {preserved_path}"
                )
        os.replace(outline_path, preserved_path)
        outputs[0] = (
            outline_path,
            yaml.safe_dump(chapter_outline, sort_keys=False, allow_unicode=True),
        )

    temporaries: list[Path] = []
    try:
        for path, content in outputs:
            if path.exists():
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(f".{path.name}.projection.tmp")
            temporary.write_text(content, encoding="utf-8", newline="\n")
            temporaries.append(temporary)
        for (path, _), temporary in zip(
            ((item for item in outputs if not item[0].exists())), temporaries, strict=True
        ):
            os.replace(temporary, path)
    except Exception:
        for temporary in temporaries:
            if temporary.exists():
                temporary.unlink()
        raise

    return PreparedChapterStructure(
        chapter_index=chapter_index,
        chapter_outline_path=outline_path,
        scene_paths=scene_paths,
        scene_id_map=scene_id_map,
        continuation_fingerprint=planning_source["continuation_fingerprint"],
    )


def prepare_accepted_chapter_plan_structure_projection(
    project_root: Path,
    chapter_index: int,
) -> PreparedChapterStructure:
    """Project a current accepted Chapter plan into unaccepted Scene drafts."""
    if type(chapter_index) is not int or chapter_index < 1:
        raise ValueError("accepted Chapter plan projection requires a positive Chapter index")
    root = Path(project_root).resolve()
    outline_path = _chapter_dir(root, chapter_index) / "outline.yaml"
    if outline_path.is_symlink() or not outline_path.resolve().is_relative_to(root):
        raise ValueError("accepted Chapter plan must be a project-local file")
    if not outline_path.is_file():
        raise FileNotFoundError(f"accepted Chapter {chapter_index} plan is missing")

    if chapter_index > 1:
        from .chapter_planning import ensure_chapter_plan_current_for_drafting

        ensure_chapter_plan_current_for_drafting(root, chapter_index)
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    if not isinstance(outline, dict) or outline.get("chapter_index") != chapter_index:
        raise ValueError("accepted Chapter plan belongs to a different Chapter")
    provenance = outline.get("source_provenance")
    if chapter_index == 1:
        if provenance is not None:
            raise ValueError(
                "Chapter 1 accepted-plan projection requires the accepted plan directly, "
                "without Beginner continuation provenance"
            )
        plan_model = CartographerOutline.model_validate(outline)
        if plan_model.scope not in (None, "chapter"):
            raise ValueError("accepted Chapter 1 plan has a different scope")
    elif not isinstance(provenance, dict) or provenance.get("kind") != "accepted_prior_chapter_context":
        raise ValueError("Chapter-N Scene projection requires an accepted prior-context plan")

    store = ArtifactStore(root)
    plan_status = store.status(outline_path, "chapter_outline")
    if (
        plan_status.lifecycle is not Lifecycle.ACCEPTED
        or plan_status.health != "valid"
        or plan_status.freshness != "fresh"
        or (chapter_index == 1 and plan_status.content_hash != store.content_hash(outline_path))
    ):
        raise ValueError("Scene projection requires a current accepted Chapter plan")
    if chapter_index == 1 and not _has_identity_and_blueprint_plan_dependencies(root, plan_status):
        raise ValueError("accepted Chapter 1 plan must depend on the current Story Identity and Blueprint")

    source_scenes = outline.get("scenes")
    if not isinstance(source_scenes, list) or not source_scenes:
        raise ValueError("accepted Chapter plan contains no Scene Plans")
    source_hash = store.content_hash(outline_path)
    source_request_sha = provenance.get("request_sha256") if isinstance(provenance, dict) else None
    if chapter_index > 1 and (
        not isinstance(source_request_sha, str)
        or not re.fullmatch(r"[0-9a-f]{64}", source_request_sha)
    ):
        raise ValueError("accepted Chapter plan provenance has no request fingerprint")

    scene_models: list[SceneOutline] = []
    scene_id_map: dict[str, str] = {}
    scene_paths: list[Path] = []
    projected_chapter_id = f"chapter_{chapter_index:02d}"
    for position, raw in enumerate(source_scenes, start=1):
        if not isinstance(raw, dict):
            raise ValueError("accepted Chapter Scene Plan must be a mapping")
        source_scene_id = raw.get("scene_id")
        if not isinstance(source_scene_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]*", source_scene_id
        ):
            raise ValueError("accepted Chapter Scene Plan has an invalid Scene ID")
        canonical_id = _canonical_scene_id(source_scene_id, chapter_index, position=position)
        if source_scene_id in scene_id_map or canonical_id in scene_id_map.values():
            raise ValueError("accepted Chapter Scene Plans contain duplicate Scene IDs")
        scene_id_map[source_scene_id] = canonical_id

        pov = raw.get("pov_character")
        summary = raw.get("summary")
        if not isinstance(pov, str) or not pov.strip():
            raise ValueError(f"accepted Chapter Scene Plan {source_scene_id} has no POV character")
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError(f"accepted Chapter Scene Plan {source_scene_id} has no summary")
        actor_id = re.sub(r"[^A-Za-z0-9_]+", "_", pov).strip("_").lower()
        if not actor_id:
            raise ValueError(f"accepted Chapter Scene Plan {source_scene_id} has an invalid POV character")

        direct_chapter_one = chapter_index == 1
        source_scene = {
            "kind": "accepted_chapter_one_plan" if direct_chapter_one else "accepted_prior_chapter_plan",
            "source_scene_id": source_scene_id,
            "canonical_scene_id": canonical_id,
            "accepted_plan_path": outline_path.relative_to(root).as_posix(),
            "accepted_plan_artifact_id": plan_status.artifact_id,
            "accepted_plan_revision": plan_status.revision,
            "accepted_plan_content_hash": source_hash,
            "plan_request_id": provenance.get("request_id") if isinstance(provenance, dict) else None,
            "plan_request_sha256": source_request_sha,
            "scene_plan": raw,
            "studio_source_context": (
                provenance.get("studio_source_context")
                if isinstance(provenance, dict) else None
            ),
            "projection": {
                "id": (
                    "beginner.project_accepted_chapter_one_plan_to_scene_realization"
                    if direct_chapter_one
                    else "beginner.project_accepted_chapter_n_plan_to_scene_realization"
                ),
                "version": 1,
                "authority": "working_projection",
                "unmodeled_fields_remain_open": True,
            },
        }
        projection_prefix = (
            "Working Scene projection from the accepted Chapter 1 plan. "
            if direct_chapter_one
            else "Working Scene projection from the accepted Chapter-N plan. "
        )
        scene_models.append(
            SceneOutline(
                id=canonical_id,
                chapter_id=projected_chapter_id,
                status=SceneStatus.DRAFT,
                narrative_position=position,
                pov_character_id=actor_id,
                participants=[actor_id],
                notes=(
                    projection_prefix
                    + "Use the accepted plan as bounded context; structure omitted from the plan remains open.\n"
                    + yaml.safe_dump(source_scene, sort_keys=False, allow_unicode=True).rstrip()
                ),
            )
        )
        scene_paths.append(
            _chapter_dir(root, chapter_index) / "scenes" / f"{source_scene_id}.yaml"
        )

    outputs = [
        (path, yaml.safe_dump(model.model_dump(mode="json"), sort_keys=False, allow_unicode=True))
        for path, model in zip(scene_paths, scene_models, strict=True)
    ]
    store = ArtifactStore(root)
    required_scene_sources = {
        ("chapter_outline", outline_path.relative_to(root).as_posix()),
        ("accepted_chapter_prose", (_chapter_dir(root, chapter_index) / "final.md").relative_to(root).as_posix()),
    }
    for path, content in outputs:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError("projected Scene path must stay inside the project")
        if path.exists() and path.read_text(encoding="utf-8") != content:
            status = store.status(path, "scene_realization")
            dependencies = {
                (dependency.artifact_type, Path(dependency.path).as_posix())
                for dependency in status.dependencies
            }
            if (
                status.lifecycle is Lifecycle.ACCEPTED
                and status.health == "valid"
                and status.freshness == "fresh"
                and required_scene_sources.issubset(dependencies)
            ):
                continue
            raise FileExistsError(f"Chapter Structure projection target already exists: {path}")

    temporaries: list[Path] = []
    try:
        for path, content in outputs:
            if path.exists():
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(f".{path.name}.projection.tmp")
            temporary.write_text(content, encoding="utf-8", newline="\n")
            temporaries.append(temporary)
        for (path, _), temporary in zip(
            ((item for item in outputs if not item[0].exists())), temporaries, strict=True
        ):
            os.replace(temporary, path)
    except Exception:
        for temporary in temporaries:
            if temporary.exists():
                temporary.unlink()
        raise

    return PreparedChapterStructure(
        chapter_index=chapter_index,
        chapter_outline_path=outline_path,
        scene_paths=tuple(scene_paths),
        scene_id_map=scene_id_map,
        continuation_fingerprint=(
            source_hash if chapter_index == 1 else provenance["source_fingerprint"]
        ),
    )


def _has_identity_and_blueprint_plan_dependencies(root: Path, plan_status: Any) -> bool:
    expected = {("story_identity", "story_identity.yaml"), ("blueprint", "blueprint.yaml")}
    actual: set[tuple[str, str]] = set()
    for dependency in plan_status.dependencies:
        dependency_path = Path(dependency.path)
        if dependency_path.is_absolute():
            try:
                relative_path = dependency_path.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                continue
        else:
            relative_path = dependency_path.as_posix()
        actual.add((dependency.artifact_type, relative_path))
    return expected.issubset(actual) and all((root / relative).is_file() for _, relative in expected)


def _revision_source(
    root: Path,
    chapter_index: int,
    version: int,
) -> tuple[str, dict[str, Any]]:
    """Read one explicitly named Working draft, not arbitrary or accepted prose."""
    if type(version) is not int or version < 1:
        raise ValueError("revision_draft_version must be a positive integer")
    path = _chapter_dir(root, chapter_index) / f"draft_v{version}.md"
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError("revision source must be a project-local Working draft")
    if not path.is_file():
        raise FileNotFoundError(f"Working revision source is missing: {path.name}")
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    content_sha256 = hashlib.sha256(raw).hexdigest()
    normalized_sha256 = hashlib.sha256(
        text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    ).hexdigest()
    final_path = _chapter_dir(root, chapter_index) / "final.md"
    if final_path.is_file() and final_path.read_bytes() == raw:
        raise ValueError("accepted prose cannot be used as a Working revision source")

    bible = _read_json(root / "bible.json")
    events = bible.get("events", [])
    if not isinstance(events, list):
        raise ValueError("could not verify whether the Working revision source was accepted")
    accepted_hashes = {f"sha256:{content_sha256}", f"sha256:{normalized_sha256}"}
    if any(
        isinstance(event, dict)
        and event.get("chapter_index") == chapter_index
        and event.get("accepted_content_sha256") in accepted_hashes
        for event in events
    ):
        raise ValueError("accepted prose cannot be used as a Working revision source")

    acceptance_root = root / ".auteur" / "beginner" / "acceptance"
    for receipt_path in acceptance_root.glob(f"{chapter_index}-*.json") if acceptance_root.is_dir() else ():
        receipt = _read_json(receipt_path)
        if (
            receipt.get("status") == "complete"
            and receipt.get("chapter_index") == chapter_index
            and receipt.get("candidate_sha256") == content_sha256
        ):
            raise ValueError("accepted prose cannot be used as a Working revision source")

    if not text.strip():
        raise ValueError("Working revision source must not be empty")
    return text, {
        "source_ref": path.relative_to(root).as_posix(),
        "draft_version": version,
        "sha256": content_sha256,
        "authority": "working_noncanonical",
    }


def _render(
    root: Path,
    chapter_index: int,
    *,
    selected_expression_refs: list[str] | tuple[str, ...] = (),
    artistic_goal: str | None = None,
    revision_draft_version: int | None = None,
    revision_draft_sha256: str | None = None,
    planning_outline: dict[str, Any] | None = None,
    planning_source_fingerprint: str | None = None,
    author_context: dict[str, Any] | None = None,
    allow_empty_initial_bible: bool = False,
    literary_source: dict[str, Any] | None = None,
) -> tuple[str, str, dict[str, Any], str]:
    if not (root / "bible.json").is_file():
        if not allow_empty_initial_bible or chapter_index != 1:
            raise FileNotFoundError("accepted story state is required before Chapter-N drafting")
        # Project.load creates the same empty initial StoryBible as Project.init.
        Project.load(root)
    if author_context is None:
        plan = build_contextual_chapter_plan(
            root, chapter_index,
            selected_expression_refs=selected_expression_refs,
            artistic_goal=artistic_goal,
        )
        if not plan.draft_handoff_ready:
            if planning_outline is None:
                raise ValueError(f"Chapter {chapter_index} is not ready for drafting")
        author_context = plan.context.get("author_context")
    else:
        evidence_index = author_context.get("evidence_index")
        if not isinstance(evidence_index, dict) or not evidence_index.get("accepted_chapter_refs"):
            raise ValueError(f"Chapter {chapter_index} is not ready for drafting")
    if not isinstance(author_context, dict):
        raise ValueError("Chapter-N contextual plan is missing author_context")
    if literary_source is not None:
        from .literary_formalization import LiterarySourceManifest, source_chapter_sections

        try:
            manifest = LiterarySourceManifest.model_validate_json(
                json.dumps(literary_source, ensure_ascii=False), strict=True
            )
        except ValueError as exc:
            raise ValueError(f"working Studio source snapshot is invalid: {exc}") from exc
        source_context = (planning_outline or {}).get("studio_source_context")
        selected_items = list(manifest.items)
        if isinstance(source_context, dict):
            if source_context.get("source_manifest_sha256") != manifest.manifest_sha256:
                raise ValueError("Chapter source context does not match the selected literary source snapshot")
            references = source_context.get("selected_sources")
            if not isinstance(references, list) or not references:
                raise ValueError("source-bound Chapter planning is missing its selected source references")
            manifest_items = {item.item_id: item for item in manifest.items}
            selected_items = []
            chapter_sections = source_chapter_sections(manifest)
            for reference in references:
                if not isinstance(reference, dict):
                    raise ValueError("Chapter source reference is invalid")
                item_id = reference.get("source_item_id")
                item = manifest_items.get(item_id) if isinstance(item_id, str) else None
                if item is None:
                    raise ValueError("Chapter source reference is outside the selected source snapshot")
                evidence = reference.get("source_evidence")
                if not isinstance(evidence, str) or evidence not in item.canvas_item.content:
                    raise ValueError("Chapter source evidence is no longer present in the selected source snapshot")
                section_digest = reference.get("source_section_sha256")
                if section_digest is not None:
                    matches = [
                        section
                        for alignment, section in chapter_sections
                        if alignment.source_item_id == item_id
                        and alignment.source_heading == reference.get("source_heading")
                        and alignment.source_section_sha256 == section_digest
                    ]
                    if len(matches) != 1 or evidence not in matches[0]:
                        raise ValueError("Chapter source division no longer matches its reviewed Outline")
                    canvas_item = item.canvas_item.model_dump(mode="json")
                    canvas_item["content"] = matches[0]
                    source_item = {
                        **canvas_item,
                        "content_sha256": hashlib.sha256(matches[0].encode("utf-8")).hexdigest(),
                    }
                else:
                    source_item = item.canvas_item.model_dump(mode="json")
                    source_item["content_sha256"] = item.content_sha256
                selected_items.append((item_id, item.content_sha256, source_item))
            if not selected_items:
                raise ValueError("Chapter source references do not identify selected source material")
        else:
            selected_items = [
                (item.item_id, item.content_sha256, {**item.canvas_item.model_dump(mode="json"), "content_sha256": item.content_sha256})
                for item in manifest.items
            ]
        author_context = {
            **author_context,
            "working_literary_source": {
                "authority": "working source material; not accepted narrative fact",
                "scope": manifest.scope,
                "source_ref": f"Studio Canvas {manifest.canvas_id} revision {manifest.canvas_revision}",
                "canvas_sha256": manifest.canvas_sha256,
                "manifest_sha256": manifest.manifest_sha256,
                "selected_items": [
                    {
                        "item_id": item_id,
                        "content_sha256": content_sha256,
                        "excerpt_content_sha256": source_item["content_sha256"],
                        "source_item": source_item,
                    }
                    for item_id, content_sha256, source_item in selected_items
                ],
                **({"chapter_source_context": source_context} if isinstance(source_context, dict) else {}),
            },
        }
    if not (root / "blueprint.yaml").is_file():
        raise FileNotFoundError("accepted blueprint is required before Chapter drafting")
    prior_draft = None
    if revision_draft_version is not None:
        if not isinstance(artistic_goal, str) or not artistic_goal.strip():
            raise ValueError("artistic revision requires an explicit artistic_goal")
        prior_draft, source = _revision_source(root, chapter_index, revision_draft_version)
        if revision_draft_sha256 is not None and source["sha256"] != revision_draft_sha256:
            raise ValueError("The draft changed since you read it. Reload and review the current text.")
        author_context = {**author_context, "working_revision_source": source}

    project = Project.load(root)
    system, user = render_bard_prompt(
        outline=(
            _load_outline(root, chapter_index)
            if planning_outline is None
            else _projected_outline(planning_outline, chapter_index)
        ),
        bible=project.bible,
        blueprint=project.blueprint,
        chapter_index=chapter_index,
        prior_draft=prior_draft,
        findings=None,
        author_context=author_context,
        **({"artistic_revision": True} if revision_draft_version is not None else {}),
    )
    settings = {"temperature": TEMPERATURE, "max_tokens": MAX_TOKENS}
    source_fingerprint = hashlib.sha256(
        json.dumps(
            {
                "chapter_index": chapter_index,
                "system": system,
                "user": user,
                "settings": settings,
                **({"planning_source_fingerprint": planning_source_fingerprint}
                   if planning_source_fingerprint is not None else {}),
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    return system, user, settings, source_fingerprint


def _assert_receipt_request(receipt: dict[str, Any], request: Any) -> None:
    if (
        receipt.get("candidate_id") != request.candidate_id
        or receipt.get("request_id") != request.request_id
        or receipt.get("request_sha256") != request.request_sha256
    ):
        raise ValueError("Chapter generation receipt does not match request")


def prepare_chapter_generation(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    selected_expression_refs: list[str] | tuple[str, ...] = (),
    artistic_goal: str | None = None,
    revision_draft_version: int | None = None,
    revision_draft_sha256: str | None = None,
    planning_outline: dict[str, Any] | None = None,
    planning_source: dict[str, Any] | None = None,
    allow_empty_initial_bible: bool = False,
    literary_source: dict[str, Any] | None = None,
) -> PreparedChapterGeneration:
    """Prepare the exact Bard request for the active host coding agent."""
    if chapter_index < 1:
        raise ValueError("chapter_index must be positive")
    if (planning_outline is None) != (planning_source is None):
        raise ValueError("accepted Chapter planning outline and provenance must be supplied together")
    if allow_empty_initial_bible and planning_source is None:
        raise ValueError("empty initial story state is supported only for an accepted Chapter handoff")
    if planning_outline is not None:
        _projected_outline(planning_outline, chapter_index)
        source_fingerprint = planning_source.get("continuation_fingerprint")
        if not isinstance(source_fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", source_fingerprint):
            raise ValueError("accepted Chapter planning provenance requires its fingerprint")
    command_id = _safe_command_id(command_id)
    root = Path(project_root).resolve()
    current_author_context: dict[str, Any] | None = None
    if chapter_index > 1:
        from .chapter_planning import (
            _chapter_outline_path,
            _current_plan,
            ensure_chapter_plan_current_for_drafting,
        )

        outline_path = _chapter_outline_path(root, chapter_index)
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8")) if outline_path.is_file() else None
        provenance = outline.get("source_provenance", {}) if isinstance(outline, dict) else {}
        uses_prior_context = (
            isinstance(provenance, dict)
            and provenance.get("kind") == "accepted_prior_chapter_context"
        )
        if uses_prior_context:
            workspace_id = provenance.get("studio_workspace_id")
            if workspace_id is not None and not isinstance(workspace_id, str):
                raise ValueError("accepted Chapter plan has invalid Studio source identity")
            _, _, current_source_fingerprint, current_author_context = _current_plan(
                root, chapter_index, workspace_id=workspace_id
            )
            ensure_chapter_plan_current_for_drafting(
                root,
                chapter_index,
                current_source_fingerprint=current_source_fingerprint,
            )
            if selected_expression_refs or artistic_goal is not None:
                plan = build_contextual_chapter_plan(
                    root,
                    chapter_index,
                    selected_expression_refs=selected_expression_refs,
                    artistic_goal=artistic_goal,
                )
                if not plan.draft_handoff_ready:
                    raise ValueError(f"Chapter {chapter_index} is not ready for drafting")
                current_author_context = plan.context.get("author_context")
            if not isinstance(current_author_context, dict):
                raise ValueError("Chapter-N contextual plan is missing author_context")
        else:
            ensure_chapter_plan_current_for_drafting(root, chapter_index)
    artifacts = _generation_dir(root, chapter_index)
    receipt_path = artifacts / f"{command_id}.receipt.json"
    request_path = artifacts / f"{command_id}.request.json"
    system, user, settings, source_fingerprint = _render(
        root, chapter_index,
        selected_expression_refs=selected_expression_refs,
        artistic_goal=artistic_goal,
        revision_draft_version=revision_draft_version,
        revision_draft_sha256=revision_draft_sha256,
        planning_outline=planning_outline,
        planning_source_fingerprint=(
            planning_source.get("continuation_fingerprint")
            if planning_source is not None else None
        ),
        author_context=current_author_context,
        allow_empty_initial_bible=allow_empty_initial_bible,
        literary_source=literary_source,
    )

    if receipt_path.is_file():
        receipt = _read_json(receipt_path)
        if receipt.get("chapter_index") != chapter_index:
            raise ValueError("Chapter generation receipt belongs to another Chapter")
        if receipt.get("source_fingerprint") != source_fingerprint:
            raise ValueError("Chapter generation request is stale; prepare a new command")
        if receipt.get("status") not in {"awaiting_host_agent", "committing", "complete"}:
            raise ValueError("Chapter generation receipt has an invalid status")
        request = load_host_agent_request(request_path)
        _assert_receipt_request(receipt, request)
    else:
        candidate_id = f"chapter-{chapter_index:02d}-{command_id}"
        request = build_host_agent_request(
            candidate_id=candidate_id,
            role="chapter_generation",
            system=system,
            user=user,
            settings=settings,
        )
        write_host_agent_request(request_path, request)
        _write_json(
            receipt_path,
            {
                "status": "awaiting_host_agent",
                "command_id": command_id,
                "chapter_index": chapter_index,
                "candidate_id": candidate_id,
                "source_fingerprint": source_fingerprint,
                "request_id": request.request_id,
                "request_sha256": request.request_sha256,
                **({"selected_expression_refs": list(selected_expression_refs)}
                   if selected_expression_refs else {}),
                **({"artistic_goal": artistic_goal} if artistic_goal is not None else {}),
                **({"revision_draft_version": revision_draft_version}
                   if revision_draft_version is not None else {}),
                **({"revision_draft_sha256": revision_draft_sha256}
                   if revision_draft_version is not None and revision_draft_sha256 is not None else {}),
                **({"planning_source": planning_source} if planning_source is not None else {}),
                **({"planning_outline": planning_outline} if planning_outline is not None else {}),
            },
        )

    return PreparedChapterGeneration(
        chapter_index=chapter_index,
        request_id=request.request_id,
        request_sha256=request.request_sha256,
        source_fingerprint=source_fingerprint,
        request_path=request_path,
        receipt_path=receipt_path,
    )


def _completed(root: Path, receipt: dict[str, Any]) -> CompletedChapterGeneration:
    chapter_index = int(receipt["chapter_index"])
    version = int(receipt["draft_version"])
    draft_path = _chapter_dir(root, chapter_index) / f"draft_v{version}.md"
    candidate_sha = str(receipt["candidate_sha256"])
    if (
        not draft_path.is_file()
        or hashlib.sha256(draft_path.read_bytes()).hexdigest() != candidate_sha
    ):
        raise RuntimeError("completed Chapter generation receipt does not match the Working draft")
    artifacts = _generation_dir(root, chapter_index)
    metadata_path = draft_path.with_suffix(".meta.json")
    response_path = artifacts / str(receipt["response_file"])
    if not metadata_path.is_file() or not response_path.is_file():
        raise RuntimeError("completed Chapter generation evidence is incomplete")
    response_sha = receipt.get("response_sha256")
    if (
        not isinstance(response_sha, str)
        or _json_fingerprint(_read_json(response_path)) != response_sha
    ):
        raise RuntimeError("completed Chapter generation response evidence does not match receipt")
    return CompletedChapterGeneration(
        chapter_index=chapter_index,
        draft_version=version,
        draft_path=draft_path,
        metadata_path=metadata_path,
        response_path=response_path,
        candidate_sha256=candidate_sha,
        provider=str(receipt["provider"]),
        elapsed_seconds=receipt.get("elapsed_seconds"),
    )


def _complete_chapter_generation_locked(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    response_payload: HostAgentResponse | dict[str, Any],
    planning_outline: dict[str, Any] | None = None,
    planning_source: dict[str, Any] | None = None,
    literary_source: dict[str, Any] | None = None,
) -> CompletedChapterGeneration:
    """Validate an exact, current response and write one Working draft."""
    if chapter_index < 1:
        raise ValueError("chapter_index must be positive")
    command_id = _safe_command_id(command_id)
    root = Path(project_root).resolve()
    artifacts = _generation_dir(root, chapter_index)
    receipt_path = artifacts / f"{command_id}.receipt.json"
    request_path = artifacts / f"{command_id}.request.json"
    if not receipt_path.is_file() or not request_path.is_file():
        raise FileNotFoundError("prepare the Chapter generation request before completing it")

    receipt = _read_json(receipt_path)
    if receipt.get("chapter_index") != chapter_index:
        raise ValueError("Chapter generation receipt belongs to another Chapter")
    request = load_host_agent_request(request_path)
    _assert_receipt_request(receipt, request)
    recorded_planning_source = receipt.get("planning_source")
    if recorded_planning_source != planning_source:
        if recorded_planning_source is not None or planning_source is not None:
            raise ValueError("accepted Chapter planning source changed after request preparation")
    if (recorded_planning_source is None) != (planning_outline is None):
        raise ValueError("accepted Chapter planning projection is required to complete this request")
    response = validate_host_agent_response(request, response_payload)
    prose = postprocess_draft(response.text)
    if not prose:
        raise ValueError("host-agent response produced an empty Chapter")
    draft_bytes = (prose.rstrip() + "\n").encode("utf-8")
    candidate_sha = hashlib.sha256(draft_bytes).hexdigest()
    response_sha = _json_fingerprint(response.model_dump())

    if receipt.get("status") == "complete":
        if (
            receipt.get("candidate_sha256") != candidate_sha
            or receipt.get("response_sha256") != response_sha
        ):
            raise ValueError("Chapter generation request already completed with a different response")
        return _completed(root, receipt)
    if receipt.get("status") not in {"awaiting_host_agent", "committing"}:
        raise ValueError("Chapter generation receipt has an invalid status")

    _, _, _, current_fingerprint = _render(
        root, chapter_index,
        selected_expression_refs=receipt.get("selected_expression_refs", ()),
        artistic_goal=receipt.get("artistic_goal"),
        revision_draft_version=receipt.get("revision_draft_version"),
        revision_draft_sha256=receipt.get("revision_draft_sha256"),
        planning_outline=planning_outline,
        planning_source_fingerprint=(
            planning_source.get("continuation_fingerprint")
            if planning_source is not None else None
        ),
        literary_source=literary_source,
    )
    if receipt.get("source_fingerprint") != current_fingerprint:
        raise ValueError("Chapter generation response is stale because story context changed")

    project = Project.load(root)
    response_path = artifacts / f"{command_id}.response.json"
    provider = f"{response.backend}/{response.runtime}/{response.model}"
    if receipt.get("status") == "awaiting_host_agent":
        version = project.next_draft_version(chapter_index)
        receipt = {
            **receipt,
            "status": "committing",
            "draft_version": version,
            "candidate_sha256": candidate_sha,
            "response_sha256": response_sha,
            "response_file": response_path.name,
            "provider": provider,
            "elapsed_seconds": response.elapsed_seconds,
        }
        _write_json(receipt_path, receipt)
    else:
        if (
            receipt.get("candidate_sha256") != candidate_sha
            or receipt.get("response_sha256") != response_sha
        ):
            raise ValueError("Chapter generation commit already reserved for a different response")
        version = int(receipt["draft_version"])

    draft_path = _chapter_dir(root, chapter_index) / f"draft_v{version}.md"
    if draft_path.is_file():
        if hashlib.sha256(draft_path.read_bytes()).hexdigest() != candidate_sha:
            raise RuntimeError("reserved Chapter draft version contains different Working prose")
    else:
        draft_path = project.write_draft(
            chapter_index,
            version,
            draft_bytes.decode("utf-8"),
        )
    metadata_path = draft_path.with_suffix(".meta.json")
    write_host_agent_response(response_path, response)
    from .post_draft import chapter_review_upstream_fingerprint

    metadata: dict[str, Any] = {
        "chapter_index": chapter_index,
        "draft_version": version,
        "status": "working",
        "candidate_sha256": candidate_sha,
        "generation_request_id": request.request_id,
        "generation_request_sha256": request.request_sha256,
        "generation_response_sha256": response_sha,
        "generation_source_fingerprint": current_fingerprint,
        "upstream_fingerprint": chapter_review_upstream_fingerprint(root, chapter_index),
        "generation_backend": response.backend,
        "generation_runtime": response.runtime,
        "generation_model": response.model,
        **({"revision_source_sha256": receipt["revision_draft_sha256"],
            "revision_aim": receipt.get("artistic_goal")}
           if receipt.get("revision_draft_sha256") else {}),
        **({"generation_revision_draft_version": receipt["revision_draft_version"]}
           if receipt.get("revision_draft_version") is not None else {}),
    }
    if response.elapsed_seconds is not None:
        metadata["generation_elapsed_seconds"] = response.elapsed_seconds
    _write_json(metadata_path, metadata)
    _write_json(receipt_path, {**receipt, "status": "complete"})
    return _completed(root, _read_json(receipt_path))


def complete_chapter_generation(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    response_payload: HostAgentResponse | dict[str, Any],
    planning_outline: dict[str, Any] | None = None,
    planning_source: dict[str, Any] | None = None,
    literary_source: dict[str, Any] | None = None,
) -> CompletedChapterGeneration:
    root = Path(project_root).resolve()
    with _FilesystemLock(root / ".auteur" / "beginner" / "chapter-review.lock"):
        return _complete_chapter_generation_locked(
            root, chapter_index, command_id=command_id,
            response_payload=response_payload,
            planning_outline=planning_outline,
            planning_source=planning_source,
            literary_source=literary_source,
        )


def replay_completed_chapter_generation(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    response_payload: HostAgentResponse | dict[str, Any],
    literary_source: dict[str, Any] | None = None,
) -> CompletedChapterGeneration | None:
    """Replay an exact completed response through the existing Chapter owner."""
    root = Path(project_root).resolve()
    receipt_path = _generation_dir(root, chapter_index) / f"{_safe_command_id(command_id)}.receipt.json"
    if not receipt_path.is_file():
        return None
    receipt = _read_json(receipt_path)
    if receipt.get("status") != "complete":
        return None
    return complete_chapter_generation(
        root,
        chapter_index,
        command_id=command_id,
        response_payload=response_payload,
        planning_outline=receipt.get("planning_outline"),
        planning_source=receipt.get("planning_source"),
        literary_source=literary_source,
    )


__all__ = [
    "CompletedChapterGeneration",
    "PreparedChapterStructure",
    "PreparedChapterGeneration",
    "complete_chapter_generation",
    "prepare_chapter_structure_projection",
    "prepare_accepted_chapter_plan_structure_projection",
    "prepare_chapter_generation",
    "replay_completed_chapter_generation",
]


def main(argv: list[str] | None = None) -> int:
    """Expose the existing Chapter owner to an active coding agent."""
    import argparse
    import sys
    from dataclasses import asdict

    parser = argparse.ArgumentParser(description="Inspect, prepare or complete a Chapter request.")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--chapter", type=int, required=True)
    parser.add_argument(
        "--workspace-id",
        help="Use the workspace's accepted Beginner Chapter/Scene plans as the request source.",
    )
    parser.add_argument(
        "--expected-session-version",
        type=int,
        help="Required with --workspace-id to bind the command to the current workspace state.",
    )
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("inspect", help="Read the current accepted Expression index.")
    actions.add_parser(
        "project-structure",
        help="Write draft Chapter and Scene artifacts from accepted plans.",
    )
    prepare = actions.add_parser("prepare", help="Prepare the existing host-agent request.")
    prepare.add_argument("--command-id", required=True)
    prepare.add_argument(
        "--expression-ref", action="append", default=[],
        help="Exact accepted prior Expression ref; repeat up to four times.",
    )
    prepare.add_argument("--artistic-goal", help="Request-specific planning guidance, not canon.")
    prepare.add_argument(
        "--revision-draft-version", type=int,
        help="Revise a specific existing Working draft; requires an artistic goal.",
    )
    complete = actions.add_parser("complete", help="Submit an actual host-agent response envelope.")
    complete.add_argument("--command-id", required=True)
    complete.add_argument("--response-file", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.workspace_id is not None and args.expected_session_version is None:
            raise ValueError("--expected-session-version is required with --workspace-id")
        if args.workspace_id is not None and args.chapter != 1:
            raise ValueError("the Beginner continuation currently hands off Chapter 1")
        if args.action == "inspect":
            if args.workspace_id is not None:
                raise ValueError("inspect currently reads the project Chapter owner directly")
            plan = build_contextual_chapter_plan(args.project.resolve(), args.chapter)
            context = plan.context["author_context"]
            result = {
                "chapter_index": plan.chapter_index,
                "draft_handoff_ready": plan.draft_handoff_ready,
                "evidence_index": context["evidence_index"],
                "selection": context["selection"],
            }
        elif args.action == "project-structure":
            if args.workspace_id is None:
                projected = prepare_accepted_chapter_plan_structure_projection(
                    args.project, args.chapter
                )
            else:
                from .application import BeginnerWorkspaceApplication

                projected = BeginnerWorkspaceApplication(
                    args.project, args.workspace_id
                ).prepare_host_agent_chapter_structure(
                    expected_session_version=args.expected_session_version,
                )
            result = asdict(projected)
        elif args.action == "prepare":
            if args.workspace_id is None:
                prepared = prepare_chapter_generation(
                    args.project, args.chapter, command_id=args.command_id,
                    selected_expression_refs=args.expression_ref,
                    artistic_goal=args.artistic_goal,
                    revision_draft_version=args.revision_draft_version,
                )
            else:
                from .application import BeginnerWorkspaceApplication

                prepared = BeginnerWorkspaceApplication(
                    args.project, args.workspace_id
                ).prepare_host_agent_chapter_generation(
                    expected_session_version=args.expected_session_version,
                    command_id=args.command_id,
                )
            result = asdict(prepared)
        else:
            if args.workspace_id is None:
                completed = complete_chapter_generation(
                    args.project, args.chapter, command_id=args.command_id,
                    response_payload=_read_json(args.response_file),
                )
            else:
                from .application import BeginnerWorkspaceApplication

                completed = BeginnerWorkspaceApplication(
                    args.project, args.workspace_id
                ).complete_host_agent_chapter_generation(
                    expected_session_version=args.expected_session_version,
                    command_id=args.command_id,
                    response_payload=_read_json(args.response_file),
                )
            result = asdict(completed)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
