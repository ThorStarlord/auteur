"""Develop instruction history and version 3 source-authority repair.

The version-1 develop instruction named no rule that the owner enforces on first-pass answers, so the four Books that were
developed each needed correction rounds. Version 2 states those rules, the reference kinds the packet carries, and the honest
classification of a construction placeholder. Versions 1 and 2 are kept, and new requests record instruction versions.
"""
from auteur.series import working_book_architecture as wba

from test_series_working_book_architecture import make_store

OWNER_RULES = (
    "open_author_decisions: attribution derived and epistemic_status unresolved",
    "every element listed under unresolved has epistemic_status unresolved",
    "a conditional element cites the assumption or author decision it depends on",
    "a typed edge target is a Book element or a Series node, never a series_question",
)
REFERENCE_KINDS = ("series_proposal", "creative_proposal", "prior_book_element")


def test_the_develop_instruction_states_each_owner_rule_a_first_pass_answer_was_refused_for():
    for rule in OWNER_RULES:
        assert rule in wba._BOOK_SYSTEM, rule


def test_the_develop_instruction_names_every_reference_kind_the_packet_carries():
    for kind in REFERENCE_KINDS:
        assert kind in wba._BOOK_SYSTEM, kind


def test_the_develop_instruction_says_a_placeholder_is_not_author_material():
    assert "source_authority is operator_placeholder" in wba._BOOK_SYSTEM
    assert "never author material" in wba._BOOK_SYSTEM


def test_version_one_is_kept_for_historical_requests_and_differs_from_version_two():
    assert "schema_version 1" in wba._BOOK_SYSTEM_V1
    assert wba._BOOK_SYSTEM_V1 != wba._BOOK_SYSTEM_V2
    assert wba._BOOK_SYSTEM_V2 != wba._BOOK_SYSTEM


def test_a_new_develop_request_records_its_instruction_version(tmp_path):
    store = make_store(tmp_path)
    status = wba.book_prepare(store, 2)
    assert status["request"]["settings"]["develop_instruction"] == 3
    assert status["request"]["system"] == wba._BOOK_SYSTEM


def test_the_v3_instruction_clarifies_inherited_authority_and_interpretation():
    assert "Inherited claims marked derived require a visible source_item" in wba._BOOK_SYSTEM
    assert "source_item marked operator_placeholder is not author material" in wba._BOOK_SYSTEM
    assert "Only a derived element may contain interpretation" in wba._BOOK_SYSTEM
    assert "open_author_decisions item is derived from its exact question binding" in wba._BOOK_SYSTEM
    assert "say in interpretation what this Book makes of it" not in wba._BOOK_SYSTEM
    assert "Inherited claims marked derived" not in wba._BOOK_SYSTEM_V2


def test_v2_text_matches_the_preserved_book_7_request():
    import json
    from pathlib import Path

    path = (Path(__file__).resolve().parents[1] / "docs" / "qualification-evidence"
            / "series-scale-inheritance-20261128" / "increment-2026-11-29"
            / "books-7-8" / "book7-request.json")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["settings"]["develop_instruction"] == 2
    assert saved["system"] == wba._BOOK_SYSTEM_V2


def test_new_revision_has_version_and_leaves_the_earlier_instruction_intact(tmp_path):
    from test_series_working_book_architecture import book_artifact, respond

    store = make_store(tmp_path)
    first = wba.book_prepare(store, 2)
    wba.book_complete(store, 2, respond(first, book_artifact(2)))
    revision = wba.book_prepare(store, 2, instruction="Develop the ledger.", targets=("inh-ledger",))
    assert revision["request"]["settings"]["revision_instruction"] == 2
    assert revision["request"]["system"] == wba._BOOK_REVISION_SYSTEM
    assert "Inherited claims marked derived" in revision["request"]["system"]
    assert "Inherited claims marked derived" not in wba._BOOK_REVISION_SYSTEM_V1
