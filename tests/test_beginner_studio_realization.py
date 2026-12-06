"""Provisional concrete story elements must remain linked and source-bound."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.studio_store import CanvasStore
from auteur.beginner.studio_architecture import prepare_architecture, complete_architecture
from auteur.beginner.studio_realization import (
    _reference_errors, _source_snapshot, apply_realization_review,
    check_realization_candidate, complete_realization,
    prepare_realization, project_realization,
)
from auteur.beginner.studio_realization import ContextualRealizationCandidate
from auteur.host_agent import HostAgentRequest, build_host_agent_response

SRC = Path(__file__).resolve().parents[1] / "src"


def store_with_architecture(tmp_path, vision="Heroic paladin progression fantasy."):
    store = CanvasStore(tmp_path, "realization-one")
    store.create()
    store.apply("create-item", expected_revision=0, command_id="vision-start",
                payload={"item": {"id": "story-vision", "kind": "note",
                                  "title": "Story Vision",
                                  "content": vision},
                         "position": {"x": 40, "y": 50}})
    pending = prepare_architecture(store)
    architecture = {
        "schema_version": 2, "summary": "Progression supports heroic generosity.",
        "nodes": [
            {"id": "growth", "title": "Progression", "category": "engine",
             "summary": "New capability creates new ethical pressures."},
            {"id": "generosity", "title": "Generosity", "category": "theme",
             "summary": "Costly mercy and care matter."},
        ],
        "links": [{"id": "a", "source": "growth", "target": "generosity",
                   "function": "enables"}],
    }
    complete_architecture(store, respond(pending, architecture))
    return store


def respond(state, payload):
    request = HostAgentRequest(**state["request"])
    return build_host_agent_response(request, json.dumps(payload),
                                     runtime="integration-test",
                                     model="UNAVAILABLE").model_dump()


def candidate():
    return {
        "schema_version": 1,
        "summary": "A specific embodiment of a general design.",
        "elements": [
            {"id": "paladin", "kind": "character", "title": "Paladin candidate",
             "description": "A character who must decide how to use new power.",
             "architecture_refs": ["growth", "generosity"]},
            {"id": "settlement", "kind": "location", "title": "Settlement candidate",
             "description": "A location where generosity has concrete consequences.",
             "architecture_refs": ["generosity"]},
        ],
        "links": [{"id": "protects", "source": "paladin", "target": "settlement",
                   "function": "protects"}],
        "architecture_feedback": [
            {"id": "feedback", "architecture_node_id": "growth",
             "observation": "The new concrete dynamic suggests a limitation.",
             "proposed_change": "Consider making ethical responsibility scale with capability."},
        ],
    }


def test_manuscript_first_realization_marks_partial_source_without_inventing_text(tmp_path):
    store = CanvasStore(tmp_path, "manuscript-realization")
    store.create()
    store.apply(
        "create-item", expected_revision=0, command_id="prose-vision",
        payload={"item": {
            "id": "story-vision", "kind": "note", "title": "Story Vision",
            "content": "A rescue is contested, and the truth remains uncertain.",
        }, "position": {"x": 20, "y": 25}},
    )
    text = "At dawn the crew sees a rescue. " + "x" * 1090
    store.apply(
        "create-item", expected_revision=store.load().revision,
        command_id="frozen-prose", payload={"item": {
            "id": "frozen-scene", "kind": "scene", "title": "First account",
            "content": text,
        }, "position": {"x": 50, "y": 85}},
    )
    # Realization receives only the first 12 working items, not all 24 that
    # the Architecture request can include; the missing thirteenth remains known.
    for index in range(12):
        store.apply(
            "create-item", expected_revision=store.load().revision,
            command_id=f"supporting-scene-{index}",
            payload={"item": {
                "id": f"supporting-scene-{index}", "kind": "scene",
                "title": f"Secondary source {index}",
                "content": f"Unsettled testimony {index}.",
            }, "position": {"x": 65 + index, "y": 120 + index}},
        )
    pending = prepare_architecture(store)
    architecture = {
        "schema_version": 2, "summary": "Conflicting rescue accounts.",
        "nodes": [
            {"id": "growth", "title": "Evidence pressure", "category": "engine",
             "summary": "Each rescue creates new uncertainty."},
            {"id": "generosity", "title": "Care", "category": "theme",
             "summary": "Heroic help may have more than one reading."},
        ],
        "links": [], "phases": [], "open_questions": [],
    }
    complete_architecture(store, respond(pending, architecture))
    prepared = prepare_realization(store, ["growth"])
    original = json.loads(prepared["request"]["user"])["source"]
    assert original["working_source_format"] == 2
    assert original["omitted_working_item_count"] == 1
    assert len(original["working_items"]) == 12
    assert len(original["omitted_working_items_sha256"]) == 64
    excerpt = original["working_items"][0]
    assert excerpt["id"] == "frozen-scene"
    assert excerpt["content_is_excerpt"] is True
    assert excerpt["content_characters"] == len(text)
    assert excerpt["content"] == text[:1000]
    assert len(excerpt["full_content_sha256"]) == 64
    assert "working item IDs" in prepared["request"]["system"]
    legacy = _source_snapshot(store, ["growth"], None, source_format=1)
    assert "working_source_format" not in legacy
    assert "content_is_excerpt" not in legacy["working_items"][0]

    # Editing unseen prose is manuscript drafting (owner decision A, #612): it no longer invalidates
    # the pending request, and the completed candidate stays a working proposal, never canon.
    prior = store.load()
    item = next(item for item in prior.items if item.id == "frozen-scene")
    updated = item.model_copy(update={"content": text[:-1] + "y"})
    store.apply(
        "update-item", expected_revision=prior.revision, command_id="change-tail",
        payload={"item": updated.model_dump(mode="json")},
    )
    completed = complete_realization(store, respond(prepared, candidate()))
    assert completed["status"] == "ready"
    assert completed["changed_sources"] == []
    # A governing change while pending still rejects it.
    again = prepare_realization(store, ["growth"])
    vision = next(item for item in store.load().items if item.id == "story-vision")
    store.apply(
        "update-item", expected_revision=store.load().revision, command_id="change-vision",
        payload={"item": vision.model_copy(update={"content": vision.content + " Revised."}).model_dump(mode="json")},
    )
    with pytest.raises(BeginnerConcurrencyError, match=r"stale realization retained"):
        complete_realization(store, respond(again, candidate()))
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()


def test_realization_is_created_only_after_architecture_and_preserves_owner(tmp_path):
    store = CanvasStore(tmp_path, "realization-one")
    store.create()
    with pytest.raises(ValueError, match="develop Narrative Architecture"):
        prepare_realization(store)
    store = store_with_architecture(tmp_path / "ready")
    pending = prepare_realization(store, ["growth"])
    assert pending["request"]["role"] == "studio_realization"
    assert "focus_ids" in pending["request"]["user"]
    ready = complete_realization(store, respond(pending, candidate()))
    assert ready["status"] == "ready"
    assert ready["candidate"]["elements"][0]["architecture_refs"] == ["growth", "generosity"]
    assert project_realization(CanvasStore(tmp_path / "ready", "realization-one"))["candidate"] == ready["candidate"]
    assert not (tmp_path / "ready" / "story_identity.yaml").exists()
    assert not (tmp_path / "ready" / "blueprint.yaml").exists()


def test_realization_rejects_invalid_links_and_unsupported_architecture_refs(tmp_path):
    store = store_with_architecture(tmp_path)
    pending = prepare_realization(store, ["growth"])
    bad = candidate()
    bad["links"][0]["target"] = "missing"
    with pytest.raises(ValidationError):
        complete_realization(store, respond(pending, bad))
    bad = candidate()
    bad["elements"][0]["architecture_refs"] = ["nonexistent"]
    with pytest.raises(ValueError, match="existing architecture nodes"):
        complete_realization(store, respond(pending, bad))
    assert project_realization(store)["candidate"] is None


def test_realization_stale_when_author_changes_working_vision(tmp_path):
    store = store_with_architecture(tmp_path)
    pending = prepare_realization(store)
    doc = store.load()
    edited = doc.items[0].model_copy(update={"content": "A different genre promise."})
    store.apply("update-item", expected_revision=doc.revision, command_id="changed-vision",
                payload={"item": edited.model_dump(mode="json")})
    with pytest.raises(BeginnerConcurrencyError, match="stale realization"):
        complete_realization(store, respond(pending, candidate()))
    assert project_realization(store)["candidate"] is None


def test_realization_revision_is_staged_and_explicitly_applied(tmp_path):
    store = store_with_architecture(tmp_path)
    first = prepare_realization(store, ["growth"])
    complete_realization(store, respond(first, candidate()))
    next_request = prepare_realization(store, ["growth"], "Strengthen the moral dilemma.")
    changed = candidate()
    changed["elements"][0]["description"] = "The paladin confronts difficult mercy."
    review = complete_realization(store, respond(next_request, changed))
    assert review["status"] == "review_ready"
    assert review["candidate"]["elements"][0]["description"] == candidate()["elements"][0]["description"]
    assert review["review"]["changes"]["elements"]["changed"] == ["paladin"]
    applied = apply_realization_review(store, review["review"]["request_sha256"])
    assert applied["status"] == "ready"
    assert applied["candidate"]["elements"][0]["description"] == "The paladin confronts difficult mercy."
    assert applied["candidate"]["architecture_feedback"][0]["architecture_node_id"] == "growth"


def test_realization_projection_reports_stale_but_retains_concrete_proposal(tmp_path):
    store = store_with_architecture(tmp_path)
    pending = prepare_realization(store)
    complete_realization(store, respond(pending, candidate()))
    doc = store.load()
    changed = doc.items[0].model_copy(update={"content": "A new author intent."})
    store.apply("update-item", expected_revision=doc.revision, command_id="vision-revision",
                payload={"item": changed.model_dump(mode="json")})
    old = project_realization(store)
    assert old["status"] == "stale"
    assert old["candidate"]["elements"][0]["id"] == "paladin"


def test_realization_cli_wraps_raw_candidate_without_faking_agent_output(tmp_path, capsys):
    from auteur.beginner.studio_realization import main
    store_with_architecture(tmp_path)
    args = ["--project", str(tmp_path), "--canvas", "realization-one"]
    assert main(args + ["prepare", "--focus", "growth"]) == 0
    packet = json.loads(capsys.readouterr().out)
    assert packet["request"]["role"] == "studio_realization"
    output = tmp_path / "concrete-proposal.json"
    output.write_text(json.dumps(candidate()), encoding="utf-8")
    assert main(args + ["complete-file", "--candidate", str(output)]) == 0
    completed = json.loads(capsys.readouterr().out)
    assert completed["status"] == "ready"
    assert completed["candidate"]["elements"][0]["architecture_refs"] == ["growth", "generosity"]


def test_stale_architecture_blocks_new_concrete_realization(tmp_path):
    store = store_with_architecture(tmp_path)
    doc = store.load()
    updated = doc.items[0].model_copy(update={"content": "Revised core narrative vision."})
    store.apply("update-item", expected_revision=doc.revision, command_id="vision-edited",
                payload={"item": updated.model_dump(mode="json")})
    with pytest.raises(ValueError, match="architecture is stale"):
        prepare_realization(store)


def test_local_http_realization_handoff_and_review(tmp_path):
    from urllib.request import Request, urlopen
    from auteur.beginner.server import BeginnerWorkspaceServer
    store_with_architecture(tmp_path)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}/api/beginner/studio/canvases/realization-one/realization"
        def call(path, body=None):
            payload = None if body is None else json.dumps(body).encode("utf-8")
            req = Request(base + path, data=payload,
                          method="POST" if body is not None else "GET",
                          headers={"Content-Type": "application/json"})
            with urlopen(req) as result:
                return result.status, json.loads(result.read().decode("utf-8"))
        status, pending = call("/prepare", {"focus_ids": ["growth"]})
        assert status == 202 and pending["status"] == "awaiting_host_agent"
        status, ready = call("/host-agent-response", respond(pending, candidate()))
        assert status == 200 and ready["status"] == "ready"
        assert call("")[1]["candidate"]["elements"][0]["id"] == "paladin"
        _, revision = call("/prepare", {"focus_ids": ["growth"], "instruction": "Adjust stakes."})
        _, review = call("/host-agent-response", respond(revision, candidate()))
        assert review["status"] == "review_ready"
        _, result = call("/apply", {"request_sha256": review["review"]["request_sha256"]})
        assert result["status"] == "ready"
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def _realization_handoff_base(tmp_path):
    return f'python -m auteur.beginner.studio_realization --project "{tmp_path.resolve()}" --canvas realization-one'


def test_pending_realization_projects_self_describing_agent_handoff(tmp_path, capsys):
    from auteur.beginner.studio_realization import main as realization_main

    store = store_with_architecture(tmp_path)
    prepared = prepare_realization(store, ["growth"])
    handoff = prepared["handoff"]
    base = _realization_handoff_base(tmp_path)
    assert handoff["show"] == f"{base} show"
    assert handoff["complete"] == f"{base} complete-file --candidate <realization.json>"
    assert "apply" not in handoff
    assert handoff["guide"] == "docs/agents/studio-architecture-bridge.md"
    assert "environment" not in handoff
    message = handoff["message"]
    assert handoff["show"] in message and handoff["complete"] in message
    assert "PYTHONUTF8" not in message
    assert "first realization becomes the current proposal" in message
    assert "never accepts prose" in message
    assert realization_main(["--project", str(tmp_path), "--canvas", "realization-one", "show"]) == 0
    capsys.readouterr()


def test_realization_revision_handoff_leaves_application_to_the_author(tmp_path):
    store = store_with_architecture(tmp_path)
    first = prepare_realization(store, ["growth"])
    complete_realization(store, respond(first, candidate()))
    revising = prepare_realization(store, ["growth"], "Make the settlement quieter.")
    reviewed = complete_realization(store, respond(revising, candidate()))
    assert reviewed["status"] == "review_ready"
    handoff = project_realization(store)["handoff"]
    base = _realization_handoff_base(tmp_path)
    assert handoff["show"] == f"{base} show"
    assert "complete" not in handoff and "apply" not in handoff
    assert "ready for the author to review" in handoff["message"]
    assert "applies it in Studio" in handoff["message"]
    assert "never accepts prose" in handoff["message"]


def test_pending_realization_revision_says_the_author_applies_it(tmp_path):
    store = store_with_architecture(tmp_path)
    first = prepare_realization(store, ["growth"])
    complete_realization(store, respond(first, candidate()))
    revising = prepare_realization(store, ["growth"], "Make the settlement quieter.")
    assert "the author applies it in Studio" in revising["handoff"]["message"]
    assert "complete" in revising["handoff"]


def test_ready_realization_has_read_commands_without_a_pending_action(tmp_path):
    store = store_with_architecture(tmp_path)
    first = prepare_realization(store, ["growth"])
    complete_realization(store, respond(first, candidate()))
    handoff = project_realization(store)["handoff"]
    assert set(handoff) == {"show", "guide"}



def test_realization_cli_serializes_non_ascii_request_without_utf8_mode(tmp_path):
    store = store_with_architecture(tmp_path, "A mystery guided by a moving star \U0001F9ED.")
    prepare_realization(store)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC)
    env["PYTHONIOENCODING"] = "cp1252"
    env.pop("PYTHONUTF8", None)

    result = subprocess.run(
        [sys.executable, "-m", "auteur.beginner.studio_realization", "--project", str(tmp_path),
         "--canvas", store.canvas_id, "show"],
        capture_output=True,
        env=env,
    )

    assert result.returncode == 0, result.stderr.decode("ascii", errors="backslashreplace")
    assert all(byte < 128 for byte in result.stdout)
    shown = json.loads(result.stdout.decode("ascii"))
    assert shown["status"] == "awaiting_host_agent"
    assert "\U0001F9ED" in shown["request"]["user"]

def _tree_snapshot(root):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


def _codes(result):
    return [error["code"] for error in result["errors"]]


def test_check_file_accepts_a_valid_candidate_without_writing(tmp_path):
    store = store_with_architecture(tmp_path)
    prepare_realization(store, ["growth"])
    before = _tree_snapshot(tmp_path)
    result = check_realization_candidate(store, json.dumps(candidate()))
    assert result["ok"] is True and result["errors"] == []
    assert _tree_snapshot(tmp_path) == before


def test_check_file_reports_schema_and_response_failures(tmp_path):
    store = store_with_architecture(tmp_path)
    prepare_realization(store, ["growth"])
    before = _tree_snapshot(tmp_path)
    assert _codes(check_realization_candidate(store, "")) == ["RESPONSE_INVALID"]
    assert _codes(check_realization_candidate(store, "{")) == [
        "CANDIDATE_SCHEMA_INVALID"
    ]
    assert _tree_snapshot(tmp_path) == before


def test_check_file_reports_reference_and_coverage_failures(tmp_path):
    store = store_with_architecture(tmp_path)
    prepare_realization(store, ["growth"])

    unknown = candidate()
    unknown["elements"][0]["architecture_refs"] = ["missing"]
    assert "ARCHITECTURE_REF_UNKNOWN" in _codes(
        check_realization_candidate(store, json.dumps(unknown))
    )

    uncovered = candidate()
    for element in uncovered["elements"]:
        element["architecture_refs"] = ["generosity"]
    assert _codes(check_realization_candidate(store, json.dumps(uncovered))) == [
        "FOCUS_NOT_COVERED"
    ]

    anchor = candidate()
    anchor["elements"][0]["anchor_refs"] = ["emotion_target:dread"]
    assert "ANCHOR_REF_UNSUPPLIED" in _codes(
        check_realization_candidate(store, json.dumps(anchor))
    )

    feedback = candidate()
    feedback["architecture_feedback"][0]["architecture_node_id"] = "ghost"
    assert "FEEDBACK_REF_UNKNOWN" in _codes(
        check_realization_candidate(store, json.dumps(feedback))
    )


def test_check_file_reports_stale_source_and_no_pending_request(tmp_path):
    store = store_with_architecture(tmp_path)
    prepare_realization(store, ["growth"])
    vision = next(item for item in store.load().items if item.id == "story-vision")
    store.apply(
        "update-item", expected_revision=store.load().revision,
        command_id="change-vision-for-check",
        payload={"item": vision.model_copy(
            update={"content": vision.content + " Revised."}
        ).model_dump(mode="json")},
    )
    result = check_realization_candidate(store, json.dumps(candidate()))
    assert _codes(result) == ["SOURCE_STALE"]
    assert result["changed_sources"]

    empty = CanvasStore(tmp_path / "no-request", "no-request")
    empty.create()
    assert _codes(check_realization_candidate(empty, json.dumps(candidate()))) == [
        "NO_PENDING_REQUEST"
    ]


def test_check_file_reports_source_unavailable_without_writing(tmp_path, monkeypatch):
    store = store_with_architecture(tmp_path)
    prepare_realization(store, ["growth"])
    before = _tree_snapshot(tmp_path)
    from auteur.beginner import studio_realization

    def unavailable(*_args, **_kwargs):
        raise ValueError("architecture is gone")

    monkeypatch.setattr(studio_realization, "_source_snapshot", unavailable)
    result = check_realization_candidate(store, json.dumps(candidate()))
    assert _codes(result) == ["SOURCE_UNAVAILABLE"]
    assert _tree_snapshot(tmp_path) == before


def test_reference_errors_cover_contextual_and_comparative_checks():
    source = {
        "architecture": {"nodes": [{"id": "n"}]},
        "focus_ids": [],
        "creative_anchors": [],
        "creative_context": {"sources": [
            {"ref": "ctx:a", "kind": "inquiry_alternative"},
            {"ref": "ctx:b", "kind": "inquiry_alternative"},
        ]},
    }
    proposal = ContextualRealizationCandidate.model_validate({
        "schema_version": 2,
        "summary": "Two alternatives.",
        "elements": [
            {"id": "one", "kind": "scene", "title": "One",
             "description": "First branch.", "architecture_refs": ["n"],
             "context_refs": ["ctx:a", "ctx:b"]},
        ],
    })
    codes = [error["code"] for error in _reference_errors(proposal, source)]
    assert "COMPARATIVE_SCENE_CONFLICT" in codes

    unsupplied = proposal.model_copy(deep=True)
    unsupplied.elements[0].context_refs = ["ctx:a", "ctx:z"]
    codes = [error["code"] for error in _reference_errors(unsupplied, source)]
    assert "CONTEXT_REF_UNSUPPLIED" in codes

    missing = proposal.model_copy(deep=True)
    missing.elements[0].context_refs = ["ctx:a"]
    codes = [error["code"] for error in _reference_errors(missing, source)]
    assert "COMPARATIVE_SCENE_MISSING" in codes

    uncovered = proposal.model_copy(deep=True)
    uncovered.elements[0].context_refs = ["ctx:a"]
    source_one = {**source, "creative_context": {"sources": [
        {"ref": "ctx:a", "kind": "inquiry_alternative"},
        {"ref": "ctx:b", "kind": "inquiry_alternative"},
    ]}}
    codes = [error["code"] for error in _reference_errors(uncovered, source_one)]
    assert "COMPARATIVE_SCENE_MISSING" in codes


def test_check_handoff_names_check_then_complete(tmp_path):
    store = store_with_architecture(tmp_path)
    prepared = prepare_realization(store, ["growth"])
    handoff = prepared["handoff"]
    assert handoff["check"].endswith("check-file --candidate <realization.json>")
    assert handoff["complete"].endswith("complete-file --candidate <realization.json>")
    assert "Check it, and fix every reported error" in handoff["message"]
    assert "Submit only when the check exits 0" in handoff["message"]
    assert "Stop after submitting" in handoff["message"]

