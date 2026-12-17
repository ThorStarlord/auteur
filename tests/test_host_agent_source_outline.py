from __future__ import annotations

import json
from urllib.request import Request, urlopen

import pytest

from auteur.beginner.application import (
    BeginnerConcurrencyError,
    BeginnerWorkspaceApplication,
    BeginnerWorkspaceError,
)
from auteur.beginner.continuation import HostAgentOutlineOutput, OutlineChapter
from auteur.beginner.contracts import DecisionStage
from auteur.beginner.discovery_models import LiterarySourceClaim, LiterarySourceReading
from auteur.beginner.literary_formalization import build_literary_source_manifest
from auteur.beginner.projections import cards_for_stage
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.identity import HighLevelCentralEngine, StoryIdentity, StoryMode, StoryType, Genre


def _canvas(revision: int = 1) -> WorkingCanvas:
    return WorkingCanvas(
        canvas_id="book7-outline",
        revision=revision,
        items=[
            CanvasItem(
                id="story-vision",
                kind="note",
                title="Story Vision",
                content="A fair, tactile mystery follows the screen's physical evidence.",
            ),
            CanvasItem(
                id="room-at-four",
                kind="scene",
                title="The Room at Four",
                content="Inez sees the hinge mark and asks, 'May I look at the hinge?'",
            ),
            CanvasItem(
                id="mara",
                kind="scene",
                title="A Softer Light",
                content="Mara tests the repair in changing light.",
            ),
        ],
        positions={
            "story-vision": CanvasPosition(x=0, y=0),
            "room-at-four": CanvasPosition(x=1, y=0),
            "mara": CanvasPosition(x=2, y=0),
        },
    )


def _identity() -> StoryIdentity:
    return StoryIdentity(
        title="The Light Behind the Fold",
        core_answer="Inez follows physical evidence about the folding screen without accusing either neighbor.",
        story_type=StoryType(mode=StoryMode.INTIMATE, genre=Genre.MYSTERY),
        central_engine=HighLevelCentralEngine(
            want="Understand the screen's changed arrangement.",
            resistance="Light and panel angle change what can be seen.",
            conflict="Inez wants a fair account without outrunning the evidence.",
            stakes="An unsupported claim could mistake a trace for an accusation.",
            change="Inez may learn to distinguish observation from inference.",
        ),
    )


def _ready_app(tmp_path):
    canvas = _canvas()
    manifest = build_literary_source_manifest(
        canvas,
        expected_revision=1,
        item_ids=[item.id for item in canvas.items],
        scope="book",
    )
    app = BeginnerWorkspaceApplication(tmp_path, canvas.canvas_id)
    app.create_workspace(
        command_id="create-book7",
        project_id=canvas.canvas_id,
        premise=canvas.items[0].content,
        guidance_genre="mystery",
        literary_source=manifest.model_dump(mode="json"),
    )
    projection = app.continue_from_architecture(
        expected_session_version=app.projection().session_version,
        command_id="continue-architecture",
    )
    discovery_handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=projection.session_version,
        command_id="prepare-discovery",
    )
    discovery_request = load_host_agent_request(tmp_path / discovery_handoff["request_path"])
    reading = LiterarySourceReading(
        source_manifest_sha256=manifest.manifest_sha256,
        explicit_meanings=(
            LiterarySourceClaim(
                statement="Inez asks before examining the hinge.",
                evidence="May I look at the hinge?",
                source_item_ids=("room-at-four",),
            ),
        ),
    )
    discovery_output = {
        "source_manifest_sha256": manifest.manifest_sha256,
        "literary_source_reading": reading.model_dump(mode="json"),
        "identity_candidate": _identity().model_dump(mode="json"),
    }
    discovery_response = build_host_agent_response(
        discovery_request, json.dumps(discovery_output)
    ).model_dump()
    projection = app.complete_host_agent_source_discovery(
        expected_session_version=discovery_handoff["expected_session_version"],
        command_id="complete-discovery",
        response_payload=discovery_response,
    )
    direction_id = projection.discovery.directions[0].direction_id
    projection = app.select_story_direction(
        direction_id=direction_id,
        expected_session_version=projection.session_version,
        command_id="select-direction",
    )
    app.accept_story_direction(
        expected_session_version=projection.session_version,
        command_id="accept-direction",
    )
    projection = app.projection()
    app.accept_story_identity(
        expected_session_version=projection.session_version,
        command_id="accept-identity",
    )
    projection = app.projection()
    inventory = app._inventory_for(app.session_store.load())
    for index, card in enumerate(cards_for_stage(inventory, DecisionStage.STORY_STRUCTURE)):
        current = app.projection()
        app.select_working_option(
            card_id=card.card_id,
            option=card.recommendation,
            expected_session_version=current.session_version,
            command_id=f"select-structure-{index}",
        )
        current = app.projection()
        app.continue_decision(
            card_id=card.card_id,
            expected_session_version=current.session_version,
            command_id=f"continue-structure-{index}",
        )
    projection = app.projection()
    app.open_milestone_review(
        stage=DecisionStage.STORY_STRUCTURE,
        expected_session_version=projection.session_version,
        command_id="review-structure",
    )
    projection = app.projection()
    app.accept_whole_story_structure(
        expected_session_version=projection.session_version,
        command_id="accept-structure",
    )
    return app, manifest


