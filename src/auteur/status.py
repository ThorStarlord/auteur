"""Author workspace status — auteur status, the git-status equivalent for a novel.

Aggregates project health, artifact status, freshness, and reconciliation state
into a single author-facing summary. Read-only, never mutates any artifact.
"""

from __future__ import annotations

import hashlib
import json
import shlex
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from auteur.expression.book import BookExpressionStore
from auteur.publish import PublishError, PublishingSnapshot


def _safe_nested(data: Any, *keys: str, default: Any = None) -> Any:
    """Safely traverse nested dicts even when intermediate values are not dicts."""
    for key in keys:
        if not isinstance(data, dict):
            return default
        data = data.get(key, {})
    return data if data else default


def _read_yaml(path: Path) -> dict[str, Any] | None:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (FileNotFoundError, yaml.YAMLError):
        return None


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8")) or {}
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _reasoning_stage_complete(status: dict[str, Any]) -> bool:
    """Return whether accepted Chapters cover the current planned work."""
    blueprint = status.get("blueprint")
    planned = blueprint.get("planned_chapters") if isinstance(blueprint, dict) else None
    rows = status.get("chapters")
    accepted: set[int] = set()
    has_accepted = False
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                continue
            expression = row.get("expression")
            chapter_id = row.get("chapter_id")
            if not isinstance(expression, str) or not expression.lower().startswith("accepted"):
                continue
            has_accepted = True
            if not isinstance(chapter_id, str):
                continue
            number = chapter_id.removeprefix("chapter_")
            if number.isdigit():
                accepted.add(int(number))

    if not has_accepted:
        return False
    if type(planned) is not int or planned < 1:
        return True
    return all(number in accepted for number in range(1, planned + 1))


def _publication_status(
    project_root: Path,
    snapshot: PublishingSnapshot | None,
) -> dict[str, Any]:
    """Project the latest publish run against its accepted Book and outputs."""
    result: dict[str, Any] = {
        "status": "not_published",
        "formats": [],
        "created_at": None,
    }
    run_path = project_root / ".auteur" / "publishing" / "latest.yaml"
    if not run_path.exists():
        return result

    run = _read_yaml(run_path)
    if not isinstance(run, dict) or run.get("run_type") != "publishing_run":
        result["status"] = "unavailable"
        return result

    renderers = run.get("renderers")
    if not isinstance(renderers, list) or not renderers:
        result["status"] = "unavailable"
        return result
    formats = [
        renderer.get("format")
        for renderer in renderers
        if isinstance(renderer, dict) and renderer.get("format") in {"html", "epub"}
    ]
    result["formats"] = formats
    result["created_at"] = run.get("created_at")
    if len(formats) != len(renderers) or not formats:
        result["status"] = "unavailable"
        return result

    source = run.get("source_book")
    if snapshot is None or not isinstance(source, dict):
        result["status"] = "stale"
        return result

    if (
        source.get("book_expression_id") != snapshot._manifest.get("book_expression_id")
        or source.get("revision") != snapshot._manifest.get("revision")
        or source.get("content_hash") != snapshot._book_hash
    ):
        result["status"] = "stale"
        return result

    for renderer in renderers:
        output_path = Path(str(renderer.get("output_path", "")))
        try:
            if renderer["format"] == "html":
                output = output_path.read_text(encoding="utf-8")
                output_bytes = output.encode("utf-8")
            else:
                output_bytes = output_path.read_bytes()
        except (OSError, UnicodeError):
            result["status"] = "stale"
            return result
        output_hash = "sha256:" + hashlib.sha256(output_bytes).hexdigest()
        if output_hash != renderer.get("output_hash"):
            result["status"] = "stale"
            return result

    result["status"] = "published"
    return result


def _book_reconciliation_dir(project_root: Path) -> Path:
    """Return the current Book reconciliation root, falling back to its legacy path."""
    current = project_root / "book" / "expression" / "reconciliation"
    if current.exists():
        return current
    return project_root / ".auteur" / "book" / "expression" / "reconciliation"


def _artifact_status(path: Path) -> str:
    data = _read_yaml(path)
    if data is None:
        return "missing"
    lifecycle = data.get("lifecycle", "unknown")
    authority = data.get("authority", "unknown")
    if lifecycle == "accepted":
        return f"accepted (rev {data.get('revision', '?')})"
    if lifecycle in ("replaced", "archived"):
        return f"replaced (was rev {data.get('revision', '?')})"
    if lifecycle == "proposed":
        return f"proposed (rev {data.get('revision', '?')})"
    return f"{lifecycle}/{authority}"


