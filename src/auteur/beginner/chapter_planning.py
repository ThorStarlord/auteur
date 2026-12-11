"""Chapter-N planning state, source currentness, and receipt safety."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from auteur.cartographer_outline import CartographerOutline
from auteur.host_agent import (
    HostAgentResponse,
    build_host_agent_request,
    load_host_agent_request,
    validate_host_agent_response,
    write_host_agent_request,
    write_host_agent_response,
)
from auteur.pipeline.runner import PipelineRunner
from auteur.project import Project, resolve_chapter_directory
from auteur.provenance import ArtifactStore, Lifecycle

from .continuation import build_contextual_chapter_plan

@dataclass(frozen=True)
class PreparedChapterPlan:
    chapter_index: int
    command_id: str
    request_id: str
    request_sha256: str
    request_path: Path
    response_path: Path


@dataclass(frozen=True)
class CompletedChapterPlan:
    chapter_index: int
    command_id: str
    status: str
    candidate_id: str
    candidate_path: Path | None
    chapter_summary: str | None
    conflict_report: str | None


@dataclass(frozen=True)
class AcceptedChapterPlan:
    chapter_index: int
    command_id: str
    status: str
    accepted_snapshot_path: Path
    canonical_outline_path: Path
    content_hash: str


def _safe_id(value: str) -> str:
    result = value.strip()
    if not result or not re.fullmatch(r"[A-Za-z0-9._-]+", result):
        raise ValueError("command_id must be a non-empty path-safe identifier")
    return result


def _chapter_dir(root: Path, chapter_index: int) -> Path:
    path = resolve_chapter_directory(root, chapter_index)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Chapter directory must stay inside the project")
    return path


def _validate_outline_path(root: Path, path: Path) -> Path:
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Chapter outline must stay inside the project")
    return path


def _chapter_outline_path(root: Path, chapter_index: int) -> Path:
    return _validate_outline_path(root, _chapter_dir(root, chapter_index) / "outline.yaml")


def _planning_dir(root: Path, chapter_index: int) -> Path:
    path = root / ".auteur" / "beginner" / "chapter_planning" / f"chapter-{chapter_index:02d}"
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Chapter planning artifacts must stay inside the project")
    return path


def _candidate_path(root: Path, receipt: dict[str, Any]) -> Path:
    relative_path = receipt.get("candidate_path")
    if not isinstance(relative_path, str) or not relative_path:
        raise ValueError("Chapter plan receipt has no proposal path")
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("Chapter plan proposal must stay inside the project")
    return path


def _receipt_path(root: Path, chapter_index: int, command_id: str) -> Path:
    return _planning_dir(root, chapter_index) / f"{command_id}.receipt.json"


def _fingerprint(system: str, user: str) -> str:
    return hashlib.sha256(
        json.dumps(
            {"system": system, "user": user},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def _accepted_source_manifest(root: Path, context: dict[str, Any]) -> dict[str, Any]:
    evidence = context.get("evidence_index", {})
    if not isinstance(evidence, dict):
        raise ValueError("Chapter planning context has no accepted-source index")
    manifest: dict[str, Any] = {}
    file_hashes: dict[str, str] = {}
    for key in ("accepted_chapter_refs", "accepted_expression_refs", "structure_refs"):
        refs = evidence.get(key, [])
        if not isinstance(refs, list):
            raise ValueError(f"Chapter planning source index {key} is invalid")
        manifest[key] = sorted(ref for ref in refs if isinstance(ref, str))
        for ref in manifest[key]:
            path = (root / ref).resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError("Chapter planning source must stay inside the project")
            file_hashes[ref] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"
    event_refs = evidence.get("accepted_event_refs", [])
    if not isinstance(event_refs, list):
        raise ValueError("Chapter planning accepted-event index is invalid")
    manifest["accepted_event_refs"] = sorted(ref for ref in event_refs if isinstance(ref, str))
    bible_path = root / "bible.json"
    file_hashes["bible.json"] = hashlib.sha256(bible_path.read_bytes()).hexdigest() if bible_path.is_file() else "missing"
    manifest["file_hashes"] = file_hashes
    manifest["pending_updates"] = context.get("pending_updates", [])
    manifest["uncertainty"] = context.get("uncertainty", [])
    return manifest


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid Chapter planning receipt: {path.name}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"invalid Chapter planning receipt: {path.name}")
    return value


def _current_plan(root: Path, chapter_index: int) -> tuple[str, str, str, dict[str, Any]]:
    _chapter_outline_path(root, chapter_index)
    project = Project.load(root)
    result = PipelineRunner(project.blueprint).plan_chapter(chapter_index, project=project)
    context_plan = build_contextual_chapter_plan(root, chapter_index)
    context = context_plan.context.get("author_context")
    if not isinstance(context, dict):
        raise ValueError("Chapter planning requires current accepted author context")
    prior_refs = context.get("evidence_index", {}).get("accepted_chapter_refs", [])
    if not prior_refs:
        raise ValueError(f"Chapter {chapter_index} needs an accepted earlier Chapter before continuation planning")
    context_yaml = yaml.safe_dump(context, sort_keys=False, allow_unicode=True).rstrip()
    user = (
        result.user_message
        + "\n\n# CURRENT ACCEPTED AUTHOR CONTEXT\n"
        + "Use this bounded context from the accepted prior Chapters and state. "
        + "Do not treat uncertain details as accepted canon.\n"
        + context_yaml
    )
    source_user = (
        result.user_message
        + "\n\n# ACCEPTED SOURCE MANIFEST\n"
        + json.dumps(_accepted_source_manifest(root, context), ensure_ascii=False, sort_keys=True)
    )
    return result.system_prompt, user, _fingerprint(result.system_prompt, source_user), context


def _outline_state(
    root: Path,
    chapter_index: int,
    outline_path: Path,
    outline: Any | None = None,
) -> tuple[Any | None, bool]:
    _validate_outline_path(root, outline_path)
    if not outline_path.is_file():
        return None, False
    if outline is None:
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    metadata = ArtifactStore(root).status(outline_path, "chapter_outline")
    source_provenance = outline.get("source_provenance", {}) if isinstance(outline, dict) else {}
    if not isinstance(source_provenance, dict):
        source_provenance = {}
    if source_provenance.get("kind") != "accepted_prior_chapter_context":
        return metadata, True
    try:
        _, _, source_fingerprint, _ = _current_plan(root, chapter_index)
    except ValueError:
        return metadata, False
    return metadata, source_provenance.get("source_fingerprint") == source_fingerprint


def _outline_ready(metadata: Any | None, source_current: bool) -> bool:
    return bool(
        metadata is not None
        and metadata.lifecycle is Lifecycle.ACCEPTED
        and metadata.health == "valid"
        and metadata.freshness == "fresh"
        and source_current
    )


def prepare_chapter_plan(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
) -> PreparedChapterPlan:
    if type(chapter_index) is not int or chapter_index <= 1:
        raise ValueError("Chapter-N planning is for Chapters after the first accepted Chapter")
    command_id = _safe_id(command_id)
    root = Path(project_root).resolve()
    outline_path = _chapter_outline_path(root, chapter_index)
    existing_metadata, existing_source_current = _outline_state(root, chapter_index, outline_path)
    if _outline_ready(existing_metadata, existing_source_current):
        raise ValueError(f"Chapter {chapter_index} already has a current accepted outline")
    system, user, source_fingerprint, context = _current_plan(root, chapter_index)
    request_path = _planning_dir(root, chapter_index) / f"{command_id}.request.json"
    response_path = _planning_dir(root, chapter_index) / f"{command_id}.response.json"
    receipt_path = _receipt_path(root, chapter_index, command_id)
    request = build_host_agent_request(
        candidate_id=f"chapter-{chapter_index:02d}-plan-{command_id}",
        role="chapter_planning",
        system=system,
        user=user,
        settings={"temperature": 0.4, "max_tokens": 4000},
        output_contract={
            "format": "yaml",
            "schema": "auteur.cartographer_outline.v1",
            "chapter_index": chapter_index,
            "authority": "proposal_only",
        },
    )
    if receipt_path.is_file():
        receipt = _read_json(receipt_path)
        if receipt.get("source_fingerprint") != source_fingerprint:
            raise ValueError("Chapter plan request is stale; prepare a new command")
        prior_request = load_host_agent_request(request_path)
        if prior_request.request_sha256 != request.request_sha256:
            raise ValueError("Chapter plan request changed; prepare a new command")
    else:
        write_host_agent_request(request_path, request)
        _write_json(
            receipt_path,
            {
                "status": "awaiting_host_agent",
                "chapter_index": chapter_index,
                "command_id": command_id,
                "candidate_id": command_id,
                "request_id": request.request_id,
                "request_sha256": request.request_sha256,
                "source_fingerprint": source_fingerprint,
                "accepted_chapter_refs": context["evidence_index"]["accepted_chapter_refs"],
                "accepted_expression_refs": context["evidence_index"]["accepted_expression_refs"],
                "request_path": request_path.relative_to(root).as_posix(),
                "response_path": response_path.relative_to(root).as_posix(),
            },
        )
    return PreparedChapterPlan(
        chapter_index=chapter_index,
        command_id=command_id,
        request_id=request.request_id,
        request_sha256=request.request_sha256,
        request_path=request_path,
        response_path=response_path,
    )

def _outline_from_response(text: str, chapter_index: int) -> tuple[dict[str, Any], str | None]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    raw = yaml.safe_load(cleaned)
    if not isinstance(raw, dict):
        raise ValueError("Cartographer response must be one YAML mapping")
    outline = CartographerOutline.model_validate(raw)
    if outline.scope != "chapter" or outline.chapter_index != chapter_index:
        raise ValueError("Cartographer response must identify this Chapter and chapter scope")
    if outline.conflict_report:
        return outline.model_dump(mode="json"), outline.conflict_report
    if len({scene.scene_id for scene in outline.scenes}) != len(outline.scenes):
        raise ValueError("Cartographer response contains duplicate Scene IDs")
    return outline.model_dump(mode="json"), None

def complete_chapter_plan(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    response_payload: HostAgentResponse | dict[str, Any],
) -> CompletedChapterPlan:
    if type(chapter_index) is not int or chapter_index <= 1:
        raise ValueError("Chapter-N planning is for Chapters after the first accepted Chapter")
    command_id = _safe_id(command_id)
    root = Path(project_root).resolve()
    receipt_path = _receipt_path(root, chapter_index, command_id)
    request_path = _planning_dir(root, chapter_index) / f"{command_id}.request.json"
    if not receipt_path.is_file() or not request_path.is_file():
        raise FileNotFoundError("prepare this Chapter plan before completing it")
    receipt = _read_json(receipt_path)
    request = load_host_agent_request(request_path)
    if receipt.get("request_sha256") != request.request_sha256:
        raise ValueError("Chapter plan receipt does not match its request")
    _, _, source_fingerprint, context = _current_plan(root, chapter_index)
    if receipt.get("source_fingerprint") != source_fingerprint:
        raise ValueError("Chapter plan response is stale because accepted story context changed")
    response = validate_host_agent_response(request, response_payload)
    response_hash = hashlib.sha256(response.text.encode("utf-8")).hexdigest()
    if receipt.get("status") in {"proposed", "accepted", "conflict"}:
        if receipt.get("response_sha256") != response_hash:
            raise ValueError("Chapter plan request already completed with a different response")
        if receipt.get("status") == "conflict":
            conflict_report = receipt.get("conflict_report")
            if not isinstance(conflict_report, str):
                raise ValueError("Chapter plan conflict receipt is invalid")
            return CompletedChapterPlan(
                chapter_index, command_id, "conflict", command_id, None, None, conflict_report,
            )
        candidate_path = _candidate_path(root, receipt)
        if hashlib.sha256(candidate_path.read_bytes()).hexdigest() != receipt.get("candidate_sha256"):
            raise ValueError("Chapter plan proposal changed after validation")
        outline = yaml.safe_load(candidate_path.read_text(encoding="utf-8"))
        return CompletedChapterPlan(
            chapter_index, command_id, str(receipt.get("status")), command_id, candidate_path,
            outline.get("chapter_summary"), None,
        )
    outline, conflict_report = _outline_from_response(response.text, chapter_index)
    response_path = _planning_dir(root, chapter_index) / f"{command_id}.response.json"
    write_host_agent_response(response_path, response)
    if conflict_report:
        _write_json(
            receipt_path,
            {
                **receipt,
                "status": "conflict",
                "conflict_report": conflict_report,
                "response_sha256": response_hash,
            },
        )
        return CompletedChapterPlan(chapter_index, command_id, "conflict", command_id, None, None, conflict_report)

    outline["source_provenance"] = {
        "kind": "accepted_prior_chapter_context",
        "plan_command_id": command_id,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "source_fingerprint": source_fingerprint,
        "accepted_chapter_refs": context["evidence_index"]["accepted_chapter_refs"],
        "accepted_expression_refs": context["evidence_index"]["accepted_expression_refs"],
    }
    candidate_path = _planning_dir(root, chapter_index) / f"{command_id}.candidate.yaml"
    candidate_path.parent.mkdir(parents=True, exist_ok=True)
    candidate_path.write_text(yaml.safe_dump(outline, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
    candidate_hash = hashlib.sha256(candidate_path.read_bytes()).hexdigest()
    _write_json(
        receipt_path,
        {
            **receipt,
            "status": "proposed",
            "candidate_path": candidate_path.relative_to(root).as_posix(),
            "candidate_sha256": candidate_hash,
            "response_sha256": response_hash,
        },
    )
    return CompletedChapterPlan(
        chapter_index, command_id, "proposed", command_id, candidate_path,
        outline.get("chapter_summary"), None,
    )
