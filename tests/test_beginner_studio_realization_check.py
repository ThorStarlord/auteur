"""Advisory review check and authoritative apply for Studio Story Realization."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, prepare_architecture
from auteur.beginner.studio_realization import (
    RealizationApplyConflict, _root, apply_realization_review,
    check_realization_application, complete_realization, prepare_realization,
    project_realization,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response


def _respond(state, payload):
    request = HostAgentRequest(**state["request"])
    return build_host_agent_response(
        request, json.dumps(payload), runtime="integration-test", model="UNAVAILABLE"
    ).model_dump()


def _architecture(store):
    pending = prepare_architecture(store)
    complete_architecture(store, _respond(pending, {
        "schema_version": 2, "summary": "Progression supports heroic generosity.",
        "nodes": [
            {"id": "growth", "title": "Progression", "category": "engine",
             "summary": "New capability creates new ethical pressures."},
            {"id": "generosity", "title": "Generosity", "category": "theme",
             "summary": "Costly mercy and care matter."},
        ],
        "links": [{"id": "a", "source": "growth", "target": "generosity",
                   "function": "enables"}],
    }))


def _store(tmp_path):
    store = CanvasStore(tmp_path, "realization-one")
    store.create()
    store.apply(
        "create-item", expected_revision=0, command_id="vision",
        payload={"item": {
            "id": "story-vision", "kind": "note", "title": "Story Vision",
            "content": "Heroic paladin progression fantasy.",
        }, "position": {"x": 40, "y": 50}},
    )
    _architecture(store)
    return store


def _candidate():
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
             "observation": "The concrete dynamic suggests a limitation.",
             "proposed_change": "Consider scaling responsibility with capability."},
        ],
    }


def _ready(tmp_path):
    store = _store(tmp_path)
    first = prepare_realization(store, ["growth"])
    complete_realization(store, _respond(first, _candidate()))
    revision = prepare_realization(store, ["growth"], "Adjust the stakes.")
    return store, complete_realization(store, _respond(revision, _candidate()))


def _snapshot(root: Path):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*") if path.is_file()
    }


def _codes(result):
    return [error["code"] for error in result["errors"]]


def test_check_ready_is_advisory_and_writes_nothing(tmp_path):
    store, review = _ready(tmp_path)
    before = _snapshot(tmp_path)
    result = check_realization_application(store, review["review"]["request_sha256"])
    assert result["ok"] is True
    assert result["status"] == "ready"
    assert result["errors"] == []
    assert result["checked_at"]
    assert len(result["state"]["state_token"]) == 64
    assert result["state"]["current_source_sha256"]
    assert result["state"]["current_candidate_sha256"]
    assert "Applying re-validates authoritatively" in result["advisory"]
    assert result["unassessed"]
    lowered = (result["advisory"] + " " + " ".join(result["unassessed"])).lower()
    for forbidden in ("passed", "safe", "approved", "ready to apply"):
        assert forbidden not in lowered
    assert _snapshot(tmp_path) == before


def test_check_no_review_superseded_and_baseline_changed(tmp_path):
    store, review = _ready(tmp_path)
    review_sha = review["review"]["request_sha256"]

    prepare_realization(store, ["growth"], "Another revision.")
    assert _codes(check_realization_application(store, review_sha)) == ["SUPERSEDED"]

    fresh = _store(tmp_path / "no-review")
    first = prepare_realization(fresh, ["growth"])
    complete_realization(fresh, _respond(first, _candidate()))
    pending = prepare_realization(fresh, ["growth"], "Revise before completion.")
    no_review = check_realization_application(fresh, pending["request"]["request_sha256"])
    assert _codes(no_review) == ["NO_REVIEW"]
    assert "refused" in no_review["advisory"].lower()
    assert "still satisfies" not in no_review["advisory"].lower()

    applied_store, applied = _ready(tmp_path / "applied")
    apply_realization_review(applied_store, applied["review"]["request_sha256"])
    assert _codes(check_realization_application(
        applied_store, applied["review"]["request_sha256"]
    )) == ["BASELINE_CHANGED"]


def test_check_source_stale_names_changed_sources(tmp_path):
    store, review = _ready(tmp_path)
    sha = review["review"]["request_sha256"]
    ready = check_realization_application(store, sha)
    assert ready["ok"] is True
    vision = next(item for item in store.load().items if item.id == "story-vision")
    store.apply(
        "update-item", expected_revision=store.load().revision,
        command_id="change-vision", payload={"item": vision.model_copy(
            update={"content": vision.content + " Revised."}
        ).model_dump(mode="json")},
    )
    result = check_realization_application(store, sha)
    assert result["ok"] is False and result["status"] == "source_stale"
    assert _codes(result) == ["SOURCE_STALE"]
    assert result["changed_sources"]
    assert "still satisfies" not in result["advisory"].lower()
    assert "refused" in result["advisory"].lower()
    assert "no application guarantee" in result["advisory"].lower()
    assert result["state"]["state_token"] != ready["state"]["state_token"]
    assert "redo the request" in result["errors"][0]["hint"].lower()


def test_check_candidate_invalid_and_apply_refuses_tampered_review(tmp_path):
    store, review = _ready(tmp_path)
    sha = review["review"]["request_sha256"]
    path = _root(store) / "requests" / sha / "review.json"
    stored = json.loads(path.read_text(encoding="utf-8"))
    stored["candidate"]["elements"][0]["architecture_refs"] = ["missing"]
    path.write_text(json.dumps(stored), encoding="utf-8")
    before = _snapshot(tmp_path)

    result = check_realization_application(store, sha)
    assert result["ok"] is False and result["status"] == "candidate_invalid"
    assert "CANDIDATE_INVALID" in _codes(result)
    assert any(code == "ARCHITECTURE_REF_UNKNOWN" for code in _codes(result))

    # Apply is authoritative for the stored bytes too and validates before any write.
    with pytest.raises(RealizationApplyConflict) as refused:
        apply_realization_review(store, sha)
    assert refused.value.code == "REALIZATION_CANDIDATE_INVALID"
    apply_codes = [error["code"] for error in refused.value.errors]
    assert "REALIZATION_CANDIDATE_INVALID" in apply_codes
    assert "ARCHITECTURE_REF_UNKNOWN" in apply_codes
    assert _snapshot(tmp_path) == before


def test_checked_state_drift_then_apply_is_refused_by_apply_code(tmp_path):
    store, review = _ready(tmp_path)
    sha = review["review"]["request_sha256"]
    checked = check_realization_application(store, sha)
    assert checked["ok"] is True and checked["status"] == "ready"

    vision = next(item for item in store.load().items if item.id == "story-vision")
    store.apply(
        "update-item", expected_revision=store.load().revision,
        command_id="drift-after-check", payload={"item": vision.model_copy(
            update={"content": vision.content + " Drifted."}
        ).model_dump(mode="json")},
    )
    with pytest.raises(RealizationApplyConflict) as refused:
        apply_realization_review(store, sha)
    assert refused.value.code == "REALIZATION_SOURCE_STALE"
    assert refused.value.errors[0]["code"] == "REALIZATION_SOURCE_STALE"
    assert refused.value.changed_sources
    # The earlier check remains a record of the earlier state, never an apply guarantee.
    assert checked["state"]["state_token"]
    assert check_realization_application(store, sha)["status"] == "source_stale"


def _server(tmp_path):
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    return server, thread


def _call(server, canvas, path, body=None):
    url = f"http://127.0.0.1:{server.port}/api/beginner/studio/canvases/{canvas}/realization{path}"
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = Request(url, data=data, method="POST" if body is not None else "GET",
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def test_http_check_and_apply_conflict_include_apply_code_and_errors(tmp_path):
    store, review = _ready(tmp_path)
    sha = review["review"]["request_sha256"]
    vision = next(item for item in store.load().items if item.id == "story-vision")
    store.apply(
        "update-item", expected_revision=store.load().revision,
        command_id="change-vision-http", payload={"item": vision.model_copy(
            update={"content": vision.content + " Revised."}
        ).model_dump(mode="json")},
    )
    before = _snapshot(tmp_path)
    server, thread = _server(tmp_path)
    try:
        status, checked = _call(server, "realization-one", "/check", {"request_sha256": sha})
        assert status == 200 and checked["ok"] is False
        assert checked["status"] == "source_stale"
        assert checked["changed_sources"]
        assert _snapshot(tmp_path) == before

        status, refused = _call(server, "realization-one", "/apply", {"request_sha256": sha})
        assert status == 409
        assert refused["code"] == "REALIZATION_SOURCE_STALE"
        assert refused["errors"] and refused["changed_sources"]
        assert refused["errors"][0]["code"] == "REALIZATION_SOURCE_STALE"

        status, _ = _call(server, "realization-one", "/check", {"request_sha256": "bad"})
        assert status == 400
        status, _ = _call(server, "missing-canvas", "/check", {"request_sha256": sha})
        assert status == 404
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_http_apply_refuses_tampered_review_with_authoritative_errors(tmp_path):
    store, review = _ready(tmp_path)
    sha = review["review"]["request_sha256"]
    path = _root(store) / "requests" / sha / "review.json"
    stored = json.loads(path.read_text(encoding="utf-8"))
    stored["candidate"]["elements"][0]["architecture_refs"] = ["missing"]
    path.write_text(json.dumps(stored), encoding="utf-8")
    before = _snapshot(tmp_path)
    server, thread = _server(tmp_path)
    try:
        status, refused = _call(server, "realization-one", "/apply", {"request_sha256": sha})
        assert status == 409
        assert refused["code"] == "REALIZATION_CANDIDATE_INVALID"
        codes = [error["code"] for error in refused["errors"]]
        assert "REALIZATION_CANDIDATE_INVALID" in codes
        assert "ARCHITECTURE_REF_UNKNOWN" in codes
        assert _snapshot(tmp_path) == before
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_http_check_ready_then_apply_success_mutates_only_working_realization(tmp_path):
    store, review = _ready(tmp_path)
    sha = review["review"]["request_sha256"]
    server, thread = _server(tmp_path)
    try:
        status, checked = _call(server, "realization-one", "/check", {"request_sha256": sha})
        assert status == 200 and checked["ok"] is True and checked["status"] == "ready"
        status, applied = _call(server, "realization-one", "/apply", {"request_sha256": sha})
        assert status == 200 and applied["status"] == "ready"
        assert applied["candidate_request_sha256"] == sha
        assert applied["candidate"] == review["review"]["candidate"]
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not (tmp_path / "blueprint.yaml").exists()
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()
    assert project_realization(store)["status"] == "ready"