def _legacy_chapter_prose_status(project_root: Path, chapter_id: str) -> str:
    """Report legacy Chapter prose separately from accepted Chapter Expression."""
    chapter_dir = project_root / "chapters" / chapter_id
    final_path = chapter_dir / "final.md"
    if not final_path.is_file():
        return "working" if any(chapter_dir.glob("draft_v*.md")) else "missing"

    try:
        chapter_index = int(chapter_id.removeprefix("chapter_"))
    except ValueError:
        return "unverified"

    bible = _read_json(project_root / "bible.json") or {}
    events = bible.get("events", [])
    if not isinstance(events, list):
        return "unverified"
    manual_acceptances = [
        event
        for event in events
        if isinstance(event, dict)
        and event.get("chapter_index") == chapter_index
        and isinstance(event.get("deltas"), dict)
        and event["deltas"].get("manually_accepted") is True
    ]
    if not manual_acceptances:
        return "unverified"
    latest_acceptance = manual_acceptances[-1]
    try:
        current_hash = "sha256:" + hashlib.sha256(final_path.read_bytes()).hexdigest()
    except OSError:
        return "unverified"
    return (
        "accepted"
        if latest_acceptance.get("accepted_content_sha256") == current_hash
        else "unverified"
    )


def _chapter_status(project_root: Path, chapter_id: str) -> dict[str, Any]:
    """Gather status for a single chapter."""
    result: dict[str, Any] = {
        "chapter_id": chapter_id,
        "expression": "missing",
        "prose": _legacy_chapter_prose_status(project_root, chapter_id),
        "reconciliation": "missing",
        "scenes": 0,
    }

    for chap_dir in sorted(project_root.glob("chapters/*")):
        if not chap_dir.is_dir():
            continue
        # Match by chapter_id or numeric prefix
        accepted = chap_dir / "expression" / "accepted.yaml"
        if not accepted.exists():
            continue
        data = _read_yaml(accepted)
        if data is None:
            continue
        src = data.get("source_chapter", {})
        cid = src.get("artifact_id", "")
        if cid != chapter_id and chap_dir.name != chapter_id.replace("chapter_", ""):
            continue

        result["expression"] = f"accepted (rev {data.get('revision', '?')})"

        # Scene count
        scenes = data.get("source_scenes", []) or data.get("sections", [])
        result["scenes"] = len(scenes)

        # Reconciliation status
        recon_dir = chap_dir / "expression" / "reconciliation"
        publications = sorted(recon_dir.glob("publications/*/publication.yaml")) if recon_dir.exists() else []
        if publications:
            pub = _read_yaml(publications[-1])
            if pub:
                pubid = pub.get("publication_id", "")
                completion = recon_dir / "publications" / pubid / "completion.yaml"
                comp = _read_yaml(completion)
                if comp:
                    result["reconciliation"] = f"completed ({comp.get('completion_status', '?')})"
                else:
                    result["reconciliation"] = f"published ({pubid[:16]}...)"
        else:
            inspections = sorted(recon_dir.glob("inspections/*.yaml")) if recon_dir.exists() else []
            if inspections:
                result["reconciliation"] = "inspected"
            else:
                result["reconciliation"] = "not_started"
        break

    return result


