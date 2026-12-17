from __future__ import annotations

import json
import hashlib

import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication, BeginnerConcurrencyError, BeginnerWorkspaceError
from auteur.beginner.discovery_models import LiterarySourceClaim, LiterarySourceReading
from auteur.beginner.literary_formalization import (
    StudioArchitectureContext,
    build_literary_source_manifest,
    canvas_fingerprint,
)
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from tests.fixtures.beginner_hybrid_mystery import HYBRID_SELECTED_IDENTITY


def _canvas() -> WorkingCanvas:
    return WorkingCanvas(
        canvas_id="source-project",
        revision=1,
        items=[
            CanvasItem(id="vision", kind="note", title="Vision", content="A fair mystery about a crossing."),
            CanvasItem(id="chapter-one", kind="scene", title="First crossing", content="Sorrel finds a blue thread."),
        ],
        positions={"vision": CanvasPosition(x=0, y=0), "chapter-one": CanvasPosition(x=0, y=100)},
    )


def _app(tmp_path, *, studio_architecture=None):
    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=1, item_ids=["vision", "chapter-one"], scope="book",
        studio_architecture=studio_architecture,
    )
    app = BeginnerWorkspaceApplication(tmp_path, "source-project")
    app.create_workspace(
        command_id="create", project_id="source-project", premise="A fair mystery about a crossing.",
        guidance_genre="generic", literary_source=manifest.model_dump(mode="json"),
    )
    projection = app.continue_from_architecture(
        expected_session_version=app.projection().session_version, command_id="discover-unavailable"
    )
    assert projection.discovery.status == "unavailable"
    return app, manifest


