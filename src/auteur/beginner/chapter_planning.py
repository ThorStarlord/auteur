"""Chapter-N plan proposals routed through the existing Cartographer and Structure owners."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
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
from .continuation import accepted_milestone_fingerprint
from .literary_formalization import load_literary_source, source_chapter_sections
from .persistence import BeginnerSessionStore, _FilesystemLock


_GENERIC_POV_LABELS = {"protagonist", "antagonist", "detective", "culprit"}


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


def _studio_chapter_context(
    root: Path, chapter_index: int, workspace_id: str | None
) -> dict[str, Any] | None:
    """Return the selected working Studio division for this Chapter, if present."""
    if workspace_id is None:
        return None
    try:
        source = load_literary_source(root, workspace_id)
    except (OSError, ValueError) as exc:
        raise ValueError("the selected Studio literary source changed or could not be verified") from exc
    if source is None:
        return None
    store = BeginnerSessionStore(root, workspace_id)
    session = store.load()
    continuation = session.continuation
    if continuation is None or continuation.stale or not continuation.outline_accepted:
        raise ValueError("the selected Studio Outline must be current and accepted before Chapter planning")
    proposal = continuation.outline_proposal
    if proposal is None or proposal.source_manifest_sha256 is None:
        raise ValueError("the selected manuscript source has no source-bound working Outline")
    if source is None or source.manifest_sha256 != proposal.source_manifest_sha256:
        raise ValueError("the selected Studio literary source changed after Outline review")
    accepted_inputs = proposal.accepted_inputs_fingerprint or (
        proposal.source_fingerprint if proposal.source_manifest_sha256 is None else ""
    )
    if accepted_inputs != accepted_milestone_fingerprint(session.accepted_milestones):
        raise ValueError("accepted Identity or Structure changed after Studio Outline review")
    sections = dict(
        (alignment.chapter_index, (alignment, section))
        for alignment, section in source_chapter_sections(source)
    )
    outline_chapter = next(
        (chapter for chapter in proposal.chapters if chapter.chapter_index == chapter_index), None
    )
    if outline_chapter is None:
        raise ValueError(f"the accepted Studio Outline has no source-grounded proposal for Chapter {chapter_index}")
    selected = sections.get(chapter_index)
    if selected is not None:
        alignment, section = selected
        if (
            outline_chapter.source_item_id != alignment.source_item_id
            or outline_chapter.source_heading != alignment.source_heading
            or outline_chapter.source_section_sha256 != alignment.source_section_sha256
        ):
            raise ValueError(f"the accepted Studio Outline no longer matches the source division for Chapter {chapter_index}")
        return {
            "authority": "working_source_and_accepted_working_outline; not accepted native Chapter content",
            "source_kind": "explicit_source_division",
            "workspace_id": workspace_id,
            "source_manifest_sha256": source.manifest_sha256,
            "source_item_id": alignment.source_item_id,
            "source_heading": alignment.source_heading,
            "source_section_sha256": alignment.source_section_sha256,
            "source_section": section,
            "selected_sources": [
                {
                    "source_item_id": alignment.source_item_id,
                    "source_heading": alignment.source_heading,
                    "source_section_sha256": alignment.source_section_sha256,
                    "source_evidence": outline_chapter.source_evidence,
                }
            ],
            "outline_chapter": outline_chapter.model_dump(mode="json"),
            "accepted_inputs_fingerprint": accepted_inputs,
        }

    # Exploratory scenes and fragments have no existing Chapter divisions.
    # Carry forward only the exact source item selected by this Chapter's
    # accepted working Outline, while preserving that interpretation's
    # source citation and the distinction between evidence and development.
    if outline_chapter.source_heading is not None or outline_chapter.source_section_sha256 is not None:
        raise ValueError("a source-derived Chapter proposal cannot claim an existing source division")
    item = next((item for item in source.items if item.item_id == outline_chapter.source_item_id), None)
    if item is None or not outline_chapter.source_evidence or outline_chapter.source_evidence not in item.canvas_item.content:
        raise ValueError(f"the accepted Studio Outline has no current source evidence for Chapter {chapter_index}")
    if not outline_chapter.source_interpretation:
        raise ValueError(f"the accepted Studio Outline has no source interpretation for Chapter {chapter_index}")
    return {
        "authority": "selected working source and accepted working Outline interpretation; not accepted native Chapter content",
        "source_kind": "source_derived_outline",
        "workspace_id": workspace_id,
        "source_manifest_sha256": source.manifest_sha256,
        "source_item_id": item.item_id,
        "source_title": item.canvas_item.title,
        "source_item_sha256": item.content_sha256,
        "source_item": item.canvas_item.model_dump(mode="json"),
        "source_evidence": outline_chapter.source_evidence,
        "source_interpretation": outline_chapter.source_interpretation,
        "source_uncertainties": outline_chapter.source_uncertainties,
        "proposed_developments": outline_chapter.proposed_developments,
        "selected_sources": [
            {
                "source_item_id": item.item_id,
                "source_evidence": outline_chapter.source_evidence,
            }
        ],
        "outline_chapter": outline_chapter.model_dump(mode="json"),
        "accepted_inputs_fingerprint": accepted_inputs,
    }


def _accepted_prior_pov_context(
    root: Path,
    chapter_index: int,
    *,
    plan_cache: dict[int, tuple[str, str, str, dict[str, Any]]] | None = None,
    status_cache: dict[int, Any] | None = None,
    book_orientation: Any | None = None,
    project: Project | None = None,
    runner: PipelineRunner | None = None,
    pipeline_plans: dict[int, Any] | None = None,
) -> list[dict[str, Any]]:
    if book_orientation is None:
        from .book_orientation import project_book_orientation

        book_orientation = project_book_orientation(root)
    if plan_cache is None:
        plan_cache = {}
    store = ArtifactStore(root)
    if status_cache is None:
        prior_outlines = []
        for prior_index in range(1, chapter_index):
            outline_path = _chapter_outline_path(root, prior_index)
            if outline_path.is_file():
                prior_outlines.append((prior_index, outline_path))
        statuses = store.status_many(
            [(path, "chapter_outline") for _, path in prior_outlines]
        )
        status_cache = {index: statuses[path] for index, path in prior_outlines}
    accepted_povs: list[dict[str, Any]] = []
    for prior_index in range(1, chapter_index):
        outline_path = _chapter_outline_path(root, prior_index)
        if not outline_path.is_file():
            continue
        metadata = status_cache.get(prior_index)
        if metadata is None:
            metadata = store.status(outline_path, "chapter_outline")
        if (
            metadata.lifecycle is not Lifecycle.ACCEPTED
            or metadata.health != "valid"
            or metadata.freshness != "fresh"
        ):
            continue
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
        scenes = outline.get("scenes") if isinstance(outline, dict) else None
        if not isinstance(scenes, list):
            continue
        provenance = outline.get("source_provenance", {})
        if (
            isinstance(provenance, dict)
            and provenance.get("kind") == "accepted_prior_chapter_context"
        ):
            if project is None:
                project = Project.load(root)
            if runner is None:
                runner = PipelineRunner(project.blueprint)
            _, _, source_fingerprint, _ = _current_plan(
                root,
                prior_index,
                workspace_id=(
                    provenance.get("studio_workspace_id")
                    if isinstance(provenance.get("studio_workspace_id"), str)
                    else None
                ),
                _plan_cache=plan_cache,
                _status_cache=status_cache,
                _book_orientation=book_orientation,
                _project=project,
                _runner=runner,
                _pipeline_plans=pipeline_plans,
            )
            if provenance.get("source_fingerprint") != source_fingerprint:
                continue
        names = list(
            dict.fromkeys(
                scene["pov_character"].strip()
                for scene in scenes
                if isinstance(scene, dict)
                and isinstance(scene.get("pov_character"), str)
                and scene["pov_character"].strip()
                and scene["pov_character"].strip().casefold() not in _GENERIC_POV_LABELS
            )
        )
        if names:
            accepted_povs.append(
                {
                    "chapter_index": prior_index,
                    "source_ref": outline_path.relative_to(root).as_posix(),
                    "names": names,
                }
            )
    return accepted_povs


def _accepted_protagonist_arc_crosswalk(
    blueprint: Any,
    planning_call: Any,
    accepted_prior_pov_context: list[dict[str, Any]],
) -> str:
    named_povs = {
        name.strip()
        for item in accepted_prior_pov_context
        for name in item.get("names", [])
        if isinstance(name, str) and name.strip()
    }
    if len(named_povs) != 1:
        return ""
    accepted_pov = next(iter(named_povs))

    generic_protagonists = [
        character
        for character in blueprint.characters
        if character.role.value == "protagonist"
        and character.name.strip().casefold() in _GENERIC_POV_LABELS
    ]
    if len(generic_protagonists) != 1:
        return ""
    protagonist = generic_protagonists[0]
    directive = next(
        (
            item
            for item in planning_call.arc_directives
            if item.character.strip().casefold() == protagonist.name.strip().casefold()
        ),
        None,
    )
    if directive is None or not directive.next_milestone:
        return ""

    milestone_key = _milestone_match_key(directive.next_milestone)
    touched_in = [
        chapter.chapter_index
        for chapter in planning_call.accepted_prior_chapters
        if any(
            item.character.strip().casefold() == accepted_pov.casefold()
            and _milestone_match_key(item.milestone) == milestone_key
            for item in chapter.milestones_touched
        )
    ]
    if not touched_in:
        return ""

    chapters = ", ".join(f"Chapter {index}" for index in touched_in)
    source_refs = ", ".join(
        str(item.get("source_ref"))
        for item in accepted_prior_pov_context
        if accepted_pov in item.get("names", [])
    )
    return (
        "# PLANNING-ONLY PROTAGONIST ARC CROSSWALK\n"
        f"Blueprint archetype: {protagonist.name} (protagonist).\n"
        f"Accepted named POV: {accepted_pov}; accepted POV source: {source_refs}.\n"
        f"The matching milestone {directive.next_milestone!r} was touched in {chapters} "
        f"under {accepted_pov}'s accepted Chapter history. For this planning request only, "
        f"compare {protagonist.name}'s protagonist-arc milestone against that named history; "
        "continue from its consequences instead of replaying it. Preserve the authored "
        "Blueprint label and percentage. This does not rename the Blueprint or identify "
        "the Culprit, a personal identity, or a mystery cause."
    )


def _milestone_match_key(value: str) -> str:
    return " ".join(value.casefold().split()).rstrip(".!?")


def _accepted_source_manifest(
    root: Path,
    context: dict[str, Any],
    *,
    chapter_index: int,
    accepted_prior_pov_context: list[dict[str, Any]],
) -> dict[str, Any]:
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
    manifest["accepted_prior_pov_context"] = accepted_prior_pov_context
    for item in accepted_prior_pov_context:
        ref = item.get("source_ref")
        if isinstance(ref, str):
            path = (root / ref).resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError("Accepted POV source must stay inside the project")
            file_hashes[ref] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"
    bible_path = root / "bible.json"
    if bible_path.is_file():
        bible = json.loads(bible_path.read_text(encoding="utf-8"))
        events = bible.get("events", []) if isinstance(bible, dict) else None
        if not isinstance(events, list):
            raise ValueError("Chapter planning Bible events are invalid")
        manifest["accepted_events"] = [
            event
            for event in events
            if isinstance(event, dict)
            and type(event.get("chapter_index")) is int
            and event["chapter_index"] < chapter_index
        ]
    else:
        manifest["accepted_events"] = []
    for key in ("pending_updates", "uncertainty"):
        notices = context.get(key, [])
        if not isinstance(notices, list):
            raise ValueError(f"Chapter planning {key} are invalid")
        manifest[key] = [
            item
            for item in notices
            if isinstance(item, dict)
            and (
                type(item.get("chapter_index")) is not int
                or item["chapter_index"] < chapter_index
            )
        ]
    manifest["file_hashes"] = file_hashes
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


def _current_plan(
    root: Path,
    chapter_index: int,
    *,
    workspace_id: str | None = None,
    _plan_cache: dict[int, tuple[str, str, str, dict[str, Any]]] | None = None,
    _status_cache: dict[int, Any] | None = None,
    _book_orientation: Any | None = None,
    _project: Project | None = None,
    _runner: PipelineRunner | None = None,
    _pipeline_plans: dict[int, Any] | None = None,
) -> tuple[str, str, str, dict[str, Any]]:
    if _plan_cache is None:
        _plan_cache = {}
    cached = _plan_cache.get(chapter_index)
    if cached is not None:
        return cached
    if _book_orientation is None:
        from .book_orientation import project_book_orientation

        _book_orientation = project_book_orientation(root)
    if _project is None:
        _project = Project.load(root)
    if _runner is None:
        _runner = PipelineRunner(_project.blueprint)
    if _pipeline_plans is None:
        _pipeline_plans = _runner.plan_chapters(
            range(1, chapter_index + 1),
            project=_project,
        )
    if _status_cache is None:
        prior_outlines = []
        for prior_index in range(1, chapter_index):
            outline_path = _chapter_outline_path(root, prior_index)
            if outline_path.is_file():
                prior_outlines.append((prior_index, outline_path))
        statuses = ArtifactStore(root).status_many(
            [(path, "chapter_outline") for _, path in prior_outlines]
        )
        _status_cache = {index: statuses[path] for index, path in prior_outlines}

    _chapter_outline_path(root, chapter_index)
    result = _pipeline_plans[chapter_index]
    context_plan = build_contextual_chapter_plan(
        root,
        chapter_index,
        book_orientation=_book_orientation,
    )
    context = context_plan.context.get("author_context")
    if not isinstance(context, dict):
        raise ValueError("Chapter planning requires current accepted author context")
    prior_refs = context.get("evidence_index", {}).get("accepted_chapter_refs", [])
    if not prior_refs:
        raise ValueError(f"Chapter {chapter_index} needs an accepted earlier Chapter before continuation planning")
    accepted_prior_pov_context = _accepted_prior_pov_context(
        root,
        chapter_index,
        plan_cache=_plan_cache,
        status_cache=_status_cache,
        book_orientation=_book_orientation,
        project=_project,
        runner=_runner,
        pipeline_plans=_pipeline_plans,
    )
    arc_crosswalk = _accepted_protagonist_arc_crosswalk(
        _project.blueprint,
        result.call,
        accepted_prior_pov_context,
    )
    system = result.system_prompt + (
        "\n\n# Chapter-N continuation character-name precedence\n"
        "For Chapter-N planning, a specifically named POV in the accepted prior Chapter POV evidence "
        "below may be used for continuity even when a generic Blueprint archetype label differs. "
        "A generic label such as Detective or Culprit does not establish a personal identity or resolve "
        "an open story question. Use an accepted name only when the accepted story and Chapter context "
        "make the identity clear; do not invent or identify an unresolved character. If a needed POV "
        "or role mapping is not established, return a conflict_report instead of guessing. When the "
        "request says no tension target is specified and asks you to choose one, choose an estimate "
        "consistent with the act tone; the target plus-or-minus-one check applies only when a numeric "
        "target was supplied."
    )
    if arc_crosswalk:
        system += (
            "\n\nA planning-only protagonist arc crosswalk appears in the user context. "
            "It applies only to the identically worded milestone already touched in accepted "
            "history. Preserve the authored Blueprint label and percentage; do not extend the "
            "crosswalk to the antagonist, an unresolved character, or a mystery cause."
        )
    context_yaml = yaml.safe_dump(context, sort_keys=False, allow_unicode=True).rstrip()
    user = (
        result.user_message
        + "\n\n# CURRENT ACCEPTED AUTHOR CONTEXT\n"
        + "Use this bounded context from the accepted prior Chapters and state. "
        + "Do not treat uncertain details as accepted canon.\n"
        + context_yaml
        + "\n\n# ACCEPTED PRIOR CHAPTER POV EVIDENCE\n"
        + yaml.safe_dump(
            accepted_prior_pov_context or [],
            sort_keys=False,
            allow_unicode=True,
        ).rstrip()
    )
    if arc_crosswalk:
        user += "\n\n" + arc_crosswalk
    source_user = (
        result.user_message
        + "\n\n# ACCEPTED SOURCE MANIFEST\n"
        + json.dumps(
            _accepted_source_manifest(
                root,
                context,
                chapter_index=chapter_index,
                accepted_prior_pov_context=accepted_prior_pov_context,
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    studio_context = _studio_chapter_context(root, chapter_index, workspace_id)
    if studio_context is not None:
        system += (
            "\n\n# Selected Studio source material\n"
            "The supplied source division or selected source item and its accepted working Outline entry are "
            "source material and author-reviewed working interpretation. They are not accepted native Chapter "
            "events or facts. Use only the supplied material for this matching Chapter; preserve uncertainty and "
            "do not silently promote proposed developments into canon."
        )
        studio_yaml = yaml.safe_dump(studio_context, sort_keys=False, allow_unicode=True).rstrip()
        user += "\n\n# SELECTED STUDIO SOURCE MATERIAL AND WORKING OUTLINE\n" + studio_yaml
        source_user += "\n\n# SELECTED STUDIO SOURCE MATERIAL AND WORKING OUTLINE\n" + studio_yaml
    result = system, user, _fingerprint(system, source_user), context
    _plan_cache[chapter_index] = result
    return result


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
    artifacts = ArtifactStore(root)
    metadata = artifacts.status(outline_path, "chapter_outline")
    if metadata.content_hash != artifacts.content_hash(outline_path):
        return metadata, False
    source_provenance = outline.get("source_provenance", {}) if isinstance(outline, dict) else {}
    if not isinstance(source_provenance, dict):
        source_provenance = {}
    if source_provenance.get("kind") != "accepted_prior_chapter_context":
        return metadata, True
    workspace_id = source_provenance.get("studio_workspace_id")
    if workspace_id is not None and not isinstance(workspace_id, str):
        return metadata, False
    try:
        _, _, source_fingerprint, _ = _current_plan(
            root, chapter_index, workspace_id=workspace_id
        )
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


def _matches_cartographer_chapter_split(
    root: Path,
    chapter_index: int,
    outline: Any,
) -> bool:
    source_path = root / "cartographer_outline.yaml"
    _validate_outline_path(root, source_path)
    if not source_path.is_file():
        return False
    source = yaml.safe_load(source_path.read_text(encoding="utf-8"))
    if not isinstance(source, dict) or not isinstance(source.get("chapters"), list):
        return False
    return any(
        isinstance(chapter, dict)
        and chapter.get("chapter_index") == chapter_index
        and chapter == outline
        for chapter in source["chapters"]
    )


def _preserve_cartographer_chapter_split(
    root: Path,
    chapter_index: int,
    outline_path: Path,
    command_id: str,
) -> None:
    archive_path = _chapter_dir(root, chapter_index) / "cartographer_outline.yaml"
    _validate_outline_path(root, archive_path)
    source_bytes = outline_path.read_bytes()
    if archive_path.exists():
        if archive_path.read_bytes() != source_bytes:
            raise FileExistsError(
                f"Chapter {chapter_index} Cartographer source archive already exists; it was preserved"
            )
        return
    temporary = archive_path.with_name(f".{archive_path.name}.{command_id}.tmp")
    if temporary.is_symlink():
        raise ValueError("Chapter Cartographer source archive must stay inside the project")
    temporary.write_bytes(source_bytes)
    try:
        try:
            os.link(temporary, archive_path)
        except FileExistsError:
            if archive_path.read_bytes() != source_bytes:
                raise FileExistsError(
                    f"Chapter {chapter_index} Cartographer source archive already exists; it was preserved"
                )
    finally:
        temporary.unlink(missing_ok=True)


def prepare_chapter_plan(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    workspace_id: str | None = None,
) -> PreparedChapterPlan:
    if type(chapter_index) is not int or chapter_index <= 1:
        raise ValueError("Chapter-N planning is for Chapters after the first accepted Chapter")
    command_id = _safe_id(command_id)
    root = Path(project_root).resolve()
    outline_path = _chapter_outline_path(root, chapter_index)
    existing_metadata, existing_source_current = _outline_state(root, chapter_index, outline_path)
    if _outline_ready(existing_metadata, existing_source_current):
        raise ValueError(f"Chapter {chapter_index} already has a current accepted outline")
    if workspace_id is not None:
        _safe_id(workspace_id)
    system, user, source_fingerprint, context = _current_plan(
        root, chapter_index, workspace_id=workspace_id
    )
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
                "workspace_id": workspace_id,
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
    workspace_id = receipt.get("workspace_id")
    if workspace_id is not None and not isinstance(workspace_id, str):
        raise ValueError("Chapter plan receipt has an invalid Studio workspace identity")
    _, _, source_fingerprint, context = _current_plan(
        root, chapter_index, workspace_id=workspace_id
    )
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
    studio_context = _studio_chapter_context(root, chapter_index, workspace_id)
    if studio_context is not None:
        outline["source_provenance"].update(
            {
                "studio_workspace_id": workspace_id,
                "studio_source_context": studio_context,
            }
        )
    candidate_path = _planning_dir(root, chapter_index) / f"{command_id}.candidate.yaml"
    candidate_path.parent.mkdir(parents=True, exist_ok=True)
    candidate_path.write_text(yaml.safe_dump(outline, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
    candidate_hash = hashlib.sha256(candidate_path.read_bytes()).hexdigest()
    _, _, final_source_fingerprint, _ = _current_plan(
        root, chapter_index, workspace_id=workspace_id
    )
    if final_source_fingerprint != source_fingerprint:
        candidate_path.unlink(missing_ok=True)
        raise ValueError("Chapter plan response became stale before proposal persistence")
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


def accept_chapter_plan(
    project_root: Path,
    chapter_index: int,
    *,
    candidate_id: str,
    command_id: str,
) -> AcceptedChapterPlan:
    if type(chapter_index) is not int or chapter_index <= 1:
        raise ValueError("Chapter-N planning is for Chapters after the first accepted Chapter")
    candidate_id = _safe_id(candidate_id)
    command_id = _safe_id(command_id)
    root = Path(project_root).resolve()
    receipt_path = _receipt_path(root, chapter_index, candidate_id)
    if not receipt_path.is_file():
        raise FileNotFoundError("Chapter plan proposal does not exist")
    receipt = _read_json(receipt_path)
    if receipt.get("status") == "accepted":
        existing = _chapter_outline_path(root, chapter_index)
        snapshot_path = _candidate_path(root, receipt)
        content_hash = receipt.get("accepted_content_sha256")
        artifact_content_hash = receipt.get("accepted_artifact_content_hash")
        acceptance_command_id = receipt.get("acceptance_command_id")
        accepted_artifact_id = receipt.get("accepted_artifact_id")
        accepted_revision = receipt.get("accepted_revision")
        if not isinstance(content_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", content_hash):
            raise ValueError("accepted Chapter plan receipt has no valid content hash")
        if not isinstance(acceptance_command_id, str) or not acceptance_command_id:
            raise ValueError("accepted Chapter plan receipt has no acceptance command")
        if not isinstance(accepted_artifact_id, str) or type(accepted_revision) is not int or accepted_revision < 1:
            raise ValueError("accepted Chapter plan receipt has no valid accepted artifact identity")
        historical = ArtifactStore(root).get_revision(accepted_artifact_id, accepted_revision)
        if (
            historical.artifact_id != accepted_artifact_id
            or historical.revision != accepted_revision
            or historical.lifecycle is not Lifecycle.ACCEPTED
            or historical.content_hash != artifact_content_hash
        ):
            raise ValueError("accepted Chapter plan revision does not match its receipt")
        if hashlib.sha256(snapshot_path.read_bytes()).hexdigest() != content_hash:
            raise ValueError("accepted Chapter plan snapshot does not match its receipt")
        return AcceptedChapterPlan(
            chapter_index,
            acceptance_command_id,
            "accepted",
            snapshot_path,
            existing,
            content_hash,
        )
    if receipt.get("status") != "proposed":
        raise ValueError("only a current Chapter plan proposal can be accepted")
    workspace_id = receipt.get("workspace_id")
    if workspace_id is not None and not isinstance(workspace_id, str):
        raise ValueError("Chapter plan receipt has an invalid Studio workspace identity")
    _, _, source_fingerprint, _ = _current_plan(
        root, chapter_index, workspace_id=workspace_id
    )
    if receipt.get("source_fingerprint") != source_fingerprint:
        raise ValueError("Chapter plan proposal is stale because accepted story context changed")
    candidate_path = _candidate_path(root, receipt)
    candidate_bytes = candidate_path.read_bytes()
    candidate_hash = hashlib.sha256(candidate_bytes).hexdigest()
    if candidate_hash != receipt.get("candidate_sha256"):
        raise ValueError("Chapter plan proposal changed after validation")
    outline_data = yaml.safe_load(candidate_bytes)
    _outline_from_response(yaml.safe_dump({k: v for k, v in outline_data.items() if k != "source_provenance"}, sort_keys=False), chapter_index)

    outline_path = _chapter_outline_path(root, chapter_index)
    store = ArtifactStore(root)
    replace_stale_outline = False
    if outline_path.is_file() or outline_path.is_symlink():
        metadata, source_current = _outline_state(root, chapter_index, outline_path)
        current = yaml.safe_load(outline_path.read_text(encoding="utf-8")) or {}
        provenance = current.get("source_provenance", {})
        current_proposal = (
            isinstance(provenance, dict)
            and provenance.get("plan_command_id") == candidate_id
            and outline_path.read_bytes() == candidate_bytes
        )
        if current_proposal:
            if metadata is not None and metadata.lifecycle is Lifecycle.ACCEPTED:
                if not _outline_ready(metadata, source_current):
                    raise ValueError("accepted Chapter plan became stale; prepare a new proposal")
                content_hash = hashlib.sha256(outline_path.read_bytes()).hexdigest()
                _write_json(
                    receipt_path,
                    {
                        **receipt,
                        "status": "accepted",
                        "acceptance_command_id": command_id,
                        "accepted_artifact_id": metadata.artifact_id,
                        "accepted_revision": metadata.revision,
                        "accepted_artifact_content_hash": metadata.content_hash,
                        "accepted_content_sha256": content_hash,
                    },
                )
                return AcceptedChapterPlan(
                    chapter_index,
                    command_id,
                    "accepted",
                    candidate_path,
                    outline_path,
                    content_hash,
                )
            raise FileExistsError(f"Chapter {chapter_index} outline already exists; it was preserved")
        elif metadata is not None and metadata.lifecycle is Lifecycle.ACCEPTED:
            if _outline_ready(metadata, source_current):
                raise FileExistsError(f"Chapter {chapter_index} already has a current accepted outline")
            replace_stale_outline = True
        elif _matches_cartographer_chapter_split(root, chapter_index, current):
            _preserve_cartographer_chapter_split(root, chapter_index, outline_path, command_id)
            replace_stale_outline = True
        else:
            raise FileExistsError(f"Chapter {chapter_index} outline already exists; it was preserved")
    else:
        outline_path.parent.mkdir(parents=True, exist_ok=True)
    if not outline_path.parent.resolve().is_relative_to(root):
        raise ValueError("Chapter outline directory must stay inside the project")
    temporary = outline_path.with_name(f".{outline_path.name}.{command_id}.tmp")
    workspace_store = BeginnerSessionStore(root, workspace_id) if workspace_id is not None else None
    acceptance_lock = (
        _FilesystemLock(workspace_store._session_lock_for_io())
        if workspace_store is not None
        else nullcontext()
    )
    with acceptance_lock:
        temporary.write_bytes(candidate_bytes)
        try:
            _, _, final_source_fingerprint, _ = _current_plan(
                root, chapter_index, workspace_id=workspace_id
            )
            if final_source_fingerprint != source_fingerprint:
                raise ValueError("Chapter plan proposal became stale before author acceptance")
            if replace_stale_outline:
                os.replace(temporary, outline_path)
            else:
                try:
                    os.link(temporary, outline_path)
                except FileExistsError as exc:
                    raise FileExistsError(f"Chapter {chapter_index} outline was created concurrently; it was preserved") from exc
        finally:
            temporary.unlink(missing_ok=True)
        accepted = store.accept(
            outline_path,
            "chapter_outline",
            accepted_by="author",
            rationale=f"Explicitly accepted Chapter planning proposal {candidate_id} (command {command_id}).",
            record_accepted_at=True,
        )
        if accepted is None or accepted.lifecycle is not Lifecycle.ACCEPTED:
            raise ValueError("Chapter Outline owner did not accept the proposed plan")
        content_hash = hashlib.sha256(outline_path.read_bytes()).hexdigest()
        _write_json(
            receipt_path,
            {
                **receipt,
                "status": "accepted",
                "acceptance_command_id": command_id,
                "accepted_artifact_id": accepted.artifact_id,
                "accepted_revision": accepted.revision,
                "accepted_artifact_content_hash": accepted.content_hash,
                "accepted_content_sha256": content_hash,
            },
        )
    return AcceptedChapterPlan(
        chapter_index,
        command_id,
        "accepted",
        candidate_path,
        outline_path,
        content_hash,
    )


def project_chapter_planning(project_root: Path, chapter_index: int) -> dict[str, Any]:
    if type(chapter_index) is not int or chapter_index <= 1:
        raise ValueError("Chapter-N planning is for Chapters after the first accepted Chapter")
    root = Path(project_root).resolve()
    outline_path = _chapter_outline_path(root, chapter_index)
    plan = build_contextual_chapter_plan(root, chapter_index)
    outline = None
    outline_status = "absent"
    outline_health = "invalid"
    outline_freshness = "unknown"
    outline_source_current = False
    if outline_path.is_file():
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
        metadata, outline_source_current = _outline_state(root, chapter_index, outline_path, outline)
        if metadata is None:
            raise ValueError("Chapter outline disappeared while projecting planning state")
        outline_status = metadata.lifecycle.value
        outline_health = metadata.health
        outline_freshness = metadata.freshness
        if not outline_source_current:
            outline_freshness = "stale"
    latest_receipt = None
    latest_candidate = None
    directory = _planning_dir(root, chapter_index)
    if directory.is_dir():
        receipts = sorted(directory.glob("*.receipt.json"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
        if receipts:
            latest_receipt = _read_json(receipts[0])
            if latest_receipt.get("candidate_path"):
                try:
                    candidate_path = _candidate_path(root, latest_receipt)
                except ValueError:
                    candidate_path = None
                if candidate_path is not None:
                    latest_candidate = yaml.safe_load(candidate_path.read_text(encoding="utf-8"))
    return {
        "chapter_index": chapter_index,
        "intended_role": plan.intended_role,
        "context": plan.context,
        "source_refs": list(plan.source_refs),
        "divergences": list(plan.divergences),
        "draft_handoff_ready": plan.draft_handoff_ready,
        "outline_status": outline_status,
        "outline_health": outline_health,
        "outline_freshness": outline_freshness,
        "outline_source_current": outline_source_current,
        "outline_ready": outline_status == Lifecycle.ACCEPTED.value
        and outline_health == "valid"
        and outline_freshness == "fresh"
        and outline_source_current,
        "outline": outline,
        "latest_plan": latest_receipt,
        "candidate": latest_candidate,
    }


def ensure_chapter_plan_current_for_drafting(
    project_root: Path,
    chapter_index: int,
    *,
    current_source_fingerprint: str | None = None,
) -> None:
    """Reject a stale accepted prior-context plan on every Chapter drafting surface."""
    if type(chapter_index) is not int or chapter_index <= 1:
        return
    root = Path(project_root).resolve()
    outline_path = _chapter_outline_path(root, chapter_index)
    if not outline_path.is_file():
        return
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    provenance = outline.get("source_provenance", {}) if isinstance(outline, dict) else {}
    if current_source_fingerprint is None:
        if not isinstance(provenance, dict) or provenance.get("kind") != "accepted_prior_chapter_context":
            return
        metadata, source_current = _outline_state(root, chapter_index, outline_path, outline)
    else:
        metadata = ArtifactStore(root).status(outline_path, "chapter_outline")
        source_current = bool(
            isinstance(provenance, dict)
            and provenance.get("kind") == "accepted_prior_chapter_context"
            and provenance.get("source_fingerprint") == current_source_fingerprint
        )
    if not _outline_ready(metadata, source_current):
        raise ValueError(f"Chapter {chapter_index} accepted plan is stale or invalid; prepare a current plan first")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chapter-N Cartographer host-agent handoff.")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--chapter", type=int, required=True)
    actions = parser.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser("prepare")
    prepare.add_argument("--command-id", required=True)
    complete = actions.add_parser("complete")
    complete.add_argument("--command-id", required=True)
    complete.add_argument("--response-file", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "prepare":
            result = prepare_chapter_plan(args.project, args.chapter, command_id=args.command_id)
        else:
            response = json.loads(args.response_file.read_text(encoding="utf-8"))
            result = complete_chapter_plan(
                args.project,
                args.chapter,
                command_id=args.command_id,
                response_payload=response,
            )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(asdict(result), indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
