"""Predecessor Books inherited by a later Book's develop request (2026-11-28, Series-scale inheritance increment).

A develop request may name predecessor Books. Their accepted working records enter the packet as noncanonical working record,
not realized prose, and a later element cites one of their elements with a `prior_book_element` reference. A completion whose
predecessor has changed since the request was prepared is refused and its response kept as stale evidence.
"""
import json

import pytest

from auteur.beginner.studio_store import CanvasStore  # noqa: F401
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series import working_book_architecture as wba
from auteur.series.working_book_architecture import book_complete, book_prepare

from test_series_working_book_architecture import book_artifact, make_store

BOOK_ONE_SOURCE = "Book one opens the market year on a round of islands and registers the first absence."


def book_one_artifact() -> dict:
    artifact = book_artifact(1)
    artifact["function"]["refs"] = [{"kind": "series_node", "id": "str_long_return"},
                                    {"kind": "source_item", "id": "book-1-source"}]
    return artifact


def develop_book_one(store) -> None:
    store.apply(
        "create-item", expected_revision=store.load().revision, command_id="book-one-source",
        # A declared construction placeholder: a Book source that is not author material leaves the Series architecture current.
        payload={"item": {"id": "book-1-source", "kind": "note", "title": "Book 1 source", "group": "book-1",
                          "content": BOOK_ONE_SOURCE, "source_authority": "operator_placeholder"},
                 "position": {"x": 60, "y": 200}},
    )
    status = book_prepare(store, 1)
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(book_one_artifact()),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 1, response)


