import hashlib
import json

import pytest

from auteur.beginner.chapter_generation import stage_imported_chapter_revision
from auteur.beginner.drafting import (
    accept_beginner_chapter,
    stage_studio_working_prose_draft as stage_studio_working_prose,
)
from auteur.beginner.literary_formalization import build_literary_source_manifest
from auteur.beginner.post_draft import accept_latest_chapter, project_draft_review
from auteur.beginner.server import _COMMAND_HANDLERS
from auteur.cli_handlers import handle_accept
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.project import Project
from tests.test_host_agent_source_outline import _canvas, _outline_output, _ready_app


def _ready_handoff_app(tmp_path):
    app, manifest = _ready_app(tmp_path)
    handoff = app.prepare_host_agent_source_outline(
        expected_session_version=app.projection().session_version,
        command_id="prepare-studio-prose-outline",
    )
    request = load_host_agent_request(tmp_path / handoff["request_path"])
    response = build_host_agent_response(
        request, _outline_output(manifest).model_dump_json()
    ).model_dump()
    projection = app.complete_host_agent_source_outline(
        expected_session_version=handoff["expected_session_version"],
        command_id="complete-studio-prose-outline",
        response_payload=response,
    )
    projection = app.accept_outline(
        expected_session_version=projection.session_version,
        command_id="accept-studio-prose-outline",
    )
    projection = app.propose_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="propose-studio-prose-chapter",
    )
    projection = app.accept_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="accept-studio-prose-chapter",
    )
    projection = app.propose_scene_plans(
        expected_session_version=projection.session_version,
        command_id="propose-studio-prose-scenes",
    )
    projection = app.accept_scene_plans(
        expected_session_version=projection.session_version,
        command_id="accept-studio-prose-scenes",
    )
    projection = app.prepare_draft_handoff(
        expected_session_version=projection.session_version,
        command_id="prepare-studio-prose-handoff",
    )
    projection = app.seed_blueprint(
        expected_session_version=projection.session_version,
        command_id="seed-studio-prose-blueprint",
    )
    return app, manifest, projection


def _source_item(manifest, item_id):
    return next(item for item in manifest.items if item.item_id == item_id)


def test_studio_command_is_registered() -> None:
    assert (
        _COMMAND_HANDLERS["use-studio-working-prose-draft"]
        == "stage_studio_working_prose_draft"
    )


def test_studio_working_prose_stages_exact_draft_and_keeps_existing_acceptance(tmp_path):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    source = _source_item(manifest, "room-at-four")
    planning_fingerprint = projection.continuation.draft_handoff.source_fingerprint

    staged = app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose",
        source_item_id="room-at-four",
    )

    draft = tmp_path / "chapters" / "01" / "draft_v1.md"
    assert staged.continuation.draft_status == "drafted"
    assert draft.read_text(encoding="utf-8") == source.canvas_item.content
    metadata = json.loads(
        (tmp_path / "chapters" / "01" / "draft_v1.meta.json").read_text(encoding="utf-8")
    )
    import_source = metadata["import_source"]
    assert import_source["source_kind"] == "studio_working_prose"
    assert import_source["manifest_sha256"] == manifest.manifest_sha256
    assert import_source["canvas_id"] == manifest.canvas_id
    assert import_source["canvas_revision"] == manifest.canvas_revision
    assert import_source["scope"] == "book"
    assert import_source["item_id"] == "room-at-four"
    assert import_source["item_content_sha256"] == source.content_sha256
    assert import_source["planning_fingerprint"] == planning_fingerprint
    assert metadata["planning_fingerprint"] == planning_fingerprint
    assert metadata["candidate_sha256"] == source.content_sha256

    review = project_draft_review(tmp_path, 1)
    assert review.accepted is False
    assert review.import_source == import_source
    assert review.planning_fingerprint == planning_fingerprint
    assert review.stale is False
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()

    accept_latest_chapter(
        tmp_path,
        1,
        command_id="accept-studio-prose",
        owner=accept_beginner_chapter,
    )
    assert (tmp_path / "chapters" / "01" / "final.md").read_text(encoding="utf-8") == (
        source.canvas_item.content
    )
    assert project_draft_review(tmp_path, 1).accepted is True


def test_studio_working_prose_refuses_a_changed_source_at_acceptance(tmp_path):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose-stale-source",
        source_item_id="room-at-four",
    )
    manifest_path = (
        tmp_path
        / ".auteur"
        / "beginner"
        / "workspaces"
        / manifest.canvas_id
        / "literary-source.json"
    )
    manifest_path.write_text(
        manifest_path.read_text(encoding="utf-8") + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="import source"):
        accept_latest_chapter(
            tmp_path,
            1,
            command_id="accept-studio-prose-stale-source",
            owner=accept_beginner_chapter,
        )
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()


