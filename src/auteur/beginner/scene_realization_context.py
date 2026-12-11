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

from auteur.narrative_realization.schema.scene_outline import SceneOutline, SceneStatus
from auteur.project import resolve_chapter_directory
from auteur.provenance import ArtifactStore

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
        raise ValueError("Chapter prose has no matching acceptance receipt from the existing Chapter owner")
    return final_path, content, content_hash


def _current_source(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str | None = None,
    source_excerpt: str | None = None,
) -> dict[str, Any]:
    if chapter_index != 1:
        raise ValueError("the accepted Beginner continuation currently owns Chapter 1")
    session = app.session_store.load()
    current_index, accepted_plan, planning_source = app._chapter_generation_inputs(session)
    if current_index != chapter_index:
        raise ValueError("accepted Beginner plan belongs to a different Chapter")

    root = app.session_store.workspace_root.resolve()
    chapter_dir = resolve_chapter_directory(root, chapter_index)
    outline_path = _project_path(root, chapter_dir / "outline.yaml", "accepted Chapter plan projection")
    if not outline_path.is_file():
        raise FileNotFoundError("project the accepted Chapter and Scene plans before Scene Realization")
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    if not isinstance(outline, dict) or outline.get("chapter_index") != chapter_index:
        raise ValueError("Chapter plan projection belongs to a different Chapter")
    provenance = outline.get("source_provenance")
    if not isinstance(provenance, dict):
        raise ValueError("Chapter plan projection has no accepted-plan provenance")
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
            or any(projected.get(key) != value for key, value in expected.items() if key != "scene_id")
        ):
            raise ValueError("accepted Scene Plan projection is stale; refresh it through the Chapter owner")
        plans.append({"scene_id": canonical_id, "source_scene_id": source_id, "plan": expected})

    if scene_id is not None and not any(item["scene_id"] == scene_id for item in plans):
        raise ValueError("scene_id must identify a Scene in the current accepted plan")
    selected = next((item for item in plans if item["scene_id"] == scene_id), None) if scene_id else None

    outline_hash = ArtifactStore(root).content_hash(outline_path)
    final_path, prose_bytes, prose_hash = _accepted_prose(root, chapter_index)
    prose = prose_bytes.decode("utf-8")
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
            chapter_dir / "scenes" / f"{selected['scene_id']}.yaml",
            "projected Scene Realization",
        )
        if not scene_path.is_file():
            raise FileNotFoundError(f"projected Scene Realization is missing for {selected['scene_id']}")
        raw_scene = yaml.safe_load(scene_path.read_text(encoding="utf-8"))
        if not isinstance(raw_scene, dict):
            raise ValueError("projected Scene Realization is malformed")
        projected_scene = SceneOutline.model_validate(raw_scene)
        if projected_scene.id != selected["scene_id"] or projected_scene.chapter_id != "chapter_01":
            raise ValueError("projected Scene Realization belongs to a different Scene or Chapter")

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
