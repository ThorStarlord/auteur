"""Series-to-Book handoff: completed Series-level synthesis judgements carried into a Book's develop request (2026-11-28).

A Book may be developed from Series proposals the author names by synthesis request. The proposals are noncanonical: their placements
are kept, each stage is cited by a `series_proposal` reference that the owner checks against the packet, and the Book records which
proposals it was developed from. A Book developed without proposals keeps its request identity.
"""
import json

import pytest

from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series import working_book_architecture as wba
from auteur.series.working_book_architecture import WorkingBookArchitecture, book_complete, book_prepare

from test_series_working_book_architecture import book_artifact, make_store, series_candidate  # noqa: F401

SHA = "a" * 64


def write_completed_synthesis(store, sha: str = SHA, *, completed: bool = True, culmination_origin: str | None = "auteur_proposed"):
    folder = store.directory / "architecture" / "synthesis" / "requests" / sha
    folder.mkdir(parents=True, exist_ok=True)
    inputs = {"question": "How might the bond practices develop?",
              "developments": [{"kind": "mechanism", "ref": "eng_ledger"}], "horizon_books": 12,
              "culmination": "The ledger is reconciled in public."}
    if culmination_origin is not None:
        inputs["culmination_origin"] = culmination_origin
    settings = {"developments_sha256": "e" * 64}
    (folder / "request.json").write_text(json.dumps({"user": json.dumps({"inputs": inputs}), "settings": settings}), encoding="utf-8")
    if completed:
        answer = {"trajectory": [
            {"book": None, "horizon": "proposed_book", "development": "The ledger is opened to heirs.", "basis": "proposed",
             "placement": {"kind": "book", "book": 2}},
            {"book": None, "horizon": "proposed_book", "development": "The ledger is tested by a poor season.", "basis": "proposed",
             "placement": {"kind": "range", "first": 4, "last": 6}},
        ], "culmination": {"statement": "The ledger is reconciled in public."}}
        (folder / "result.json").write_text(json.dumps({"answer": answer}), encoding="utf-8")
    return folder


def packet_of(status: dict) -> dict:
    return json.loads(status["request"]["user"])


def test_a_book_developed_without_proposals_has_no_proposal_section(tmp_path):
    store = make_store(tmp_path)
    status = book_prepare(store, 2)
    assert "series_proposals" not in packet_of(status)
    assert "series_proposals" not in status["request"]["settings"]


def test_proposals_are_carried_with_their_placements_and_cited_by_stage_identifier(tmp_path):
    store = make_store(tmp_path)
    write_completed_synthesis(store)
    status = book_prepare(store, 2, proposals=(SHA,))
    carried = packet_of(status)["series_proposals"]
    assert carried["authority"] == "noncanonical_series_proposal"
    synthesis = carried["syntheses"][0]
    assert synthesis["request_sha256"] == SHA
    assert [stage["id"] for stage in synthesis["trajectory"]] == [f"{SHA}#s1", f"{SHA}#s2"]
    assert synthesis["trajectory"][1]["placement"] == {"kind": "range", "first": 4, "last": 6}
    assert synthesis["culmination"] == {"statement": "The ledger is reconciled in public.", "origin": "auteur_proposed",
                                        "authority": "not_adopted"}
    assert status["request"]["settings"]["series_proposals"] == [SHA]


def test_a_culmination_with_no_recorded_origin_says_not_recorded_and_is_not_assigned_one(tmp_path):
    store = make_store(tmp_path)
    write_completed_synthesis(store, culmination_origin=None)
    status = book_prepare(store, 2, proposals=(SHA,))
    synthesis = packet_of(status)["series_proposals"]["syntheses"][0]
    assert synthesis["culmination"]["origin"] == "not_recorded"
    assert synthesis["culmination"]["authority"] == "not_adopted"


def test_a_book_cites_a_carried_proposal_only_by_a_stage_identifier_the_packet_lists(tmp_path):
    store = make_store(tmp_path)
    write_completed_synthesis(store)
    status = book_prepare(store, 2, proposals=(SHA,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "series_proposal", "id": f"{SHA}#s2"})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text(encoding="utf-8"))
    assert record["series_proposals"] == [SHA]


def test_a_citation_of_a_stage_the_packet_does_not_list_is_refused(tmp_path):
    store = make_store(tmp_path)
    write_completed_synthesis(store)
    status = book_prepare(store, 2, proposals=(SHA,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "series_proposal", "id": f"{SHA}#s9"})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(ValueError, match="series_proposal reference"):
        book_complete(store, 2, response)


def test_a_carried_proposal_is_reported_as_a_synthesis_proposal_and_never_as_author_source(tmp_path):
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(book_artifact(2)))
    artifact.inherited[0].refs = [wba.Ref(kind="series_proposal", id=f"{SHA}#s2")]
    provenance = wba._inherited_provenance(artifact, series_candidate(), {"book-2-source"})
    assert provenance["items"][0]["source_basis"] == "series_synthesis_proposal"
    assert provenance["items"][0]["author_grounded"] is False


def test_a_synthesis_that_is_unknown_or_uncompleted_cannot_inform_a_book(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="no Series synthesis is recorded"):
        book_prepare(store, 2, proposals=("b" * 64,))
    write_completed_synthesis(store, sha="c" * 64, completed=False)
    with pytest.raises(ValueError, match="is not completed, so it cannot inform a Book"):
        book_prepare(store, 2, proposals=("c" * 64,))


def test_proposals_are_refused_on_a_revision_request(tmp_path):
    store = make_store(tmp_path)
    write_completed_synthesis(store)
    with pytest.raises(ValueError, match="carried into a develop request only"):
        book_prepare(store, 2, instruction="Tighten the reading rights.", proposals=(SHA,))


def test_a_mixed_element_reports_its_reliance_on_a_series_proposal(tmp_path):
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(book_artifact(2)))
    artifact.inherited[0].refs = [wba.Ref(kind="source_item", id="book-2-source"),
                                  wba.Ref(kind="series_proposal", id=f"{SHA}#s2")]
    provenance = wba._inherited_provenance(artifact, series_candidate(), {"book-2-source"})
    item = provenance["items"][0]
    assert item["author_grounded"] is True
    assert item["series_proposal_cited"] is True
    assert item["source_basis"] == "author_source_and_series_synthesis_proposal"


def test_the_order_of_the_proposals_does_not_change_the_book_request(tmp_path):
    store = make_store(tmp_path)
    other = "d" * 64
    write_completed_synthesis(store, sha=SHA)
    write_completed_synthesis(store, sha=other)
    forward = book_prepare(store, 2, proposals=(SHA, other))["request"]["request_sha256"]
    backward = book_prepare(store, 2, proposals=(other, SHA))["request"]["request_sha256"]
    assert forward == backward


def test_a_proposal_states_whether_its_synthesis_is_current_or_superseded(tmp_path):
    store = make_store(tmp_path)
    write_completed_synthesis(store, sha=SHA)
    pointers = store.directory / "architecture" / "synthesis" / "latest_by_developments"
    pointers.mkdir(parents=True, exist_ok=True)
    pointer = pointers / ("e" * 64 + ".json")
    pointer.write_text(json.dumps({"request_sha256": "f" * 64}), encoding="utf-8")
    superseded = packet_of(book_prepare(store, 2, proposals=(SHA,)))["series_proposals"]["syntheses"][0]["standing"]
    pointer.write_text(json.dumps({"request_sha256": SHA}), encoding="utf-8")
    current = packet_of(book_prepare(store, 2, proposals=(SHA,)))["series_proposals"]["syntheses"][0]["standing"]
    assert (superseded, current) == ("superseded", "current")