def test_host_agent_source_discovery_receives_exact_studio_architecture_as_context(tmp_path):
    canvas = _canvas()
    candidate = {"title": "The crossing's shared signal", "phases": [{"title": "A new practice"}]}
    context = StudioArchitectureContext(
        canvas_id=canvas.canvas_id,
        canvas_revision=canvas.revision,
        canvas_sha256=canvas_fingerprint(canvas),
        candidate_request_sha256="b" * 64,
        candidate_sha256=hashlib.sha256(
            json.dumps(candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        candidate=candidate,
    )
    app, manifest = _app(tmp_path, studio_architecture=context)

    _, handoff, request = _prepared(app)
    user = json.loads(request.user)

    assert handoff["request_sha256"] == request.request_sha256
    assert request.settings["source_manifest_sha256"] == manifest.manifest_sha256
    assert user["source_manifest_sha256"] == manifest.manifest_sha256
    assert user["studio_working_architecture"] == context.model_dump(mode="json")
    assert "not source evidence or accepted native Identity/Structure" in request.system


def _prepared(app):
    version = app.projection().session_version
    handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=version, command_id="prepare-source-discovery"
    )
    request = load_host_agent_request(app.session_store.workspace_root / handoff["request_path"])
    return version, handoff, request


def _response(request, manifest, *, evidence="Sorrel finds a blue thread."):
    reading = LiterarySourceReading(
        source_manifest_sha256=manifest.manifest_sha256,
        explicit_meanings=(LiterarySourceClaim(
            statement="Sorrel discovers a thread.", evidence=evidence, source_item_ids=("chapter-one",)
        ),),
    )
    payload = {
        "source_manifest_sha256": manifest.manifest_sha256,
        "literary_source_reading": reading.model_dump(mode="json"),
        "identity_candidate": HYBRID_SELECTED_IDENTITY.model_dump(mode="json"),
        "tradeoffs": [],
        "risks": [],
    }
    return build_host_agent_response(request, json.dumps(payload, ensure_ascii=False)).model_dump()


def test_host_agent_source_discovery_persists_unselected_identity_and_resumes(tmp_path):
    app, manifest = _app(tmp_path)
    version, handoff, request = _prepared(app)
    assert request.request_id == handoff["request_id"]
    assert request.candidate_id == handoff["candidate_id"]
    assert request.request_sha256 == handoff["request_sha256"]
    assert request.settings["source_manifest_sha256"] == manifest.manifest_sha256

    response = build_host_agent_response(
        request, json.dumps({
            "source_manifest_sha256": manifest.manifest_sha256,
            "literary_source_reading": LiterarySourceReading(
                source_manifest_sha256=manifest.manifest_sha256,
                explicit_meanings=(LiterarySourceClaim(
                    statement="Sorrel discovers a thread.", evidence="Sorrel finds a blue thread.",
                    source_item_ids=("chapter-one",),
                ),),
            ).model_dump(mode="json"),
            "identity_candidate": HYBRID_SELECTED_IDENTITY.model_dump(mode="json"),
            "tradeoffs": [], "risks": [],
        }, ensure_ascii=False),
    ).model_dump()
    result = app.complete_host_agent_source_discovery(
        expected_session_version=version, command_id="complete-source-discovery", response_payload=response
    )
    assert result.discovery.status == "needs_author_choice"
    assert result.discovery.selected_direction_id is None
    assert result.discovery.recommended_direction_id is None
    assert result.identity_candidate is None
    assert not (tmp_path / "story_identity.yaml").exists()

    restarted = BeginnerWorkspaceApplication(tmp_path, "source-project")
    resumed = restarted.projection()
    assert resumed.discovery.recommendation_id == result.discovery.recommendation_id
    assert resumed.discovery.literary_source_reading == result.discovery.literary_source_reading


def test_host_agent_source_discovery_rejects_superseded_request(tmp_path):
    app, manifest = _app(tmp_path)
    version, _, old_request = _prepared(app)
    app.prepare_host_agent_source_discovery(expected_session_version=version, command_id="prepare-newer")
    old_response = _response(old_request, manifest)
    with pytest.raises(BeginnerWorkspaceError, match="different request|superseded"):
        app.complete_host_agent_source_discovery(
            expected_session_version=version, command_id="complete-old", response_payload=old_response
        )


def test_host_agent_source_discovery_rejects_nonverbatim_source_evidence(tmp_path):
    app, manifest = _app(tmp_path)
    version, _, request = _prepared(app)
    with pytest.raises(BeginnerWorkspaceError, match="verbatim|quote|selected source"):
        app.complete_host_agent_source_discovery(
            expected_session_version=version,
            command_id="complete-invalid-quote",
            response_payload=_response(request, manifest, evidence="An invented sentence."),
        )


def test_host_agent_source_discovery_rejects_changed_session_and_source(tmp_path):
    app, manifest = _app(tmp_path)
    version, _, request = _prepared(app)
    response = _response(request, manifest)
    current = app.projection()
    app.session_store.update(current.session_version, lambda state: state.model_copy(update={"premise": "Changed intention."}))
    with pytest.raises(BeginnerConcurrencyError, match="changed|basis|Project"):
        app.complete_host_agent_source_discovery(
            expected_session_version=version, command_id="complete-stale", response_payload=response
        )


def test_host_agent_source_discovery_rejects_changed_source_snapshot(tmp_path):
    app, manifest = _app(tmp_path)
    version, _, request = _prepared(app)
    response = _response(request, manifest)
    changed_canvas = WorkingCanvas(
        canvas_id="source-project",
        revision=2,
        items=[
            CanvasItem(id="vision", kind="note", title="Vision", content="A different mystery."),
            CanvasItem(id="chapter-one", kind="scene", title="First crossing", content="Sorrel finds a blue thread."),
        ],
        positions={"vision": CanvasPosition(x=0, y=0), "chapter-one": CanvasPosition(x=0, y=100)},
    )
    changed_manifest = build_literary_source_manifest(
        changed_canvas, expected_revision=2, item_ids=["vision", "chapter-one"], scope="book"
    )
    source_path = (
        app.session_store.workspace_root
        / ".auteur"
        / "beginner"
        / "workspaces"
        / "source-project"
        / "literary-source.json"
    )
    source_path.write_text(
        changed_manifest.model_dump_json(indent=2), encoding="utf-8"
    )
    with pytest.raises(BeginnerConcurrencyError, match="source|basis"):
        app.complete_host_agent_source_discovery(
            expected_session_version=version, command_id="complete-changed-source", response_payload=response
        )


def test_host_agent_source_discovery_completion_replay_is_idempotent(tmp_path):
    app, manifest = _app(tmp_path)
    version, _, request = _prepared(app)
    response = _response(request, manifest)
    first = app.complete_host_agent_source_discovery(
        expected_session_version=version, command_id="complete-once", response_payload=response
    )
    replay = app.complete_host_agent_source_discovery(
        expected_session_version=version, command_id="complete-once", response_payload=response
    )
    assert replay.discovery.recommendation_id == first.discovery.recommendation_id
    assert replay.session_version == first.session_version


def test_host_agent_source_discovery_recovers_after_session_persistence(tmp_path, monkeypatch):
    app, manifest = _app(tmp_path)
    version, _, request = _prepared(app)
    response = _response(request, manifest)
    original_complete = app.receipt_store.complete

    def interrupt_after_session_save(*args, **kwargs):
        raise OSError("simulated interruption after session persistence")

    monkeypatch.setattr(app.receipt_store, "complete", interrupt_after_session_save)
    with pytest.raises(OSError, match="simulated interruption"):
        app.complete_host_agent_source_discovery(
            expected_session_version=version, command_id="recover-source-discovery", response_payload=response
        )

    monkeypatch.setattr(app.receipt_store, "complete", original_complete)
    recovered = app.complete_host_agent_source_discovery(
        expected_session_version=version, command_id="recover-source-discovery", response_payload=response
    )
    assert recovered.session_version == version + 1
    assert recovered.discovery.status == "needs_author_choice"