def _book_status(project_root: Path) -> dict[str, Any]:
    """Gather book expression and reconciliation status."""
    result: dict[str, Any] = {
        "expression": "missing",
        "manuscript": "missing",
        "acceptances": 0,
        "completions": 0,
        "latest_acceptance": None,
        "latest_completion": None,
        "accepted": False,
        "proposal": None,
    }

    book_dir = project_root / "book" / "expression"
    pointer_path = book_dir / "accepted-book-pointer.yaml"
    snapshot: PublishingSnapshot | None = None
    try:
        snapshot = PublishingSnapshot(project_root)
    except (PublishError, OSError, KeyError, TypeError, ValueError, yaml.YAMLError):
        pass

    if snapshot is not None:
        manifest = snapshot._manifest
        revision = manifest.get("revision", "?")
        result["expression"] = f"accepted (rev {revision})"
        result["accepted"] = True
        pointer = manifest.get("_accepted_book_pointer")
        if isinstance(pointer, dict):
            result["accepted_at"] = pointer.get("updated_at", "")
            target = pointer.get("target")
            result["manuscript"] = f"exists ({target})" if target else "exists (accepted Book)"
        else:
            result["accepted_at"] = manifest.get("accepted_at", "")
            manuscripts = sorted(book_dir.glob("book_v*.md"))
            if manuscripts:
                result["manuscript"] = f"exists ({manuscripts[-1].name})"
    elif pointer_path.exists():
        result["expression"] = "accepted Book pointer unavailable"
        result["manuscript"] = "unavailable"
    else:
        accepted_manifest = _read_yaml(book_dir / "accepted.yaml")
        if accepted_manifest and accepted_manifest.get("lifecycle") == "accepted":
            revision = accepted_manifest.get("revision", "?")
            result["expression"] = f"accepted (rev {revision})"
            result["accepted"] = True
            result["accepted_at"] = accepted_manifest.get("accepted_at", "")
            manuscripts = sorted(book_dir.glob("book_v*.md"))
            if manuscripts:
                result["manuscript"] = f"exists ({manuscripts[-1].name})"

    proposed_manifests = []
    if book_dir.exists():
        for path in book_dir.glob("book_v*.yaml"):
            manifest = _read_yaml(path)
            revision = manifest.get("revision") if manifest else None
            if (
                manifest
                and manifest.get("lifecycle") == "proposed"
                and type(revision) is int
            ):
                proposed_manifests.append((revision, path, manifest))

    if proposed_manifests:
        revision, manifest_path, manifest = max(
            proposed_manifests, key=lambda item: item[0]
        )
        expression_id = manifest.get("book_expression_id")
        try:
            inspected = BookExpressionStore(project_root).inspect(expression_id)
            freshness = inspected["freshness"]
        except (
            FileNotFoundError,
            OSError,
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
            yaml.YAMLError,
        ):
            freshness = "unavailable"
        manuscript_path = manifest_path.with_suffix(".md")
        manuscript = manuscript_path.name if manuscript_path.exists() else "missing"
        result["proposal"] = {
            "expression_id": expression_id,
            "revision": revision,
            "freshness": freshness,
            "manuscript": manuscript,
        }
        if not result["accepted"] and result["expression"] == "missing":
            result["expression"] = f"proposed (rev {revision})"
            result["manuscript"] = (
                f"candidate ({manuscript})" if manuscript != "missing" else "missing"
            )

    reconciliation_dir = _book_reconciliation_dir(project_root)

    acceptance_files = sorted((reconciliation_dir / "acceptances").glob("*.yaml"))
    result["acceptances"] = len(acceptance_files)
    acceptance_records = [
        data
        for path in acceptance_files
        if (data := _read_yaml(path)) is not None
    ]
    if acceptance_records:
        latest_acceptance = max(
            acceptance_records, key=lambda data: data.get("accepted_at", "")
        )
        result["latest_acceptance"] = latest_acceptance.get("accepted_at", "")

    completion_files = sorted((reconciliation_dir / "completions").glob("*.yaml"))
    result["completions"] = len(completion_files)
    completion_records = [
        data
        for path in completion_files
        if (data := _read_yaml(path)) is not None
    ]
    if completion_records:
        latest_completion = max(
            completion_records, key=lambda data: data.get("completed_at", "")
        )
        result["latest_completion"] = latest_completion.get("completed_at", "")

    result["publication"] = _publication_status(project_root, snapshot)

    return result


def _reconciliation_status(project_root: Path) -> dict[str, Any]:
    """Gather Book-level reconciliation status."""
    result: dict[str, Any] = {
        "status": "not_started",
        "inspection": None,
        "publication": None,
        "acceptance": None,
        "completion": None,
    }

    book_recon = _book_reconciliation_dir(project_root)
    if not book_recon.exists():
        return result

    # Inspections
    inspections = sorted(book_recon.glob("inspections/*.yaml"))
    if inspections:
        result["inspection"] = inspections[-1].stem[:20]
        result["status"] = "inspected"

    # Routing
    routings = sorted(book_recon.glob("routing/*.yaml"))
    if routings:
        result["routing"] = routings[-1].stem[:20]
        result["status"] = "routed"

    # Plans
    plans = sorted(book_recon.glob("plans/*.yaml"))
    if plans:
        result["plan"] = plans[-1].stem[:20]
        result["status"] = "planned"

    # Publications
    publications = sorted(book_recon.glob("publications/*/publication.yaml"))
    if publications:
        result["publication"] = publications[-1].parent.name[:20]
        result["status"] = "published"

    # Acceptances
    acceptances = sorted(book_recon.glob("acceptances/*.yaml"))
    if acceptances:
        result["acceptance"] = acceptances[-1].stem[:32]
        result["status"] = "accepted"

    # Completions
    completion_files = sorted(book_recon.glob("completions/*.yaml"))
    completion_records = [
        data
        for path in completion_files
        if (data := _read_yaml(path)) is not None
    ]
    if completion_records:
        latest_completion = max(
            completion_records, key=lambda data: data.get("completed_at", "")
        )
        completion_id = latest_completion.get("completion_id")
        result["completion"] = str(completion_id)[:32] if completion_id else None
        result["status"] = "completed"

    return result


