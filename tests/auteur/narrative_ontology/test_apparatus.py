"""Applied acceptance probes against the real linked L0 pilot."""

from dataclasses import replace

import pytest

from .apparatus import Case, Pilot, build_index, report


@pytest.fixture(scope="module")
def pilot(tmp_path_factory):
    return Pilot(build_index(tmp_path_factory.mktemp("apparatus")))


@pytest.mark.parametrize(
    "changes,status",
    [
        ({}, "corrected"),
        ({"observer": "Mira"}, "different assessment"),
        ({"subject": "Mira"}, "different assessment"),
        ({"dimension": "teaching"}, "different assessment"),
        ({"after": 4}, "overshoot"),
        ({"after": 2}, "narrowed"),
        ({"after": 1}, "unchanged"),
        ({"prior": False}, "no prior estimate"),
        ({"prior": None}, "unresolved"),
        ({"current": False}, "stale estimate"),
        ({"comparable": False}, "incomparable"),
        ({"comparable": None}, "unresolved"),
        ({"reference": None}, "unresolved"),
        ({"before": 3}, "no initial shortfall"),
        ({"attributable": None}, "unresolved"),
        ({"interpreted": False}, "no discovery"),
    ],
)
def test_correction(pilot, changes, status):
    result = pilot.apply(Case(**changes))
    assert result["correction"] == status
    assert result["public_credit"] is None
    assert result["observed_audience_response"] is None


def test_discovery_survives_removed_estimate(pilot):
    r = pilot.apply(Case(prior=False))
    assert r["discovery"] is True and r["correction"] == "no prior estimate"
    assert r["accuracy"] is None
    r = pilot.apply(Case(after=4))
    assert r["shortfall_removed"] and r["accuracy"] is False
    r = pilot.apply(Case(observer="Mira"))
    assert r["discovery"] and r["shortfall_removed"] is None


@pytest.mark.parametrize(
    "goal,effect", [("private", "possible preservation"), ("public", "possible loss"), (None, "open")]
)
def test_disclosure(pilot, goal, effect):
    case = Case(private=True, credit_goal=goal)
    r = pilot.apply(case)
    assert r["reward"] == effect and r["academy_access"] is None
    assert r["public_credit"] is None
    assert pilot.apply(replace(case, other_path=True))["academy_access"] is True
    assert pilot.apply(replace(case, other_path=False))["academy_access"] is False
    if goal == "private":
        assert pilot.apply(replace(case, legible=None))["reward"] == "open"


def test_independent_engines(pilot):
    closed = Case(last_question=True, new_task=True, allocation_changes=True)
    r = pilot.apply(closed)
    assert r["engines"] == {
        "DiscoveryChain": "exhausted",
        "EverydayMastery": "available",
        "ResponsibilityChain": "available",
    }
    assert r["pressure"] == "possible"
    assert pilot.apply(replace(closed, last_question=False))["engines"]["DiscoveryChain"] == "open"
    assert pilot.apply(replace(closed, interpreted=None))["engines"]["DiscoveryChain"] == "unresolved"
    assert pilot.apply(replace(closed, allocation_changes=False))["pressure"] == "unsupported"


def test_book_priorities(pilot):
    case = Case(ends=("freedom", "burden"))
    result = pilot.apply(case)
    options = result["alternatives"]
    assert options["permanent duty"]["assessment"]["freedom"] == "conflict"
    assert options["return to garden"]["assessment"]["burden"] == "open"
    shared = options["shared teaching"]
    assert set(shared["missing"]) == {"transferable", "training_cost_covered", "mira_consents", "residual_duty_covered"}
    assert shared["assessment"]["burden"] == "unresolved"
    assert (
        pilot.apply(replace(case, mira_consents=False))["alternatives"]["shared teaching"]["feasibility"] == "blocked"
    )
    supported = replace(
        case, mira_consents=True, transferable=True, training_cost_covered=True, residual_duty_covered=True
    )
    assert pilot.apply(supported)["alternatives"]["shared teaching"]["feasibility"] == "supported"
    for end in case.ends:
        one = pilot.apply(replace(case, ends=(end,)))
        assert all(set(option["assessment"]) == {end} for option in one["alternatives"].values())


def test_unsettled_priorities_and_order(pilot):
    result = pilot.apply(Case())
    assert all(v["consequences"] and not v["assessment"] for v in result["alternatives"].values())
    assert "winner" not in result and "governing_engine" not in result
    assert pilot.apply(Case(prepared_first=False))["delivery"] == "review order"
    assert pilot.apply(Case(prepared_first=None))["delivery"] == "unresolved"


def test_report_reproducible_and_grounded(pilot):
    snapshot = report(pilot)
    assert report(pilot) == snapshot
    assert len(snapshot["cases"]) >= 10
    assert all(item["digest"] for item in snapshot["knowledge"].values())
    for key in (
        "Clue_MysteryProblem",
        "Fact_KnowledgeDelta",
        "KnowledgeDelta_Character",
        "Revelation_Beat",
        "Setup_Payoff",
        "Promise_Payoff",
        "Payoff_Setup",
        "EngineMode_Arc",
        "reward",
        "correction",
        "exposure",
        "exhaustion",
    ):
        assert "claim:" + key in snapshot["knowledge"]


@pytest.mark.parametrize(
    "voluntary,crowded,expected",
    [
        (True, False, ["claim:contrast"]),
        (False, True, ["claim:displacement"]),
        (True, True, ["claim:contrast", "claim:displacement"]),
        (None, None, []),
    ],
)
def test_tension_and_reward_can_coexist(pilot, voluntary, crowded, expected):
    case = Case(allocation_changes=True, voluntary=voluntary, crowded_out=crowded)
    r = pilot.apply(case)
    assert list(r["possible_effects"]) == expected
    for ref in expected:
        assert r["possible_effects"][ref] == pilot.entries[ref].record.conditions
    assert not pilot.apply(replace(case, allocation_changes=False))["possible_effects"]


def test_scope_and_transfer(pilot):
    r = pilot.apply(Case(last_question=True, allocation_changes=True))
    assert r["continuation"]["ResponsibilityChain"]
    assert "DiscoveryChain" not in r["continuation"]
    assert r["revision_checks"]["ShareTheMethod"] == pilot.entries["configuration:ShareTheMethod"].record.recheck
    assert r["revision_checks"]["ShiftToConsequences"]
    assert pilot.apply(Case(prior=False))["revision_checks"]["RemovePriorEstimate"]
    assert pilot.apply(Case(private=True))["revision_checks"]["RestrictDisclosure"]


def test_evidence_links(pilot):
    for key, subject, relation, target in (
        ("Clue_MysteryProblem", "Clue", "bears_on", "MysteryProblem"),
        ("Clue_Character", "Clue", "received_by", "Character"),
        ("Fact_KnowledgeDelta", "KnowledgeDelta", "updates_access_to", "Fact"),
        ("KnowledgeDelta_Character", "KnowledgeDelta", "updates_awareness_of", "Character"),
        ("Revelation_Beat", "Revelation", "presented_in", "Beat"),
        ("EngineMode_Arc", "EngineMode", "guides_progression_of", "Arc"),
        ("Promise_Payoff", "Promise", "enables", "Payoff"),
        ("Payoff_Setup", "Payoff", "resolves", "Setup"),
    ):
        c = pilot.entries["claim:" + key].record
        assert (c.subject, c.relation, c.object) == ("concept:" + subject, relation, "concept:" + target)
        roles = pilot.entries[c.via].record.roles
        assert roles[c.subject_binding] == c.subject and roles[c.object_binding] == c.object
