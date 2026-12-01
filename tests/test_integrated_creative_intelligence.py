"""Integrated development qualification for #662, #664 and #670.

Deterministic host-response fixtures exercise actual owners and authority
boundaries. They do not establish the quality of independent creative reasoning.
"""
import json

import pytest

from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.studio_architecture import (
    _candidate, main as architecture_main, project_architecture_resume,
)
from auteur.beginner.studio_architecture_discovery import discovery_origin
from auteur.beginner.studio_architecture_inquiry import (
    complete_architecture_inquiry, prepare_architecture_inquiry, project_architecture_inquiry,
)
from auteur.beginner.studio_realization import (
    apply_realization_review, complete_realization, prepare_realization,
    project_realization, realization_proposal_source,
)
from auteur.series.working_book_architecture import book_element_evidence

from test_beginner_studio_realization_context import packet as realization_context, scene
from test_book_development_opportunity_discovery import (
    answer as discovery_answer, complete as complete_discovery, prepare as prepare_discovery,
)
from test_series_working_book_architecture import (
    develop_book, develop_series, make_store, respond, series_candidate,
)


def keep_intention(store, tmp_path, capsys, identifier, directive, status):
    text_file = tmp_path / (identifier + ".txt")
    text_file.write_text(directive, encoding="utf-8")
    assert architecture_main([
        "--project", str(tmp_path), "--canvas", store.canvas_id, "keep-intention",
        "--id", identifier, "--title", identifier, "--directive-file", str(text_file),
        "--status", status,
    ]) == 0
    return json.loads(capsys.readouterr().out)["intention"]


def inquiry_intent(store, evidence, operation, question):
    return {
        "version": 1, "canvas_id": store.canvas_id, "target": "current", "operation": operation,
        "expected_candidate_request_sha256": _candidate(store)["request_sha256"],
        "anchors": [{"kind": "node", "id": "str_long_return"}],
        "author_text": question,
        "book_evidence": {
            "book_number": 2, "element_id": "cons-return",
            "expected_book_request_sha256": evidence["book_request_sha256"],
            "expected_element_content_sha256": evidence["element"]["content_sha256"],
        },
    }


def complete_inquiry(store, pending, analysis, hypotheses):
    return complete_architecture_inquiry(store, respond(pending, {
        "schema_version": 1, "analysis": analysis, "hypotheses": hypotheses,
        "recorded_observations": [], "uncertainties": ["No reader response is established."],
    }))


def construction(ref):
    body = scene(["inquiry_alternative:" + ref])
    body["elements"][0].update({
        "title": "The unrequired reading",
        "description": "The heir leaves the ledger open for others and declines to read aloud.",
        "architecture_refs": ["str_long_return"],
    })
    return body