def _find_blocks(project_root: Path) -> list[dict[str, str]]:
    """Identify what blocks progression through the workflow."""
    blocks: list[dict[str, str]] = []

    # Identity check
    identity_paths = [
        project_root / "story_identity.yaml",
        project_root / ".auteur" / "state" / "artifacts" / "story_identity.yaml",
    ]
    identity_ok = any(p.exists() for p in identity_paths)
    if not identity_ok:
        blocks.append({"artifact": "identity", "severity": "blocking", "message": "no accepted story identity found"})

    # Blueprint check
    bp = project_root / "blueprint.yaml"
    if not bp.exists():
        blocks.append({"artifact": "blueprint", "severity": "blocking", "message": "no blueprint.yaml found"})
    elif _read_yaml(bp) is None:
        blocks.append({"artifact": "blueprint", "severity": "error", "message": "blueprint.yaml is unparseable"})

    # Chapter expressions
    chapter_dirs = sorted(project_root.glob("chapters/*"))
    for ch in chapter_dirs:
        if not ch.is_dir():
            continue
        cid = ch.name
        a = ch / "expression" / "accepted.yaml"
        if not a.exists():
            continue
        data = _read_yaml(a)
        if data and data.get("freshness") == "stale":
            src = data.get("source_chapter", {})
            sid = src.get("artifact_id", cid)
            blocks.append({"artifact": f"chapter:{sid}", "severity": "warning", "message": "chapter expression is stale"})

    # Book expression
    book_acc = project_root / "book" / "expression" / "accepted.yaml"
    if book_acc.exists():
        data = _read_yaml(book_acc)
        if data and data.get("freshness") == "stale":
            blocks.append({"artifact": "book", "severity": "warning", "message": "book expression is stale"})

    return blocks


def _beginner_workspace_progress(project_root: Path) -> dict[str, Any] | None:
    """Project one unambiguous persisted Beginner workspace without changing it."""
    from auteur.beginner.continuation import accepted_milestone_fingerprint
    from auteur.beginner.persistence import BeginnerPersistenceError, BeginnerSessionStore
    from auteur.beginner.workspace_index import list_workspace_summaries

    root = Path(project_root).resolve()
    summaries = list_workspace_summaries(root)
    if not summaries:
        return None
    if len(summaries) > 1:
        return {
            "status": "ambiguous",
            "workspace_ids": sorted(summary.workspace_id for summary in summaries),
        }

    summary = summaries[0]
    try:
        session = BeginnerSessionStore(root, summary.workspace_id).load()
    except (BeginnerPersistenceError, OSError, ValueError):
        return {
            "status": "unavailable",
            "workspace_id": summary.workspace_id,
            "title": summary.title,
        }

    continuation = session.continuation
    accepted_milestones = {
        reference.milestone_id for reference in session.accepted_milestones
    }
    handoff = continuation.draft_handoff if continuation is not None else None
    ready = (
        (root / "blueprint.yaml").is_file()
        and _read_yaml(root / "blueprint.yaml") is not None
        and {"story_identity", "whole_story_structure"}.issubset(accepted_milestones)
        and continuation is not None
        and not continuation.stale
        and continuation.outline_accepted
        and continuation.chapter_plan_accepted
        and continuation.scene_plans_accepted
        and bool(continuation.scene_plans)
        and handoff is not None
        and handoff.status == "ready"
        and handoff.chapter_index == 1
        and handoff.source_fingerprint
        == accepted_milestone_fingerprint(session.accepted_milestones)
    )
    chapter_one_accepted = (
        ready and _legacy_chapter_prose_status(root, "01") == "accepted"
    )

    result: dict[str, Any] = {
        "status": (
            "chapter_accepted"
            if chapter_one_accepted
            else "chapter_draft_ready"
            if ready
            else "present"
        ),
        "workspace_id": summary.workspace_id,
        "title": summary.title,
        "session_version": session.session_version,
        "accepted_milestones": sorted(accepted_milestones),
    }
    if ready:
        result["chapter_index"] = 1
    if ready and not chapter_one_accepted:
        result["suggested_command"] = (
            "python -m auteur.beginner.chapter_generation "
            f"--project {shlex.quote(str(root))} --chapter 1 "
            f"--workspace-id {summary.workspace_id} "
            f"--expected-session-version {session.session_version} prepare "
            f"--command-id workflow-chapter-01-{summary.workspace_id}-v{session.session_version}"
        )
    return result


