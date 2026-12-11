from __future__ import annotations

from auteur.beginner.promotion import identity_semantic_projection
from auteur.blueprint import LengthClass
from auteur.beginner.contracts import DimensionCategory
from auteur.identity import StoryIdentity, compile_to_blueprint
from tests.fixtures.beginner_hybrid_mystery import (
    HYBRID_SELECTED_IDENTITY,
    app_after_direction_acceptance,
)


def test_identity_preview_starts_from_selected_discovery_candidate(tmp_path) -> None:
    app = app_after_direction_acceptance(tmp_path)
    preview = app.projection().mapping_preview
    assert preview is not None
    assert preview.candidate_identity.core_answer == HYBRID_SELECTED_IDENTITY.core_answer
    assert (
        preview.candidate_identity.central_engine.conflict
        == HYBRID_SELECTED_IDENTITY.central_engine.conflict
    )
    assert preview.current_identity != preview.candidate_identity
    assert preview.ready_to_accept is True


def test_accepting_identity_is_first_canonical_identity_write(tmp_path) -> None:
    app = app_after_direction_acceptance(tmp_path)
    before = app.projection()
    assert before.mapping_preview is not None
    assert not (tmp_path / "story_identity.yaml").exists()
    result = app.accept_story_identity(
        command_id="accept-identity",
        expected_session_version=before.session_version,
    )
    assert result.accepted is True
    canonical = StoryIdentity.from_yaml(tmp_path / "story_identity.yaml")
    assert (
        canonical.central_engine.conflict
        == before.mapping_preview.candidate_identity.central_engine.conflict
    )


def test_author_selected_book_length_is_accepted_by_identity_owner_and_seeds_blueprint(tmp_path) -> None:
    app = app_after_direction_acceptance(tmp_path)
    before = app.projection()
    assert before.mapping_preview is not None
    assert before.mapping_preview.candidate_identity.story_type.length_class is None

    app.add_author_dimension(
        category=DimensionCategory.BOOK_LENGTH,
        label="novella",
        rationale="The author selected a finite novella-sized Book.",
        expected_session_version=before.session_version,
    )
    review = app.projection()
    assert review.mapping_preview is not None
    assert review.mapping_preview.candidate_identity.story_type.length_class is LengthClass.NOVELLA
    assert not (tmp_path / "story_identity.yaml").exists()

    accepted = app.accept_story_identity(
        command_id="accept-novella-identity",
        expected_session_version=review.session_version,
    )

    assert accepted.accepted is True
    canonical = StoryIdentity.from_yaml(tmp_path / "story_identity.yaml")
    assert canonical.story_type.length_class is LengthClass.NOVELLA
    blueprint = compile_to_blueprint(canonical)
    assert blueprint.identity.length_class is LengthClass.NOVELLA
    assert blueprint.structure.estimated_chapters == 8


def test_book_length_can_be_accepted_in_a_revision_of_composed_identity(tmp_path) -> None:
    app = app_after_direction_acceptance(tmp_path)
    initial = app.projection()
    app.accept_story_identity(
        command_id="accept-initial-identity",
        expected_session_version=initial.session_version,
    )
    opened = app.projection()
    app.open_milestone_review(
        stage="story_identity",
        command_id="open-identity-review",
        expected_session_version=opened.session_version,
    )
    opened = app.projection()
    revision_id = "book-length-revision"
    app.open_revision(
        revision_id=revision_id,
        stage="story_identity",
        command_id="open-book-length-revision",
        expected_session_version=opened.session_version,
    )
    revision = app.projection()
    app.add_author_dimension(
        category=DimensionCategory.BOOK_LENGTH,
        label="novella",
        rationale="The author selected a finite novella-sized Book.",
        expected_session_version=revision.session_version,
    )
    ready = app.projection()

    accepted = app.accept_revised_story_identity(
        revision_id=revision_id,
        command_id="accept-revised-identity",
        expected_session_version=ready.session_version,
    )

    assert accepted.accepted is True
    canonical = StoryIdentity.from_yaml(tmp_path / "story_identity.yaml")
    assert canonical.story_type.length_class is LengthClass.NOVELLA
    assert accepted.revision == 2


def test_identity_semantic_projection_excludes_advisory_metadata() -> None:
    projection = identity_semantic_projection(HYBRID_SELECTED_IDENTITY)
    assert set(projection) == {
        "core_answer",
        "target_experience",
        "story_type",
        "central_engine",
        "architecture_preferences",
        "hard_constraints",
        "not_this",
        "open_questions",
        "characters",
        "genre_profile",
    }
    advisory_change = HYBRID_SELECTED_IDENTITY.model_copy(
        update={
            "confidence": 0.1,
            "why_this_is_best": "Different advisory rationale.",
            "alternatives": ["Different generated alternative."],
        }
    )
    assert identity_semantic_projection(advisory_change) == projection


def test_promotion_preview_classifies_visible_loss_and_provenance(tmp_path) -> None:
    preview = app_after_direction_acceptance(tmp_path).projection().mapping_preview
    assert preview is not None
    assert "core_answer" in preview.becomes_canonical
    assert preview.preserved_as_provenance
    assert isinstance(preview.unresolved_not_representable, tuple)



def test_promotion_preview_preserves_noncomposition_architecture_meaning(tmp_path) -> None:
    preview = app_after_direction_acceptance(tmp_path).projection().mapping_preview
    assert preview is not None
    assert any(
        item.startswith("architecture:character:")
        for item in preview.preserved_as_provenance
    )
    assert any(
        item.startswith("architecture:trope:")
        for item in preview.preserved_as_provenance
    )
    assert "Erotic betrayal melodrama" in preview.unresolved_not_representable
