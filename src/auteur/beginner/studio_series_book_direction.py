"""Studio handoff for a later Book Direction through the existing Series owner."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from auteur.beginner.studio_series_planning import project_repeated_book_planning
from auteur.host_agent import (
    HostAgentRequest,
    _atomic_json_write,
    build_host_agent_request,
    load_host_agent_request,
    model_output_contract,
    validate_host_agent_response,
    write_host_agent_request,
)
from auteur.series.vertical_slice_models import BookDirection
from auteur.series.vertical_slice_service import SeriesVerticalSliceService


def _root(project_root: Path) -> Path:
    return Path(project_root).resolve()


def _workflow_dir(project_root: Path, book_number: int) -> Path:
    return _root(project_root) / ".auteur" / "studio" / "series-book-directions" / f"book-{book_number}"


def _canonical_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _selected_facts(planning: dict[str, Any]) -> list[dict[str, Any]]:
    intent = planning.get("planning_intent")
    if intent is None:
        return []
    selected = {
        json.dumps(ref, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        for ref in intent.get("relevance_refs", [])
    }
    return [
        fact for fact in planning.get("accepted_facts", [])
        if json.dumps(fact.get("source"), ensure_ascii=False, sort_keys=True, separators=(",", ":")) in selected
    ]


def _source_state(project_root: Path, book_number: int) -> dict[str, Any]:
    service = SeriesVerticalSliceService(_root(project_root))
    planning = project_repeated_book_planning(_root(project_root), book_number)
    accepted_series = service.load_accepted_series_direction()
    series_metadata = service.load_series_direction_metadata()
    if accepted_series is None or series_metadata is None:
        return {
            "state": "not_ready",
            "reason": "Accept a Series Direction and complete current planning for this Book first.",
            "planning": planning,
        }
    if service.load_accepted_episodic_entry_form() is not None:
        return {
            "state": "not_ready",
            "reason": "Book Direction handoff is unavailable for an explicitly episodic Series.",
            "planning": planning,
        }

    planning_state = planning.get("state")
    state = "current" if planning_state == "current" else "stale" if planning_state == "stale" else "incomplete"
    snapshot = {
        "book_number": book_number,
        "accepted_series_direction": accepted_series.model_dump(mode="json"),
        "accepted_series_source": {
            "artifact_id": accepted_series.artifact_id,
            "revision": series_metadata.revision,
        },
        "planning_intent": planning.get("planning_intent"),
        "planning_intent_source": planning.get("sources", {}).get("planning_intent"),
        "accepted_facts": _selected_facts(planning),
        "global_map": planning.get("global_map"),
        "focus": planning.get("focus"),
    }
    fingerprint = _canonical_hash(snapshot)
    return {
        "state": state,
        "fingerprint": fingerprint,
        "reason": None if state == "current" else "Save current planning intent and refresh its Map and Focus before preparing a Book Direction.",
        "snapshot": snapshot,
        "planning_state": planning_state,
    }


def _request_path(project_root: Path, book_number: int, request_sha256: str) -> Path:
    return _workflow_dir(project_root, book_number) / "requests" / request_sha256 / "request.json"


def _latest_request(project_root: Path, book_number: int) -> tuple[HostAgentRequest, Path] | None:
    pointer = _workflow_dir(project_root, book_number) / "latest.json"
    if not pointer.is_file():
        return None
    data = json.loads(pointer.read_text(encoding="utf-8"))
    request_path = _request_path(project_root, book_number, data["request_sha256"])
    return load_host_agent_request(request_path), request_path.parent


def _require_current(project_root: Path, book_number: int) -> dict[str, Any]:
    source_state = _source_state(project_root, book_number)
    if source_state["state"] != "current":
        raise ValueError(source_state.get("reason") or "Current Series planning context is required")
    return source_state


def project_book_direction_workflow(project_root: Path, book_number: int) -> dict[str, Any]:
    """Read the handoff, proposal, currentness and accepted Direction for one later Book."""
    root = _root(project_root)
    service = SeriesVerticalSliceService(root)
    source_state = _source_state(root, book_number)
    accepted = service.load_accepted_book_direction(book_number)
    if accepted is not None:
        return {
            "book_number": book_number,
            "state": "accepted",
            "source_state": source_state,
            "accepted": accepted.model_dump(mode="json"),
            "proposal": service.load_book_direction_proposal(accepted.proposal_id).model_dump(mode="json"),
        }

    latest = _latest_request(root, book_number)
    if latest is None:
        return {"book_number": book_number, "state": source_state["state"], "source_state": source_state}
    request, directory = latest
    if (source_state.get("fingerprint") != request.settings.get("source_fingerprint")
            or source_state["state"] != "current"):
        return {
            "book_number": book_number,
            "state": "stale",
            "source_state": source_state,
            "request": request.model_dump(),
        }

    result_path = directory / "result.json"
    if result_path.is_file():
        result = json.loads(result_path.read_text(encoding="utf-8"))
        proposal = service.load_book_direction_proposal(result["proposal_id"])
        return {
            "book_number": book_number,
            "state": "proposal_ready",
            "source_state": source_state,
            "request": request.model_dump(),
            "proposal": proposal.model_dump(mode="json"),
        }
    return {
        "book_number": book_number,
        "state": "awaiting_host_agent",
        "source_state": source_state,
        "request": request.model_dump(),
    }


def prepare_book_direction_handoff(project_root: Path, book_number: int) -> dict[str, Any]:
    """Prepare or reuse a host-agent request tied to current Series and planning sources."""
    root = _root(project_root)
    source_state = _require_current(root, book_number)
    service = SeriesVerticalSliceService(root)
    if service.load_accepted_book_direction(book_number) is not None:
        raise ValueError(f"Book {book_number} already has an accepted Book Direction")

    existing = _latest_request(root, book_number)
    if existing is not None and existing[0].settings.get("source_fingerprint") == source_state["fingerprint"]:
        return project_book_direction_workflow(root, book_number)

    snapshot = source_state["snapshot"]
    user = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, indent=2)
    request = build_host_agent_request(
        candidate_id=f"studio-series-book-{book_number}-{source_state['fingerprint'][:16]}",
        role="series_book_direction",
        system=(
            "Develop one proposed BookDirection as a single JSON object. Ground the direction in the accepted "
            "Series Direction, the author's explicit planning intent, selected accepted facts, the current Global "
            "Map and Focus. Preserve the supplied book_number. Use only commitment IDs present in the accepted "
            "Series Direction. Do not claim this proposal is accepted or canonical."
        ),
        user=user,
        settings={
            "book_number": book_number,
            "source_fingerprint": source_state["fingerprint"],
            "accepted_series_source": snapshot["accepted_series_source"],
        },
        output_contract=model_output_contract(BookDirection),
    )
    path = _request_path(root, book_number, request.request_sha256)
    write_host_agent_request(path, request)
    _atomic_json_write(_workflow_dir(root, book_number) / "latest.json", {
        "request_sha256": request.request_sha256,
    })
    return project_book_direction_workflow(root, book_number)


def complete_book_direction_handoff(
    project_root: Path,
    book_number: int,
    response_payload: dict[str, Any],
) -> dict[str, Any]:
    """Validate a host-agent answer and save only a noncanonical Series-owner proposal."""
    root = _root(project_root)
    source_state = _require_current(root, book_number)
    latest = _latest_request(root, book_number)
    if latest is None:
        raise ValueError("Prepare a Book Direction request before submitting a response")
    request, directory = latest
    if source_state["fingerprint"] != request.settings.get("source_fingerprint"):
        raise ValueError("planning context changed after this Book Direction request")
    response = validate_host_agent_response(request, response_payload)
    direction = BookDirection.model_validate_json(response.text)
    if direction.book_number != book_number:
        raise ValueError(f"BookDirection book_number must be {book_number}")

    result_path = directory / "result.json"
    if result_path.is_file():
        result = json.loads(result_path.read_text(encoding="utf-8"))
        if result.get("response") != response.model_dump():
            raise ValueError("a different response already completed this Book Direction request")
        proposal = SeriesVerticalSliceService(root).load_book_direction_proposal(result["proposal_id"])
        return {
            "book_number": book_number,
            "state": "proposal_ready",
            "source_state": source_state,
            "proposal": proposal.model_dump(mode="json"),
        }

    _atomic_json_write(directory / "response.json", response.model_dump())
    proposal = SeriesVerticalSliceService(root).propose_book_direction(direction)
    _atomic_json_write(result_path, {"proposal_id": proposal.proposal_id, "response": response.model_dump()})
    return {
        "book_number": book_number,
        "state": "proposal_ready",
        "source_state": source_state,
        "proposal": proposal.model_dump(mode="json"),
    }


def accept_book_direction_handoff(
    project_root: Path,
    book_number: int,
    *,
    proposal_id: str,
    rationale: str | None = None,
) -> dict[str, Any]:
    """Accept only this handoff's current proposal, through the existing Series owner."""
    root = _root(project_root)
    source_state = _require_current(root, book_number)
    latest = _latest_request(root, book_number)
    if latest is None:
        raise ValueError("No Book Direction handoff exists for this Book")
    request, directory = latest
    if source_state["fingerprint"] != request.settings.get("source_fingerprint"):
        raise ValueError("planning context changed after this Book Direction request")
    result_path = directory / "result.json"
    if not result_path.is_file():
        raise ValueError("No completed Book Direction proposal is ready for acceptance")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if result.get("proposal_id") != proposal_id:
        raise ValueError("proposal does not belong to the current Book Direction handoff")
    service = SeriesVerticalSliceService(root)
    proposal = service.load_book_direction_proposal(proposal_id)
    if proposal.direction.book_number != book_number:
        raise ValueError("Book Direction proposal belongs to a different Book")
    accepted = service.accept_book_direction(
        proposal_id,
        accepted_by="author",
        rationale=rationale,
    )
    return {
        "book_number": book_number,
        "state": "accepted",
        "source_state": source_state,
        "accepted": accepted.model_dump(mode="json"),
        "proposal": proposal.model_dump(mode="json"),
    }