def _suggest_command(
    project_root: Path,
    beginner_workspace: dict[str, Any] | None = None,
    book_status: dict[str, Any] | None = None,
) -> str | None:
    """Suggest the next sensible CLI command based on project state."""
    if (
        isinstance(beginner_workspace, dict)
        and beginner_workspace.get("status") == "ambiguous"
    ):
        return None
    if (
        isinstance(beginner_workspace, dict)
        and beginner_workspace.get("status") == "chapter_draft_ready"
        and isinstance(beginner_workspace.get("suggested_command"), str)
    ):
        return beginner_workspace["suggested_command"]

    bp_path = project_root / "blueprint.yaml"
    identity_paths = [
        project_root / "story_identity.yaml",
        project_root / ".auteur" / "state" / "artifacts" / "story_identity.yaml",
    ]
    identity_path = next((path for path in identity_paths if _read_yaml(path)), None)
    if identity_path is None:
        return f"auteur story-discovery start --project {project_root}"

    if not bp_path.exists() or not bp_path.is_file():
        return f"auteur blueprint seed {identity_path} --output {bp_path}"

    chapter_dirs = sorted(project_root.glob("chapters/*"))
    has_accepted_chapters = False
    for ch in chapter_dirs:
        a = ch / "expression" / "accepted.yaml"
        if a.exists():
            has_accepted_chapters = True
            break

    if not has_accepted_chapters:
        for ch in chapter_dirs:
            if ch.is_dir():
                if _legacy_chapter_prose_status(project_root, ch.name) == "accepted":
                    continue
                try:
                    return f"auteur draft {int(ch.name)} --project {project_root}"
                except ValueError:
                    return f"auteur draft {ch.name} --project {project_root}"
        return None

    proposal = book_status.get("proposal") if isinstance(book_status, dict) else None
    if (
        isinstance(proposal, dict)
        and proposal.get("freshness") == "fresh"
        and not book_status.get("accepted")
    ):
        return f"auteur workflow next {project_root}"

    book_acc = project_root / "book" / "expression" / "accepted.yaml"
    if not book_acc.exists():
        def _ch_id(name: str) -> str:
            try:
                return f"chapter_{int(name):02d}"
            except ValueError:
                return str(name)
        ch_ids = [_ch_id(ch.name) for ch in chapter_dirs if ch.is_dir()]
        if len(ch_ids) >= 2:
            return f"auteur expression compose-book --project {project_root} --chapter {ch_ids[0]} --chapter {ch_ids[1]} --title \"My Novel\""
        elif len(ch_ids) == 1:
            return f"auteur expression compose-book --project {project_root} --chapter {ch_ids[0]} --title \"My Novel\""
        else:
            return None
    status = _reconciliation_status(project_root)
    if status.get("completion"):
        return None
    if status.get("acceptance"):
        return f"auteur expression complete-book-reconciliation <acceptance_id> --project {project_root}"
    return f"auteur expression inspect-book-manuscript <manuscript> --against <book_id> --project {project_root}"


