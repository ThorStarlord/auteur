from __future__ import annotations

import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.persistence import BeginnerPersistenceError
from auteur.beginner.literary_formalization import (
    build_literary_source_manifest,
    load_literary_source,
    persist_literary_source,
)
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas


def _canvas(revision: int = 4) -> WorkingCanvas:
    vision = CanvasItem(id="story-vision", kind="note", title="Story Vision", content="A finite story about a crossing.")
    chapter = CanvasItem(
        id="chapter-one", kind="scene", title="I. The first crossing", content="Sorrel finds a blue thread.",
        scene_intent="Preserve wonder and uncertainty.",
    )
    return WorkingCanvas(
        canvas_id="observatory-working",
        revision=revision,
        items=[vision, chapter],
        positions={"story-vision": CanvasPosition(x=0, y=0), "chapter-one": CanvasPosition(x=0, y=100)},
    )


def test_formalization_manifest_preserves_selected_working_sources_and_scope():
    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["story-vision", "chapter-one"], scope="book",
    )

    assert manifest.scope == "book"
    assert manifest.canvas_revision == 4
    assert [item.item_id for item in manifest.items] == ["story-vision", "chapter-one"]
    assert manifest.items[1].canvas_item.content == "Sorrel finds a blue thread."
    assert manifest.items[1].canvas_item.scene_intent == "Preserve wonder and uncertainty."
    assert manifest.manifest_sha256


def test_formalization_refuses_a_canvas_changed_after_source_inspection():
    with pytest.raises(ValueError, match="changed after inspection"):
        build_literary_source_manifest(
            _canvas(revision=5), expected_revision=4, item_ids=["story-vision"], scope="book",
        )


def test_formalization_manifest_detects_tampered_source_content():
    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["story-vision"], scope="book",
    )
    payload = manifest.model_dump(mode="json")
    payload["items"][0]["canvas_item"]["content"] = "different text"
    with pytest.raises(ValueError, match="content hash does not match"):
        type(manifest).model_validate_json(__import__("json").dumps(payload), strict=True)


def test_formalization_sidecar_survives_resume_and_rejects_replacement(tmp_path):
    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["story-vision"], scope="book",
    )
    persist_literary_source(tmp_path, "observatory-working", manifest)
    assert load_literary_source(tmp_path, "observatory-working") == manifest
    with pytest.raises(ValueError, match="different Studio source snapshot"):
        persist_literary_source(
            tmp_path,
            "observatory-working",
            build_literary_source_manifest(
                _canvas(), expected_revision=4, item_ids=["chapter-one"], scope="chapter",
            ),
        )


def test_interrupted_project_creation_recovers_the_exact_source_intent(tmp_path):
    import hashlib

    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["story-vision", "chapter-one"], scope="book",
    )
    app = BeginnerWorkspaceApplication(tmp_path, "observatory-working")
    premise = "A finite story about a crossing."
    intent = {
        "operation": "create_workspace",
        "project_id": "observatory-working",
        "guidance_genre": "generic",
        "premise_sha256": hashlib.sha256(premise.encode("utf-8")).hexdigest(),
        "literary_source_sha256": manifest.manifest_sha256,
    }
    app.receipt_store.begin("interrupted-create", "create_workspace", operation_intent=intent)

    created = app.create_workspace(
        command_id="interrupted-create",
        project_id="observatory-working",
        premise=premise,
        guidance_genre="generic",
        literary_source=manifest.model_dump(mode="json"),
    )
    assert created.project_id == "observatory-working"
    assert load_literary_source(tmp_path, "observatory-working") == manifest
    assert app.receipt_store.load("interrupted-create").status == "complete"

    replay = app.create_workspace(
        command_id="interrupted-create",
        project_id="observatory-working",
        premise=premise,
        guidance_genre="generic",
        literary_source=manifest.model_dump(mode="json"),
    )
    assert replay.session_version == created.session_version
    changed = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["chapter-one"], scope="chapter",
    )
    with pytest.raises(BeginnerPersistenceError, match="intent conflict"):
        app.create_workspace(
            command_id="interrupted-create",
            project_id="observatory-working",
            premise=premise,
            guidance_genre="generic",
            literary_source=changed.model_dump(mode="json"),
        )


def test_source_creation_collision_does_not_attach_material_to_an_existing_project(tmp_path):
    app = BeginnerWorkspaceApplication(tmp_path, "observatory-working")
    original = app.create_workspace(
        command_id="create-original-project",
        project_id="existing-project",
        premise="The existing project has no Studio source.",
        guidance_genre="generic",
    )
    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["story-vision", "chapter-one"], scope="book",
    )

    with pytest.raises(BeginnerPersistenceError, match="session already exists"):
        app.create_workspace(
            command_id="create-source-project-collision",
            project_id="new-project",
            premise="A separate source-led Project.",
            guidance_genre="generic",
            literary_source=manifest.model_dump(mode="json"),
        )

    assert app.session_store.load() == original
    assert load_literary_source(tmp_path, "observatory-working") is None
    assert not app.receipt_store.receipt_path("create-source-project-collision").exists()
