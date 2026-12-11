"""Working Book Architecture: develop, persist, fresh-process resume, and authority boundaries."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from auteur.cli_parser import build_parser
from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.studio_architecture import (
    apply_architecture_review, complete_architecture, prepare_architecture,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.provenance.store import ArtifactStore
from auteur.series.repeated_map_focus import RepeatedDecisionSeed
from auteur.series import working_book_architecture as wba
from auteur.series.vertical_slice_models import (
    ArtifactRef,
    AcceptedFactRef,
    BookDirection,
    DecisionOption,
    RealizationCandidate,
    SeriesDirection,
    StateTransition,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService
from auteur.series.working_book_architecture import (
    WorkingBookArchitecture, book_accepted_series_history, book_apply_review, book_complete, book_prepare,
    book_project, book_resume,
)

SRC = Path(__file__).resolve().parents[1] / "src"
QUESTIONS = [
    "Who may read the shared ledger?",
    "How much of the long return is promised?",
]
SERIES_FIXTURES = Path(__file__).parent / "fixtures" / "archive_of_lies_vertical_slice"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def series_candidate() -> dict:
    return {
        "schema_version": 2,
        "summary": "A shared ledger governs the water commons across generations.",
        "nodes": [
            {"id": "rx_wonder", "title": "Wonder at the commons", "category": "reader_experience",
             "summary": "Readers feel the scale of shared water."},
            {"id": "eng_ledger", "title": "The ledger", "category": "engine",
             "summary": "Every withdrawal is recorded and can be disputed."},
            {"id": "str_long_return", "title": "The long return", "category": "structure",
             "summary": "A promised return that the Series must eventually confront."},
            {"id": "inst_gate", "title": "Gate table", "category": "other",
             "summary": "An institution that allots water at the gate."},
        ],
        "links": [{"id": "ledger_to_return", "source": "eng_ledger", "target": "str_long_return",
                   "function": "the ledger keeps the return open"}],
        "phases": [],
        "open_questions": list(QUESTIONS),
        "emotion_targets": [],
        "complex_emotions": [],
        "genre_contracts": [],
        "genre_interactions": [],
    }


BOOK_SOURCE = (
    "Book two turns the gate table into a question of trust. The council must decide whether "
    "the ledger may be read by the children who inherit it. The return stays promised."
)


def make_store(tmp_path: Path, *, series: bool = True, book_source: bool = True) -> CanvasStore:
    store = CanvasStore(tmp_path, "book-canvas")
    store.create()
    store.apply(
        "create-item", expected_revision=0, command_id="vision-created",
        payload={"item": {"id": "story-vision", "kind": "note", "title": "Story Vision",
                          "content": "A shared water commons; wonder, belonging and a long return."},
                 "position": {"x": 20, "y": 50}},
    )
    if book_source:
        store.apply(
            "create-item", expected_revision=store.load().revision, command_id="book-two-source",
            payload={"item": {"id": "book-2-source", "kind": "note", "title": "Book 2 source",
                              "group": "book-2", "content": BOOK_SOURCE},
                     "position": {"x": 20, "y": 200}},
        )
    if series:
        develop_series(store)
    return store


def accepted_book1_history(tmp_path: Path) -> tuple[SeriesVerticalSliceService, AcceptedFactRef]:
    service = SeriesVerticalSliceService(tmp_path)
    series = SeriesDirection.model_validate(
        yaml.safe_load((SERIES_FIXTURES / "series_direction.yaml").read_text(encoding="utf-8"))
    )
    series_proposal = service.propose_series_direction(series)
    service.accept_series_direction(series_proposal.proposal_id, accepted_by="test-author")
    direction = BookDirection.model_validate(
        yaml.safe_load((SERIES_FIXTURES / "book_1_direction.yaml").read_text(encoding="utf-8"))
    )
    book_proposal = service.propose_book_direction(direction)
    service.accept_book_direction(book_proposal.proposal_id, accepted_by="test-author")
    outcome = RealizationCandidate.model_validate(
        yaml.safe_load((SERIES_FIXTURES / "book_1_outcome.yaml").read_text(encoding="utf-8"))
    )
    service.propose_realization(outcome)
    accepted = service.accept_realization(outcome.candidate_id, accepted_by="test-author")
    fact = AcceptedFactRef(
        artifact_id=accepted.artifact_id,
        revision=1,
        fact_id=accepted.transitions[0].transition_id,
    )
    service.enter_repeated_book_planning(
        2, entered_by="test-author", intent="Carry the accepted ledger finding into Book 2.",
        relevance_refs=[fact],
    )
    service.derive_repeated_book_context(2)
    return service, fact


def accept_book2_direction(service: SeriesVerticalSliceService):
    direction = BookDirection.model_validate(
        yaml.safe_load((SERIES_FIXTURES / "book_1_direction.yaml").read_text(encoding="utf-8"))
    ).model_copy(update={"book_number": 2})
    proposal = service.propose_book_direction(direction)
    return service.accept_book_direction(proposal.proposal_id, accepted_by="test-author")


def respond(status: dict, data: dict) -> dict:
    request = HostAgentRequest(**status["request"])
    return build_host_agent_response(request, json.dumps(data), runtime="test", model="UNAVAILABLE").model_dump()


def develop_series(store: CanvasStore, candidate: dict | None = None) -> dict:
    status = prepare_architecture(store)
    return complete_architecture(store, respond(status, candidate or series_candidate()))


def revise_series(store: CanvasStore, candidate: dict) -> dict:
    """Change the working Series architecture through its real revision lifecycle: review, then apply."""
    status = prepare_architecture(store, "Revise the Series architecture for the Book tests.")
    finished = complete_architecture(store, respond(status, candidate))
    return apply_architecture_review(store, finished["review"]["request_sha256"])


def book_artifact(book: int = 2) -> dict:
    return {
        "schema_version": 1,
        "book_number": book,
        "title": "The Gate Question",
        "function": {
            "id": "fn-question", "provenance": "derived",
            "text": "Book two asks whether the ledger belongs to the inheritors.",
            "question": "May the next generation read the ledger?",
            "pressure": "The return is promised but the reading rights are unsettled.",
            "refs": [{"kind": "series_node", "id": "str_long_return"},
                     {"kind": "source_item", "id": "book-2-source"}],
        },
        "inherited": [{
            "id": "inh-ledger", "provenance": "derived",
            "text": "The ledger keeps every withdrawal open to dispute.",
            "refs": [{"kind": "series_node", "id": "eng_ledger"}],
        }],
        "engines": [{
            "id": "eng-trust", "provenance": "agent_proposed",
            "text": "Reading rights convert trust into an argument.",
            "condition": "A child asks to read a disputed entry.",
            "consequence": "The council must answer in public.",
            "changed_state": "The gate table loses its monopoly on access.",
            "refs": [{"kind": "series_node", "id": "inst_gate"}],
        }],
        "agents": [{
            "id": "agent-council", "provenance": "derived",
            "text": "The gate council wants the ledger closed to protect its allotments.",
            "refs": [{"kind": "series_node", "id": "inst_gate"}],
        }],
        "choice": {
            "id": "choice-reading", "provenance": "agent_proposed",
            "text": "The council chooses how far reading rights extend.",
            "options": [
                {"id": "opt-open", "provenance": "agent_proposed", "text": "Open the ledger to heirs."},
                {"id": "opt-closed", "provenance": "agent_proposed", "text": "Keep the ledger with the council."},
            ],
            "chosen_option_id": "opt-open",
            "costs_kept_visible": [{"id": "cost-allotments", "provenance": "derived",
                                    "text": "Allotments shrink for two seasons."}],
            "transformation": {"id": "trans-access", "provenance": "agent_proposed",
                               "text": "Access becomes a public act rather than a privilege."},
        },
        "local_resolution": [{"id": "res-heirs", "provenance": "agent_proposed", "closure": True,
                              "text": "Heirs read the first open entry in public."}],
        "series_consequences": [{
            "id": "cons-return", "provenance": "derived", "kind": "changes",
            "text": "The long return now depends on who can read the ledger.",
            "refs": [{"kind": "series_node", "id": "str_long_return"}],
        }],
        "later_possibilities": [{"id": "later-audit", "provenance": "agent_proposed",
                                 "kind": "enabled", "text": "A later Book may audit the ledger."}],
        "assumptions": [{"id": "assume-access", "provenance": "agent_proposed",
                         "text": "Heirs will use reading rights responsibly.",
                         "reversal": "Reverse if public reading produces hoarding within one season."}],
        "alternatives": [{"id": "alt-closed", "provenance": "hypothetical", "title": "Closed ledger",
                          "status": "hypothetical", "text": "The ledger stays with the council.",
                          "rationale": "Keeps allotments stable but leaves the return unexamined."}],
        "unresolved": [{"id": "unk-scale", "provenance": "unresolved",
                        "text": "The source does not say how many heirs exist."}],
        "open_author_decisions": [{"id": "dec-reading", "provenance": "unresolved",
                                   "text": "The author decides who counts as an heir.",
                                   "series_question_index": 0,
                                   "series_question_sha256": _sha(QUESTIONS[0])}],
        "typed_edges": [{"id": "edge-return", "source": "cons-return",
                         "target": {"kind": "series_node", "id": "str_long_return"},
                         "dependency": "pressures",
                         "function": "Reading rights pressure the promised return."}],
    }


def develop_book(store: CanvasStore, artifact: dict | None = None) -> dict:
    status = book_prepare(store, 2)
    request = HostAgentRequest(**status["request"])
    response = build_host_agent_response(
        request, json.dumps(artifact or book_artifact()), runtime="test", model="UNAVAILABLE",
    ).model_dump()
    return book_complete(store, 2, response)


def snapshot(store: CanvasStore) -> dict[str, str]:
    """Digest every canvas file outside the Book architecture records."""
    result = {}
    for path in sorted(store.directory.rglob("*")):
        relative = path.relative_to(store.directory)
        if path.is_file() and "books" not in relative.parts:
            result[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


# --- schema and authority ----------------------------------------------------------------

def test_reduced_artifact_validates():
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(book_artifact()))
    assert artifact.book_number == 2
    assert artifact.choice.chosen_option_id == "opt-open"


@pytest.mark.parametrize("mutate", [
    lambda a: a["inherited"][0].update(provenance="author_fixed"),
    lambda a: a["inherited"][0].update(provenance="accepted"),
    lambda a: a["inherited"][0].update(provenance="unlabelled"),
    lambda a: a["inherited"][0].update(provenance="author_declared"),
    lambda a: a["assumptions"][0].update(reversal=None),
    lambda a: a["agents"][0].update(name="Idrun Sallow"),
    lambda a: a["alternatives"][0].update(provenance="derived"),
    lambda a: a["function"].update(refs=[{"kind": "source_item", "id": "book-2-source"}]),
    lambda a: a["choice"].update(chosen_option_id="opt-missing"),
    lambda a: a["typed_edges"][0].update(dependency="causes"),
])
def test_schema_rejects_agent_authority_and_unsupported_claims(mutate):
    artifact = copy.deepcopy(book_artifact())
    mutate(artifact)
    with pytest.raises(ValidationError):
        WorkingBookArchitecture.model_validate_json(json.dumps(artifact))


def test_named_agent_with_visible_source_is_admitted():
    artifact = copy.deepcopy(book_artifact())
    artifact["agents"][0].update(name="Gate Keeper", name_source={"kind": "source_item", "id": "story-vision"})
    WorkingBookArchitecture.model_validate_json(json.dumps(artifact))


def test_develop_persists_validated_book_and_no_accepted_or_series_state_changes(tmp_path, monkeypatch):
    store = make_store(tmp_path)
    before = snapshot(store)

    def refuse(*_args, **_kwargs):
        raise AssertionError("no Book command may reach an accept path")

    monkeypatch.setattr(ArtifactStore, "accept", refuse)
    monkeypatch.setattr(SeriesVerticalSliceService, "accept_book_direction", refuse)
    finished = develop_book(store)
    assert finished["status"] == "ready"
    assert finished["artifact"]["title"] == "The Gate Question"
    assert snapshot(store) == before
    assert not (tmp_path / "story_identity.yaml").exists()


def test_develop_and_resume_retain_the_series_owners_relevant_accepted_history(tmp_path):
    service, fact = accepted_book1_history(tmp_path)
    store = make_store(tmp_path)
    status = book_prepare(store, 2)
    request = HostAgentRequest(**status["request"])
    packet = json.loads(request.user)

    history = packet["accepted_series_history"]
    assert history["authority"] == "accepted_series_context_not_canon"
    assert history["planning_intent"]["intent"] == "Carry the accepted ledger finding into Book 2."
    assert history["repeated_context"]["book_number"] == 2
    fact_entries = [item for item in history["repeated_context"]["entries"] if item["kind"] == "fact"]
    assert fact.model_dump(mode="json") in fact_entries[0]["source_refs"]
    assert any(item["ref"] == fact.model_dump(mode="json") for item in history["accepted_facts"])
    assert any(item["artifact_id"] == fact.artifact_id and item["revision"] == fact.revision
               for item in history["accepted_sources"])
    assert request.settings["accepted_series_history_sha256"] == history["snapshot_sha256"]

    response = build_host_agent_response(
        request, json.dumps(book_artifact()), runtime="test", model="UNAVAILABLE",
    ).model_dump()
    finished = book_complete(store, 2, response)
    saved = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text())
    assert saved["accepted_series_history_sha256"] == history["snapshot_sha256"]
    assert finished["status"] == "ready"

    recovered = book_resume(store, 2)
    assert recovered["packet"]["accepted_series_history"]["freshness"] == "current"
    assert recovered["packet"]["accepted_series_history"]["snapshot_sha256"] == history["snapshot_sha256"]
    assert service.load_accepted_series_direction() is not None


def test_book_develop_uses_verified_accepted_direction_without_duplicate_canvas_source(tmp_path):
    store = make_store(tmp_path, book_source=False)
    service, _ = accepted_book1_history(tmp_path)
    accepted = accept_book2_direction(service)

    status = book_prepare(store, 2)
    request = HostAgentRequest(**status["request"])
    packet = json.loads(request.user)
    source = packet["author_source"]["accepted_book_direction"]

    assert [row["id"] for row in packet["author_source"]["book_source"]] == [source["source_item_id"]]
    assert source["authority"] == "accepted_book_direction_read_only"
    assert source["artifact_id"] == accepted.artifact_id == "book-2-direction"
    assert source["revision"] == 1
    assert source["content_hash"].startswith("sha256:")
    assert source["freshness"] == "current"
    assert source["direction"]["identity"]["title"] == accepted.direction.identity.title
    assert request.settings["source_sha256"] == wba._digest(packet["author_source"])

    candidate = book_artifact()
    candidate["function"]["refs"][1]["id"] = source["source_item_id"]
    completed = book_complete(store, 2, respond(status, candidate))
    assert completed["status"] == "ready"
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text())
    assert record["accepted_book_direction"] == source
    resumed = book_resume(store, 2)
    assert resumed["packet"]["accepted_book_direction"]["freshness"] == "current"


def test_targeted_revision_preserves_accepted_book_direction_for_fresh_resume(tmp_path):
    store = make_store(tmp_path, book_source=False)
    service, _ = accepted_book1_history(tmp_path)
    accepted = accept_book2_direction(service)

    initial_status = book_prepare(store, 2)
    accepted_direction = json.loads(initial_status["request"]["user"])["author_source"]["accepted_book_direction"]
    candidate = book_artifact()
    candidate["function"]["refs"][1]["id"] = accepted_direction["source_item_id"]
    initial = book_complete(store, 2, respond(initial_status, candidate))

    revision_status = book_prepare(
        store, 2, instruction="Clarify the Book's pressure without changing its accepted direction.",
        targets=("fn-question",),
        expect=wba.RevisionExpectation(
            baseline_request_sha256=initial["request_sha256"],
            pending_request_sha256=None,
            pending_reviewed=False,
            current_only=True,
        ),
    )
    revised_candidate = copy.deepcopy(candidate)
    revised_candidate["function"].pop("provenance")
    revised_candidate["function"]["attribution"] = "agent_proposed"
    revised_candidate["function"]["epistemic_status"] = "asserted"
    revised_candidate["function"]["pressure"] = "The council's reading rule risks confusing evidence with attribution."
    completed = book_complete(store, 2, respond(revision_status, revised_candidate))
    applied = book_apply_review(store, 2, completed["review"]["request_sha256"])

    assert applied["result"] == "applied"
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text())
    assert record["accepted_book_direction"] == accepted_direction
    resumed = book_resume(store, 2)
    assert resumed["packet"]["accepted_book_direction"]["freshness"] == "current"
    assert record["accepted_book_direction"]["artifact_id"] == accepted.artifact_id


def test_changing_accepted_book_direction_after_prepare_refuses_candidate(tmp_path):
    store = make_store(tmp_path)
    service, _ = accepted_book1_history(tmp_path)
    accepted = accept_book2_direction(service)
    status = book_prepare(store, 2)
    revised_direction = accepted.direction.model_copy(update={
        "identity": accepted.direction.identity.model_copy(update={"title": "The Revised Gate Question"}),
    })
    proposal = service.propose_book_direction(revised_direction)
    service.accept_book_direction(proposal.proposal_id, accepted_by="test-author")

    with pytest.raises(BeginnerConcurrencyError, match="Book's source changed"):
        book_complete(store, 2, respond(status, book_artifact()))


def test_book_history_projection_shows_exact_snapshot_and_stale_state_without_refreshing(tmp_path):
    service, fact = accepted_book1_history(tmp_path)
    store = make_store(tmp_path)
    before = book_accepted_series_history(store, 2)
    assert before["state"] == "current"
    assert before["planning_intent"]["intent"] == "Carry the accepted ledger finding into Book 2."
    assert any(row["ref"] == fact.model_dump(mode="json") for row in before["accepted_facts"])

    book_prepare(store, 2)
    context_path = service.store.repeated_book_context_path(2)
    context_before = context_path.read_bytes()
    service.enter_repeated_book_planning(
        2,
        entered_by="test-author",
        intent="Remove the selected Book 2 history fact.",
        relevance_refs=[],
    )

    stale = book_accepted_series_history(store, 2)
    assert stale["state"] == "stale"
    assert stale["snapshot_sha256"] == before["snapshot_sha256"]
    assert stale["refresh_command"] == "auteur series journey map <project> --book 2 --repeated"
    assert context_path.read_bytes() == context_before


def test_book_history_projection_checks_currentness_against_one_history_snapshot(monkeypatch, tmp_path):
    service, _ = accepted_book1_history(tmp_path)
    store = make_store(tmp_path)
    calls = []
    original = service.__class__.load_repeated_history_for_book

    def counted_history(service_instance, book_number):
        calls.append(book_number)
        return original(service_instance, book_number)

    monkeypatch.setattr(service.__class__, "load_repeated_history_for_book", counted_history)

    result = book_accepted_series_history(store, 2)

    assert result["state"] == "current"
    assert calls == [2]


def test_accepted_series_context_change_after_prepare_refuses_book_completion(tmp_path):
    service, fact = accepted_book1_history(tmp_path)
    proposal = service.propose_repeated_next_decision(
        2,
        decision_seed=RepeatedDecisionSeed(
            question="How should the Book continue the accepted relationship?",
            recommended_option_id="renew-by-choice",
            options=(
                DecisionOption(option_id="renew-by-choice", label="Renew by choice", summary="Bounded renewal.",
                               tradeoff="The practice begins with a narrower reach."),
                DecisionOption(option_id="invite-neighbors", label="Invite neighbors", summary="Shared renewal.",
                               tradeoff="More people increase coordination pressure."),
            ),
            rationale="This explores the accepted relationship's next consequence.",
        ),
    )
    service.record_decision_action(proposal.proposal_id, action="choose_recommended", repeated=True)
    store = make_store(tmp_path)
    status = book_prepare(store, 2, series_decision_id=proposal.proposal_id)
    service.enter_repeated_book_planning(
        2, entered_by="test-author", intent="Change the explicitly selected Book 2 relevance.",
        relevance_refs=[fact],
    )
    service.derive_repeated_book_context(2)
    request = HostAgentRequest(**status["request"])
    response = build_host_agent_response(
        request, json.dumps(book_artifact()), runtime="test", model="UNAVAILABLE",
    ).model_dump()

    with pytest.raises(BeginnerConcurrencyError, match="accepted Series history changed after this request"):
        book_complete(store, 2, response)

    stale = store.directory / "architecture" / "books" / "2" / "requests" / request.request_sha256 / "stale_response.json"
    assert stale.exists()
    assert book_project(store, 2)["artifact"] is None


@pytest.mark.parametrize("context_state", ["missing", "stale"])
def test_book_prepare_requires_current_persisted_series_context_without_refreshing_it(
    tmp_path, context_state,
):
    service, fact = accepted_book1_history(tmp_path)
    context_path = service.store.repeated_book_context_path(2)
    if context_state == "missing":
        service.store.delete_repeated_book_context(2)
        previous = None
    else:
        previous = context_path.read_bytes()
        service.enter_repeated_book_planning(
            2,
            entered_by="test-author",
            intent="Change the explicitly selected Book 2 relevance.",
            relevance_refs=[],
        )

    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="Series owner.*refresh.*journey map"):
        book_prepare(store, 2)

    if previous is None:
        assert not context_path.exists()
    else:
        assert context_path.read_bytes() == previous
    assert book_project(store, 2)["artifact"] is None


def test_book_prepare_captures_explicit_series_planning_choice(tmp_path):
    service, _fact = accepted_book1_history(tmp_path)
    proposal = service.propose_repeated_next_decision(
        2,
        decision_seed=RepeatedDecisionSeed(
            question="How should the Book continue the accepted relationship?",
            recommended_option_id="renew-by-choice",
            options=(
                DecisionOption(
                    option_id="renew-by-choice",
                    label="Renew the role by choice",
                    summary="A character chooses a bounded continuation.",
                    tradeoff="The practice begins with a narrower reach.",
                ),
                DecisionOption(
                    option_id="invite-neighbors",
                    label="Invite neighbors",
                    summary="Extend the practice through voluntary neighbors.",
                    tradeoff="More people increase coordination pressure.",
                ),
            ),
            rationale="The selected relationship change carries the prior Book forward.",
        ),
    )
    action = service.record_decision_action(
        proposal.proposal_id,
        action="choose_recommended",
        repeated=True,
    )
    store = make_store(tmp_path)

    prepared = book_prepare(
        store, 2, series_decision_id=proposal.proposal_id
    )
    request = HostAgentRequest(**prepared["request"])
    packet = json.loads(request.user)
    decision = packet["accepted_series_history"]["series_planning_choice"]

    assert request.settings["series_decision_id"] == proposal.proposal_id
    assert decision["authority"] == "noncanonical_series_planning_choice"
    assert decision["proposal_id"] == proposal.proposal_id
    assert decision["action"] == action.model_dump(mode="json")
    assert decision["selected_option"] == proposal.options[0].model_dump(mode="json")
    assert decision["accepted_input_refs"] == [
        ref.model_dump(mode="json") for ref in proposal.accepted_input_refs
    ]
    response = build_host_agent_response(
        request, json.dumps(book_artifact()), runtime="test", model="UNAVAILABLE",
    ).model_dump()
    assert book_complete(store, 2, response)["status"] == "ready"
    current = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text())
    assert current["series_decision_id"] == proposal.proposal_id
    resumed = book_resume(store, 2)
    assert resumed["packet"]["accepted_series_history"]["series_planning_choice"]["proposal_id"] == proposal.proposal_id


@pytest.mark.parametrize("record_action", [None, "defer"])
def test_book_prepare_rejects_unselected_series_planning_choice(tmp_path, record_action):
    service, _fact = accepted_book1_history(tmp_path)
    proposal = service.propose_repeated_next_decision(
        2,
        decision_seed=RepeatedDecisionSeed(
            question="How should the Book continue the accepted relationship?",
            recommended_option_id="renew-by-choice",
            options=(
                DecisionOption(option_id="renew-by-choice", label="Renew by choice", summary="Bounded renewal.",
                               tradeoff="The practice begins with a narrower reach."),
                DecisionOption(option_id="invite-neighbors", label="Invite neighbors", summary="Shared renewal.",
                               tradeoff="More people increase coordination pressure."),
            ),
            rationale="This explores the accepted relationship's next consequence.",
        ),
    )
    if record_action == "defer":
        service.record_decision_action(proposal.proposal_id, action="defer", repeated=True)
    store = make_store(tmp_path)

    with pytest.raises(ValueError, match="one explicitly selected option"):
        book_prepare(store, 2, series_decision_id=proposal.proposal_id)


def test_book_prepare_rejects_series_choice_for_another_book(tmp_path):
    service, _fact = accepted_book1_history(tmp_path)
    accept_book2_direction(service)
    book2_outcome = RealizationCandidate(
        candidate_id="book-2-choice-test-outcome",
        book_number=2,
        summary="Book 2 records the custodian's admission.",
        transitions=[StateTransition(
            transition_id="book-2-custodian-admission",
            subject="custodian",
            attribute="admission",
            after="recorded",
            explanation="The custodian admits protecting the archive record.",
        )],
        source_refs=[ArtifactRef(artifact_id="book-2-direction", revision=1)],
    )
    service.propose_realization(book2_outcome)
    accepted_book2 = service.accept_realization(
        book2_outcome.candidate_id, accepted_by="test-author"
    )
    book2_fact = AcceptedFactRef(
        artifact_id=accepted_book2.artifact_id,
        revision=1,
        fact_id="book-2-custodian-admission",
    )
    proposal = service.propose_repeated_next_decision(
        2,
        decision_seed=RepeatedDecisionSeed(
            question="How should the Book continue the accepted relationship?",
            recommended_option_id="renew-by-choice",
            options=(
                DecisionOption(option_id="renew-by-choice", label="Renew by choice", summary="Bounded renewal.",
                               tradeoff="The practice begins with a narrower reach."),
                DecisionOption(option_id="invite-neighbors", label="Invite neighbors", summary="Shared renewal.",
                               tradeoff="More people increase coordination pressure."),
            ),
            rationale="This explores the accepted relationship's next consequence.",
        ),
    )
    service.record_decision_action(proposal.proposal_id, action="choose_recommended", repeated=True)
    service.enter_repeated_book_planning(
        3, entered_by="test-author", intent="Carry the Book 2 admission into Book 3.",
        relevance_refs=[book2_fact],
    )
    service.derive_repeated_book_context(3)

    with pytest.raises(ValueError, match="belongs to Book 2, not Book 3"):
        service.selected_repeated_decision_context(proposal.proposal_id, 3)


def test_working_book_prepare_cli_accepts_explicit_series_decision_id():
    args = build_parser().parse_args([
        "series", "working-book", "prepare", "project", "--canvas", "canvas-a", "--book", "3",
        "--series-decision", "proposal-a",
    ])

    assert args.series_decision == "proposal-a"


def test_accepted_series_context_change_after_revision_prepare_refuses_completion(tmp_path):
    service, fact = accepted_book1_history(tmp_path)
    store = make_store(tmp_path)
    finished = develop_book(store)
    prepared = book_prepare(store, 2, instruction="Reconsider the Book's central choice.", holistic=True)
    request = HostAgentRequest(**prepared["request"])
    packet = json.loads(request.user)
    assert packet["accepted_series_history"]["snapshot_sha256"] == request.settings["accepted_series_history_sha256"]

    service.enter_repeated_book_planning(
        2, entered_by="test-author", intent="Change the explicitly selected Book 2 relevance.",
        relevance_refs=[fact],
    )
    service.derive_repeated_book_context(2)
    response = build_host_agent_response(
        request, json.dumps(finished["artifact"]), runtime="test", model="UNAVAILABLE",
    ).model_dump()

    with pytest.raises(BeginnerConcurrencyError, match="accepted Series history changed after this revision"):
        book_complete(store, 2, response)

    stale = store.directory / "architecture" / "books" / "2" / "requests" / request.request_sha256 / "stale_response.json"
    assert stale.exists()
    assert book_project(store, 2)["artifact"]["title"] == finished["artifact"]["title"]


def test_accepted_series_context_change_after_revision_review_refuses_application(tmp_path):
    service, fact = accepted_book1_history(tmp_path)
    store = make_store(tmp_path)
    finished = develop_book(store)
    prepared = book_prepare(store, 2, instruction="Sharpen the trust pressure.", holistic=True)
    request = HostAgentRequest(**prepared["request"])
    revised = copy.deepcopy(finished["artifact"])
    engine = revised["engines"][0]
    engine.pop("provenance")
    engine.update(attribution="agent_proposed", epistemic_status="asserted")
    engine["text"] = "The earlier favor can become a standing expectation unless trust includes a chosen boundary."
    response = build_host_agent_response(
        request, json.dumps(revised), runtime="test", model="UNAVAILABLE",
    ).model_dump()
    reviewed = book_complete(store, 2, response)
    assert reviewed["review"]["applicable"] is True

    service.enter_repeated_book_planning(
        2, entered_by="test-author", intent="Change the explicitly selected Book 2 relevance.",
        relevance_refs=[fact],
    )
    service.derive_repeated_book_context(2)
    with pytest.raises(BeginnerConcurrencyError, match="accepted Series history changed; review again"):
        book_apply_review(store, 2, request.request_sha256)

    resumed = book_resume(store, 2)
    assert resumed["freshness"] == "stale"
    assert resumed["accepted_series_history_changed"] is True
    assert resumed["packet"]["accepted_series_history"]["freshness"] == "stale"
    assert book_project(store, 2)["artifact"] == finished["artifact"]


# --- lifecycle --------------------------------------------------------------------------

def test_fresh_process_resume_recovers_the_book_and_its_identity(tmp_path):
    store = make_store(tmp_path)
    finished = develop_book(store)
    env = dict(os.environ, PYTHONPATH=str(SRC), PYTHONUTF8="1")
    completed = subprocess.run(
        [sys.executable, "-m", "auteur.series.working_book_architecture",
         "--project", str(tmp_path), "--canvas", "book-canvas", "book-resume", "--book", "2"],
        capture_output=True, text=True, env=env, timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    recovered = json.loads(completed.stdout)
    assert recovered["freshness"] == "ready"
    assert recovered["semantic_impact"] == "clear"
    assert recovered["artifact"] == finished["artifact"]
    packet = recovered["packet"]
    assert packet["identity"]["question"] == "May the next generation read the ledger?"
    assert packet["revision_identity"]["content_sha256"] == wba._digest(finished["artifact"])
    assert [c["id"] for c in packet["series_constraints"]] == ["eng_ledger", "inst_gate", "str_long_return"]
    assert all(c["status"] == "present" for c in packet["series_constraints"])
    assert packet["open_author_decisions"][0]["reference_stale"] is False
    assert recovered["verbatim_source"] == [{
        "id": "book-2-source", "title": "Book 2 source", "group": "book-2", "content": BOOK_SOURCE,
    }]


def test_identical_response_is_idempotent_and_a_different_one_is_refused(tmp_path):
    store = make_store(tmp_path)
    request = HostAgentRequest(**book_prepare(store, 2)["request"])

    def reply(artifact: dict) -> dict:
        return build_host_agent_response(
            request, json.dumps(artifact), runtime="test", model="UNAVAILABLE",
            completed_at="2026-11-12T00:00:00+00:00",
        ).model_dump()

    first = book_complete(store, 2, reply(book_artifact()))
    again = book_complete(store, 2, reply(book_artifact()))
    assert again == first
    different = copy.deepcopy(book_artifact())
    different["function"]["question"] = "A different question."
    with pytest.raises(BeginnerConcurrencyError):
        book_complete(store, 2, reply(different))


def test_series_change_after_prepare_refuses_completion_and_retains_evidence(tmp_path):
    store = make_store(tmp_path)
    status = book_prepare(store, 2)
    changed = series_candidate()
    changed["summary"] = "A different Series summary written after the Book request."
    revise_series(store, changed)
    request = HostAgentRequest(**status["request"])
    response = build_host_agent_response(request, json.dumps(book_artifact()), runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(BeginnerConcurrencyError, match="response retained as stale evidence"):
        book_complete(store, 2, response)
    stale = store.directory / "architecture" / "books" / "2" / "requests" / request.request_sha256 / "stale_response.json"
    assert stale.exists()
    assert book_project(store, 2)["artifact"] is None


def test_source_change_after_prepare_refuses_completion(tmp_path):
    store = make_store(tmp_path)
    status = book_prepare(store, 2)
    store.apply(
        "create-item", expected_revision=store.load().revision, command_id="book-two-addendum",
        payload={"item": {"id": "book-2-addendum", "kind": "note", "title": "Addendum",
                          "group": "book-2", "content": "A later note the Book never saw."},
                 "position": {"x": 20, "y": 400}},
    )
    request = HostAgentRequest(**status["request"])
    response = build_host_agent_response(request, json.dumps(book_artifact()), runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(BeginnerConcurrencyError, match="changed after this request"):
        book_complete(store, 2, response)


def test_unresolved_series_reference_is_refused_and_not_persisted(tmp_path):
    store = make_store(tmp_path)
    status = book_prepare(store, 2)
    artifact = copy.deepcopy(book_artifact())
    artifact["inherited"][0]["refs"] = [{"kind": "series_node", "id": "eng_missing"}]
    request = HostAgentRequest(**status["request"])
    response = build_host_agent_response(request, json.dumps(artifact), runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(ValueError, match="eng_missing"):
        book_complete(store, 2, response)
    assert book_project(store, 2)["status"] == "awaiting_host_agent"


def test_wrong_open_question_hash_is_refused(tmp_path):
    store = make_store(tmp_path)
    status = book_prepare(store, 2)
    artifact = copy.deepcopy(book_artifact())
    artifact["open_author_decisions"][0]["series_question_sha256"] = _sha("A reworded question?")
    request = HostAgentRequest(**status["request"])
    response = build_host_agent_response(request, json.dumps(artifact), runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(ValueError, match="text changed"):
        book_complete(store, 2, response)


def test_develop_requires_a_current_series_architecture(tmp_path):
    store = make_store(tmp_path, series=False)
    with pytest.raises(BeginnerConcurrencyError, match="Series working architecture"):
        book_prepare(store, 2)


def test_develop_refuses_to_replace_an_existing_book(tmp_path):
    store = make_store(tmp_path)
    develop_book(store)
    with pytest.raises(ValueError, match="already has a working architecture"):
        book_prepare(store, 2)


def test_resume_reports_series_change_as_stale_with_semantic_impact(tmp_path):
    store = make_store(tmp_path)
    develop_book(store)
    changed = series_candidate()
    changed["nodes"][2]["summary"] = "The return is now explicitly deferred."
    revise_series(store, changed)
    recovered = book_resume(store, 2)
    assert recovered["freshness"] == "stale"
    assert recovered["series_changed"] is True
    assert recovered["semantic_impact"] == "suspect"


def test_resume_reports_removed_referenced_node_as_contradictory(tmp_path):
    store = make_store(tmp_path)
    develop_book(store)
    changed = series_candidate()
    changed["nodes"] = [node for node in changed["nodes"] if node["id"] != "str_long_return"]
    changed["links"] = []
    revise_series(store, changed)
    assert book_resume(store, 2)["semantic_impact"] == "contradictory"


def test_packet_constraints_hold_only_series_ids_within_budget(tmp_path):
    store = make_store(tmp_path)
    develop_book(store)
    packet = book_resume(store, 2)["packet"]
    constraint_ids = {c["id"] for c in packet["series_constraints"]}
    assert constraint_ids <= {node["id"] for node in series_candidate()["nodes"]}
    assert len(json.dumps(packet, ensure_ascii=False)) < 6000


def test_cli_develop_and_refusals_use_exit_codes_and_structured_output(tmp_path, capsys):
    store = make_store(tmp_path)
    base = ["--project", str(tmp_path), "--canvas", "book-canvas"]
    assert wba.main([*base, "book-complete-file", "--book", "2", "--candidate", str(tmp_path / "none.json")]) == 1
    assert json.loads(capsys.readouterr().out)["result"] == "rejected"
    assert wba.main([*base, "book-prepare", "--book", "2"]) == 0
    capsys.readouterr()
    candidate = tmp_path / "book-2.json"
    candidate.write_text(json.dumps(book_artifact()), encoding="utf-8")
    assert wba.main([*base, "book-complete-file", "--book", "2", "--candidate", str(candidate)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "ready"
    assert wba.main([*base, "book-prepare", "--book", "2"]) == 1
    assert "already has a working architecture" in json.loads(capsys.readouterr().out)["error"]
    assert store.load().items  # the canvas survives the CLI operations


def test_a_decision_identity_must_match_the_series_question_it_names(tmp_path):
    """A Book decision may name a Series question's persistent identity; a mismatched identity is refused."""
    candidate = series_candidate()
    candidate["open_question_ids"] = [f"q-question-{i}" for i in range(len(candidate["open_questions"]))]
    store = make_store(tmp_path, series=False)
    develop_series(store, candidate)
    status = book_prepare(store, 2)
    artifact = copy.deepcopy(book_artifact())
    decision = artifact["open_author_decisions"][0]
    index = decision["series_question_index"]
    decision["series_question_id"] = f"q-question-{index + 1}"
    with pytest.raises(ValueError, match="does not match the question it names"):
        book_complete(store, 2, respond(status, artifact))
    # The same decision with the identity the Series question actually has is accepted.
    artifact["open_author_decisions"][0]["series_question_id"] = f"q-question-{index}"
    book_complete(store, 2, respond(status, artifact))
