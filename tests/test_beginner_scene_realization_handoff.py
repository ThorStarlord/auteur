from __future__ import annotations

import json
from pathlib import Path

from auteur.beginner.drafting import accept_beginner_chapter
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.beginner.scene_realization_handoff import (
    prepare_scene_realization_handoff,
    project_scene_realization_handoff,
)
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.provenance import ArtifactStore, Lifecycle

from tests.test_beginner_chapter_generation_handoff import _workspace


def _accepted_chapter_workspace(root: Path):
    app = _workspace(root)
    version = app.projection().session_version
    prepared = app.prepare_host_agent_chapter_drafting(
        expected_session_version=version,
        command_id="accepted-chapter-for-scene-realization",
    )
    response = build_host_agent_response(
        load_host_agent_request(prepared.request_path),
        "Mara copied the ledger entry before the ferry left. The mark did not identify its writer.",
    )
    app.complete_host_agent_chapter_generation(
        expected_session_version=version,
        command_id="accepted-chapter-for-scene-realization",
        response_payload=response.model_dump(),
    )
    accept_latest_chapter(
        root,
        1,
        command_id="accept-chapter-for-scene-realization",
        owner=accept_beginner_chapter,
    )
    return app


def test_projection_uses_accepted_chapter_and_scene_plan_sources(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)

    projection = project_scene_realization_handoff(app, chapter_index=1)

    assert projection["chapter_accepted"] is True
    assert projection["author_acceptance_required"] is True
    assert projection["outline_sha256"]
    assert projection["chapter_sha256"]
    assert [item["scene_id"] for item in projection["scenes"]] == ["scene_01_01"]
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    assert projection["scenes"][0]["scene_status"] == "incomplete"
    assert projection["scenes"][0]["status"] == Lifecycle.DRAFT.value
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
    assert projection["scenes"][0]["candidate"] is None


def test_prepare_binds_scene_proposal_to_accepted_plan_and_prose(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    scene_before = scene_path.read_bytes()

    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="first-scene-realization",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
        instruction="Preserve what remains unresolved.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    receipt_path = (
        root
        / ".auteur"
        / "beginner"
        / "scene_realization"
        / "chapter-01"
        / "scene_01_01"
        / "first-scene-realization.receipt.json"
    )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    replay = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="first-scene-realization",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
        instruction="Preserve what remains unresolved.",
    )

    assert request.role == "scene_realization"
    assert receipt["status"] == "awaiting_host_agent"
    assert receipt["outline_sha256"] in request.user
    assert receipt["chapter_sha256"] in request.user
    assert "Preserve what remains unresolved." in request.user
    assert replay["request_id"] == prepared["request_id"]
    assert scene_path.read_bytes() == scene_before
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