def gather_status(project_root: Path) -> dict[str, Any]:
    """Gather comprehensive project status. Read-only."""
    root = Path(project_root)

    # Identity
    identity_data = _read_yaml(root / "story_identity.yaml")
    if identity_data is None:
        identity_data = _read_yaml(root / ".auteur" / "state" / "artifacts" / "story_identity.yaml")
    identity_status: dict[str, Any] = {"status": "missing"}
    if identity_data:
        # Current schema: genres are in story_type.genre
        story_type = _safe_nested(identity_data, "story_type", default={})
        genre = story_type.get("genre", "unknown")
        mode = story_type.get("mode", "unknown")
        medium = story_type.get("medium", "unknown")
        identity_status = {
            "status": identity_data.get("lifecycle", "present"),
            "genre": genre,
            "mode": mode,
            "medium": medium,
            "title": identity_data.get("title", identity_data.get("working_title", "untitled")),
        }

    # Blueprint
    bp_data = _read_yaml(root / "blueprint.yaml")
    bp_lines = 0
    planned_chapters = 0
    if bp_data:
        chapter_plan = bp_data.get("chapters", bp_data.get("structure", {}).get("chapters", []))
        bp_lines = chapter_plan if type(chapter_plan) is int else len(chapter_plan)
        structure_plan = (bp_data.get("structure") or {}).get("estimated_chapters", 0)
        planned_chapters = bp_lines or (structure_plan if type(structure_plan) is int else 0)
    blueprint_status: dict[str, Any] = {"status": "present" if bp_data else "missing"}
    if bp_data:
        blueprint_status["chapters"] = bp_lines
        blueprint_status["planned_chapters"] = planned_chapters

    # Structure
    diag_dir = root / "structure" / "diagnostics"
    diag_files = sorted(diag_dir.glob("*.json")) if diag_dir.exists() else []
    latest_diag = None
    if diag_files:
        d = _read_json(diag_files[-1])
        if d:
            items = d.get("diagnostics") or d.get("items", [])
            if not isinstance(items, list):
                items = []
            errors = sum(
                1 for item in items
                if isinstance(item, dict) and item.get("severity") == "error"
            )
            warnings = sum(
                1 for item in items
                if isinstance(item, dict) and item.get("severity") == "warning"
            )
            latest_diag = {
                "errors": errors,
                "warnings": warnings,
                "total": len(items),
            }

    # Chapters
    chapters = []
    for ch_dir in sorted(root.glob("chapters/*")):
        if not ch_dir.is_dir():
            continue
        cid = ch_dir.name
        chapters.append(_chapter_status(root, cid))
    if not chapters:
        chapters = None

    # Scene realization summary
    scene_total = 0
    scene_accepted = 0
    if chapters:
        for ch in chapters:
            if isinstance(ch, dict):
                ch_scenes = ch.get("scenes", 0)
                scene_total += ch_scenes
                if "accepted" in ch.get("expression", ""):
                    scene_accepted += ch_scenes
    scene_status = {
        "total": scene_total,
        "accepted": scene_accepted,
    } if scene_total > 0 else {}

    scene_status = {
        "total": scene_total,
        "accepted": scene_accepted,
    } if scene_total > 0 else {}

    # Book
    book = _book_status(root)

    # Reconciliation
    reconciliation = _reconciliation_status(root)

    # Blocks
    blocks = _find_blocks(root)
    # Decision lifecycle
    lifecycle_data: dict[str, Any] = {}
    try:
        from auteur.lifecycle.service import LifecycleService
        lc = LifecycleService(root)
        lifecycle_data = lc.get_status()
    except Exception:
        pass

    # Commitment data
    commitment_data: dict[str, Any] = {}
    try:
        from auteur.commitment.service import CommitmentService
        cm = CommitmentService(root)
        commitment_data = cm.get_status()
    except Exception:
        pass

    # Build per-stage summary from collected data
    stages: dict[str, Any] = {}
    identity = identity_status
    stages["identity"] = {
        "complete": identity.get("status") != "missing",
        "detail": identity.get("title", identity.get("status", "missing")),
    }

    # Compute chapter counts for stage status
    ch_accepted = 0
    ch_drafted = 0
    chapters_with_content = 0
    if chapters:
        for ch in chapters:
            if isinstance(ch, dict):
                expression = ch.get("expression", "missing")
                prose = ch.get("prose", "missing")
                if expression != "missing" or prose != "missing":
                    chapters_with_content += 1
                if "accepted" in expression:
                    ch_accepted += 1
                elif expression != "missing":
                    ch_drafted += 1

    stages["structure"] = {
        "complete": latest_diag is not None or bp_data is not None,
        "detail": f"{latest_diag['errors']} errors, {latest_diag['warnings']} warnings" if latest_diag else "not diagnosed",
    }
    stages["realization"] = {
        "complete": ch_accepted > 0,
        "detail": f"{scene_accepted} of {scene_total} scenes accepted" if scene_total > 0 else "no scenes",
    }
    stages["drafting"] = {
        "complete": chapters_with_content > 0,
        "detail": f"{chapters_with_content} chapters with content" if chapters_with_content > 0 else "no drafts",
    }
    reasoning_complete = _reasoning_stage_complete(
        {"blueprint": blueprint_status, "chapters": chapters}
    )
    if planned_chapters > 0:
        reasoning_detail = (
            f"{ch_accepted} of {planned_chapters} planned Chapter"
            f"{'s' if planned_chapters != 1 else ''} accepted"
        )
    elif ch_accepted > 0:
        reasoning_detail = f"{ch_accepted} accepted Chapter{'s' if ch_accepted != 1 else ''}"
    else:
        total_decisions = lifecycle_data.get("total_decisions", 0)
        reasoning_detail = f"{total_decisions} decisions tracked" if total_decisions > 0 else "not started"
    stages["reasoning"] = {
        "complete": reasoning_complete,
        "detail": reasoning_detail,
    }
    stages["reconciliation"] = {
        "complete": reconciliation.get("status") == "completed",
        "detail": reconciliation.get("status","not_started"),
    }
    stages["acceptance"] = {
        "complete": book.get("acceptances", 0) > 0,
        "detail": f"{book.get('acceptances', 0)} acceptances",
    }
    stages["assembly"] = {
        "complete": book.get("accepted", False),
        "detail": book.get("expression", "missing"),
    }
    publication = book.get("publication") or {}
    publication_status = publication.get("status", "not_published")
    publication_formats = publication.get("formats") or []
    if publication_status == "published":
        publication_detail = f"published ({', '.join(publication_formats)})"
    elif publication_status == "stale":
        publication_detail = "published output is stale"
    elif publication_status == "unavailable":
        publication_detail = "publication status unavailable"
    else:
        publication_detail = "not published"
    stages["publishing"] = {
        "complete": publication_status == "published",
        "detail": publication_detail,
    }
    # Accepted Series work is a separate scope from this project's Book.
    # Project its current direction and an existing-owner review handoff
    # without changing either lifecycle.
    try:
        from auteur.series.productization import SeriesProductizationService

        series = SeriesProductizationService(root).project_status()
    except Exception as exc:
        series = {"status": "unavailable", "error": str(exc)}

    # Find current stage
    current = "publishing"
    for sk in ["identity","structure","realization","drafting","reasoning","reconciliation","acceptance","assembly","publishing"]:
        if not stages[sk]["complete"]:
            current = sk
            break

    # Suggested command
    beginner_workspace = _beginner_workspace_progress(root)
    suggested = _suggest_command(root, beginner_workspace, book)
    if series and series.get("next_command"):
        suggested = str(series["next_command"])

    # Freshness overview
    stale_items = [b["artifact"] for b in blocks if b.get("severity") == "warning"]
    return {
        "project": str(root),
        "gathered_at": datetime.now(timezone.utc).isoformat(),
        "identity": identity_status,
        "blueprint": blueprint_status,
        "structure_diagnostics": latest_diag,
        "scenes": scene_status,
        "stages": stages,
        "current_stage": current,
        "chapters": chapters,
        "book": book,
        "series": series,
        "beginner_workspace": beginner_workspace,
        "reconciliation": reconciliation,
        "lifecycle": lifecycle_data,
        "commitment": commitment_data,
        "stale": stale_items,
        "blocks": blocks,
        "suggested_command": suggested,
    }


