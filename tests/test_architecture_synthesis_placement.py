"""Prospective Book placement and culmination provenance in the long-horizon synthesis (2026-11-28), on the Spring Ledger study.

A proposed stage states where it falls in the Series: a Book number, a range, a relative position after an earlier stage, or open.
The author declares the Series horizon when one exists, and every placement must fall inside it. A placement is a creative judgement:
it creates no Book, and it never turns a proposal into recorded content. A named culmination records its origin only when the author
gives one; the owner never infers origin from the way the culmination was entered.
"""
import json
import sys
from pathlib import Path

import pytest

from auteur.beginner.studio_architecture_synthesis import (
    SynthesisAnswer, complete_architecture_synthesis, prepare_architecture_synthesis, project_architecture_synthesis,
)
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.working_book_architecture import book_numbers

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tests"))
from test_architecture_consequence import pristine, project, store_for  # noqa: E402,F401

COMPACT_QUESTION = "q-compact-settlement"
QUESTION = "How might the compact's settlement develop across the next Books without becoming repetitive?"


def replay(request: dict, payload: dict) -> dict:
    return build_host_agent_response(HostAgentRequest(**request), json.dumps(payload), runtime="placement-test").model_dump()


def prepared(store, **overrides):
    arguments = {"question": QUESTION, "developments": [{"kind": "question", "ref": COMPACT_QUESTION}]}
    arguments.update(overrides)
    return prepare_architecture_synthesis(store, **arguments)


def complete(store, request, answer):
    return complete_architecture_synthesis(store, replay(request, answer))


def answer_with(user: dict, *, second_placement=None, first_extra=None, culmination=None) -> dict:
    cited = user["developments"][0]["evidence"]
    quote = next(item["text"] for item in user["evidence"] if item["id"] == cited)[:40]
    first = {"book": 24, "horizon": "existing_book", "development": "The compact's grain-labour duty is first met by a named household.",
             "becomes_available": "The labour duty is recorded as owed to the rebuild.",
             "changes": "It makes the settlement a question of who carries the duty.",
             "basis": "recorded", "evidence": [cited], "quote": quote}
    second = {"book": None, "horizon": "proposed_book",
              "development": "A later Book tests whether the settlement holds under a poor harvest.",
              "becomes_available": "The settlement has been carried by a household for a full season.",
              "changes": "It turns the settlement from a promise into a practice the reader can judge.",
              "basis": "proposed", "evidence": [cited], "quote": quote,
              "placement": second_placement if second_placement is not None else {"kind": "open"}}
    if first_extra:
        first.update(first_extra)
    return {
        "schema_version": 2,
        "trajectory": [first, second],
        "relations": [],
        "culmination": culmination,
        "alternative_paths": [{"ordering": "If the settlement comes after the harvest test, the duty reads as a remedy.",
                               "effect": "The reader meets the failure before the remedy.", "viability": "viable", "evidence": []}],
        "opportunities": [],
        "reader_experience": "The reader feels the settlement as a debt that has to be paid in person.",
        "open_decisions": ["Who carries the duty when the household cannot."],
        "uncertainty": [],
        "criticism_assessments": [],
        "changes_from_prior": [],
    }


# --- Prospective placement inside a declared horizon ----------------------------------------------------------------------

def test_a_proposed_stage_may_state_a_book_placement_inside_the_declared_horizon(project):
    store = store_for(project)
    request = prepared(store, horizon_books=25)["request"]
    result = complete(store, request, answer_with(json.loads(request["user"]), second_placement={"kind": "book", "book": 4}))
    assert result["result"]["trajectory"][1]["placement"] == {"kind": "book", "book": 4}
    assert result["inputs"]["horizon_books"] == 25


def test_a_placement_beyond_the_declared_horizon_is_refused_by_number(project):
    store = store_for(project)
    request = prepared(store, horizon_books=25)["request"]
    with pytest.raises(ValueError, match="s2 places Book 26 beyond the declared horizon of 25 Books"):
        complete(store, request, answer_with(json.loads(request["user"]), second_placement={"kind": "book", "book": 26}))


def test_a_range_runs_forward_and_stays_inside_the_declared_horizon(project):
    store = store_for(project)
    request = prepared(store, horizon_books=25)["request"]
    user = json.loads(request["user"])
    with pytest.raises(ValueError, match="s2's range runs backward from 6 to 4"):
        complete(store, request, answer_with(user, second_placement={"kind": "range", "first": 6, "last": 4}))
    with pytest.raises(ValueError, match="s2's range 24 to 26 reaches beyond the declared horizon of 25 Books"):
        complete(store, request, answer_with(user, second_placement={"kind": "range", "first": 24, "last": 26}))
    result = complete(store, request, answer_with(user, second_placement={"kind": "range", "first": 4, "last": 6}))
    assert result["result"]["trajectory"][1]["placement"] == {"kind": "range", "first": 4, "last": 6}