def test_a_predecessor_record_enters_the_packet_as_noncanonical_working_record(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    status = book_prepare(store, 2, prior=(1,))
    prior = json.loads(status["request"]["user"])["prior_books"]
    (row,) = prior
    assert row["book_number"] == 1
    assert row["authority"] == "accepted_noncanonical_working_record"
    assert row["realization"] == "not_realized_prose"
    assert "book-1#fn-question" in [element["ref"] for element in row["elements"]]
    assert status["request"]["settings"]["prior_books"] == {"1": row["content_sha256"]}


def test_a_later_book_cites_a_predecessor_element_only_by_a_listed_reference(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    status = book_prepare(store, 2, prior=(1,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "prior_book_element", "id": "book-1#fn-question"})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text(encoding="utf-8"))
    assert set(record["prior_books"]) == {"1"}


def test_an_unlisted_predecessor_element_is_refused(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    status = book_prepare(store, 2, prior=(1,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "prior_book_element", "id": "book-1#no-such-element"})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(ValueError, match="prior_book_element reference"):
        book_complete(store, 2, response)


def test_a_predecessor_without_an_accepted_record_cannot_be_inherited(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="has no accepted working record to inherit"):
        book_prepare(store, 2, prior=(1,))


def test_a_predecessor_that_changes_after_the_request_refuses_its_completion(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    status = book_prepare(store, 2, prior=(1,))
    record_path = store.directory / "architecture" / "books" / "1" / "current.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["content_sha256"] = "f" * 64
    record_path.write_text(json.dumps(record), encoding="utf-8")
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(book_artifact(2)),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(Exception, match="predecessor Book 1 changed"):
        book_complete(store, 2, response)
    assert (store.directory / "architecture" / "books" / "2" / "requests" / status["request"]["request_sha256"]
            / "stale_response.json").exists()


def test_a_revision_may_newly_engage_a_predecessor_record(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    status = book_prepare(store, 2)
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(book_artifact(2)),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    revision = book_prepare(store, 2, instruction="Build on the first Book's observances.", targets=("inh-ledger",),
                            prior=(1,))
    packet = json.loads(revision["request"]["user"])
    assert [row["book_number"] for row in packet["prior_books"]] == [1]
    assert revision["request"]["settings"]["prior_books"] == {"1": packet["prior_books"][0]["content_sha256"]}


def test_a_revision_cannot_inherit_from_its_own_book(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="cannot inherit from itself"):
        book_prepare(store, 2, instruction="Tighten the reading rights.", targets=("inh-ledger",), prior=(2,))


def test_a_book_cannot_inherit_from_itself(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="cannot inherit from itself"):
        book_prepare(store, 2, prior=(2,))


def test_at_most_four_predecessors_may_be_inherited(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="at most four predecessor Books"):
        book_prepare(store, 12, prior=(1, 2, 3, 4, 5))


def test_the_develop_instruction_states_how_predecessor_records_may_be_cited():
    assert "prior_book_element" in wba._BOOK_SYSTEM
    assert "not realized prose" in wba._BOOK_SYSTEM.lower() or "not_realized_prose" in wba._BOOK_SYSTEM


def test_a_predecessor_that_changes_between_completion_and_apply_refuses_the_application(tmp_path):
    from auteur.series.working_book_architecture import book_apply_review
    from auteur.beginner.persistence import BeginnerConcurrencyError

    store = make_store(tmp_path)
    develop_book_one(store)
    status = book_prepare(store, 2)
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(book_artifact(2)),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    revision = book_prepare(store, 2, instruction="Build on the first Book's observances.", targets=("inh-ledger",),
                            prior=(1,))
    revised = book_artifact(2)
    revised["inherited"][0] = {"id": "inh-ledger", "attribution": "agent_proposed", "epistemic_status": "asserted",
                               "text": "The ledger keeps every withdrawal open to dispute.",
                               "refs": [{"kind": "prior_book_element", "id": "book-1#fn-question"}]}
    completed = build_host_agent_response(HostAgentRequest(**revision["request"]), json.dumps(revised),
                                          runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, completed)
    record_path = store.directory / "architecture" / "books" / "1" / "current.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["content_sha256"] = "e" * 64
    record_path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(BeginnerConcurrencyError, match="predecessor Book 1 changed after this review was prepared"):
        book_apply_review(store, 2, revision["request"]["request_sha256"])


def test_a_develop_request_labels_a_placeholder_source_and_its_claim_is_never_author_source(tmp_path):
    from auteur.series.working_book_architecture import book_resume
    from test_placeholder_provenance import add_placeholder

    store = make_store(tmp_path)
    add_placeholder(store, 3)
    status = book_prepare(store, 3)
    (source,) = json.loads(status["request"]["user"])["author_source"]["book_source"]
    assert source["authority"] == "operator_construction_placeholder"
    artifact = book_artifact(3)
    artifact["function"]["refs"] = [{"kind": "series_node", "id": "str_long_return"}]
    artifact["inherited"][0]["refs"] = [{"kind": "source_item", "id": "book-3-placeholder"}]
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 3, response)
    item = book_resume(store, 3)["inherited_provenance"]["items"][0]
    assert item["source_basis"] == "operator_construction_placeholder"
    assert item["author_grounded"] is False


def test_accepted_book_reports_changed_inheritance_without_rewriting_its_record(tmp_path):
    from test_series_working_book_architecture import respond

    store = make_store(tmp_path)
    develop_book_one(store)
    pending = book_prepare(store, 2, prior=(1,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "prior_book_element", "id": "book-1#fn-question"})
    ready = book_complete(store, 2, respond(pending, artifact))
    assert ready["inheritance_currentness"]["status"] == "current"
    path = store.directory / "architecture" / "books" / "2" / "current.json"
    saved = path.read_bytes()

    # Model an unavailable predecessor; the historical receiving Book remains inspectable.
    (store.directory / "architecture" / "books" / "1" / "current.json").unlink()
    projected = wba.book_project(store, 2)
    resumed = wba.book_resume(store, 2)
    assert projected["status"] == "ready"
    assert resumed["freshness"] == "ready"
    assert projected["inheritance_currentness"] == resumed["inheritance_currentness"]
    assert projected["inheritance_currentness"]["status"] == "needs_reconsideration"
    assert projected["inheritance_currentness"]["changed_predecessors"] == [1]
    assert path.read_bytes() == saved


def test_realization_packet_preserves_direct_placeholder_provenance(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    (row,) = wba.realization_book_elements(store, ("book-1#fn-question",))
    assert row["authority"] == "accepted_noncanonical_working_record"
    assert row["realization"] == "not_realized_prose"
    assert row["ref"] == "book_element:book-1#fn-question"
    assert any(ref["kind"] == "source_item"
               and ref["recorded_source_authority"] == "operator_construction_placeholder"
               for ref in row["direct_refs"])
    with pytest.raises(ValueError, match="no accepted working Book element"):
        wba.realization_book_elements(store, ("book-1#not-present",))


def test_selected_book_element_carries_historical_predecessor_pin(tmp_path):
    from test_series_working_book_architecture import respond

    store = make_store(tmp_path)
    develop_book_one(store)
    pending = book_prepare(store, 2, prior=(1,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "prior_book_element", "id": "book-1#fn-question"})
    book_complete(store, 2, respond(pending, artifact))
    original_pin = pending["request"]["settings"]["prior_books"]["1"]
    (row,) = wba.realization_book_elements(store, ("book-2#inh-ledger",))
    predecessor = next(ref for ref in row["direct_refs"] if ref["kind"] == "prior_book_element")
    assert predecessor["recorded_predecessor_content_sha256"] == original_pin
    assert row["authority"] == "accepted_noncanonical_working_record"
