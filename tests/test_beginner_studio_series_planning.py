"""Studio's Series planning entry uses the existing Series owner."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
import yaml

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.repeated_map_focus import selection_token_display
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


def _json_response(url: str) -> dict:
    return json.loads(urlopen(url).read())


def _post_json(url: str, payload: dict) -> dict:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return json.loads(urlopen(request).read())


def _tree_digest(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _accepted_project(root: Path) -> AcceptedFactRef:
    seed_atelier(root, "atelier-small", SPECIMENS["atelier-small"])
    service = SeriesVerticalSliceService(root)
    series = SeriesDirection.model_validate(
        yaml.safe_load((SPARSE / "series_direction.yaml").read_text(encoding="utf-8"))
    )
    series_proposal = service.propose_series_direction(series)
    service.accept_series_direction(series_proposal.proposal_id, accepted_by="test author")
    book = BookDirection.model_validate(
        yaml.safe_load((SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    )
    book_proposal = service.propose_book_direction(book)
    accepted_book = service.accept_book_direction(book_proposal.proposal_id, accepted_by="test author")
    realization = RealizationCandidate(
        candidate_id="studio-planning-history",
        book_number=1,
        summary="A public choice is preserved for the next Book.",
        transitions=[StateTransition(
            transition_id="public-ledger-choice",
            subject="the council",
            attribute="ledger access",
            after="the record is publicly readable",
            explanation="The council accepts public access.",
        )],
        source_refs=[ArtifactRef(artifact_id=accepted_book.artifact_id, revision=1)],
    )
    outcome = service.accept_realization(
        service.propose_realization(realization).candidate_id,
        accepted_by="test author",
    )
    return AcceptedFactRef(
        artifact_id=outcome.artifact_id,
        revision=1,
        fact_id="public-ledger-choice",
    )


@pytest.fixture
def served_project(tmp_path):
    project = tmp_path / "project"
    fact_ref = _accepted_project(project)
    server = BeginnerWorkspaceServer(project, port=0)
    thread = server.start_in_thread()
    try:
        yield project, f"http://127.0.0.1:{server.port}", fact_ref
    finally:
        server.stop()
        thread.join(timeout=5)


def test_studio_series_planning_reads_facts_and_saves_intent_map_and_focus(served_project):
    project, base, fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    facts = _json_response(planning_url)
    assert facts["book_number"] == 2
    (fact,) = facts["accepted_facts"]
    assert fact["token"] == selection_token_display(1, 1, fact_ref)
    assert "the council" in fact["summary"] and "publicly readable" in fact["summary"]
    assert fact["source"] == {
        "artifact_id": fact_ref.artifact_id,
        "revision": 1,
        "fact_id": fact_ref.fact_id,
    }

    accepted_dir = project / ".auteur/series/vertical-slice/accepted"
    accepted_before = _tree_digest(accepted_dir)
    service = SeriesVerticalSliceService(project)
    canonical_before = service.load_canonical_state()
    result = _post_json(planning_url, {
        "intent": "Carry the public record into a dispute about who may interpret it.",
        "relevance_tokens": [fact["token"]],
    })

    assert result["state"] == "current"
    assert result["planning_intent"]["intent"] == (
        "Carry the public record into a dispute about who may interpret it."
    )
    assert result["planning_intent"]["relevance_refs"] == [fact_ref.model_dump(mode="json")]
    assert result["global_map"]["state"] == "current"
    assert result["global_map"]["snapshot"]["planning_book_number"] == 2
    assert result["focus"]["state"] == "current"
    assert result["focus"]["context"]["book_number"] == 2
    assert result["sources"]["accepted_facts"] == [fact["source"]]
    assert _tree_digest(accepted_dir) == accepted_before
    assert SeriesVerticalSliceService(project).load_canonical_state() == canonical_before

    reopened = _json_response(base + "/api/beginner/studio/canvases/atelier-small/series-context")
    (saved,) = reopened["sources"]["repeated_planning"]["books"]
    assert saved["book_number"] == 2
    assert saved["state"] == "current"
    assert saved["planning_intent"]["intent"] == result["planning_intent"]["intent"]
    assert saved["global_map"]["freshness"] == "fresh"
    assert saved["focus"]["state"] == "current"


def test_studio_series_planning_rejects_stale_fact_token_before_writing(served_project):
    project, base, _fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    before = _tree_digest(project)
    request = Request(
        planning_url,
        data=json.dumps({
            "intent": "Carry a history into the next Book.",
            "relevance_tokens": ["B1-01~STALE00"],
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with pytest.raises(HTTPError) as raised:
        urlopen(request)
    assert raised.value.code == 422
    assert "no longer identifies a current accepted fact" in raised.value.read().decode("utf-8")

    owner = SeriesVerticalSliceService(project)
    assert owner.store.load_planning_entry(2) is None
    assert owner.store.load_book_planning_intent(2) is None
    assert owner.load_global_map(2) is None
    assert owner.store.load_repeated_book_context(2) is None
    after = _tree_digest(project)
    assert after == before


def test_source_revision_makes_saved_map_stale_and_old_fact_selection_is_rejected(served_project):
    project, base, fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    facts = _json_response(planning_url)
    old_token = facts["accepted_facts"][0]["token"]
    saved = _post_json(planning_url, {
        "intent": "Carry the public record into the next Book.",
        "relevance_tokens": [old_token],
    })
    assert saved["state"] == "current"

    owner = SeriesVerticalSliceService(project)
    revision = RealizationCandidate(
        candidate_id="studio-planning-history-revised",
        book_number=1,
        summary="A revised accepted history fact.",
        transitions=[StateTransition(
            transition_id=fact_ref.fact_id,
            subject="the council",
            attribute="ledger access",
            after="the record is publicly readable by residents",
            explanation="The public record is preserved in a resident-accessible copy.",
        )],
        source_refs=[ArtifactRef(artifact_id="book-1-direction", revision=1)],
    )
    owner.propose_realization(revision)
    owner.accept_realization_revision(
        fact_ref.artifact_id,
        revision.candidate_id,
        accepted_by="test author",
    )

    reopened = _json_response(base + "/api/beginner/studio/canvases/atelier-small/series-context")
    (plan,) = reopened["sources"]["repeated_planning"]["books"]
    assert plan["state"] == "stale"
    assert plan["global_map"]["state"] == "stale"
    assert plan["focus"]["state"] == "stale"

    after_source_revision = _tree_digest(project)
    request = Request(
        planning_url,
        data=json.dumps({
            "intent": "Carry the public record into the next Book.",
            "relevance_tokens": [old_token],
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with pytest.raises(HTTPError) as raised:
        urlopen(request)
    assert raised.value.code == 422
    assert "no longer identifies a current accepted fact" in raised.value.read().decode("utf-8")
    assert _tree_digest(project) == after_source_revision


def test_planning_route_requires_a_real_canvas(served_project):
    _project, base, _fact_ref = served_project
    with pytest.raises(HTTPError) as raised:
        _json_response(base + "/api/beginner/studio/canvases/missing/series/books/2/planning")
    assert raised.value.code == 404


def test_studio_book_direction_request_proposal_and_acceptance_use_series_owner(served_project):
    project, base, fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    fact = _json_response(planning_url)["accepted_facts"][0]
    _post_json(planning_url, {
        "intent": "Carry the public record into a dispute about who may interpret it.",
        "relevance_tokens": [fact["token"]],
    })
    direction_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/direction"

    state = _json_response(direction_url)
    assert state["state"] == "current"
    assert state["source_state"]["snapshot"]["accepted_facts"][0]["source"]["fact_id"] == fact_ref.fact_id

    prepared = _post_json(direction_url + "/prepare", {})
    assert prepared["state"] == "awaiting_host_agent"
    request = HostAgentRequest(**prepared["request"])
    body = yaml.safe_load((SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    body["book_number"] = 2
    body["identity"]["title"] = "The Public Ledger"
    response = build_host_agent_response(
        request,
        json.dumps(body, ensure_ascii=False, sort_keys=True),
        backend="host-agent",
        runtime="browser-test",
        model="fixture",
    )
    proposal = _post_json(direction_url + "/host-agent-response", {"response": response.model_dump()})
    assert proposal["state"] == "proposal_ready"
    assert proposal["proposal"]["direction"]["identity"]["title"] == "The Public Ledger"
    owner = SeriesVerticalSliceService(project)
    assert owner.load_accepted_book_direction(2) is None

    accepted = _post_json(direction_url + "/accept", {
        "proposal_id": proposal["proposal"]["proposal_id"],
        "rationale": "The direction follows the selected intent and current Series context.",
    })
    assert accepted["state"] == "accepted"
    assert accepted["accepted"]["artifact_id"] == "book-2-direction"
    assert owner.load_accepted_book_direction(2).direction.identity.title == "The Public Ledger"
    context = _json_response(base + "/api/beginner/studio/canvases/atelier-small/series-context")
    planned = context["sources"]["planned_books"]["books"]
    assert any(book["book_number"] == 2 and book["direction_source"] for book in planned)


def test_studio_book_direction_submission_refuses_changed_planning_sources(served_project):
    _project, base, _fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    fact = _json_response(planning_url)["accepted_facts"][0]
    _post_json(planning_url, {
        "intent": "Carry the public record into a dispute about who may interpret it.",
        "relevance_tokens": [fact["token"]],
    })
    direction_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/direction"
    prepared = _post_json(direction_url + "/prepare", {})
    request = HostAgentRequest(**prepared["request"])
    _post_json(planning_url, {
        "intent": "Revisit who may interpret the accepted public record.",
        "relevance_tokens": [],
    })
    body = yaml.safe_load((SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    body["book_number"] = 2
    response = build_host_agent_response(request, json.dumps(body, sort_keys=True))

    with pytest.raises(HTTPError) as raised:
        _post_json(direction_url + "/host-agent-response", {"response": response.model_dump()})
    assert raised.value.code == 422
    assert "planning context changed" in raised.value.read().decode("utf-8")
    assert SeriesVerticalSliceService(_project).load_accepted_book_direction(2) is None
