from __future__ import annotations

import json
from pathlib import Path

import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication, BeginnerWorkspaceError
from auteur.beginner.chapter_generation import main as chapter_generation_main
from auteur.beginner.contracts import AcceptedMilestoneReference, RevisionRef
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.identity import compile_to_blueprint
from auteur.project import Project


def _workspace(root: Path) -> BeginnerWorkspaceApplication:
    identity = BeginnerWorkspaceApplication._default_identity()
    Project.init(root, compile_to_blueprint(identity))
    identity.to_yaml(root / "story_identity.yaml")
    (root / "bible.json").unlink()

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