def _outline_output(manifest):
    return HostAgentOutlineOutput(
        proposal_rationale="The residents retain independent purposes while Inez learns what the physical traces can establish.",
        alternative_readings=("A mystery of changing views.", "A story of several valuable uses."),
        tradeoffs=("A quiet inquiry protects ambiguity but needs cumulative evidence.",),
        risks=("Do not make Mara or Tomas into investigators by default.",),
        chapters=(
            OutlineChapter(
                chapter_index=1,
                role="A changed view becomes a question",
                purpose="Inez notices the screen's changed arrangement and asks to inspect the hinge.",
                advancing_threads=("Inez's inquiry", "Tomas's craft"),
                character_pressure="Inez asks without accusation; Tomas pursues his shadow experiment.",
                setup=("The screen's changed arrangement is visible, but its cause remains open.",),
                payoff=("Inez's request begins an inquiry without naming a responsible person.",),
                reader_after="The screen has moved, but its cause remains open.",
                source_item_id="room-at-four",
                source_evidence="May I look at the hinge?",
                source_interpretation="The request begins an inquiry without naming a responsible person.",
                source_cartographer_outline={
                    "scenes": [
                        {
                            "scene_id": "scene-01-01",
                            "summary": "Inez asks to examine the hinge.",
                            "key_events": ["She asks before touching the screen."],
                        }
                    ]
                },
            ),
            OutlineChapter(
                chapter_index=2,
                role="A repair is tested in use",
                purpose="Mara tests the visible seam as the afternoon light changes.",
                advancing_threads=("Mara's repair",),
                character_pressure="Mara decides what a successful repair means for her own work.",
                reader_after="The screen's shifting angle has uses outside the mystery.",
                source_item_id="mara",
                source_evidence="Mara tests the repair in changing light.",
                source_interpretation="Mara's test is a worthwhile accomplishment in its own right.",
            ),
        ),
    )


