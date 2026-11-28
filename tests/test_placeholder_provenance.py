"""Honest provenance for construction placeholders (2026-11-28, Series-scale inheritance increment).

An operator-supplied construction placeholder is a working note that declares `source_authority: operator_placeholder`. It may
stand in for a Book's source only as itself: the packet labels it as a construction placeholder, a claim grounded only in it is
never reported as author source, and adding it does not stale the Series architecture.
"""
import json

import pytest

from auteur.beginner.studio_architecture import _candidate, _current_candidate_freshness
from auteur.beginner.studio_store import CanvasItem
from auteur.series import working_book_architecture as wba
from auteur.series.working_book_architecture import book_prepare

from test_series_working_book_architecture import book_artifact, make_store

PLACEHOLDER = "Construction placeholder for Book 3: the voyage beyond known routes. Not author material."


def add_placeholder(store, number: int = 3) -> None:
    store.apply(
        "create-item", expected_revision=store.load().revision, command_id=f"placeholder-{number}",
        payload={"item": {"id": f"book-{number}-placeholder", "kind": "note", "title": f"Book {number} placeholder",
                          "group": f"book-{number}", "content": PLACEHOLDER, "source_authority": "operator_placeholder"},
                 "position": {"x": 80, "y": 260}},
    )


def test_an_item_without_a_source_authority_serializes_exactly_as_before():
    item = CanvasItem(id="book-2-source", kind="note", title="Book 2 source", group="book-2", content="Author text.")
    assert "source_authority" not in item.model_dump(mode="json")


def test_a_placeholder_declares_its_source_authority_in_the_canvas():
    item = CanvasItem(id="book-3-placeholder", kind="note", title="Book 3", group="book-3", content=PLACEHOLDER,
                      source_authority="operator_placeholder")
    assert item.model_dump(mode="json")["source_authority"] == "operator_placeholder"


def test_a_placeholder_is_presented_as_a_construction_placeholder_and_never_as_author_direction(tmp_path):
    store = make_store(tmp_path)
    add_placeholder(store)
    status = book_prepare(store, 3)
    (source,) = json.loads(status["request"]["user"])["author_source"]["book_source"]
    assert source["id"] == "book-3-placeholder"
    assert source["source_authority"] == "operator_placeholder"
    assert json.loads(status["request"]["user"])["author_source"]["creative_intentions"] == []


def test_a_claim_grounded_only_in_a_placeholder_is_not_author_source():
    artifact = wba.WorkingBookArchitecture.model_validate_json(json.dumps(book_artifact(3)))
    artifact.inherited[0].refs = [wba.Ref(kind="source_item", id="book-3-placeholder")]
    provenance = wba._inherited_provenance(artifact, {"nodes": []}, {"book-3-placeholder"},
                                           placeholder_ids=frozenset({"book-3-placeholder"}))
    item = provenance["items"][0]
    assert item["source_basis"] == "operator_construction_placeholder"
    assert item["author_grounded"] is False
    assert item["placeholder_cited"] is True


def test_a_claim_grounded_in_author_source_is_still_author_source():
    artifact = wba.WorkingBookArchitecture.model_validate_json(json.dumps(book_artifact(2)))
    artifact.inherited[0].refs = [wba.Ref(kind="source_item", id="book-2-source")]
    provenance = wba._inherited_provenance(artifact, {"nodes": []}, {"book-2-source"},
                                           placeholder_ids=frozenset({"book-3-placeholder"}))
    assert provenance["items"][0]["source_basis"] == "author_source"


def test_a_placeholder_recorded_as_an_intention_is_still_not_an_author_directed_intention(tmp_path):
    from auteur.beginner.studio_architecture import _creative_intentions

    store = make_store(tmp_path)
    store.apply(
        "create-item", expected_revision=store.load().revision, command_id="placeholder-intention",
        payload={"item": {"id": "book-4-placeholder", "kind": "note", "title": "Book 4", "group": "book-4",
                          "content": PLACEHOLDER, "intention_status": "provisional",
                          "source_authority": "operator_placeholder"},
                 "position": {"x": 90, "y": 280}},
    )
    assert [row["id"] for row in _creative_intentions(store)] == []


def test_adding_a_placeholder_does_not_stale_the_series_architecture(tmp_path):
    store = make_store(tmp_path)
    before = _candidate(store)
    add_placeholder(store)
    after = _candidate(store)
    assert _current_candidate_freshness(store, before) == "ready"
    assert after["request_sha256"] == before["request_sha256"]


def test_the_mentor_never_discloses_a_construction_placeholder_as_author_working_material(tmp_path):
    from auteur.beginner.studio_mentor import _context

    store = make_store(tmp_path)
    add_placeholder(store)
    context = _context(store, "book-2-source", "working")["context"]
    assert "book-3-placeholder" not in [row["id"] for row in context["working_ideas"]]
    assert all(entry["id"] != "book-3-placeholder" for entry in context["creative_intentions"])
    with pytest.raises(ValueError, match="construction placeholder"):
        _context(store, "book-3-placeholder", "working")