def format_status(status: dict[str, Any], verbose: bool = False) -> str:
    """Format the status dict for human-readable terminal output."""
    lines: list[str] = []
    title = status.get("identity", {}).get("title", "Project")
    lines.append(f"Project: {title}")
    lines.append(f"  Path:    {status['project']}")

    # Identity
    id_s = status.get("identity", {})
    lines.append(f"\nIdentity:  {id_s.get('status', 'missing')}")
    if id_s.get("title"):
        lines.append(f"  Title:    {id_s['title']}")
    if id_s.get("genre"):
        lines.append(f"  Genre:    {id_s['genre']}")
    elif id_s.get("genres"):
        lines.append(f"  Genre:    {id_s['genres']}")
    if id_s.get("mode"):
        lines.append(f"  Mode:     {id_s['mode']}")
    if id_s.get("medium"):
        lines.append(f"  Medium:   {id_s['medium']}")
    if id_s.get("pov_type"):
        lines.append(f"  POV:      {id_s['pov_type']}")
    if id_s.get("lifecycle") and id_s["lifecycle"] != "present":
        lines.append(f"  Lifecycle: {id_s['lifecycle']}")

    # Blueprint
    bp_s = status.get("blueprint", {})
    if bp_s.get("status") == "present":
        ch_count = bp_s.get(
            "planned_chapters",
            bp_s.get("chapters", bp_s.get("chapter_count", "?")),
        )
        lines.append(f"\nBlueprint: published ({ch_count} chapters planned)")
        if bp_s.get("published"):
            lines.append(f"  Published: {bp_s['published']}")
    elif bp_s.get("status"):
        lines.append(f"\nBlueprint: {bp_s['status']}")
    # Show structure publish status
    struct_pub = status.get("structure_publish", "")
    if struct_pub:
        lines.append(f"  Structure published: {struct_pub}")

    # Structure diagnostics
    diag = status.get("structure_diagnostics")
    if diag:
        lines.append(f"\nStructure: {diag['errors']} errors, {diag['warnings']} warnings ({diag['total']} total)")
    else:
        lines.append("\nStructure: not yet diagnosed")

    # Scene Realization
    sc = status.get("scenes", {})
    if sc:
        total = sc.get("total", 0)
        accepted = sc.get("accepted", 0)
        if accepted == total:
            lines.append(f"\nScenes: {total}/{total} accepted — complete")
        elif accepted > 0:
            lines.append(f"\nScenes: {accepted}/{total} accepted ({total - accepted} remaining)")
        else:
            lines.append(f"\nScenes: {total} total (none accepted yet)")

    # Chapters
    chapters = status.get("chapters")
    if chapters:
        total = len(chapters)
        expression_accepted = sum(
            1 for ch in chapters if "accepted" in ch.get("expression", "")
        )
        expression_drafted = sum(
            1
            for ch in chapters
            if ch.get("expression", "missing") != "missing"
            and "accepted" not in ch.get("expression", "")
        )
        prose_accepted = sum(1 for ch in chapters if ch.get("prose") == "accepted")
        prose_working = sum(
            1 for ch in chapters if ch.get("prose") in {"working", "unverified"}
        )
        missing = sum(
            1
            for ch in chapters
            if ch.get("expression", "missing") == "missing"
            and ch.get("prose", "missing") == "missing"
        )
        lines.append(
            f"\nChapters: {total} total ({expression_accepted} expression accepted, "
            f"{expression_drafted} expression drafted, {prose_accepted} prose accepted, "
            f"{prose_working} prose working or unverified, {missing} missing)"
        )
        for ch in chapters:
            sc = ch.get("scenes", 0)
            expr = ch.get("expression", "missing")
            prose = ch.get("prose", "missing")
            recon = ch.get("reconciliation", "not_started")
            lines.append(
                f"  {ch['chapter_id']}:  expression {expr}, prose {prose}, "
                f"{sc} scenes, reconciliation: {recon}"
            )
    # Book
    book = status.get("book", {})
    lines.append("\nBook:")
    lines.append(f"  Expression: {book.get('expression', 'missing')}")
    proposal = book.get("proposal")
    if isinstance(proposal, dict):
        lines.append(
            f"  Proposal: rev {proposal.get('revision', '?')} "
            f"({proposal.get('freshness', 'unknown')}), candidate: "
            f"{proposal.get('manuscript', 'missing')}"
        )
    lines.append(f"  Acceptances: {book.get('acceptances', 0)}")
    if book.get("completions"):
        lines.append(f"  Completions: {book.get('completions', 0)}")

    series = status.get("series")
    if series:
        lines.append(f"\nSeries: {series.get('title', 'status unavailable')}")
        current_book = series.get("current_book")
        if isinstance(current_book, dict):
            lines.append(
                "  Current Book: "
                f"{current_book['number']} — {current_book['title']} "
                f"(accepted direction, {current_book.get('freshness', 'unknown')})"
            )
            if current_book.get("planning_intent") == "present":
                lines.append("  Planning intent: present")
        elif series.get("status") == "unavailable":
            lines.append("  Status: unavailable")
        else:
            lines.append("  No accepted Book Direction yet")
        if series.get("next_action"):
            lines.append(f"  Next: {series['next_action']}")
        if series.get("next_command"):
            lines.append(f"  {series['next_command']}")
        if series.get("error"):
            lines.append(f"  Detail: {series['error']}")

    beginner_workspace = status.get("beginner_workspace")
    if isinstance(beginner_workspace, dict):
        workspace_status = beginner_workspace.get("status", "unavailable")
        if workspace_status == "ambiguous":
            ids = beginner_workspace.get("workspace_ids", [])
            lines.append(f"\nBeginner workspace: choose a workspace ({', '.join(ids)})")
        else:
            lines.append(
                "\nBeginner workspace: "
                f"{beginner_workspace.get('title', beginner_workspace.get('workspace_id', 'unavailable'))} "
                f"({workspace_status.replace('_', ' ')})"
            )
            if (
                beginner_workspace.get("suggested_command")
                and status.get("suggested_command")
                == beginner_workspace["suggested_command"]
            ):
                lines.append(f"  Next: {beginner_workspace['suggested_command']}")

    # Reconciliation
    recon = status.get("reconciliation", {})
    rstatus = recon.get("status", "not_started")
    lines.append(f"\nReconciliation: {rstatus}")
    if verbose and recon.get("inspection"):
        lines.append(f"  Inspection:    {recon['inspection']}")
    if verbose and recon.get("publication"):
        lines.append(f"  Publication:   {recon['publication']}")
    if verbose and recon.get("acceptance"):
        lines.append(f"  Acceptance:    {recon['acceptance']}")
    if verbose and recon.get("completion"):
        lines.append(f"  Completion:    {recon['completion']}")

    # Stale
    stale = status.get("stale", [])
    if stale:
        lines.append(f"\nStale: {', '.join(stale)}")

    # Blocks
    blocks = status.get("blocks", [])
    if blocks:
        lines.append("\nBlocks:")
        for b in blocks:
            lines.append(f"  [{b.get('severity', 'info')}] {b.get('message', b.get('artifact', '?'))}")
    else:
        lines.append("")
    # Decision lifecycle
    lc = status.get("lifecycle", {})
    lc_total = lc.get("total_decisions", 0)
    if lc_total > 0:
        lines.append("Lifecycle:")
        lines.append(f"  Total decisions:    {lc_total}")
        by_stage = lc.get("by_stage", {})
        for sk in ["open", "evidence_gathered", "simulated", "portfolio",
                    "under_review", "acceptance_ready", "accepted", "committed"]:
            c = by_stage.get(sk, 0)
            if c > 0:
                lines.append(f"    {sk.replace('_', ' ').title():<20} {c}")
        if lc.get("diverged", 0) > 0:
            lines.append(f"  Diverged:           {lc['diverged']}")
        if lc.get("with_gaps", 0) > 0:
            lines.append(f"  With gaps:          {lc['with_gaps']}")

    # Commitment
    cm = status.get("commitment", {})
    cm_total = cm.get("total_commitments", 0)
    if cm_total > 0:
        lines.append("Commitments:")
        lines.append(f"  Total:              {cm_total}")
        if cm.get("state"):
            lines.append(f"  State:              {cm['state']}")

    return "\n".join(lines)
