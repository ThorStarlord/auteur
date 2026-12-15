from __future__ import annotations

import json
import shlex
from pathlib import Path
from urllib.request import Request, urlopen

import pytest
import yaml

from auteur.beginner.application import BeginnerWorkspaceApplication, BeginnerWorkspaceError
from auteur.beginner.chapter_generation import main as chapter_generation_main
from auteur.beginner.contracts import AcceptedMilestoneReference, RevisionRef
from auteur.beginner.drafting import accept_beginner_chapter
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.expression import BookExpressionStore, ChapterExpressionStore, ExpressionStore
from auteur.narrative_realization.loader.scene_loader import SceneLoader
from auteur.host_agent import (
    build_host_agent_response,
    load_host_agent_request,
    write_host_agent_response,
)
from auteur.identity import compile_to_blueprint
from auteur.project import Project
from auteur.provenance import ArtifactStore, Lifecycle
from auteur.status import format_status, gather_status
from auteur.workflow.engine import WorkflowEngine, _normalize_windows_paths


def _workspace(
    root: Path,
    *,
    cartographer_outline: dict | None = None,
) -> BeginnerWorkspaceApplication:
    identity = BeginnerWorkspaceApplication._default_identity()
    Project.init(root, compile_to_blueprint(identity))
    identity.to_yaml(root / "story_identity.yaml")
    (root / "bible.json").unlink()
    if cartographer_outline is not None:
        (root / "cartographer_outline.yaml").write_text(
            yaml.safe_dump(cartographer_outline, sort_keys=False),
            encoding="utf-8",
        )

    app = BeginnerWorkspaceApplication(root, "discovery-workspace")
    app.create_workspace(
        command_id="create-discovery-workspace",
        project_id="discovery-project",
        premise="A locked room hides a kindness mistaken for betrayal.",
    )
    session = app.session_store.load()
    accepted = [
        AcceptedMilestoneReference(
            milestone_id="story_identity",
            revision=RevisionRef(artifact_id="story_identity", revision=1),
            fingerprint="accepted-identity-v1",
        ),
        AcceptedMilestoneReference(
            milestone_id="whole_story_structure",
            revision=RevisionRef(artifact_id="blueprint", revision=1),
            fingerprint="accepted-structure-v1",
        ),
    ]
    app.session_store.update(
        session.session_version,
        lambda current: current.model_copy(update={"accepted_milestones": accepted}),
    )
    projection = app.projection()
    for method, command_id in (
        (app.propose_outline, "outline-proposal"),
        (app.accept_outline, "outline-acceptance"),
        (app.propose_chapter_plan, "chapter-plan-proposal"),
        (app.accept_chapter_plan, "chapter-plan-acceptance"),
        (app.propose_scene_plans, "scene-plan-proposal"),
        (app.accept_scene_plans, "scene-plan-acceptance"),
        (app.prepare_draft_handoff, "draft-handoff"),
    ):
        projection = method(
            expected_session_version=projection.session_version,
            command_id=command_id,
        )
    return app


