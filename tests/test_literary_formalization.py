from __future__ import annotations

import hashlib
import json

import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.persistence import BeginnerPersistenceError
from auteur.beginner.literary_formalization import (
    StudioArchitectureContext,
    build_literary_source_manifest,
    canvas_fingerprint,
    load_literary_source,
    persist_literary_source,
    propose_source_organization,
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


def test_formalization_manifest_binds_exact_working_studio_architecture_context():
    canvas = _canvas()
    candidate = {"title": "A bell kept by three hands", "phases": [{"title": "Changed practice"}]}
    candidate_sha = hashlib.sha256(
        json.dumps(candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    context = StudioArchitectureContext(
        authority_status="WORKING / NOT ACCEPTED",
        canvas_id="observatory-working",
        canvas_revision=4,
        canvas_sha256=canvas_fingerprint(canvas),
        candidate_request_sha256="b" * 64,
        candidate_sha256=candidate_sha,
        candidate=candidate,
    )

    manifest = build_literary_source_manifest(
        canvas, expected_revision=4, item_ids=["story-vision"], scope="book",
        studio_architecture=context,
    )

    assert manifest.studio_architecture == context
    assert manifest.studio_architecture.candidate_request_sha256 == "b" * 64
    assert manifest.studio_architecture.candidate == candidate
    assert manifest.manifest_sha256 != build_literary_source_manifest(
        canvas, expected_revision=4, item_ids=["story-vision"], scope="book",
    ).manifest_sha256


def test_studio_architecture_context_rejects_changed_candidate_digest():
    candidate = {"title": "Original working candidate"}
    candidate_sha = hashlib.sha256(
        json.dumps(candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    payload = {
        "authority_status": "WORKING / NOT ACCEPTED",
        "canvas_id": "observatory-working",
        "canvas_revision": 4,
        "canvas_sha256": "a" * 64,
        "candidate_request_sha256": "b" * 64,
        "candidate_sha256": candidate_sha,
        "candidate": {"title": "Changed after inspection"},
    }

    with pytest.raises(ValueError, match="candidate digest"):
        StudioArchitectureContext.model_validate(payload)


def test_observatory_source_divisions_align_to_working_chapters_without_inventing_scenes():
    content = "\n\n".join(
        [
            "## I. A holiday that counts as school\nOpening evidence.",
            "## II. The white country\nThe station is reached.",
            "## III. The wrong blue city\nEvidence remains uncertain.",
            "## IV. The room above the water\nA supervised test occurs.",
            "## V. The returning door\nThey return with an open question.",
            "## Standing and continuity\nThis is a five-chapter undertaking.",
        ]
    )
    canvas = WorkingCanvas(
        canvas_id="observatory",
        revision=1,
        items=[CanvasItem(id="manuscript", kind="note", title="Observatory", content=content)],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    manifest = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["manuscript"], scope="book"
    )

    proposal = propose_source_organization(manifest)

    assert proposal is not None
    assert proposal.authority_status == "WORKING / NOT ACCEPTED"
    assert proposal.source_manifest_sha256 == manifest.manifest_sha256
    assert [chapter.chapter_index for chapter in proposal.chapters] == [1, 2, 3, 4, 5]
    assert [chapter.source_heading for chapter in proposal.chapters] == [
        "I. A holiday that counts as school",
        "II. The white country",
        "III. The wrong blue city",
        "IV. The room above the water",
        "V. The returning door",
    ]
    assert all(chapter.source_item_id == "manuscript" for chapter in proposal.chapters)
    assert proposal.scene_boundaries_proposed is False
    assert proposal.model_dump_json() == propose_source_organization(manifest).model_dump_json()


def test_source_organization_requires_one_exact_five_division_manuscript():
    canvas = _canvas()
    manifest = build_literary_source_manifest(
        canvas, expected_revision=4, item_ids=["story-vision", "chapter-one"], scope="book"
    )
    assert propose_source_organization(manifest) is None

    manuscript = "\n\n".join(
        f"## {roman}. Part {roman}" for roman in ("I", "II", "III", "IV", "V")
    )
    canvas = WorkingCanvas(
        canvas_id="series-source",
        revision=1,
        items=[CanvasItem(id="series", kind="note", title="Series source", content=manuscript)],
        positions={"series": CanvasPosition(x=0, y=0)},
    )
    series_manifest = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["series"], scope="series"
    )
    assert propose_source_organization(series_manifest) is None


def test_working_source_organization_resumes_without_accepting_identity_or_structure(tmp_path):
    content = "\n\n".join(
        f"## {roman}. Part {roman}\nA retained section."
        for roman in ("I", "II", "III", "IV", "V")
    )
    canvas = WorkingCanvas(
        canvas_id="observatory-resume",
        revision=1,
        items=[CanvasItem(id="manuscript", kind="note", title="Observatory", content=content)],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    manifest = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["manuscript"], scope="book"
    )
    app = BeginnerWorkspaceApplication(tmp_path, "observatory-resume")
    app.create_workspace(
        command_id="create-observatory",
        project_id="observatory-resume",
        premise="A short scholarly expedition discovers an incomplete lead.",
        guidance_genre="generic",
        literary_source=manifest.model_dump(mode="json"),
    )

    resumed = BeginnerWorkspaceApplication(tmp_path, "observatory-resume").projection()

    assert resumed.source_organization is not None
    assert resumed.source_organization.source_manifest_sha256 == manifest.manifest_sha256
    assert [chapter.source_heading for chapter in resumed.source_organization.chapters] == [
        "I. Part I", "II. Part II", "III. Part III", "IV. Part IV", "V. Part V"
    ]
    assert not {ref.milestone_id for ref in resumed.canonical_refs} & {
        "story_identity", "whole_story_structure"
    }


def test_unreadable_source_sidecar_does_not_break_workspace_recovery(tmp_path):
    content = "\n\n".join(
        f"## {roman}. Part {roman}" for roman in ("I", "II", "III", "IV", "V")
    )
    canvas = WorkingCanvas(
        canvas_id="damaged-source",
        revision=1,
        items=[CanvasItem(id="manuscript", kind="note", title="Source", content=content)],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    manifest = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["manuscript"], scope="book"
    )
    app = BeginnerWorkspaceApplication(tmp_path, "damaged-source")
    app.create_workspace(
        command_id="create-damaged-source",
        project_id="damaged-source",
        premise="A bounded undertaking.",
        guidance_genre="generic",
        literary_source=manifest.model_dump(mode="json"),
    )
    source_path = tmp_path / ".auteur" / "beginner" / "workspaces" / "damaged-source" / "literary-source.json"
    source_path.write_text("{not valid JSON", encoding="utf-8")

    projection = BeginnerWorkspaceApplication(tmp_path, "damaged-source").projection()

    assert projection.source_organization is None
    assert projection.source_organization_notice is not None
    assert "could not be verified" in projection.source_organization_notice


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


def test_source_grounded_direction_resumes_and_refuses_changed_snapshot(tmp_path):
    from auteur.beginner.application import BeginnerWorkspaceError
    from auteur.beginner.discovery_models import (
        DiscoveryDirection,
        DiscoveryRecommendation,
        DiscoveryRecommendationStatus,
        LiterarySourceClaim,
        LiterarySourceReading,
    )
    from tests.fixtures.beginner_hybrid_mystery import HYBRID_SELECTED_IDENTITY

    manifest = build_literary_source_manifest(
        _canvas(), expected_revision=4, item_ids=["story-vision", "chapter-one"], scope="book",
    )
    quote = "Sorrel finds a blue thread."
    reading = LiterarySourceReading(
        source_manifest_sha256=manifest.manifest_sha256,
        explicit_meanings=(LiterarySourceClaim(
            statement="The working source places Sorrel at the start of a discovery.",
            evidence=quote,
            source_item_ids=("chapter-one",),
        ),),
    )

    class SourceRecommender:
        def recommend(self, **kwargs):
            raise AssertionError("source material must not fall through to generic Discovery")

        def recommend_from_literary_source(self, *, premise, analysis, source, composition, guidance_genre):
            assert premise == "A finite story about a crossing."
            assert source.manifest_sha256 == manifest.manifest_sha256
            return DiscoveryRecommendation(
                recommendation_id="source-discovery-1",
                source_analysis_id=analysis.analysis_id,
                source_basis_fingerprint="0" * 64,
                status=DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE,
                recommended_direction_id=None,
                rationale="Review the source-grounded working Identity.",
                directions=(DiscoveryDirection(
                    direction_id="source-direction-1",
                    title=HYBRID_SELECTED_IDENTITY.title,
                    summary=HYBRID_SELECTED_IDENTITY.core_answer,
                    identity_candidate=HYBRID_SELECTED_IDENTITY,
                    architecture_summary="Bounded discovery from selected prose.",
                    source_analysis_id=analysis.analysis_id,
                    source_component_ids=(),
                ),),
                literary_source_manifest_sha256=source.manifest_sha256,
                literary_source_reading=reading,
            )

    app = BeginnerWorkspaceApplication(
        tmp_path, "observatory-working", discovery_recommender=SourceRecommender()
    )
    app.create_workspace(
        command_id="source-project",
        project_id="observatory-working",
        premise="A finite story about a crossing.",
        guidance_genre="generic",
        literary_source=manifest.model_dump(mode="json"),
    )
    projection = app.continue_from_architecture(
        expected_session_version=app.projection().session_version,
        command_id="source-discovery",
    )
    assert projection.discovery.literary_source_manifest_sha256 == manifest.manifest_sha256
    assert projection.discovery.literary_source_reading.explicit_meanings[0].evidence == quote
    projection = app.select_story_direction(
        direction_id="source-direction-1",
        expected_session_version=projection.session_version,
        command_id="select-source-direction",
    )
    app.accept_story_direction(
        expected_session_version=projection.session_version,
        command_id="accept-working-source-direction",
    )

    restarted = BeginnerWorkspaceApplication(
        tmp_path, "observatory-working", discovery_recommender=SourceRecommender()
    )
    resumed = restarted.projection()
    assert resumed.discovery.literary_source_reading == reading
    assert resumed.identity_candidate.literary_source_reading == reading
    assert not (tmp_path / "story_identity.yaml").exists()

    from auteur.beginner.promotion import PromotionPreview

    source_path = (
        tmp_path / ".auteur" / "beginner" / "workspaces" / "observatory-working"
        / "literary-source.json"
    )
    original_source_payload = source_path.read_text(encoding="utf-8")
    source_path.unlink()
    with pytest.raises(BeginnerWorkspaceError, match="source snapshot is unavailable"):
        restarted.accept_composed_identity(
            preview=PromotionPreview(
                current_identity=HYBRID_SELECTED_IDENTITY,
                candidate_identity=HYBRID_SELECTED_IDENTITY,
                ready_to_accept=True,
            ),
            expected_session_version=resumed.session_version,
            command_id="accept-identity-with-missing-source",
        )
    assert not (tmp_path / "story_identity.yaml").exists()
    source_path.write_text(original_source_payload, encoding="utf-8")

    changed = build_literary_source_manifest(
        _canvas(revision=5), expected_revision=5,
        item_ids=["story-vision", "chapter-one"], scope="book",
    )
    source_path.write_text(changed.model_dump_json(indent=2), encoding="utf-8")
    with pytest.raises(BeginnerWorkspaceError, match="recommendation is stale"):
        restarted.accept_story_direction(
            expected_session_version=resumed.session_version,
            command_id="accept-stale-source-direction",
        )