def test_host_agent_source_outline_is_bound_revisable_and_resumable(tmp_path):
    app, manifest = _ready_app(tmp_path)
    projection = app.projection()
    handoff = app.prepare_host_agent_source_outline(
        expected_session_version=projection.session_version,
        command_id="prepare-source-outline",
    )
    request = load_host_agent_request(tmp_path / handoff["request_path"])
    assert request.request_id == handoff["request_id"]
    assert request.settings["source_manifest_sha256"] == manifest.manifest_sha256
    assert request.settings["accepted_inputs_fingerprint"]
    response = build_host_agent_response(
        request, _outline_output(manifest).model_dump_json()
    ).model_dump()
    projection = app.complete_host_agent_source_outline(
        expected_session_version=handoff["expected_session_version"],
        command_id="complete-source-outline",
        response_payload=response,
    )
    proposal = projection.continuation.outline_proposal
    assert proposal is not None
    assert len(proposal.chapters) == 2
    assert proposal.chapters[0].source_heading is None
    assert proposal.source_manifest_sha256 == manifest.manifest_sha256
    assert proposal.alternative_readings == ("A mystery of changing views.", "A story of several valuable uses.")
    assert not projection.continuation.outline_accepted

    revised_chapter = proposal.chapters[1].model_copy(update={"purpose": "Mara tests the repair on her own terms."})
    projection = app.revise_outline(
        expected_session_version=projection.session_version,
        command_id="revise-source-outline",
        chapters=[proposal.chapters[0].model_dump(mode="json"), revised_chapter.model_dump(mode="json")],
    )
    assert projection.continuation.outline_proposal.chapters[1].purpose == "Mara tests the repair on her own terms."
    assert len(projection.continuation.outline_history) == 1
    resumed = BeginnerWorkspaceApplication(tmp_path, "book7-outline").projection()
    assert resumed.continuation.outline_proposal == projection.continuation.outline_proposal
    assert not resumed.continuation.outline_accepted


def test_source_derived_chapter_plan_and_draft_keep_only_its_exact_source(tmp_path):
    app, manifest = _ready_app(tmp_path)
    handoff = app.prepare_host_agent_source_outline(
        expected_session_version=app.projection().session_version,
        command_id="prepare-chapter-source-outline",
    )
    request = load_host_agent_request(tmp_path / handoff["request_path"])
    response = build_host_agent_response(request, _outline_output(manifest).model_dump_json()).model_dump()
    projection = app.complete_host_agent_source_outline(
        expected_session_version=handoff["expected_session_version"],
        command_id="complete-chapter-source-outline",
        response_payload=response,
    )
    projection = app.accept_outline(
        expected_session_version=projection.session_version,
        command_id="accept-chapter-source-outline",
    )
    projection = app.propose_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="propose-source-chapter-plan",
    )
    chapter_plan = projection.continuation.chapter_plan
    assert chapter_plan is not None
    assert chapter_plan.reader_knows == "The request begins an inquiry without naming a responsible person."
    assert chapter_plan.reader_feels == "The screen has moved, but its cause remains open."
    assert "The screen's changed arrangement is visible" in chapter_plan.recommended_shape
    assert "Inez's request begins an inquiry" in chapter_plan.recommended_shape
    projection = app.accept_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="accept-source-chapter-plan",
    )
    projection = app.propose_scene_plans(
        expected_session_version=projection.session_version,
        command_id="propose-source-scene-plan",
    )
    scene = projection.continuation.scene_plans[0]
    assert scene.source_manifest_sha256 == manifest.manifest_sha256
    assert scene.source_item_id == "room-at-four"
    assert scene.source_cartographer_scene is not None
    assert scene.source_cartographer_scene["summary"] == "Inez asks to examine the hinge."
    assert scene.source_evidence == "May I look at the hinge?"
    assert scene.source_interpretation == "The request begins an inquiry without naming a responsible person."
    assert "prior story assumption" not in scene.entry_state
    assert "The order and cause" not in scene.entry_state

    projection = app.accept_scene_plans(
        expected_session_version=projection.session_version,
        command_id="accept-source-scene-plan",
    )
    projection = app.prepare_draft_handoff(
        expected_session_version=projection.session_version,
        command_id="prepare-source-draft-handoff",
    )
    projection = app.seed_blueprint(
        expected_session_version=projection.session_version,
        command_id="seed-source-blueprint",
    )
    prepared = app.prepare_host_agent_chapter_drafting(
        expected_session_version=projection.session_version,
        command_id="prepare-source-chapter-draft",
    )
    draft_request = load_host_agent_request(prepared.request_path)
    assert manifest.manifest_sha256 in draft_request.user
    assert "room-at-four" in draft_request.user
    assert "May I look at the hinge?" in draft_request.user
    assert '"excerpt_content_sha256"' in draft_request.user
    assert "A Softer Light" not in draft_request.user
    assert "Mara tests the repair in changing light." not in draft_request.user