def test_cartographer_scene_ids_are_mapped_to_chapter_scene_ids(tmp_path: Path) -> None:
    root = tmp_path / "project"
    source_outline = {
        "title": "A choice about what to share",
        "total_chapters": 1,
        "chapters": [
            {
                "index": 1,
                "scope": "chapter",
                "chapter_index": 1,
                "chapter_summary": "The mapmaker prepares a bounded route copy.",
                "scenes": [
                    {
                        "scene_id": "opening-record",
                        "pov_character": "Mapmaker",
                        "location": "Chart room",
                        "summary": "The mapmaker separates dated marks from blank stretches.",
                        "key_events": ["Compare dated marks", "Mark the unknown gaps"],
                        "character_state_changes": [],
                        "arc_advancements": [],
                        "estimated_tension": 3,
                        "emotional_tone": "quiet unease",
                    },
                    {
                        "scene_id": "festival-request",
                        "pov_character": "Mapmaker",
                        "location": "Festival table",
                        "summary": "The sibling asks for the old route.",
                        "key_events": ["Receive the request", "Offer a bounded copy"],
                        "character_state_changes": [],
                        "arc_advancements": [],
                        "estimated_tension": 3,
                        "emotional_tone": "cautious trust",
                    },
                ],
                "arc_pushes": [],
                "contract_compliance": [],
                "expected_elements_touched": [],
                "forbidden_tropes_avoided": [],
                "estimated_chapter_tension": 3,
                "thematic_reinforcement": "Share evidence while preserving uncertainty.",
                "conflict_report": None,
            }
        ],
    }
    app = _workspace(root, cartographer_outline=source_outline)
    chapter_dir = root / "chapters" / "01"
    chapter_dir.mkdir(parents=True, exist_ok=True)
    split_outline_path = chapter_dir / "outline.yaml"
    split_outline_path.write_text(
        yaml.safe_dump(source_outline["chapters"][0], sort_keys=False),
        encoding="utf-8",
    )

    prepared = app.prepare_host_agent_chapter_structure(
        expected_session_version=app.projection().session_version
    )
    chapter_outline = yaml.safe_load(prepared.chapter_outline_path.read_text(encoding="utf-8"))
    preserved_cartographer_outline = yaml.safe_load(
        (chapter_dir / "cartographer_outline.yaml").read_text(encoding="utf-8")
    )

    assert preserved_cartographer_outline == source_outline["chapters"][0]
    assert chapter_outline["source_provenance"]["scene_id_map"] == {
        "opening-record": "scene_01_01",
        "festival-request": "scene_01_02",
    }
    assert [scene["summary"] for scene in chapter_outline["scenes"]] == [
        "The mapmaker separates dated marks from blank stretches.",
        "The sibling asks for the old route.",
    ]
    assert chapter_outline["source_provenance"]["cartographer_outline_ref"] == (
        "cartographer_outline.yaml#chapter-1"
    )

    request = app.prepare_host_agent_chapter_drafting(
        expected_session_version=app.projection().session_version,
        command_id="cartographer-chapter-draft-request",
    )

    assert request.request_path.is_file()
    assert load_host_agent_request(request.request_path).request_sha256 == request.request_sha256


def test_status_and_workflow_continue_from_one_ready_beginner_workspace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "project with spaces"
    app = _workspace(root)
    version = app.session_store.load().session_version
    session_path = app.session_store.session_path
    session_bytes = session_path.read_bytes()
    identity_bytes = (root / "story_identity.yaml").read_bytes()
    blueprint_bytes = (root / "blueprint.yaml").read_bytes()

    status = gather_status(root)

    workspace = status["beginner_workspace"]
    assert workspace["status"] == "chapter_draft_ready"
    assert workspace["workspace_id"] == app.workspace_id
    assert workspace["session_version"] == version
    assert workspace["chapter_index"] == 1
    assert status["suggested_command"] == workspace["suggested_command"]
    assert "python -m auteur.beginner.chapter_generation" in workspace["suggested_command"]
    assert "--workspace-id discovery-workspace" in workspace["suggested_command"]
    assert f"--expected-session-version {version}" in workspace["suggested_command"]
    rendered_status = format_status(status)
    assert "Beginner workspace:" in rendered_status
    assert workspace["suggested_command"] in rendered_status
    assert session_path.read_bytes() == session_bytes

    workflow = WorkflowEngine(root).analyze().to_dict()
    action = next(
        item
        for item in workflow["actions"]
        if item["label"] == "Prepare Chapter 1 from accepted Beginner plans"
    )
    assert action["command"] == workspace["suggested_command"]
    assert action["authority"] == "candidate_generation"
    assert action["auto_executable"] is False
    assert not any(
        item["label"] in {"Draft first chapter", "Compile chapter outlines"}
        for item in workflow["actions"]
    )
    assert session_path.read_bytes() == session_bytes

    command_parts = shlex.split(_normalize_windows_paths(workspace["suggested_command"]))
    assert command_parts[:3] == [
        "python",
        "-m",
        "auteur.beginner.chapter_generation",
    ]
    assert chapter_generation_main(command_parts[3:]) == 0
    output = json.loads(capsys.readouterr().out)
    request = load_host_agent_request(Path(output["request_path"]))
    assert request.role == "chapter_generation"
    assert (root / "story_identity.yaml").read_bytes() == identity_bytes
    assert (root / "blueprint.yaml").read_bytes() == blueprint_bytes
    assert session_path.read_bytes() == session_bytes
    assert not (root / "chapters" / "01" / "final.md").exists()


