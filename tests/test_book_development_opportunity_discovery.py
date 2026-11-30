"""Book-driven opportunity review reuses discovery and never writes narrative state."""
import json

import pytest

from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.studio_architecture_discovery import (
    _SYSTEM, DiscoveryAnswer, DevelopmentDiscoveryAnswer, complete_architecture_discovery,
    discovery_origin, prepare_architecture_discovery, project_architecture_discoveries,
)
from auteur.beginner.studio_architecture_discovery_development import COLLECTION_LIMITS, TEXT_LIMIT
from auteur.host_agent import HostAgentRequest, build_host_agent_response

from test_series_working_book_architecture import develop_book, make_store


def seeded(tmp_path):
    store = make_store(tmp_path)
    develop_book(store)
    return store


def prepare(store, book_number=2):
    return prepare_architecture_discovery(store, book_number=book_number)["pending"]["request"]


def focus(request):
    return json.loads(request["user"])["discovery_packet"]["development_focus"]


def answer(*, ref="res-heirs", book_number=2, questions=None, schema_version=2, grounded=False):
    evidence = [{"ref_kind": "book_element", "book_number": book_number, "ref_id": ref,
                 "note": "The working record proposes a public reading."}]
    if grounded:
        evidence.append({"ref_kind": "node", "ref_id": "eng_ledger", "note": "The shared ledger."})
    return {"schema_version": schema_version, "coverage_note": "Review the Book's concrete consequences.",
            "possibilities": [{"title": "A new use of reading", "possibility": "An heir could refuse to read aloud.",
                               "significance": "Access becomes a responsibility rather than merely a right.",
                               "questions": [] if questions is None else questions, "evidence": evidence,
                               "basis": "grounded" if grounded else "speculative",
                               "next_investigation": "Try a scene to test the cost of a public refusal."}]}


def complete(store, request, body):
    response = build_host_agent_response(HostAgentRequest(**request), json.dumps(body),
                                         runtime="development-review-test")
    return complete_architecture_discovery(store, response.model_dump())


def narrative_files(store):
    return {str(path.relative_to(store.directory)): path.read_bytes()
            for path in store.directory.rglob("*") if path.is_file()
            and "discoveries" not in path.parts and path.name != ".canvas.lock"}


def test_book_focus_supplies_development_without_question_binding(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store)
    packet = focus(request)
    assert request["settings"]["discovery_schema_version"] == 2
    assert packet["book_number"] == 2 and packet["authority"] == "working_noncanonical"
    assert packet["realization"] == "not_realized_prose"
    assert packet["book_request_sha256"]
    assert len(packet["elements"]) <= sum(COLLECTION_LIMITS.values())
    resolution = next(row for row in packet["elements"] if row["id"] == "res-heirs")
    assert resolution["question_refs"] == []
    assert resolution["content_sha256"] and len(resolution["text"]) <= TEXT_LIMIT
    assert packet["limits"]["omitted_by_collection"]["local_resolution"] == 0


def test_questionless_opportunity_is_recorded_but_not_transferable(tmp_path):
    store = seeded(tmp_path)
    before = narrative_files(store)
    request = prepare(store)
    result = complete(store, request, answer())
    row = result["discoveries"][0]
    item = row["possibilities"][0]
    assert item["questions"] == []
    assert item["status"]["state"] == "advisory_development"
    assert item["status"]["transferable"] is False
    assert item["evidence"][0]["development_evidence"]["id"] == "res-heirs"
    assert item["evidence"][0]["development_source_status"] == "current"
    assert narrative_files(store) == before
    with pytest.raises(ValueError, match="Advisory Book opportunity"):
        discovery_origin(store, {"request_sha256": row["request_sha256"], "possibility_id": item["id"]}, [])


@pytest.mark.parametrize("body,match", [
    (answer(ref="never-present"), "is not in this request"),
    (answer(book_number=3), "is not in this request"),
    (answer(questions=["q-invented"]), "not a continuing open question"),
    (answer(schema_version=1), "schema_version"),
])
def test_invalid_context_and_wrong_version_are_refused(tmp_path, body, match):
    store = seeded(tmp_path)
    request = prepare(store)
    with pytest.raises(ValueError, match=match):
        complete(store, request, body)


def test_a_possibility_needs_a_focused_book_reference(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store)
    body = answer()
    body["possibilities"][0]["evidence"] = [
        {"ref_kind": "node", "ref_id": "eng_ledger", "note": "The ledger."}]
    body["possibilities"][0]["basis"] = "grounded"
    with pytest.raises(ValueError, match="must cite a supplied Book-development element"):
        complete(store, request, body)


def test_book_only_evidence_does_not_establish_a_recorded_mechanism(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store)
    body = answer()
    body["possibilities"][0]["basis"] = "grounded"
    with pytest.raises(ValueError, match="cites no recorded mechanism"):
        complete(store, request, body)


def test_empty_development_review_is_legitimate(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store)
    body = {"schema_version": 2, "coverage_note": "Read the Book.", "possibilities": [],
            "no_possibility_reason": "No opportunity is worth interrupting this work."}
    assert complete(store, request, body)["discoveries"][0]["possibilities"] == []


def test_missing_or_invalid_book_refuses_preparation(tmp_path):
    store = seeded(tmp_path)
    for number in (True, "2", 0, 61):
        with pytest.raises(ValueError, match="integer from 1 to 60"):
            prepare(store, number)
    with pytest.raises(ValueError, match="no working record"):
        prepare(store, 3)
    assert project_architecture_discoveries(store)["status"] == "not_started"


def test_missing_book_marks_pending_response_stale(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store)
    path = store.directory / "architecture" / "books" / "2" / "current.json"
    path.unlink()
    with pytest.raises(BeginnerConcurrencyError, match="focused Book changed"):
        complete(store, request, answer())
    folder = store.directory / "architecture" / "discoveries" / "requests" / request["request_sha256"]
    assert (folder / "stale_response.json").exists()
    assert not (folder / "result.json").exists()


def test_completed_book_opportunity_stays_readable_after_source_disappears(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store)
    complete(store, request, answer(grounded=True))
    path = store.directory / "architecture" / "books" / "2" / "current.json"
    path.unlink()
    row = project_architecture_discoveries(store)["discoveries"][0]
    assert row["development_current"] is False
    item = row["possibilities"][0]
    assert item["status"]["state"] == "development_changed"
    assert item["evidence"][0]["development_evidence"]["id"] == "res-heirs"


def test_legacy_no_book_request_preserves_its_instruction_and_contract(tmp_path):
    store = seeded(tmp_path)
    request = prepare(store, None)
    assert request["system"] == _SYSTEM
    assert request["settings"]["discovery_schema_version"] == 1
    assert "development_focus" not in json.loads(request["user"])["discovery_packet"]
    with pytest.raises(ValueError):
        DiscoveryAnswer.model_validate(answer(schema_version=1))
    assert DevelopmentDiscoveryAnswer.model_validate(answer()).possibilities[0].questions == []
