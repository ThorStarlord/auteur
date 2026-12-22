"""Derived post-draft review contracts.

This module deliberately reads existing chapter artifacts.  It does not write
canon, call a provider, or decide whether prose is artistically successful.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, field, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any

import yaml

from .creative_divergence import infer_creative_discoveries, proposal_target_for
from .persistence import _FilesystemLock


class ChapterProductionStatus(str, Enum):
    NOT_STARTED = "not_started"
    HANDOFF_READY = "handoff_ready"
    CANDIDATE_DRAFT = "candidate_draft"
    REVISION_REQUIRED = "revision_required"
    ACCEPTED = "accepted"
    STALE = "stale"


@dataclass(frozen=True)
class DraftReviewProjection:
    chapter_index: int
    source_draft: str | None
    draft_text: str | None
    draft_version: int | None
    draft_sha256: str | None
    production_status: ChapterProductionStatus
    accepted: bool
    revision_comparison: dict[str, Any] | None = None
    review_artifact: str | None = None
    review_available: bool = False
    review_error: str | None = None
    blocking_findings: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    plan_alignment: dict[str, Any] = field(default_factory=dict)
    accepted_input_refs: list[str] = field(default_factory=list)
    revision_options: list[str] = field(default_factory=list)
    recommended_next_action: str = ""
    stale: bool = False
    review_stale: bool = False
    review_action_ready: bool = False
    creative_discoveries: list[dict[str, str]] = field(default_factory=list)
    reconciliation_available: bool = False
    import_source: dict[str, Any] | None = None
    planning_fingerprint: str | None = None


@dataclass(frozen=True)
class AcceptanceReconciliation:
    chapter_index: int
    command_id: str
    reconciled: bool
    authority_result: Any = None


@dataclass(frozen=True)
class RevisionHandoff:
    chapter_index: int
    source_draft: str
    route: str
    decision: str
    path: Path


@dataclass(frozen=True)
class CreativeDivergenceResolution:
    chapter_index: int
    decision: str
    source_draft: str
    accepted: bool
    path: Path
    proposal_count: int = 0


def _draft_version(path: Path) -> int:
    match = re.fullmatch(r"draft_v(\d+)", path.stem)
    if not match:
        raise ValueError(f"invalid draft filename: {path.name}")
    return int(match.group(1))


def chapter_review_upstream_fingerprint(project_root: Path, chapter_index: int) -> str:
    """Fingerprint the accepted story and current/prior Chapter context."""
    digest = hashlib.sha256()
    paths = [
        project_root / "story_identity.yaml",
        project_root / "blueprint.yaml",
        project_root / "outline.yaml",
    ]
    bible_path = project_root / "bible.json"
    if bible_path.is_file():
        try:
            bible = json.loads(bible_path.read_text(encoding="utf-8"))
            if isinstance(bible, dict):
                # Acceptance records the current Chapter in the Story Bible.
                # That is an effect of accepting this draft, not an upstream
                # change that should immediately stale it.
                events = bible.get("events")
                if isinstance(events, list):
                    bible["events"] = [
                        event
                        for event in events
                        if not isinstance(event, dict)
                        or not isinstance(event.get("chapter_index"), int)
                        or event["chapter_index"] < chapter_index
                    ]
                tension = bible.get("realized_tension")
                if isinstance(tension, list):
                    prior = tension[: max(chapter_index - 1, 0)]
                    # Accepting a later Chapter pads earlier unrecorded slots
                    # with None; that padding is not an upstream change (T4).
                    while prior and prior[-1] is None:
                        prior.pop()
                    bible["realized_tension"] = prior
                digest.update(bible_path.relative_to(project_root).as_posix().encode())
                digest.update(json.dumps(bible, indent=2, ensure_ascii=False).encode())
            else:
                digest.update(bible_path.relative_to(project_root).as_posix().encode())
                digest.update(bible_path.read_bytes())
        except (OSError, json.JSONDecodeError):
            digest.update(bible_path.relative_to(project_root).as_posix().encode())
            digest.update(bible_path.read_bytes())
    chapter_root = project_root / "chapters"
    if chapter_root.is_dir():
        for directory in chapter_root.iterdir():
            try:
                index = int(directory.name)
            except ValueError:
                continue
            if not directory.is_dir() or index > chapter_index:
                continue
            paths.append(directory / "outline.yaml")
            if index < chapter_index:
                paths.append(directory / "final.md")
                paths.extend(directory.glob("scene*.yaml"))
                paths.extend((directory / "scenes").glob("*.yaml"))
            # Current Chapter Scene Realizations are downstream of its prose.
    for path in sorted(paths):
        if path.is_file():
            digest.update(path.relative_to(project_root).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def assert_imported_draft_current(
    project_root: Path,
    chapter_index: int,
    draft_path: Path,
) -> None:
    """Refuse a staged imported draft whose source or planning context is no longer current."""
    metadata_path = Path(draft_path).with_suffix(".meta.json")
    if not metadata_path.is_file():
        return
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"invalid draft metadata for {Path(draft_path).name}") from exc
    if not isinstance(metadata, dict):
        raise ValueError(f"invalid draft metadata for {Path(draft_path).name}")
    import_source = metadata.get("import_source")
    if import_source is None:
        return
    if not isinstance(import_source, dict):
        raise ValueError("draft import source metadata is invalid")
    candidate_sha256 = hashlib.sha256(Path(draft_path).read_bytes()).hexdigest()
    from .chapter_generation import assert_import_source_current

    assert_import_source_current(project_root, import_source, candidate_sha256)
    stored_upstream = metadata.get("upstream_fingerprint")
    if isinstance(stored_upstream, str) and stored_upstream:
        if stored_upstream != chapter_review_upstream_fingerprint(project_root, chapter_index):
            raise ValueError(
                "The story plan changed after this draft was staged; review or restage before keeping it."
            )


def _findings(report: Any) -> tuple[list[str], list[str]]:
    if not isinstance(report, dict) or not isinstance(report.get("findings", []), list):
        raise ValueError("review report has no findings list")
    blocking: list[str] = []
    warnings: list[str] = []
    for finding in report["findings"]:
        if not isinstance(finding, dict):
            raise ValueError("review finding is not an object")
        message = finding.get("message") or finding.get("explanation") or finding.get("detail")
        if not isinstance(message, str) or not message.strip():
            critic = finding.get("critic")
            rule = finding.get("rule")
            evidence = finding.get("evidence")
            requested_change = finding.get("requested_change")
            if any(value is not None for value in (critic, rule, evidence, requested_change)):
                label = str(critic) if critic else "critic"
                if rule:
                    label = f"{label} ({rule})"
                message = f"{label}: {evidence}" if evidence else label
                if requested_change:
                    message = f"{message} Requested change: {requested_change}"
        if not isinstance(message, str) or not message.strip():
            raise ValueError("review finding has no message")
        severity = str(finding.get("severity", "WARNING")).upper()
        (blocking if severity in {"ERROR", "FATAL", "BLOCKER"} else warnings).append(message)
    return blocking, warnings


def _creative_discovery_baseline_text(
    project_root: Path,
    chapter_index: int,
    chapter_dir: Path,
) -> str:
    """Compare draft hints with accepted story context, not only this outline."""
    paths = [
        project_root / "story_identity.yaml",
        project_root / "blueprint.yaml",
        project_root / "outline.yaml",
        project_root / "bible.json",
        chapter_dir / "outline.yaml",
    ]
    from .book_orientation import project_book_orientation

    for source_ref in project_book_orientation(project_root).accepted_chapter_refs:
        match = re.match(r"chapters/([0-9]+)/", source_ref)
        if match and 0 < int(match.group(1)) < chapter_index:
            accepted_path = project_root / Path(source_ref)
            paths.extend(
                [
                    accepted_path,
                    project_root / "chapters" / match.group(1) / "outline.yaml",
                ]
            )

    sections: list[str] = []
    for path in paths:
        try:
            sections.append(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
    return "\n".join(sections)


def _plan_alignment(chapter_dir: Path, draft: Path | None) -> dict[str, Any]:
    outline_path = chapter_dir / "outline.yaml"
    if not outline_path.is_file():
        return {"status": "unknown", "reason": "chapter plan unavailable"}
    try:
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return {"status": "unknown", "reason": "chapter plan is malformed"}
    if not isinstance(outline, dict):
        return {"status": "unknown", "reason": "chapter plan is malformed"}
    scenes = outline.get("scenes")
    if not isinstance(scenes, list):
        return {"status": "unknown", "reason": "planned scenes unavailable"}
    planned_scene_count = len(scenes)
    if draft is None:
        return {
            "status": "unobservable",
            "planned_scene_count": planned_scene_count,
            "reason": "Chapter prose is not available to compare.",
        }
    lines = draft.read_text(encoding="utf-8").splitlines()
    observed = sum(
        1 for line in lines if re.match(r"^\s*#{0,3}\s*scene\b", line, re.I)
    )
    if observed == 0:
        scene_breaks = sum(
            1 for line in lines if re.fullmatch(r"\s*\*\s+\*\s+\*\s*", line)
        )
        if scene_breaks:
            observed = scene_breaks + 1
    if observed == 0 and planned_scene_count:
        return {
            "status": "unobservable",
            "planned_scene_count": planned_scene_count,
            "reason": (
                "The prose has no explicit Scene headings or recognized scene breaks, "
                "so its scene count cannot be inferred."
            ),
        }
    return {
        "status": "observed",
        "planned_scene_count": planned_scene_count,
        "observed_scene_count": observed,
        "scene_count_matches": planned_scene_count == observed,
    }


def _revision_comparison(
    root: Path, directory: Path, metadata: dict[str, Any], version: int | None
) -> dict[str, Any] | None:
    """Only show the earlier prose when it still matches the staged revision."""
    prior = metadata.get("generation_revision_draft_version")
    expected = metadata.get("revision_source_sha256")
    aim = metadata.get("revision_aim")
    if not version or type(prior) is not int or not 0 < prior < version:
        return None
    if not isinstance(expected, str) or not isinstance(aim, str):
        return None
    source = directory / f"draft_v{prior}.md"
    try:
        if source.is_symlink() or not source.resolve().is_relative_to(root.resolve()) or not source.is_file():
            return None
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            return None
        return {"version": prior, "text": raw.decode("utf-8"), "aim": aim}
    except (OSError, ValueError, RuntimeError):
        return None


def project_draft_review(project_root: Path, chapter_index: int) -> DraftReviewProjection:
    """Project a beginner-readable review without mutating or invoking providers."""
    chapter_dir = project_root / "chapters" / f"{chapter_index:02d}"
    if not chapter_dir.exists():
        chapter_dir = project_root / "chapters" / str(chapter_index)
    drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version) if chapter_dir.is_dir() else []
    final = chapter_dir / "final.md"
    latest = drafts[-1] if drafts else None
    # Kept prose is still readable when no working draft is retained.
    expression = latest if latest is not None else (final if final.is_file() else None)
    draft_text = expression.read_text(encoding="utf-8") if expression else None
    version = _draft_version(latest) if latest else None
    draft_sha256 = hashlib.sha256(latest.read_bytes()).hexdigest() if latest else None
    accepted = final.is_file() and (latest is None or final.read_bytes() == latest.read_bytes())
    stale = False
    review_stale = False
    metadata: dict[str, Any] = {}
    metadata_error: str | None = None
    if latest is not None:
        meta_path = chapter_dir / f"{latest.stem}.meta.json"
        if meta_path.is_file():
            try:
                metadata = json.loads(meta_path.read_text(encoding="utf-8"))
                if not isinstance(metadata, dict):
                    raise ValueError("expected an object")
                if "upstream_fingerprint" in metadata:
                    stale = metadata.get("upstream_fingerprint") != chapter_review_upstream_fingerprint(
                        project_root, chapter_index
                    )
                expected_hash = metadata.get("candidate_sha256")
                if "candidate_sha256" in metadata:
                    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
                        raise ValueError("invalid draft fingerprint")
                    review_stale = expected_hash.lower() != hashlib.sha256(latest.read_bytes()).hexdigest()
            except (OSError, ValueError) as exc:
                stale = True
                review_stale = True
                metadata = {}
                metadata_error = f"Invalid review metadata: {exc}"

    review_action_ready = bool(
        latest is not None
        and not accepted
        and not stale
        and not review_stale
        and draft_sha256 is not None
        and metadata.get("candidate_sha256") == draft_sha256
        and metadata.get("upstream_fingerprint")
        == chapter_review_upstream_fingerprint(project_root, chapter_index)
        and not (chapter_dir / f"validation_v{version}.json").is_file()
    )

    blocking: list[str] = []
    warnings: list[str] = []
    review_artifact: str | None = None
    review_available = False
    review_error: str | None = None
    if version is not None:
        report_path = chapter_dir / f"validation_v{version}.json"
        if report_path.is_file():
            review_artifact = report_path.name
            try:
                blocking, warnings = _findings(json.loads(report_path.read_text(encoding="utf-8")))
                review_available = not review_stale and not stale
                if review_stale or stale:
                    review_error = metadata_error or (
                        "The draft changed after this review. Review findings are stale."
                        if review_stale
                        else "The draft was prepared against an older story plan."
                    )
                    blocking = []
                    warnings = []
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                review_error = f"invalid review artifact: {exc}"
        else:
            review_error = (
                metadata_error or "The draft was prepared against an older story plan."
                if stale
                else f"review artifact missing for draft_v{version}"
            )

    if accepted:
        status = ChapterProductionStatus.ACCEPTED
    elif stale:
        status = ChapterProductionStatus.STALE
    elif blocking:
        status = ChapterProductionStatus.REVISION_REQUIRED
    elif latest:
        status = ChapterProductionStatus.CANDIDATE_DRAFT
    elif (chapter_dir / "outline.yaml").is_file():
        status = ChapterProductionStatus.HANDOFF_READY
    else:
        status = ChapterProductionStatus.NOT_STARTED

    alignment = _plan_alignment(chapter_dir, expression)
    discoveries = infer_creative_discoveries(
        draft_text or "",
        baseline_text=_creative_discovery_baseline_text(
            project_root, chapter_index, chapter_dir
        ),
        plan_alignment=alignment,
        blocking_findings=blocking,
    ) if latest else []
    reconciliation_available = bool(latest and not accepted and (discoveries or blocking or review_stale))

    if accepted:
        next_action = f"Re-orient the story and plan Chapter {chapter_index + 1}."
    elif stale:
        next_action = "Review the draft against the newer story plan."
    elif review_stale:
        next_action = "The draft changed after review. Keep it and update the story, keep it as intentional divergence, or revise toward the plan."
    elif blocking:
        next_action = "Decide whether to keep the discovery, keep it as an intentional divergence, or revise toward the plan."
    elif reconciliation_available:
        next_action = "Review what changed while writing before deciding what the story should remember."
    elif latest:
        next_action = "Review the draft before keeping or revising it."
    else:
        next_action = "Prepare the chapter draft handoff."
    return DraftReviewProjection(
        chapter_index=chapter_index,
        source_draft=latest.name if latest else None,
        draft_text=draft_text,
        draft_version=version,
        draft_sha256=draft_sha256,
        production_status=status,
        revision_comparison=(
            _revision_comparison(project_root, chapter_dir, metadata, version)
            if draft_sha256 and metadata.get("candidate_sha256") == draft_sha256 and not stale
            else None
        ),
        accepted=accepted,
        review_artifact=review_artifact,
        review_available=review_available,
        review_error=review_error,
        blocking_findings=blocking,
        warnings=warnings,
        plan_alignment=alignment,
        revision_options=(
            ["keep_and_reconcile", "accept_deliberate_divergence", "revise"]
            if latest and not accepted else []
        ),
        recommended_next_action=next_action,
        stale=stale,
        review_stale=review_stale,
        review_action_ready=review_action_ready,
        creative_discoveries=discoveries,
        reconciliation_available=reconciliation_available,
        import_source=metadata.get("import_source") if isinstance(metadata.get("import_source"), dict) else None,
        planning_fingerprint=(
            metadata.get("planning_fingerprint")
            if isinstance(metadata.get("planning_fingerprint"), str)
            else None
        ),
    )


def _write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f"{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _receipt_value(value: Any) -> Any:
    if is_dataclass(value):
        return _receipt_value(asdict(value))
    if isinstance(value, dict):
        return {str(key): _receipt_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_receipt_value(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "value"):
        return value.value
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def accept_latest_chapter(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    owner: Any | None = None,
) -> AcceptanceReconciliation:
    """Delegate acceptance and reconcile a durable receipt on retry.

    ``owner`` is injectable for application integration tests.  The default
    routes through the existing CLI acceptance handler; this module never
    writes ``final.md`` or ``bible.json`` itself.
    """
    if not command_id or any(char in command_id for char in "/\\"):
        raise ValueError("command_id must be a non-empty path-safe identifier")
    chapter_dir = project_root / "chapters" / f"{chapter_index:02d}"
    if not chapter_dir.is_dir():
        chapter_dir = project_root / "chapters" / str(chapter_index)
    drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version)
    if not drafts:
        raise FileNotFoundError(f"no candidate draft for chapter {chapter_index}")
    latest = drafts[-1]
    candidate_bytes = latest.read_bytes()
    candidate_sha256 = hashlib.sha256(candidate_bytes).hexdigest()
    final = chapter_dir / "final.md"
    receipt_path = project_root / ".auteur" / "beginner" / "acceptance" / f"{chapter_index}-{command_id}.json"
    if receipt_path.is_file():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if (
            not isinstance(receipt, dict)
            or receipt.get("candidate") != latest.name
            or receipt.get("candidate_sha256") != candidate_sha256
        ):
            raise ValueError(
                "This acceptance request belongs to a different draft. "
                "Review the current draft and make a new keep decision."
            )
        if receipt.get("status") == "complete":
            if not final.is_file() or final.read_bytes() != candidate_bytes:
                raise ValueError("The accepted chapter no longer matches this acceptance request.")
            return AcceptanceReconciliation(chapter_index, command_id, True, receipt.get("authority_result"))
    # If the owning service completed before the process died, the matching
    # final artifact is sufficient to reconcile without replaying acceptance.
    reconciled = final.is_file() and final.read_bytes() == candidate_bytes
    if not reconciled:
        assert_imported_draft_current(project_root, chapter_index, latest)
    receipt = {
        "status": "started",
        "chapter_index": chapter_index,
        "command_id": command_id,
        "candidate": latest.name,
        "candidate_sha256": candidate_sha256,
    }
    _write_json_atomic(receipt_path, receipt)

    if reconciled:
        result: Any = {"accepted": True, "reconciled_from_authority": True}
    else:
        if owner is None:
            from auteur.cli_handlers import handle_accept
            from auteur.project import Project

            project = Project.load(project_root)
            with _FilesystemLock(project_root / ".auteur" / "beginner" / "chapter-review.lock"):
                result = handle_accept(project, chapter_index)
            if hasattr(result, "is_success") and not result.is_success:
                raise RuntimeError(f"acceptance owner refused chapter {chapter_index}: {result.error or result}")
        else:
            result = owner(project_root, chapter_index)
        if not final.is_file() or final.read_bytes() != candidate_bytes:
            raise RuntimeError("acceptance owner did not produce matching final.md")
    receipt.update({"status": "complete", "authority_result": _receipt_value(result)})
    _write_json_atomic(receipt_path, receipt)
    return AcceptanceReconciliation(chapter_index, command_id, reconciled, result)


def prepare_revision_handoff(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    decision: str,
    route: str,
) -> RevisionHandoff:
    """Persist a non-canonical routing handoff for retry or deterministic editing."""
    if route not in {"retry", "editing"}:
        raise ValueError("route must be 'retry' or 'editing'")
    chapter_dir = project_root / "chapters" / f"{chapter_index:02d}"
    if not chapter_dir.is_dir():
        chapter_dir = project_root / "chapters" / str(chapter_index)
    drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version)
    if not drafts:
        raise FileNotFoundError(f"no candidate draft for chapter {chapter_index}")
    source = drafts[-1]
    path = project_root / ".auteur" / "beginner" / "revisions" / f"{chapter_index}-{command_id}.json"
    payload = {
        "canonical": False,
        "chapter_index": chapter_index,
        "source_draft": source.name,
        "decision": decision,
        "route": route,
    }
    _write_json_atomic(path, payload)
    return RevisionHandoff(chapter_index, source.name, route, decision, path)


def prepare_creative_divergence_resolution(
    project_root: Path,
    chapter_index: int,
    *,
    command_id: str,
    decision: str,
    owner: Any | None = None,
) -> CreativeDivergenceResolution:
    """Persist an explicit post-draft decision without silently changing upstream state."""
    if decision not in {"keep_and_reconcile", "keep_intentional_divergence", "revise_to_plan"}:
        raise ValueError("unsupported creative-divergence decision")
    review = project_draft_review(project_root, chapter_index)
    if not review.source_draft:
        raise FileNotFoundError(f"no candidate draft for chapter {chapter_index}")

    if decision == "revise_to_plan":
        handoff = prepare_revision_handoff(
            project_root,
            chapter_index,
            command_id=command_id,
            decision="revise current draft toward the existing story plan",
            route="retry",
        )
        return CreativeDivergenceResolution(
            chapter_index=chapter_index,
            decision=decision,
            source_draft=review.source_draft,
            accepted=False,
            path=handoff.path,
            proposal_count=0,
        )

    acceptance = accept_latest_chapter(
        project_root,
        chapter_index,
        command_id=f"{command_id}-accept",
        owner=owner,
    )
    chapter_dir = project_root / "chapters" / f"{chapter_index:02d}"
    if not chapter_dir.is_dir():
        chapter_dir = project_root / "chapters" / str(chapter_index)
    draft = chapter_dir / review.source_draft
    proposal_items = []
    if decision == "keep_and_reconcile":
        proposal_items = [
            {
                **item,
                "target_owner": proposal_target_for(item),
                "status": "proposed",
                "canonical": False,
            }
            for item in review.creative_discoveries
        ]

    path = (
        project_root
        / ".auteur"
        / "beginner"
        / "reconciliation"
        / f"{chapter_index}-{command_id}.json"
    )
    payload = {
        "canonical": False,
        "chapter_index": chapter_index,
        "command_id": command_id,
        "decision": decision,
        "source_draft": review.source_draft,
        "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
        "chapter_accepted": True,
        "acceptance_result": _receipt_value(acceptance),
        "review_was_stale": review.review_stale,
        "discoveries": review.creative_discoveries,
        "proposal_items": proposal_items,
        "status": (
            "proposal_ready"
            if decision == "keep_and_reconcile"
            else "acknowledged_intentional_divergence"
        ),
    }
    _write_json_atomic(path, payload)
    return CreativeDivergenceResolution(
        chapter_index=chapter_index,
        decision=decision,
        source_draft=review.source_draft,
        accepted=True,
        path=path,
        proposal_count=len(proposal_items),
    )


def project_chapter_outcome(project_root: Path, chapter_index: int) -> dict[str, Any]:
    """Return a derived expression/state comparison for an accepted chapter."""
    chapter_dir = project_root / "chapters" / f"{chapter_index:02d}"
    if not (chapter_dir / "final.md").is_file():
        chapter_dir = project_root / "chapters" / str(chapter_index)
    final = chapter_dir / "final.md"
    if not final.is_file():
        raise FileNotFoundError(f"accepted chapter not found: {final}")
    events: list[Any] = []
    bible_path = project_root / "bible.json"
    if bible_path.is_file():
        data = json.loads(bible_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            events = [event for event in data["events"] if isinstance(event, dict) and event.get("chapter_index") == chapter_index]
    return {
        "accepted_expression": final.name,
        "chapter_index": chapter_index,
        "events": events,
        "realization_delta": "review_required",
        "source_refs": [final.relative_to(project_root).as_posix()],
    }


def project_next_chapter_context(
    project_root: Path,
    chapter_index: int,
    *,
    book_orientation: Any | None = None,
) -> dict[str, Any]:
    """Project context for planning N from accepted prior Chapter sources."""
    if book_orientation is None:
        from .book_orientation import project_book_orientation

        book_orientation = project_book_orientation(project_root)

    prior_refs = []
    for source_ref in book_orientation.accepted_chapter_refs:
        match = re.match(r"chapters/([0-9]+)/", source_ref)
        if not match:
            continue
        index = int(match.group(1))
        if 0 < index < chapter_index:
            prior_refs.append({"chapter_index": index, "path": source_ref})
    bible: Any = {}
    bible_path = project_root / "bible.json"
    if bible_path.is_file():
        bible = json.loads(bible_path.read_text(encoding="utf-8"))
    return {
        "chapter_index": chapter_index,
        "prior_accepted_chapters": [ref["chapter_index"] for ref in prior_refs],
        "prior_chapter_refs": prior_refs,
        "realized_state": bible,
        "outline_purpose": None,
    }