def test_studio_source_is_available_to_the_existing_chapter_request_owner(tmp_path: Path) -> None:
    from auteur.beginner.literary_formalization import build_literary_source_manifest, persist_literary_source
    from auteur.beginner.post_draft import project_draft_review
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition, CanvasStore

    root = tmp_path / "source-bound-project"
    app = _workspace(root)
    store = CanvasStore(root, app.workspace_id)
    canvas = store.create()
    canvas = store.apply(
        "create-item",
        expected_revision=canvas.revision,
        command_id="source-item",
        payload={
            "item": CanvasItem(
                id="story-vision", kind="note", title="Story Vision",
                content="A finite crossing story with unresolved wonder.",
            ).model_dump(mode="json"),
            "position": CanvasPosition(x=0, y=0).model_dump(mode="json"),
        },
    )
    manifest = build_literary_source_manifest(
        canvas,
        expected_revision=canvas.revision,
        item_ids=["story-vision"],
        scope="book",
    )
    persist_literary_source(root, app.workspace_id, manifest)

    request = app.prepare_host_agent_chapter_drafting(
        expected_session_version=app.projection().session_version,
        command_id="source-aware-chapter-request",
    )
    host_request = load_host_agent_request(request.request_path)
    assert "working_literary_source" in host_request.user
    assert "A finite crossing story with unresolved wonder." in host_request.user
    assert manifest.manifest_sha256 in host_request.user
    assert "not accepted narrative fact" in host_request.user
    assert (root / "story_identity.yaml").is_file()
    assert not (root / "chapters" / "01" / "final.md").exists()

    response = build_host_agent_response(
        host_request,
        "Sorrel followed the blue thread only as far as the crossing, then stopped where its end disappeared beneath the grass.",
    )
    completed = app.complete_host_agent_chapter_generation(
        expected_session_version=app.projection().session_version,
        command_id="source-aware-chapter-request",
        response_payload=response,
    )
    review = project_draft_review(root, 1)
    assert completed.draft_path == root / "chapters" / "01" / review.source_draft
    assert "blue thread" in (review.draft_text or "")
    assert review.accepted is False
    assert (root / "chapters" / "01" / "final.md").exists() is False


def test_chapter_response_is_refused_when_saved_studio_source_changes(tmp_path: Path) -> None:
    from auteur.beginner.literary_formalization import build_literary_source_manifest, persist_literary_source
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition, CanvasStore

    root = tmp_path / "source-change-project"
    app = _workspace(root)
    store = CanvasStore(root, app.workspace_id)
    canvas = store.create()
    canvas = store.apply(
        "create-item",
        expected_revision=canvas.revision,
        command_id="create-source-item",
        payload={
            "item": CanvasItem(
                id="story-vision", kind="note", title="Story Vision",
                content="A crossing story whose ending remains open.",
            ).model_dump(mode="json"),
            "position": CanvasPosition(x=0, y=0).model_dump(mode="json"),
        },
    )
    manifest = build_literary_source_manifest(
        canvas, expected_revision=canvas.revision, item_ids=["story-vision"], scope="book",
    )
    persist_literary_source(root, app.workspace_id, manifest)
    request = app.prepare_host_agent_chapter_drafting(
        expected_session_version=app.projection().session_version,
        command_id="source-change-chapter-request",
    )
    host_request = load_host_agent_request(request.request_path)
    response = build_host_agent_response(
        host_request, "The crossing opened into a field of blue grass, and Sorrel did not know who had planted it."
    )

    changed_canvas = store.apply(
        "update-item",
        expected_revision=canvas.revision,
        command_id="revise-source-item",
        payload={"item": canvas.items[0].model_copy(update={"content": "A crossing story with a newly chosen ending."}).model_dump(mode="json")},
    )
    changed_manifest = build_literary_source_manifest(
        changed_canvas,
        expected_revision=changed_canvas.revision,
        item_ids=["story-vision"],
        scope="book",
    )
    source_path = root / ".auteur" / "beginner" / "workspaces" / app.workspace_id / "literary-source.json"
    source_path.write_text(changed_manifest.model_dump_json(indent=2), encoding="utf-8")

    with pytest.raises(BeginnerWorkspaceError, match="response is stale because story context changed"):
        app.complete_host_agent_chapter_generation(
            expected_session_version=app.projection().session_version,
            command_id="source-change-chapter-request",
            response_payload=response,
        )
    assert not (root / "chapters" / "01" / "draft_v1.md").exists()
    assert not (root / "chapters" / "01" / "final.md").exists()