def test_a_relative_placement_names_an_earlier_stage_and_no_book_number(project):
    store = store_for(project)
    request = prepared(store)["request"]
    user = json.loads(request["user"])
    with pytest.raises(ValueError, match="s2 is placed after s2, which is not an earlier stage"):
        complete(store, request, answer_with(user, second_placement={"kind": "after", "stage": "s2"}))
    with pytest.raises(ValueError, match="s2 is placed after s9, which is not a stage of this synthesis"):
        complete(store, request, answer_with(user, second_placement={"kind": "after", "stage": "s9"}))
    result = complete(store, request, answer_with(user, second_placement={"kind": "after", "stage": "s1"}))
    assert result["result"]["trajectory"][1]["placement"] == {"kind": "after", "stage": "s1"}


def test_an_open_placement_is_accepted_and_a_proposed_stage_must_state_one(project):
    store = store_for(project)
    request = prepared(store)["request"]
    user = json.loads(request["user"])
    missing = answer_with(user)
    del missing["trajectory"][1]["placement"]
    with pytest.raises(ValueError, match="s2 is proposed and states no placement; state a Book, a range, a relative position, or open"):
        complete(store, request, missing)
    assert complete(store, request, answer_with(user))["result"]["trajectory"][1]["placement"] == {"kind": "open"}


def test_an_existing_book_stage_carries_its_book_and_no_prospective_placement(project):
    store = store_for(project)
    request = prepared(store)["request"]
    user = json.loads(request["user"])
    with pytest.raises(ValueError, match="s1 is an existing Book stage and carries no prospective placement"):
        complete(store, request, answer_with(user, first_extra={"placement": {"kind": "book", "book": 24}}))


def test_a_proposal_about_an_existing_book_is_still_a_proposal_and_creates_no_record(project):
    store = store_for(project)
    before = book_numbers(store)
    assert 25 in before, "the study has Book 25 on record, so the placement names an existing Book"
    request = prepared(store)["request"]
    user = json.loads(request["user"])
    result = complete(store, request, answer_with(user, second_placement={"kind": "book", "book": 25}))
    assert result["result"]["trajectory"][1]["horizon"] == "proposed_book"
    assert result["result"]["trajectory"][1]["book"] is None
    assert book_numbers(store) == before


def test_an_existing_book_stage_may_not_be_a_proposal_and_must_lie_inside_the_declared_horizon(project):
    store = store_for(project)
    request = prepared(store, horizon_books=12)["request"]
    user = json.loads(request["user"])
    proposed_existing = answer_with(user, second_placement={"kind": "open"})
    proposed_existing["trajectory"][0]["basis"] = "proposed"
    with pytest.raises(ValueError, match="s1 is proposed and names an existing Book"):
        complete(store, request, proposed_existing)
    # Book 24 is on record, but a 12-Book horizon does not hold it.
    with pytest.raises(ValueError, match="s1 names Book 24, beyond the declared horizon of 12 Books"):
        complete(store, request, answer_with(user, second_placement={"kind": "open"}))
    wide = prepared(store, horizon_books=25)["request"]
    assert complete(store, wide, answer_with(json.loads(wide["user"]), second_placement={"kind": "open"}))


def test_the_declared_horizon_is_between_one_and_sixty_books(project):
    store = store_for(project)
    for value in (0, 61):
        with pytest.raises(ValueError, match="a declared Series horizon is from 1 to 60 Books"):
            prepared(store, horizon_books=value)


def test_the_same_inputs_with_the_same_horizon_prepare_the_same_request(project):
    store = store_for(project)
    first = prepared(store, horizon_books=12)["request"]["request_sha256"]
    second = prepared(store, horizon_books=12)["request"]["request_sha256"]
    assert first == second
    assert prepared(store, horizon_books=6)["request"]["request_sha256"] != first


# --- Culmination provenance ----------------------------------------------------------------------------------------------

CULMINATION = "The household that refuses the rota is the one the finale must answer."


def culminating_answer(user: dict) -> dict:
    cited = user["developments"][0]["evidence"]
    quote = next(item["text"] for item in user["evidence"] if item["id"] == cited)[:40]
    return answer_with(user, culmination={
        "statement": "The finale answers the refusing household.", "necessary": [
            {"text": "The duty has been carried once in full.", "evidence": [cited], "quote": quote}],
        "enrichment": [], "standalone_value": "Books 24 and 25 keep their own reckoning of the duty."})


def test_a_culmination_origin_is_refused_without_a_culmination_and_when_unknown(project):
    store = store_for(project)
    with pytest.raises(ValueError, match="a culmination origin is recorded only with a named culmination"):
        prepared(store, culmination_origin="author")
    with pytest.raises(ValueError, match="a culmination origin is author, auteur_proposed or collaborative"):
        prepared(store, culmination=CULMINATION, culmination_origin="a_model")


