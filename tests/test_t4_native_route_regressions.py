"""Regressions from the T4 Step 1 native-route trial (2026-12-20).

An agent-operated run of Studio -> Outline -> Chapters 1-3 accepted a
Story Identity that the author never chose: ``mode=tragic`` and a grimdark
genre contract (``StoryType`` model defaults), a 25-chapter novel, an
invented "Culprit", and "not this" exclusions that read as requirements.
"""

from __future__ import annotations

from auteur.blueprint import Genre, StoryMode
from auteur.cartographer_models import _flatten_contract
from auteur.identity import StoryIdentity, compile_to_blueprint
from auteur.beginner.discovery import without_assumed_story_type
from auteur.beginner.projections import identity_consequences_preview


def _identity(**story_type: object) -> StoryIdentity:
    payload: dict[str, object] = {
        "title": "The Lost Hour",
        "core_answer": "Keeping a place and telling the truth about it are not opposites.",
        "target_experience": {"primary": "tactile grief", "progression": "slow thaw", "avoid": []},
        "central_engine": {
            "want": "Keep the shop.",
            "resistance": "Her brother wants to sell.",
            "conflict": "Two readings of one clock.",
            "stakes": "The family's last shared place.",
            "change": "Staying is not remembering.",
        },
        "not_this": ["A thriller", "A ghost story"],
        "characters": [{"name": "Odile Marchetti", "structural_role": "protagonist"}],
    }
    if story_type:
        payload["story_type"] = story_type
    return StoryIdentity.model_validate(payload)


def test_unstated_story_type_is_not_silently_tragic_grimdark() -> None:
    assumed = _identity()
    assert assumed.story_type.mode is StoryMode.TRAGIC  # the legacy model default

    cleaned = without_assumed_story_type(assumed)

    assert cleaned.story_type.mode is StoryMode.OTHER
    assert cleaned.story_type.genre is Genre.OTHER
    assert cleaned.genre_contract_snapshot.genre_id is Genre.OTHER


def test_unstated_genre_uses_guidance_and_matching_contract() -> None:
    cleaned = without_assumed_story_type(_identity(), "mystery")

    assert cleaned.story_type.genre is Genre.MYSTERY
    assert cleaned.genre_contract_snapshot.genre_id is Genre.MYSTERY


def test_explicit_story_type_is_preserved() -> None:
    explicit = _identity(mode="tragic", genre="mystery")

    assert without_assumed_story_type(explicit) is explicit


def test_genre_mapping_refreshes_contract_snapshot() -> None:
    from auteur.beginner.composition import _apply_mapping
    from auteur.beginner.contracts import MappingRecord

    identity = without_assumed_story_type(_identity())
    mapping = MappingRecord.model_construct(
        destination_field="story_type.genre", proposed_value="mystery"
    )

    mapped = _apply_mapping(identity, mapping)

    assert mapped.story_type.genre is Genre.MYSTERY
    assert mapped.genre_contract_snapshot.genre_id is Genre.MYSTERY


def test_identity_consequences_expose_derived_defaults_before_acceptance() -> None:
    preview = identity_consequences_preview(_identity(mode="tragic", genre="mystery"))

    assert preview is not None
    assert preview["ending_tone"] == "tragic"
    assert preview["length_chosen"] is False
    assert preview["estimated_chapters"] == 25
    placeholders = [role["name"] for role in preview["derived_roles"] if role["placeholder"]]
    assert placeholders == ["Culprit"]
    assert preview["not_this"] == ["A thriller", "A ghost story"]


def test_planning_contract_labels_not_this_as_exclusions() -> None:
    blueprint = compile_to_blueprint(_identity(mode="other", genre="mystery"))

    rules = _flatten_contract(blueprint.contract, blueprint.identity_propagation)

    assert "NOT THIS (exclusion; the story must avoid this): A thriller" in rules
    assert "A thriller" not in rules


def test_keeping_a_chapter_does_not_stale_its_own_review(tmp_path) -> None:
    """T4 trial: keeping Chapter 2 padded Chapter 1's tension slot and flashed 'older story plan'."""
    import json

    from auteur.beginner.post_draft import chapter_review_upstream_fingerprint

    bible = tmp_path / "bible.json"
    bible.write_text(json.dumps({"events": [], "realized_tension": []}), encoding="utf-8")
    before_keep = chapter_review_upstream_fingerprint(tmp_path, 2)
    bible.write_text(
        json.dumps(
            {"events": [{"chapter_index": 2, "summary": "kept"}], "realized_tension": [None, 4]}
        ),
        encoding="utf-8",
    )

    assert chapter_review_upstream_fingerprint(tmp_path, 2) == before_keep

    bible.write_text(json.dumps({"events": [], "realized_tension": [3, 4]}), encoding="utf-8")
    assert chapter_review_upstream_fingerprint(tmp_path, 2) != before_keep


def test_reentry_lists_the_story_title_not_the_premise() -> None:
    from types import SimpleNamespace

    from auteur.beginner.workspace_index import _story_title

    identity = SimpleNamespace(title="The Lost Hour")
    recommendation = SimpleNamespace(
        selected_direction_id="d1",
        direction=lambda _id: SimpleNamespace(identity_candidate=identity),
    )
    assert _story_title(SimpleNamespace(discovery_recommendation=recommendation)) == "The Lost Hour"
    assert _story_title(SimpleNamespace(discovery_recommendation=None)) is None


def test_browser_sweep_fixes_from_the_t4_trial() -> None:
    from pathlib import Path

    browser = Path("src/auteur/beginner/browser")
    app = (browser / "app.js").read_text(encoding="utf-8")
    html = (browser / "index.html").read_text(encoding="utf-8")

    assert "â†’" not in app  # mojibake arrow on "Create Blueprint"
    assert "accepted && !(currentChapterFromQuery() > 1)" in app  # no "Chapter 1 is kept" on Ch 2/3
    assert "Outline revisions saved" in app
    assert 'String(item.content || "").trim() ? " checked"' in app  # all Studio items pre-ticked
    assert "Save the response to:" in app  # Chapter-N card shows paths and command
    assert 'id="scene-realization-request-path"' in html
    assert "auteur open --provider" in app  # critics unavailability is explained
