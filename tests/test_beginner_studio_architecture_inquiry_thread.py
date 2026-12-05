"""Creative deliberation continuity for read-only architecture inquiries.

Inquiries remain noncanonical and never write a working ArchitectureCandidate. These tests cover
explore differentiation (distinct titles/descriptions and declared divergence axes), stable alternative IDs,
same-baseline prior exchanges, history projection, lineage across a changed baseline, operation-specific
instructions and the host-agent CLI bridge.
"""
from __future__ import annotations

import json

import pytest

from auteur.beginner.studio_architecture import (
    complete_architecture, prepare_architecture, project_architecture,
)
from auteur.beginner.studio_architecture_inquiry import (
    complete_architecture_inquiry, prepare_architecture_inquiry,
    project_architecture_inquiry,
)

from test_beginner_studio_architecture_inquiry import intent, packet, seeded_store
from test_beginner_studio_architecture_review import valid_candidate, response


def _result(hypotheses, analysis="Analysis of the engine.", observations=None):
    return {
        "schema_version": 1,
        "analysis": analysis,
        "recorded_observations": observations or [],
        "hypotheses": hypotheses,
        "uncertainties": ["The candidate does not establish either effect."],
    }


def _hypothesis(title, axis, description="A distinct causal mechanism."):
    return {"title": title, "description": description, "divergence_axis": axis}


def _pair():
    return [
        _hypothesis("Restorative knowledge", "causal_engine",
                    "Discovery restores shared understanding for the district."),
        _hypothesis("Consolation without knowledge", "reader_emotion",
                    "The community keeps comfort instead of the record of the loss."),
    ]


def _supersede_baseline(store):
    canvas = store.load()
    vision = next(item for item in canvas.items if item.id == "story-vision").model_dump(mode="json")
    vision["content"] += " The author now wants the cost to fall on a community."
    store.apply("update-item", expected_revision=canvas.revision,
                command_id="supersede-vision", payload={"item": vision})
    replacement = prepare_architecture(store)
    changed = valid_candidate()
    changed["summary"] = "A different governing summary."
    complete_architecture(store, response(replacement, changed))