def test_the_origin_of_a_named_culmination_is_recorded_as_given_and_never_inferred(project):
    store = store_for(project)
    request = prepared(store, culmination=CULMINATION, culmination_origin="auteur_proposed")["request"]
    complete(store, request, culminating_answer(json.loads(request["user"])))
    row = project_architecture_synthesis(store)
    assert row["culmination_provenance"] == {
        "origin": "auteur_proposed", "investigative_standing": "under_investigation",
        "authority": "not_adopted",
        "authority_note": "No narrative owner records an adoption of this culmination. A Series ending is adopted only in the "
                          "author's Series plan, which this owner does not write.",
    }


def test_a_culmination_without_a_recorded_origin_says_so_and_is_not_assigned_one(project):
    store = store_for(project)
    request = prepared(store, culmination=CULMINATION)["request"]
    complete(store, request, culminating_answer(json.loads(request["user"])))
    row = project_architecture_synthesis(store)
    assert row["culmination_provenance"]["origin"] == "not_recorded"


def test_origin_changes_the_request_but_not_the_configuration_of_the_same_culmination(project):
    store = store_for(project)
    authored = prepared(store, culmination=CULMINATION, culmination_origin="author")["request"]
    proposed = prepared(store, culmination=CULMINATION, culmination_origin="auteur_proposed")["request"]
    assert authored["request_sha256"] != proposed["request_sha256"]
    assert authored["settings"]["configuration_sha256"] == proposed["settings"]["configuration_sha256"]


def test_a_follow_up_that_changes_the_culmination_is_marked_changed_in_follow_up(project):
    store = store_for(project)
    first = prepared(store)["request"]
    complete(store, first, answer_with(json.loads(first["user"])))
    follow = prepared(store, culmination=CULMINATION, culmination_origin="author",
                      prior_request_sha256=first["request_sha256"])["request"]
    complete(store, follow, culminating_answer(json.loads(follow["user"])))
    row = project_architecture_synthesis(store)
    assert row["culmination_provenance"]["investigative_standing"] == "changed_in_follow_up"
    assert row["culmination_provenance"]["origin"] == "author"


# --- Instruction: the question kinds and the placement rules are stated to the agent ----------------------------------------

def test_the_instruction_separates_design_questions_in_world_questions_and_states_the_placement_rules(project):
    store = store_for(project)
    system = prepared(store)["request"]["system"].lower()
    assert "author's design question" in system
    assert "in-world question" in system
    assert "narrative mystery" in system
    assert "reader knowledge" in system
    assert "proposed future investigation" in system
    assert "\"kind\"" in system and "auteur_proposed" in system
    assert "prospective placement." in system
    assert "an existing_book stage is a record, never a proposal" in system


def test_the_answer_schema_keeps_the_placement_optional_so_earlier_answers_still_validate():
    assert SynthesisAnswer.model_validate(
        {"schema_version": 2, "trajectory": [
            {"book": 24, "horizon": "existing_book", "development": "d", "becomes_available": "b", "changes": "c",
             "basis": "recorded", "evidence": ["E1"], "quote": None},
            {"book": None, "horizon": "proposed_book", "development": "d", "becomes_available": "b", "changes": "c",
             "basis": "proposed", "evidence": []}],
         "alternative_paths": [{"ordering": "o", "effect": "e", "viability": "viable", "evidence": []}],
         "reader_experience": "r"}).trajectory[1].placement is None


def test_a_culmination_condition_may_state_a_placement_that_the_horizon_checks(project):
    store = store_for(project)
    request = prepared(store, horizon_books=25, culmination=CULMINATION)["request"]
    user = json.loads(request["user"])

    def with_condition(placement):
        answer = culminating_answer(user)
        answer["culmination"]["necessary"][0]["placement"] = placement
        return answer

    with pytest.raises(ValueError, match="necessary condition n1's range 24 to 26 reaches beyond the declared horizon of 25 Books"):
        complete(store, request, with_condition({"kind": "range", "first": 24, "last": 26}))
    with pytest.raises(ValueError, match="necessary condition n1 is placed after s9, which is not a stage of this synthesis"):
        complete(store, request, with_condition({"kind": "after", "stage": "s9"}))
    result = complete(store, request, with_condition({"kind": "range", "first": 24, "last": 25}))
    assert result["result"]["culmination"]["necessary"][0]["placement"] == {"kind": "range", "first": 24, "last": 25}


def test_the_instruction_gives_the_schema_version_its_contract_value_and_states_condition_placements(project):
    store = store_for(project)
    system = prepared(store)["request"]["system"]
    assert "schema_version (2)" in system
    assert "necessary or enrichment condition" in system