def test_host_agent_source_outline_prepare_retry_recovers_exact_packet(tmp_path):
    app, _manifest = _ready_app(tmp_path)
    version = app.projection().session_version
    first = app.prepare_host_agent_source_outline(
        expected_session_version=version,
        command_id="recover-source-outline-request",
    )
    second = app.prepare_host_agent_source_outline(
        expected_session_version=version,
        command_id="recover-source-outline-request",
    )
    assert second == first
    persisted = load_host_agent_request(tmp_path / first["request_path"])
    assert persisted.request_sha256 == first["request_sha256"]


def test_host_agent_source_outline_served_prepare_and_complete(tmp_path):
    _app, manifest = _ready_app(tmp_path)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    base = f"http://127.0.0.1:{server.port}"

    def post(path, payload):
        request = Request(
            base + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    try:
        status, handoff = post(
            "/api/beginner/workspaces/book7-outline/outline/host-agent/prepare",
            {
                "expected_session_version": _app.projection().session_version,
                "command_id": "served-source-outline",
            },
        )
        assert status == 202
        request = load_host_agent_request(tmp_path / handoff["request_path"])
        assert request.request_sha256 == handoff["request_sha256"]
        response = build_host_agent_response(
            request, _outline_output(manifest).model_dump_json()
        ).model_dump()
        status, projection = post(
            "/api/beginner/workspaces/book7-outline/outline/host-agent/complete",
            {
                "expected_session_version": handoff["expected_session_version"],
                "command_id": "served-source-outline-complete",
                "response": response,
            },
        )
        assert status == 200
        assert projection["continuation"]["outline_proposal"]["source_manifest_sha256"] == manifest.manifest_sha256
        assert projection["continuation"]["outline_accepted"] is False
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_host_agent_source_outline_refuses_stale_manifest_and_superseded_request(tmp_path):
    app, manifest = _ready_app(tmp_path)
    projection = app.projection()
    handoff = app.prepare_host_agent_source_outline(
        expected_session_version=projection.session_version,
        command_id="prepare-stale-outline",
    )
    request = load_host_agent_request(tmp_path / handoff["request_path"])
    response = build_host_agent_response(request, _outline_output(manifest).model_dump_json()).model_dump()
    app.prepare_host_agent_source_outline(
        expected_session_version=projection.session_version,
        command_id="prepare-newer-outline",
    )
    with pytest.raises(BeginnerWorkspaceError, match="different request|superseded"):
        app.complete_host_agent_source_outline(
            expected_session_version=handoff["expected_session_version"],
            command_id="complete-old-outline",
            response_payload=response,
        )


def test_host_agent_source_outline_refuses_changed_saved_source(tmp_path):
    app, manifest = _ready_app(tmp_path)
    projection = app.projection()
    handoff = app.prepare_host_agent_source_outline(
        expected_session_version=projection.session_version,
        command_id="prepare-changed-source-outline",
    )
    request = load_host_agent_request(tmp_path / handoff["request_path"])
    response = build_host_agent_response(
        request, _outline_output(manifest).model_dump_json()
    ).model_dump()

    changed_canvas = _canvas(revision=2)
    changed_items = list(changed_canvas.items)
    changed_items[1] = changed_items[1].model_copy(
        update={"content": "Inez now accuses the neighbors before inspecting the hinge."}
    )
    changed_canvas = changed_canvas.model_copy(update={"items": changed_items})
    changed_manifest = build_literary_source_manifest(
        changed_canvas,
        expected_revision=2,
        item_ids=[item.id for item in changed_canvas.items],
        scope="book",
    )
    source_path = tmp_path / ".auteur" / "beginner" / "workspaces" / "book7-outline" / "literary-source.json"
    source_path.write_text(changed_manifest.model_dump_json(indent=2), encoding="utf-8")

    with pytest.raises(BeginnerConcurrencyError, match="source changed"):
        app.complete_host_agent_source_outline(
            expected_session_version=handoff["expected_session_version"],
            command_id="complete-changed-source-outline",
            response_payload=response,
        )
    assert app.projection().continuation.outline_proposal is None