def test_status_does_not_choose_between_beginner_workspaces(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _workspace(root)
    other = BeginnerWorkspaceApplication(root, "other-workspace")
    other.create_workspace(
        command_id="create-other-workspace",
        project_id="other-project",
        premise="A second story with a different premise.",
    )
    (root / "chapters" / "01").mkdir(parents=True)

    status = gather_status(root)

    assert status["beginner_workspace"]["status"] == "ambiguous"
    assert set(status["beginner_workspace"]["workspace_ids"]) == {
        "discovery-workspace",
        "other-workspace",
    }
    assert status["suggested_command"] is None
    assert "choose a workspace" in format_status(status)


def test_accepted_beginner_chapter_suppresses_its_stale_generation_handoff(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    version = app.projection().session_version
    prepared = app.prepare_host_agent_chapter_generation(
        expected_session_version=version,
        command_id="accepted-chapter-handoff",
    )
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(
        request,
        "Lysa recorded what the outer post showed without deciding what the chart meant.",
    )
    app.complete_host_agent_chapter_generation(
        expected_session_version=version,
        command_id="accepted-chapter-handoff",
        response_payload=response.model_dump(),
    )
    accept_latest_chapter(
        root,
        1,
        command_id="accept-beginner-chapter",
        owner=accept_beginner_chapter,
    )

    status = gather_status(root)

    workspace = status["beginner_workspace"]
    assert workspace["status"] == "chapter_accepted"
    assert workspace.get("suggested_command") is None
    assert status["suggested_command"] is None

    workflow = WorkflowEngine(root).analyze().to_dict()
    assert not any(
        item["label"] == "Prepare Chapter 1 from accepted Beginner plans"
        for item in workflow["actions"]
    )


def test_accepted_discovery_plans_reach_real_chapter_request_without_fake_canon(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    identity_bytes = (root / "story_identity.yaml").read_bytes()
    blueprint_bytes = (root / "blueprint.yaml").read_bytes()

    prepared = app.prepare_host_agent_chapter_generation(
        expected_session_version=app.projection().session_version,
        command_id="discovery-chapter-1",
    )

    request = load_host_agent_request(prepared.request_path)
    receipt = json.loads(prepared.receipt_path.read_text(encoding="utf-8"))
    assert request.role == "chapter_generation"
    assert "A locked room hides a kindness" in request.user
    assert "Respond to the chapter's immediate pressure." in request.user
    assert receipt["planning_source"]["workspace_id"] == app.workspace_id
    assert receipt["planning_source"]["handoff_source_fingerprint"]
    assert receipt["planning_source"]["continuation_fingerprint"]
    assert (root / "bible.json").is_file()
    assert not (root / "chapters" / "01" / "outline.yaml").exists()
    assert not (root / "chapters" / "01" / "scenes").exists()
    assert not (root / "chapters" / "01" / "draft_v1.md").exists()
    assert not (root / "chapters" / "01" / "final.md").exists()
    assert (root / "story_identity.yaml").read_bytes() == identity_bytes
    assert (root / "blueprint.yaml").read_bytes() == blueprint_bytes


def test_served_blueprint_seed_unlocks_chapter_planning_without_changing_identity(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    identity_path = root / "story_identity.yaml"
    identity_bytes = identity_path.read_bytes()
    ArtifactStore(root).accept(identity_path, "story_identity", accepted_by="simulated-author")
    (root / "blueprint.yaml").unlink()

    initial = app.projection()
    assert "seed-blueprint" in initial.available_actions
    assert "propose-outline" not in initial.available_actions

    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        payload = {
            "workspace_id": app.workspace_id,
            "expected_session_version": initial.session_version,
            "command_id": "seed-blueprint-before-chapter",
            "payload": {},
        }
        request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/workspaces/{app.workspace_id}"
            "/commands/seed-blueprint",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            projected = json.loads(response.read().decode("utf-8"))

        assert (root / "blueprint.yaml").is_file()
        assert "prepare-host-agent-chapter" in projected["available_actions"]
        assert "seed-blueprint" not in projected["available_actions"]
        assert identity_path.read_bytes() == identity_bytes
        assert ArtifactStore(root).status(identity_path, "story_identity").lifecycle is Lifecycle.ACCEPTED

        handoff_payload = {
            "expected_session_version": projected["session_version"],
            "command_id": "chapter-request-after-blueprint-seed",
        }
        handoff_request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/workspaces/{app.workspace_id}"
            "/chapter-generation/prepare",
            data=json.dumps(handoff_payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urlopen(handoff_request) as response:
            chapter_handoff = json.loads(response.read().decode("utf-8"))
        chapter_request = load_host_agent_request(root / chapter_handoff["request_path"])
        assert chapter_request.request_sha256 == chapter_handoff["request_sha256"]
        assert chapter_request.role == "chapter_generation"
        assert (root / "chapters" / "01" / "outline.yaml").is_file()
        assert (root / "chapters" / "01" / "scenes" / "scene_01_01.yaml").is_file()
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_missing_blueprint_blocks_chapter_projection_before_writing_files(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    (root / "blueprint.yaml").unlink()

    with pytest.raises(BeginnerWorkspaceError, match="auteur blueprint seed story_identity.yaml"):
        app.prepare_host_agent_chapter_drafting(
            expected_session_version=app.projection().session_version,
            command_id="missing-blueprint-chapter",
        )

    assert not (root / "chapters" / "01" / "outline.yaml").exists()
    assert not (root / "chapters" / "01" / "scenes").exists()


def test_blueprint_seed_never_overwrites_an_existing_blueprint(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    blueprint_path = root / "blueprint.yaml"
    original = blueprint_path.read_bytes()

    with pytest.raises(BeginnerWorkspaceError, match="already exists"):
        app.seed_blueprint(
            expected_session_version=app.projection().session_version,
            command_id="preserve-existing-blueprint",
        )

    assert blueprint_path.read_bytes() == original


def test_chapter_response_is_rejected_when_accepted_upstream_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    prepared = app.prepare_host_agent_chapter_generation(
        expected_session_version=app.projection().session_version,
        command_id="stale-discovery-chapter",
    )
    response = build_host_agent_response(
        load_host_agent_request(prepared.request_path),
        "The Working draft follows the accepted scene plan.",
    )

    session = app.session_store.load()
    identity_ref = session.accepted_milestones[0].model_copy(
        update={"fingerprint": "changed-identity-v2"}
    )
    app.session_store.update(
        session.session_version,
        lambda current: current.model_copy(
            update={"accepted_milestones": [identity_ref, *current.accepted_milestones[1:]]}
        ),
    )

    with pytest.raises(BeginnerWorkspaceError, match="stale|changed"):
        app.complete_host_agent_chapter_generation(
            expected_session_version=app.projection().session_version,
            command_id="stale-discovery-chapter",
            response_payload=response,
        )
    assert not (root / "chapters" / "01" / "draft_v1.md").exists()


def test_current_host_response_becomes_working_draft_for_existing_chapter_owner(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    prepared = app.prepare_host_agent_chapter_generation(
        expected_session_version=app.projection().session_version,
        command_id="complete-discovery-chapter",
    )
    response = build_host_agent_response(
        load_host_agent_request(prepared.request_path),
        "The brass key warmed in Mara's hand as the locked room answered with a second knock.",
    )

    completed = app.complete_host_agent_chapter_generation(
        expected_session_version=app.projection().session_version,
        command_id="complete-discovery-chapter",
        response_payload=response,
    )

    assert completed.draft_path.is_file()
    assert completed.draft_path.read_text(encoding="utf-8").startswith("The brass key")
    assert not (root / "chapters" / "01" / "final.md").exists()

    session = app.session_store.load()
    identity_ref = session.accepted_milestones[0].model_copy(
        update={"fingerprint": "later-identity-v2"}
    )
    app.session_store.update(
        session.session_version,
        lambda current: current.model_copy(
            update={"accepted_milestones": [identity_ref, *current.accepted_milestones[1:]]}
        ),
    )
    replay = app.complete_host_agent_chapter_generation(
        expected_session_version=app.projection().session_version,
        command_id="complete-discovery-chapter",
        response_payload=response,
    )
    assert replay.draft_path == completed.draft_path
    assert replay.candidate_sha256 == completed.candidate_sha256
    assert not (root / "chapters" / "01" / "draft_v2.md").exists()


def test_supported_chapter_owner_cli_prepares_from_beginner_workspace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)

    result = chapter_generation_main([
        "--project", str(root),
        "--chapter", "1",
        "--workspace-id", app.workspace_id,
        "--expected-session-version", str(app.projection().session_version),
        "prepare",
        "--command-id", "cli-discovery-chapter",
    ])

    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["request_path"].endswith("cli-discovery-chapter.request.json")
    request = load_host_agent_request(Path(output["request_path"]))
    assert request.role == "chapter_generation"


def test_accepted_beginner_plans_project_as_unaccepted_chapter_and_scene_artifacts(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    accepted_before = app.session_store.load().model_dump(mode="json")

    projected = app.prepare_host_agent_chapter_structure(
        expected_session_version=app.projection().session_version,
    )
    replayed = app.prepare_host_agent_chapter_structure(
        expected_session_version=app.projection().session_version,
    )

    outline_path = Path(projected.chapter_outline_path)
    scene_path = Path(projected.scene_paths[0])
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    scene = SceneLoader().load_scene(str(scene_path))
    source_scene = app.session_store.load().continuation.scene_plans[0]
    assert outline["chapter_summary"] == app.session_store.load().continuation.chapter_plan.what_changes
    assert outline["source_provenance"]["workspace_id"] == app.workspace_id
    assert outline["source_provenance"]["continuation_fingerprint"]
    assert outline["scenes"][0]["scene_id"] == "scene_01_01"
    assert outline["scenes"][0]["source_scene_id"] == source_scene.scene_id
    assert scene.id == "scene_01_01"
    assert scene.chapter_id == "chapter_01"
    assert scene.status.value == "incomplete"
    assert scene.goal.objective == source_scene.immediate_goal
    assert scene.opposition.pressure == source_scene.conflict
    assert scene.outcome.consequences == [source_scene.ending_state]
    assert projected.continuation_fingerprint in scene.notes
    assert ArtifactStore(root).status(outline_path, "chapter_outline").lifecycle is Lifecycle.DRAFT
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
    assert app.session_store.load().model_dump(mode="json") == accepted_before
    assert replayed == projected


def test_browser_chapter_handoff_rejects_an_unsafe_command_before_projection(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)

    with pytest.raises(BeginnerWorkspaceError, match="command_id"):
        app.prepare_host_agent_chapter_drafting(
            expected_session_version=app.projection().session_version,
            command_id="../unsafe",
        )

    assert not (root / "chapters" / "01" / "outline.yaml").exists()
    assert not (root / "chapters" / "01" / "scenes").exists()


def test_chapter_structure_projection_refuses_to_overwrite_an_existing_outline(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    outline_path = root / "chapters" / "01" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    outline_path.write_text("chapter_summary: an unrelated outline\n", encoding="utf-8")

    with pytest.raises(BeginnerWorkspaceError, match="already exists"):
        app.prepare_host_agent_chapter_structure(
            expected_session_version=app.projection().session_version,
        )

    assert list((outline_path.parent / "scenes").glob("*.yaml")) == []


def test_projected_plans_reach_expression_and_local_book_export_through_owners(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    projected = app.prepare_host_agent_chapter_structure(
        expected_session_version=app.projection().session_version,
    )
    outline_path = Path(projected.chapter_outline_path)
    scene_path = Path(projected.scene_paths[0])

    artifacts = ArtifactStore(root)
    artifacts.accept(outline_path, "chapter_outline", accepted_by="simulated-author")
    artifacts.accept(scene_path, "scene_realization", accepted_by="simulated-author")
    prose = "The ferry held to its rope while the harbor chart remained disputed."
    expressions = ExpressionStore(root)
    candidate = expressions.generate(scene_path, prose)
    expressions.accept(candidate.candidate_id, accepted_by="simulated-author")

    chapters = ChapterExpressionStore(root)
    chapter = chapters.compose("chapter_01")
    chapters.accept(chapter.artifact_id, accepted_by="simulated-author")
    books = BookExpressionStore(root)
    book = books.compose(["chapter_01"], title="A Working Book")
    export_path = books.export(book["book_expression_id"], tmp_path / "working-book.md")

    assert chapter.source_order == ["scene_01_01"]
    assert "The ferry held to its rope" in export_path.read_text(encoding="utf-8")
    assert "auteur:scene" not in export_path.read_text(encoding="utf-8")
    assert books.inspect(book["book_expression_id"])["freshness"] == "fresh"
    assert not (root / "book" / "expression" / "accepted.yaml").exists()


def test_served_host_agent_handoff_projects_accepted_plans_and_resumes_in_review(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        payload = {
            "expected_session_version": app.projection().session_version,
            "command_id": "browser-chapter-agent-1",
        }
        request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/workspaces/{app.workspace_id}/chapter-generation/prepare",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            prepared = json.loads(response.read().decode("utf-8"))

        host_request = load_host_agent_request(root / prepared["request_path"])
        assert host_request.request_sha256 == prepared["request_sha256"]
        assert host_request.role == "chapter_generation"
        assert "A locked room hides a kindness" in host_request.user
        assert (root / "chapters" / "01" / "outline.yaml").is_file()
        assert (root / "chapters" / "01" / "scenes" / "scene_01_01.yaml").is_file()
        response_payload = build_host_agent_response(
            host_request,
            "The brass key warmed in Mara's hand as the locked room answered with a second knock.",
            runtime="test-runtime",
            model="test-model",
        )
        response_path = root / prepared["response_path"]
        write_host_agent_response(response_path, response_payload)
        assert chapter_generation_main(
            [
                "--project", str(root),
                "--chapter", "1",
                "--workspace-id", app.workspace_id,
                "--expected-session-version", str(payload["expected_session_version"]),
                "complete",
                "--command-id", "browser-chapter-agent-1",
                "--response-file", str(response_path),
            ]
        ) == 0
        assert not (root / "chapters" / "01" / "final.md").exists()

        with urlopen(
            f"http://127.0.0.1:{server.port}/api/beginner/workspaces/{app.workspace_id}"
        ) as response:
            projection = json.loads(response.read().decode("utf-8"))
        assert projection["continuation"]["draft_status"] == "drafted"
        assert "review-chapter-1" in projection["available_actions"]

        with urlopen(f"http://127.0.0.1:{server.port}/api/beginner/chapters/1/review") as response:
            review = json.loads(response.read().decode("utf-8"))
        assert review["source_draft"] == "draft_v1.md"
        assert review["review_available"] is False
        assert review["review_error"] == "review artifact missing for draft_v1"
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_structure_projection_cli_requires_and_uses_current_beginner_workspace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)

    result = chapter_generation_main([
        "--project", str(root),
        "--chapter", "1",
        "--workspace-id", app.workspace_id,
        "--expected-session-version", str(app.projection().session_version),
        "project-structure",
    ])

    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["scene_id_map"] == {"scene-01-01": "scene_01_01"}
    assert Path(output["chapter_outline_path"]).is_file()