def test_studio_working_prose_refuses_changed_planning_at_acceptance(tmp_path):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose-stale-planning",
        source_item_id="room-at-four",
    )
    outline = tmp_path / "chapters" / "01" / "outline.yaml"
    assert outline.is_file()
    outline.write_text(
        outline.read_text(encoding="utf-8") + "\n# plan changed after staging\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="story plan changed"):
        accept_latest_chapter(
            tmp_path,
            1,
            command_id="accept-studio-prose-stale-planning",
            owner=accept_beginner_chapter,
        )
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()


def test_studio_working_prose_stale_source_is_refused_by_cli_acceptance(tmp_path):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose-cli-stale",
        source_item_id="room-at-four",
    )
    manifest_path = (
        tmp_path
        / ".auteur"
        / "beginner"
        / "workspaces"
        / manifest.canvas_id
        / "literary-source.json"
    )
    manifest_path.write_text(
        manifest_path.read_text(encoding="utf-8") + "\n",
        encoding="utf-8",
    )

    result = handle_accept(Project.load(tmp_path), 1)
    assert not result.is_success
    assert "import source" in (result.error or "")
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()


def test_studio_working_prose_acceptance_reconciles_matching_final_after_source_changed(
    tmp_path,
):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose-crash",
        source_item_id="room-at-four",
    )

    def crashing_owner(root, chapter_index):
        chapter_dir = root / "chapters" / "01"
        latest = sorted(chapter_dir.glob("draft_v*.md"))[-1]
        (chapter_dir / "final.md").write_text(
            latest.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        raise RuntimeError("crash after authority")

    with pytest.raises(RuntimeError):
        accept_latest_chapter(
            tmp_path,
            1,
            command_id="studio-prose-crash",
            owner=crashing_owner,
        )
    manifest_path = (
        tmp_path
        / ".auteur"
        / "beginner"
        / "workspaces"
        / manifest.canvas_id
        / "literary-source.json"
    )
    manifest_path.write_text(
        manifest_path.read_text(encoding="utf-8") + "\n",
        encoding="utf-8",
    )
    replay = accept_latest_chapter(
        tmp_path,
        1,
        command_id="studio-prose-crash",
        owner=crashing_owner,
    )
    assert replay.reconciled is True
    assert (tmp_path / "chapters" / "01" / "final.md").is_file()


def test_studio_working_prose_repeated_staging_is_idempotent(tmp_path):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    first = app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose-once",
        source_item_id="room-at-four",
    )
    second = app.stage_studio_working_prose_draft(
        expected_session_version=first.session_version,
        command_id="stage-studio-prose-twice",
        source_item_id="room-at-four",
    )
    drafts = sorted((tmp_path / "chapters" / "01").glob("draft_v*.md"))
    assert [draft.name for draft in drafts] == ["draft_v1.md"]
    assert second.continuation.draft_status == "drafted"


def test_changed_planning_identity_stages_a_new_imported_candidate(tmp_path):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    app.stage_studio_working_prose_draft(
        expected_session_version=projection.session_version,
        command_id="stage-studio-prose-replan-first",
        source_item_id="room-at-four",
    )
    source = _source_item(manifest, "room-at-four")
    manifest_path = (
        tmp_path
        / ".auteur"
        / "beginner"
        / "workspaces"
        / manifest.canvas_id
        / "literary-source.json"
    )
    stage_imported_chapter_revision(
        tmp_path,
        1,
        source.canvas_item.content,
        import_run_id="studio-replanned",
        source_ref=manifest_path.relative_to(tmp_path).as_posix(),
        source_sha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        imported_content_sha256=source.content_sha256,
        extra_import_source={
            "source_kind": "studio_working_prose",
            "planning_fingerprint": "replanned",
        },
        planning_fingerprint="replanned",
    )
    drafts = sorted((tmp_path / "chapters" / "01").glob("draft_v*.md"))
    assert [draft.name for draft in drafts] == ["draft_v1.md", "draft_v2.md"]


def test_studio_working_prose_staging_rejects_chapter_scope_manifest(tmp_path):
    canvas = _canvas()
    manifest = build_literary_source_manifest(
        canvas,
        expected_revision=1,
        item_ids=["room-at-four"],
        scope="chapter",
    )
    with pytest.raises(ValueError, match="book-scope"):
        stage_studio_working_prose(
            tmp_path,
            {},
            manifest=manifest,
            source_manifest_path=tmp_path / "literary-source.json",
            source_item_id="room-at-four",
            planning_fingerprint="planning",
        )