def test_integrated_discovery_inquiry_realization_and_intention_reentry(tmp_path, capsys):
    store = make_store(tmp_path, series=False)
    develop_series(store, {**series_candidate(),
                           "open_question_ids": ["q-reading-rights", "q-long-return"]})
    develop_book(store)
    architecture_before = _candidate(store)
    original = keep_intention(store, tmp_path, capsys, "wonder",
                              "Preserve wonder and the promised return.", "active")
    evidence = book_element_evidence(store, 2, "cons-return")

    # Discovery is an advisory opportunity, never a source-transfer authority.
    discovery_request = prepare_discovery(store, 2)
    discovery = complete_discovery(store, discovery_request, discovery_answer(
        ref="cons-return", questions=["q-reading-rights"],
    ))["discoveries"][0]
    possibility = discovery["possibilities"][0]
    assert possibility["status"]["state"] == "advisory_development"
    assert not possibility["status"]["transferable"]
    with pytest.raises(ValueError, match="Advisory Book opportunity"):
        discovery_origin(store, {"request_sha256": discovery["request_sha256"],
                                 "possibility_id": possibility["id"]}, ["q-reading-rights"])

    # An explicitly directed inquiry rereads the actual Book element.
    explore = prepare_architecture_inquiry(store, inquiry_intent(
        store, evidence, "explore", "Explore the cost of public reading while retaining the return.",
    ))
    explored = complete_inquiry(store, explore, "A right need not be a duty.", [
        {"title": "Public refusal", "description": "The heir declines aloud before the council.",
         "divergence_axis": "character_agency"},
        {"title": "Unnoticed refusal", "description": "Another heir reads without forcing a declaration.",
         "divergence_axis": "character_agency"},
    ])
    assert explored["status"] == "ready"
    comparison = prepare_architecture_inquiry(store, inquiry_intent(
        store, evidence, "compare", "Can public accountability coexist with voluntary reading?",
    ))
    context = json.loads(comparison["request"]["user"])
    assert context["creative_intentions"][0]["id"] == original["id"]
    assert context["prior_exchanges"][0]["intention_standing"] == "current"
    assert context["book_evidence"]["element"]["content_sha256"] == evidence["element"]["content_sha256"]
    assert "from_discovery" not in context
    composed = [{"title": "A visible invitation", "description": (
        "Leave the ledger open to everyone while allowing each heir to decline public reading. "
        "The invitation is public but participation is voluntary."
    ), "divergence_axis": "character_agency"}]
    finished = complete_inquiry(
        store, comparison, "An emergent purpose could be wonder without compelled participation.", composed,
    )
    assert finished["status"] == "ready"
    assert project_architecture_resume(store)["creative_intentions"] == [original]
    old_ref = comparison["request_sha256"] + "#h1"
    goal = "Preserve wonder while exploring voluntary participation."
    pending = prepare_realization(store, ["str_long_return"], inquiry_refs=[old_ref], creative_goal=goal)
    source = realization_context(pending)["sources"][0]
    assert source["alternative"]["title"] == "A visible invitation"
    assert source["book_evidence_as_read"]["element"]["content_sha256"] == evidence["element"]["content_sha256"]
    assert json.loads(pending["request"]["user"])["creative_goal"] == goal
    assert _candidate(store) == architecture_before

    # An explicitly recorded authorial refinement invalidates the selected inquiry,
    # not the underlying Architecture or Book. The old response is retained stale.
    refined = keep_intention(store, tmp_path, capsys, "voluntary",
                             "Investigate whether public participation can remain voluntary.", "provisional")
    assert project_architecture_resume(store)["architecture_status"] == "ready"
    assert project_architecture_inquiry(store)["status"] == "stale"
    with pytest.raises(BeginnerConcurrencyError, match="creative_context"):
        complete_realization(store, respond(pending, construction(old_ref)))
    old_folder = store.directory / "realization" / "requests" / pending["request"]["request_sha256"]
    assert (old_folder / "stale_response.json").is_file()
    assert not (old_folder / "response.json").exists()
    assert project_realization(store)["candidate"] is None
    with pytest.raises(ValueError, match="selected inquiry is historical"):
        prepare_realization(store, ["str_long_return"], inquiry_refs=[old_ref], creative_goal=goal)

    # Re-enter through a new current inquiry; never rebind the earlier h1.
    fresh = prepare_architecture_inquiry(store, inquiry_intent(
        store, evidence, "compare", "Reconsider the invitation under the refined artistic purpose.",
    ))
    fresh_user = json.loads(fresh["request"]["user"])
    assert {row["id"]: row["status"] for row in fresh_user["creative_intentions"]} == {
        original["id"]: "active", refined["id"]: "provisional",
    }
    previous = next(row for row in fresh_user["prior_exchanges"]
                    if row["request_sha256"] == comparison["request_sha256"])
    assert previous["intention_standing"] == "changed"
    complete_inquiry(store, fresh, "Participation remains voluntary and its cost remains open.", composed)
    ref = fresh["request_sha256"] + "#h1"
    assert ref != old_ref
    ready_request = prepare_realization(store, ["str_long_return"], inquiry_refs=[ref], creative_goal=goal)
    ready = complete_realization(store, respond(ready_request, construction(ref)))
    assert ready["status"] == "ready"
    assert ready["candidate_creative_goal"] == goal
    assert ready["candidate_creative_context"]["inquiry_refs"] == [ref]
    assert realization_proposal_source(store, ready["candidate_request_sha256"])["creative_goal"] == goal

    revised = prepare_realization(store, ["str_long_return"], "Test the price of public refusal.")
    assert json.loads(revised["request"]["user"])["creative_goal"] == goal
    body = construction(ref)
    body["elements"][0]["description"] += " The council must explain the absence without blaming the heir."
    review = complete_realization(store, respond(revised, body))
    assert review["status"] == "review_ready"
    assert review["candidate_request_sha256"] == ready["candidate_request_sha256"]
    assert review["review"]["creative_goal"] == goal
    applied = apply_realization_review(store, review["review"]["request_sha256"])
    assert applied["status"] == "ready"
    assert applied["candidate_creative_context"]["inquiry_refs"] == [ref]
    assert _candidate(store) == architecture_before
    after = book_element_evidence(store, 2, "cons-return")
    assert after["book_request_sha256"] == evidence["book_request_sha256"]
    assert after["element"]["content_sha256"] == evidence["element"]["content_sha256"]
    assert project_architecture_resume(store)["creative_intentions"] == [original, refined]
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()
    assert not (tmp_path / "chapters").exists()
