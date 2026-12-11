"""Studio's later-Book Direction handoff uses the existing Series owner."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

from auteur.beginner.studio_series_book_direction import (
    accept_book_direction_handoff,
    complete_book_direction_handoff,
    prepare_book_direction_handoff,
)
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.vertical_slice_models import (
    AcceptedFactRef,
    ArtifactRef,
    BookDirection,
    RealizationCandidate,
    SeriesDirection,
    StateTransition,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from seed_atelier_study import SPECIMENS, seed as seed_atelier  # noqa: E402
from seed_series_context_study import SPARSE  # noqa: E402


def _planned_project(root: Path) -> tuple[SeriesVerticalSliceService, AcceptedFactRef]:
    seed_atelier(root, "atelier-small", SPECIMENS["atelier-small"])
    service = SeriesVerticalSliceService(root)
    series = SeriesDirection.model_validate(
        yaml.safe_load((SPARSE / "series_direction.yaml").read_text(encoding="utf-8"))
    )
    series_proposal = service.propose_series_direction(series)
    service.accept_series_direction(series_proposal.proposal_id, accepted_by="test author")
    book_payload = yaml.safe_load((SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    book = BookDirection.model_validate(book_payload)
    book_proposal = service.propose_book_direction(book)
    accepted_book = service.accept_book_direction(book_proposal.proposal_id, accepted_by="test author")
    outcome = service.propose_realization(RealizationCandidate(
        candidate_id="direction-handoff-history",
        book_number=1,
        summary="A public choice remains available to later readers.",
        transitions=[StateTransition(
            transition_id="public-ledger-choice",
            subject="the council",
            attribute="ledger access",
            after="the record is publicly readable",
            explanation="The council accepts public access.",
        )],
        source_refs=[ArtifactRef(artifact_id=accepted_book.artifact_id, revision=1)],
    ))
    accepted_outcome = service.accept_realization(outcome.candidate_id, accepted_by="test author")
    fact_ref = AcceptedFactRef(
        artifact_id=accepted_outcome.artifact_id,
        revision=1,
        fact_id="public-ledger-choice",
    )
    service.enter_repeated_book_planning(
        2,
        entered_by="test author",
        intent="Carry the public record into a dispute about who may interpret it.",
        relevance_refs=[fact_ref],
    )
    service.build_global_map(2)
    service.derive_focus_from_global_map(2)
    return service, fact_ref


def _response_for(prepared: dict, *, book_number: int = 2) -> dict:
    request = HostAgentRequest(**prepared["request"])
    payload = yaml.safe_load((SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    payload["book_number"] = book_number
    payload["identity"]["title"] = "The Public Ledger"
    direction = BookDirection.model_validate(payload)
    response = build_host_agent_response(
        request,
        json.dumps(direction.model_dump(mode="json"), ensure_ascii=False, sort_keys=True),
        backend="host-agent",
        runtime="Codex",
        model="GPT-6",
    )
    return response.model_dump()


def test_prepare_binds_current_series_intent_map_and_focus(tmp_path):
    service, fact_ref = _planned_project(tmp_path / "project")
    before_direction = service.load_accepted_book_direction(2)

    prepared = prepare_book_direction_handoff(tmp_path / "project", 2)

    assert prepared["state"] == "awaiting_host_agent"
    request = HostAgentRequest(**prepared["request"])
    packet = json.loads(request.user)
    assert request.output_contract["model"] == "BookDirection"
    assert packet["book_number"] == 2
    assert packet["planning_intent"]["intent"] == (
        "Carry the public record into a dispute about who may interpret it."
    )
    assert packet["accepted_facts"][0]["source"]["fact_id"] == fact_ref.fact_id
    assert packet["accepted_series_direction"]["artifact_id"] == "series-direction"
    assert prepared["source_state"]["state"] == "current"
    assert before_direction is None
    assert service.load_accepted_book_direction(2) is None


def test_current_map_focus_is_a_current_repeated_book_context(tmp_path):
    service, _fact_ref = _planned_project(tmp_path / "project")

    assert service.repeated_book_context_is_current(2)


def test_stale_planning_context_rejects_agent_response_before_proposal_write(tmp_path):
    project = tmp_path / "project"
    service, _fact_ref = _planned_project(project)
    prepared = prepare_book_direction_handoff(project, 2)
    before_proposals = set(service.store.book_direction_proposal_path(2, "placeholder").parent.glob("*.yaml"))
    service.enter_repeated_book_planning(
        2,
        entered_by="test author",
        intent="Use the same public record to question what counts as a fair interpretation.",
        relevance_refs=[],
    )
    service.build_global_map(2)
    service.derive_focus_from_global_map(2)

    with pytest.raises(ValueError, match="planning context changed"):
        complete_book_direction_handoff(project, 2, _response_for(prepared))

    after_proposals = set(service.store.book_direction_proposal_path(2, "placeholder").parent.glob("*.yaml"))
    assert after_proposals == before_proposals
    assert service.load_accepted_book_direction(2) is None


def test_valid_agent_response_is_only_a_series_owner_proposal_until_acceptance(tmp_path):
    project = tmp_path / "project"
    service, _fact_ref = _planned_project(project)
    prepared = prepare_book_direction_handoff(project, 2)

    candidate = complete_book_direction_handoff(project, 2, _response_for(prepared))

    assert candidate["state"] == "proposal_ready"
    assert candidate["proposal"]["direction"]["identity"]["title"] == "The Public Ledger"
    assert service.load_accepted_book_direction(2) is None
    proposal = service.load_book_direction_proposal(candidate["proposal"]["proposal_id"])
    assert proposal.direction.book_number == 2
    assert proposal.source_refs[0].artifact_id == "series-direction"

    accepted = accept_book_direction_handoff(
        project,
        2,
        proposal_id=proposal.proposal_id,
        rationale="The later Book's direction follows the selected planning intent.",
    )

    assert accepted["state"] == "accepted"
    assert accepted["accepted"]["artifact_id"] == "book-2-direction"
    assert service.load_accepted_book_direction(2).direction.identity.title == "The Public Ledger"


def test_planning_change_after_proposal_refuses_explicit_acceptance(tmp_path):
    project = tmp_path / "project"
    service, _fact_ref = _planned_project(project)
    prepared = prepare_book_direction_handoff(project, 2)
    candidate = complete_book_direction_handoff(project, 2, _response_for(prepared))
    proposal_id = candidate["proposal"]["proposal_id"]
    service.enter_repeated_book_planning(
        2,
        entered_by="test author",
        intent="A changed intention must not silently accept the earlier candidate.",
        relevance_refs=[],
    )
    service.build_global_map(2)
    service.derive_focus_from_global_map(2)

    with pytest.raises(ValueError, match="planning context changed"):
        accept_book_direction_handoff(project, 2, proposal_id=proposal_id)

    assert service.load_accepted_book_direction(2) is None


def test_malformed_direction_response_is_not_stored_as_a_proposal(tmp_path):
    project = tmp_path / "project"
    service, _fact_ref = _planned_project(project)
    prepared = prepare_book_direction_handoff(project, 2)
    request = HostAgentRequest(**prepared["request"])
    response = build_host_agent_response(request, '{"book_number": 2}')

    with pytest.raises(ValueError, match="BookDirection"):
        complete_book_direction_handoff(project, 2, response.model_dump())

    assert service.load_accepted_book_direction(2) is None

