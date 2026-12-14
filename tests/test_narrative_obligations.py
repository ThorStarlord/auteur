from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from auteur.narrative_obligations import review_setup_payoffs


def plan(*, link="payoff", status="resolved", book=3, payoff_setup="promise"):
    return {
        "book_plans": [{"book_number": n} for n in (1, 2, 3, 4)],
        "narrative_setups": [{
            "id": "promise", "book_introduced": 2,
            "expected_payoff_by_book": 3, "status": status, "payoff_id": link,
        }],
        "narrative_payoffs": [{"id": "payoff", "setup_id": payoff_setup, "book": book}],
    }


def codes(result):
    return {code for code, _ in result.problems}


def test_declared_plan_fixture_preserves_open_and_linked_obligations():
    path = Path(__file__).parent / "fixtures/studio_series_context/series_identity.yaml"
    original = yaml.safe_load(path.read_text(encoding="utf-8"))
    before = deepcopy(original)
    linked, open_ = review_setup_payoffs(original)
    assert linked.setup_id == "setup_execution_ledger"
    assert linked.linked_payoff_book == 3
    assert linked.eligible_payoff_ids == ("payoff_ledger_read_aloud",)
    assert not linked.problems
    assert open_.setup_id == "setup_mercy_oath"
    assert open_.status == "unresolved"
    assert open_.candidate_books == (2, 3)
    assert open_.payoff_id is None and not open_.eligible_payoff_ids
    assert original == before


@pytest.mark.parametrize("book,expected", [
    (1, {"SETUP_PAYOFF_BEFORE_SETUP"}),
    (2, set()),  # Same Book is eligible, not proof of scene order.
    (4, {"SETUP_PAYOFF_AFTER_DEADLINE"}),
    (5, {"SETUP_PAYOFF_OUTSIDE_PLAN", "SETUP_PAYOFF_AFTER_DEADLINE"}),
])
def test_placement_preserves_actual_book_coordinates(book, expected):
    result, = review_setup_payoffs(plan(book=book))
    assert codes(result) == expected
    assert result.candidate_books == (2, 3)
    assert result.linked_payoff_book == book
    assert result.eligible_payoff_ids == (("payoff",) if book in (2, 3) else ())
    assert result.evidence()["standing"] == "declared_plan_only"


def test_missing_wrong_and_ambiguous_links_are_not_equivalent():
    missing, = review_setup_payoffs(plan(link="absent"))
    assert codes(missing) == {"SETUP_PAYOFF_LINK_MISSING"}
    assert missing.eligible_payoff_ids == ("payoff",)
    wrong, = review_setup_payoffs(plan(payoff_setup="other"))
    assert codes(wrong) == {"SETUP_PAYOFF_WRONG_SETUP"}
    assert not wrong.eligible_payoff_ids and wrong.linked_payoff_book is None
    duplicate = plan()
    duplicate["narrative_payoffs"].append({"id": "payoff", "setup_id": "other", "book": 2})
    ambiguous, = review_setup_payoffs(duplicate)
    assert codes(ambiguous) == {"SETUP_PAYOFF_LINK_AMBIGUOUS"}
    assert not ambiguous.eligible_payoff_ids


def test_duplicate_setup_withholds_reverse_link_and_open_link_stays_advisory():
    data = plan(link=None, status="unresolved")
    open_, = review_setup_payoffs(data)
    assert not open_.problems and open_.payoff_id is None
    assert open_.eligible_payoff_ids == ("payoff",)
    data["narrative_setups"].append(dict(data["narrative_setups"][0]))
    for result in review_setup_payoffs(data):
        assert codes(result) == {"SETUP_ID_AMBIGUOUS"}
        assert not result.eligible_payoff_ids


def test_attribute_records_match_mappings_and_actual_plan_horizon():
    data = plan()
    data["book_plans"] = [{"book_number": 1}, {"book_number": 3}]
    attributes = SimpleNamespace(**{
        key: [SimpleNamespace(**row) for row in records]
        for key, records in data.items()
    })
    expected, = review_setup_payoffs(data)
    actual, = review_setup_payoffs(attributes)
    assert expected == actual
    assert actual.candidate_books == (3,)
    assert actual.planned_through_book == 3


def test_abandonment_and_resolved_without_link_are_distinct():
    abandoned, = review_setup_payoffs(plan(link="absent", status="abandoned"))
    assert not abandoned.problems and not abandoned.eligible_payoff_ids
    resolved, = review_setup_payoffs(plan(link=None))
    assert codes(resolved) == {"SETUP_RESOLVED_NO_PAYOFF_ID"}
    assert resolved.eligible_payoff_ids == ("payoff",)


def test_both_consumers_expose_same_declared_link_problem():
    from auteur.reasoning.setup_payoff import run_setup_payoff
    from auteur.series.continuity_validators import SetupPayoffValidator
    from auteur.series.models import SeriesIdentity

    path = Path(__file__).parent / "fixtures/studio_series_context/series_identity.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["narrative_setups"][0]["payoff_id"] = "missing-ledger"
    before = deepcopy(data)
    typed = SeriesIdentity.model_validate(data)
    typed_before = typed.model_dump(mode="json")
    diagnostics = SetupPayoffValidator().validate(typed)
    findings = run_setup_payoff(series=data)
    diag = next(d for d in diagnostics if d.id == "SETUP_PAYOFF_LINK_MISSING")
    finding = next(f for f in findings if f["rule"] == "setup_payoff.setup_payoff_link_missing")
    assert diag.severity == "WARNING"
    assert "payoff_ledger_read_aloud" in diag.explanation
    assert finding["evidence"]["eligible_payoff_ids"] == ["payoff_ledger_read_aloud"]
    assert finding["evidence"]["candidate_books"] == [1, 2, 3]
    assert data == before and typed.model_dump(mode="json") == typed_before


def test_validator_legacy_compile_gate_is_not_strengthened():
    from auteur.reasoning.setup_payoff import run_setup_payoff
    from auteur.series.continuity_validators import SetupPayoffValidator
    from auteur.series.models import SeriesIdentity

    path = Path(__file__).parent / "fixtures/studio_series_context/series_identity.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert SetupPayoffValidator().validate(SeriesIdentity.model_validate(data)) == []
    assert [f["rule"] for f in run_setup_payoff(series=data)] == ["setup_payoff.unresolved"]
    data["narrative_setups"][0]["payoff_id"] = None
    diagnostics = SetupPayoffValidator().validate(SeriesIdentity.model_validate(data))
    assert [(d.id, d.severity) for d in diagnostics] == [("SETUP_RESOLVED_NO_PAYOFF_ID", "ERROR")]


def test_reasoning_scope_uses_book_coordinate_not_count():
    from auteur.reasoning.setup_payoff import run_setup_payoff

    data = plan(link=None, status="unresolved")
    data["book_plans"] = [{"book_number": 1}, {"book_number": 3}]
    finding, = run_setup_payoff(series=data)
    assert finding["evidence"]["available_books"] == 2
    assert finding["evidence"]["planned_through_book"] == 3
    assert finding["evidence"]["candidate_books"] == [3]