def test_explore_requires_at_least_two_alternatives(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    single = _result([_hypothesis("Only alternative", "structure")])
    with pytest.raises(ValueError, match="at least two"):
        complete_architecture_inquiry(store, packet(pending, single))
    assert project_architecture_inquiry(store)["status"] == "awaiting_host_agent"


def test_explore_rejects_relabelled_duplicate_alternatives(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    duplicate = _result([
        _hypothesis("Restorative knowledge", "causal_engine"),
        _hypothesis("  restorative KNOWLEDGE  ", "causal_engine", "The same mechanism with different words."),
    ])
    with pytest.raises(ValueError, match="distinct"):
        complete_architecture_inquiry(store, packet(pending, duplicate))
    assert project_architecture_inquiry(store)["status"] == "awaiting_host_agent"


def test_explore_accepts_same_axis_when_operating_rules_and_consequences_genuinely_differ(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    completed = complete_architecture_inquiry(store, packet(pending, _result([
        {"title": "Renewal-bound debt", "divergence_axis": "causal_engine",
         "description": "A memory is returned only if the same resident renews the survey each season."},
        {"title": "Fixed tithe per survey", "divergence_axis": "causal_engine",
         "description": "Every survey takes a fixed, non-recoverable share of memories from the whole district."},
    ])))
    assert completed["status"] == "ready"
    assert [h["divergence_axis"] for h in completed["result"]["hypotheses"]] == ["causal_engine", "causal_engine"]


def test_explore_rejects_identical_descriptions_even_under_distinct_titles(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    same_words = _result([
        {"title": "Restorative knowledge", "divergence_axis": "causal_engine",
         "description": "Discovery restores shared understanding for the whole district."},
        {"title": "Consolation without knowledge", "divergence_axis": "reader_emotion",
         "description": "  discovery restores  shared understanding for the whole DISTRICT. "},
    ])
    with pytest.raises(ValueError, match="distinct descriptions"):
        complete_architecture_inquiry(store, packet(pending, same_words))
    assert project_architecture_inquiry(store)["status"] == "awaiting_host_agent"


def test_explore_requires_each_alternative_to_declare_its_divergence_axis(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    undeclared = _result([
        {"title": "Restorative knowledge", "description": "Discovery restores shared understanding."},
        _hypothesis("Consolation without knowledge", "reader_emotion",
                    "The community keeps comfort instead of the record of the loss."),
    ])
    with pytest.raises(ValueError, match="divergence_axis"):
        complete_architecture_inquiry(store, packet(pending, undeclared))


def test_explain_still_completes_without_alternatives(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explain"))
    completed = complete_architecture_inquiry(store, packet(pending, _result([])))
    assert completed["status"] == "ready"
    assert completed["result"]["hypotheses"] == []


def test_completed_alternatives_receive_stable_server_ids_and_keep_their_axis(tmp_path):
    store = seeded_store(tmp_path)
    pending = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    completed = complete_architecture_inquiry(store, packet(pending, _result(_pair())))
    assert [h["id"] for h in completed["result"]["hypotheses"]] == ["h1", "h2"]
    assert completed["result"]["hypotheses"][1]["divergence_axis"] == "reader_emotion"


def test_next_request_carries_prior_exchange_for_the_same_baseline(tmp_path):
    store = seeded_store(tmp_path)
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    complete_architecture_inquiry(store, packet(first, _result(_pair())))
    follow = intent(store, operation="explore")
    follow["author_text"] = "Develop the second alternative against the wonder engine."
    second = prepare_architecture_inquiry(store, follow)
    user = json.loads(second["request"]["user"])
    prior = user["prior_exchanges"]
    assert len(prior) == 1
    assert prior[0]["author_question"] == "What other narratives could this engine support?"
    assert [h["id"] for h in prior[0]["hypotheses"]] == ["h1", "h2"]
    assert prior[0]["hypotheses"][1]["title"] == "Consolation without knowledge"
    assert user["author_question"] == follow["author_text"]


def test_prior_exchanges_do_not_leak_across_a_changed_baseline(tmp_path):
    store = seeded_store(tmp_path)
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    complete_architecture_inquiry(store, packet(first, _result(_pair())))
    _supersede_baseline(store)
    follow = prepare_architecture_inquiry(store, intent(store, operation="explain"))
    assert json.loads(follow["request"]["user"])["prior_exchanges"] == []


def test_superseded_exchanges_remain_lineage_not_current_history(tmp_path):
    store = seeded_store(tmp_path)
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    complete_architecture_inquiry(store, packet(first, _result(_pair())))
    _supersede_baseline(store)
    projection = project_architecture_inquiry(store)
    assert projection["history"] == []
    from auteur.beginner.studio_architecture_inquiry import superseded_history
    lineage = superseded_history(store, project_architecture(store)["candidate_request_sha256"])
    assert lineage[0]["hypotheses"][1]["id"] == "h2"
    assert lineage[0]["baseline_candidate_request_sha256"] != project_architecture(store)["candidate_request_sha256"]


def test_projection_lists_completed_exchanges_for_current_baseline_newest_first(tmp_path):
    store = seeded_store(tmp_path)
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    complete_architecture_inquiry(store, packet(first, _result(_pair())))
    second_intent = intent(store, operation="challenge")
    second_intent["author_text"] = "Where is this engine weakest?"
    second = prepare_architecture_inquiry(store, second_intent)
    complete_architecture_inquiry(store, packet(second, _result([])))
    history = project_architecture_inquiry(store)["history"]
    assert [entry["operation"] for entry in history] == ["challenge", "explore"]
    assert history[0]["author_question"] == "Where is this engine weakest?"
    assert history[1]["hypotheses"][0]["id"] == "h1"


def test_operation_specific_instructions_differentiate_creative_operations(tmp_path):
    store = seeded_store(tmp_path)
    explain = prepare_architecture_inquiry(store, intent(store, operation="explain"))["request"]
    explore = prepare_architecture_inquiry(store, intent(store, operation="explore"))["request"]
    challenge = prepare_architecture_inquiry(store, intent(store, operation="challenge"))["request"]
    assert explain["system"] != explore["system"] != challenge["system"]
    assert "distinct" in explore["system"].lower() and "alternative" in explore["system"].lower()
    assert "divergence_axis" in explore["system"]
    assert "weakest" in challenge["system"].lower()


def test_inquiry_cli_prepares_shows_and_completes_without_http(tmp_path, capsys):
    from auteur.beginner.studio_architecture_inquiry import main as inquiry_main

    seeded_store(tmp_path)
    question = tmp_path / "question.txt"
    question.write_text("What other narratives could this engine support?", encoding="utf-8")
    inquiry_main([
        "--project", str(tmp_path), "--canvas", "story-one", "prepare",
        "--op", "explore", "--anchor", "node:wonder-engine", "--text-file", str(question),
    ])
    prepared = json.loads(capsys.readouterr().out)
    assert prepared["status"] == "awaiting_host_agent"
    answer = tmp_path / "answer.json"
    answer.write_text(json.dumps(_result(_pair())), encoding="utf-8")
    inquiry_main(["--project", str(tmp_path), "--canvas", "story-one", "complete-file",
                  "--response-file", str(answer)])
    completed = json.loads(capsys.readouterr().out)
    assert completed["status"] == "ready"
    assert completed["result"]["hypotheses"][0]["id"] == "h1"
    inquiry_main(["--project", str(tmp_path), "--canvas", "story-one", "show"])
    assert json.loads(capsys.readouterr().out)["status"] == "ready"


def test_presentation_exploration_keeps_fixed_events_and_distinct_reader_access(tmp_path):
    store = seeded_store(tmp_path)
    before = project_architecture(store)
    explore = intent(store, operation="explore")
    explore["author_text"] = (
        "Keep the fictional events fixed. Compare ways of revealing the cost of discovery."
    )
    pending = prepare_architecture_inquiry(store, explore)
    request = pending["request"]
    assert "A presentation alternative may hold the same fictional events fixed" in request["system"]
    assert "Do not invent a new event, clue or decision" in request["system"]
    assert "A causal alternative changes a fictional event" in request["system"]
    assert "not observed responses" in request["system"]
    assert json.loads(request["user"])["author_question"] == explore["author_text"]
    completed = complete_architecture_inquiry(store, packet(pending, _result([
        _hypothesis("Cost before discovery", "reader_emotion",
                    "The same survey and loss occur. Reveal the loss first; "
                    "the discovery carries anticipated cost."),
        _hypothesis("Discovery before cost", "reader_emotion",
                    "The same survey and loss occur. Reveal the discovery first; "
                    "the later loss may reframe earlier wonder."),
    ])))
    assert completed["status"] == "ready"
    assert [h["id"] for h in completed["result"]["hypotheses"]] == ["h1", "h2"]
    assert all(h["divergence_axis"] == "reader_emotion"
               for h in completed["result"]["hypotheses"])
    assert project_architecture(store) == before


def test_comparison_and_reflective_challenge_use_the_existing_inquiry_thread(tmp_path):
    store = seeded_store(tmp_path)
    before = project_architecture(store)
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    complete_architecture_inquiry(store, packet(first, _result(_pair())))
    comparison = intent(store, operation="compare", anchors=[
        {"kind": "node", "id": "wonder-engine"},
        {"kind": "node", "id": "dread-engine"},
    ])
    comparison["author_text"] = "Compare the two alternatives for wonder and agency."
    pending = prepare_architecture_inquiry(store, comparison)
    request = pending["request"]
    assert "supplied prior_exchanges" in request["system"]
    assert "stronger for one purpose and weaker for another" in request["system"]
    assert "conditional preference" in request["system"]
    assert "without invoking it or revising the story" in request["system"]
    previous = json.loads(request["user"])["prior_exchanges"]
    assert [h["id"] for h in previous[-1]["hypotheses"]] == ["h1", "h2"]
    complete_architecture_inquiry(store, packet(pending, _result(
        [], analysis="The first may support wonder; the second may preserve a different agency. "
                     "Investigate reader access before changing either event."
    )))
    challenge = intent(store, operation="challenge")
    challenge["author_text"] = "Challenge the assumption that a different event is necessary."
    pending = prepare_architecture_inquiry(store, challenge)
    assert "Do not prescribe a plot change for a presentation problem" in pending["request"]["system"]
    assert "keep it advisory" in pending["request"]["system"]
    assert len(json.loads(pending["request"]["user"])["prior_exchanges"]) == 2
    complete_architecture_inquiry(store, packet(pending, _result([])))
    assert project_architecture(store) == before


def test_generative_comparison_recovers_full_alternatives_and_stays_provisional(tmp_path):
    store = seeded_store(tmp_path)
    before = project_architecture(store)
    left = "The survey reveals the loss early. " + "Consider reader knowledge. " * 24 + "Keep the final decision voluntary."
    right = "The survey reveals the loss late. " + "Consider character agency. " * 24 + "Do not alter the underlying event."
    analysis = "Compare the conditions. " * 60 + "The timing of the loss is fixed."
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    answer = _result([
        _hypothesis("Early knowledge", "reader_emotion", left),
        _hypothesis("Late knowledge", "reader_emotion", right),
    ], analysis=analysis)
    answer["uncertainties"] = ["Uncertainty " * 40]
    original = complete_architecture_inquiry(store, packet(first, answer))
    assert original["history"][0]["hypotheses"][0]["description"] == left[:500]
    assert original["history"][0]["analysis"] == analysis[:1200]
    assert "excerpted_fields" not in original["history"][0]

    explain = prepare_architecture_inquiry(store, intent(store, operation="explain"))
    legacy = json.loads(explain["request"]["user"])["prior_exchanges"][0]
    assert legacy["hypotheses"][0]["description"] == left[:500]
    assert legacy["analysis"] == analysis[:1200]
    assert "excerpted_fields" not in legacy

    comparison = intent(store, operation="compare", anchors=[
        {"kind": "node", "id": "wonder-engine"},
        {"kind": "node", "id": "dread-engine"},
    ])
    comparison["author_text"] = "Construct a distinct alternative if their valuable conditions can coexist."
    pending = prepare_architecture_inquiry(store, comparison)
    request = pending["request"]
    earlier = json.loads(request["user"])["prior_exchanges"][0]
    assert earlier["request_sha256"] == first["request"]["request_sha256"]
    assert [h["description"] for h in earlier["hypotheses"]] == [left, right]
    assert earlier["analysis"] == analysis
    assert earlier["excerpted_fields"] == ["uncertainties"]
    assert "instead of forcing a hybrid" in request["system"]
    assert "not a complete history" in request["system"]
    assert "Keep new hypotheses noncanonical" in request["system"]
    composition = _hypothesis(
        "Separated knowledge and choice", "structure",
        "Reveal the loss to the reader early but let the character discover it late. "
        "The event and voluntary decision stay fixed; the cost is reduced shared discovery.",
    )
    combined = complete_architecture_inquiry(store, packet(pending, _result(
        [composition], analysis="Early knowledge and late character discovery need not coincide.",
    )))
    assert combined["status"] == "ready"
    assert combined["result"]["authority"] == "noncanonical_inquiry"
    assert combined["result"]["hypotheses"][0]["id"] == "h1"
    assert project_architecture(store) == before
    challenge = intent(store, operation="challenge")
    challenge["author_text"] = "Test whether the new separation sacrifices too much shared wonder."
    follow = prepare_architecture_inquiry(store, challenge)
    thread = json.loads(follow["request"]["user"])["prior_exchanges"]
    assert thread[-1]["hypotheses"][0]["description"] == composition["description"]
    assert "test the compatibility" in follow["request"]["system"]
    complete_architecture_inquiry(store, packet(follow, _result([])))
    assert project_architecture(store) == before

    revision = prepare_architecture(
        store, instruction="Investigate the separated access without adopting it as fact.",
        selected_alternative={
            "inquiry_request_sha256": request["request_sha256"], "hypothesis_id": "h1",
        },
    )
    selected = json.loads(revision["request"]["user"])["selected_creative_alternative"]
    assert selected["description"] == composition["description"]
    assert selected["authority"] == "noncanonical_creative_alternative"
    assert selected["operation"] == "compare"
    assert project_architecture(store)["candidate_request_sha256"] == before["candidate_request_sha256"]


def test_generative_comparison_can_leave_incompatible_alternatives_uncombined(tmp_path):
    store = seeded_store(tmp_path)
    first = prepare_architecture_inquiry(store, intent(store, operation="explore"))
    complete_architecture_inquiry(store, packet(first, _result(_pair())))
    comparison = intent(store, operation="compare", anchors=[
        {"kind": "node", "id": "wonder-engine"},
        {"kind": "node", "id": "dread-engine"},
    ])
    comparison["author_text"] = "Do their merits require incompatible conditions?"
    pending = prepare_architecture_inquiry(store, comparison)
    completed = complete_architecture_inquiry(store, packet(pending, _result(
        [], analysis="The same community cannot both possess and lack the record at the same time.",
    )))
    assert completed["status"] == "ready"
    assert completed["result"]["hypotheses"] == []
    assert completed["history"][1]["hypotheses"][0]["title"] == _pair()[0]["title"]


def test_whole_comparison_recovers_original_purpose_and_earlier_designs(tmp_path):
    store = seeded_store(tmp_path)
    before = project_architecture(store)
    whole = intent(store, operation="explore")
    whole["anchors"] = []
    first = prepare_architecture_inquiry(store, whole)
    original = complete_architecture_inquiry(store, packet(first, _result(_pair())))
    assert original["history"][0]["scope"] == "whole_architecture"

    # More recent focused exchanges must not displace the earlier whole designs.
    for i in range(4):
        focused = intent(store, operation="explain")
        focused["author_text"] = f"Explain recorded mechanism {i}."
        pending = prepare_architecture_inquiry(store, focused)
        complete_architecture_inquiry(store, packet(pending, _result([])))

    comparison = dict(whole, operation="compare",
                      author_text="Compare the two whole designs. Keep both if their merits conflict.")
    pending = prepare_architecture_inquiry(store, comparison)
    user = json.loads(pending["request"]["user"])
    assert user["graph_intent"]["scope"] == "whole_architecture"
    assert user["story_vision"] == next(item.content for item in store.load().items if item.id == "story-vision")
    assert user["working_candidate"] == before["candidate"]
    earlier, = user["prior_exchanges"]
    assert earlier["request_sha256"] == first["request"]["request_sha256"]
    assert earlier["scope"] == "whole_architecture"
    assert [row["description"] for row in earlier["hypotheses"]] == [row["description"] for row in _pair()]
    assert "may return no new hypotheses" in pending["request"]["system"]
    compared = complete_architecture_inquiry(store, packet(pending, _result(
        [], analysis="The two designs can remain separate because they serve different purposes."
    )))
    assert compared["result"]["hypotheses"] == []
    assert project_architecture(store) == before

    # A constructive comparison can alternatively propose a genuinely new construction.
    next_compare = dict(comparison, author_text="Could their merits coexist without forcing a resolution?")
    pending = prepare_architecture_inquiry(store, next_compare)
    composed = _hypothesis(
        "Voluntary restoration", "character_agency",
        "Discovery makes an informed choice to restore knowledge possible; accepting it is not required for comfort."
    )
    answer = complete_architecture_inquiry(store, packet(pending, _result([composed])))
    assert answer["result"]["intent"]["scope"] == "whole_architecture"
    assert project_architecture(store) == before
    revision = prepare_architecture(
        store, "Develop voluntary restoration provisionally.",
        selected_alternative={"inquiry_request_sha256": answer["request_sha256"], "hypothesis_id": "h1"},
    )
    selected = json.loads(revision["request"]["user"])["selected_creative_alternative"]
    assert selected["operation"] == "compare"
    assert selected["inquiry_scope"] == "whole_architecture"
    assert selected["description"] == composed["description"]
    assert project_architecture(store)["candidate"] == before["candidate"]


def test_cli_requires_explicit_whole_architecture_scope(tmp_path, capsys):
    from auteur.beginner.studio_architecture_inquiry import main as inquiry_main

    seeded_store(tmp_path)
    question = tmp_path / "question.txt"
    question.write_text("Compare whole designs.", encoding="utf-8")
    args = ["--project", str(tmp_path), "--canvas", "story-one", "prepare",
            "--op", "compare", "--text-file", str(question)]
    with pytest.raises(SystemExit) as missing:
        inquiry_main(args)
    assert missing.value.code == 2
    with pytest.raises(SystemExit) as conflict:
        inquiry_main(args + ["--whole-architecture", "--anchor", "node:wonder-engine"])
    assert conflict.value.code == 2
    capsys.readouterr()
    assert inquiry_main(args + ["--whole-architecture"]) == 0
    prepared = json.loads(capsys.readouterr().out)
    assert json.loads(prepared["request"]["user"])["graph_intent"]["scope"] == "whole_architecture"
