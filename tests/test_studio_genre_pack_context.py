"""Actual pack resources and the explicit Studio projection, not literary quality tests."""
import copy
import hashlib
from importlib.resources import files
import itertools
import json
from types import SimpleNamespace

import pytest

from auteur.beginner.studio_genre_context import (
    build_genre_pack_context, captured_genre_pack_context, genre_pack_projection,
    require_valid_genre_pack_context,
)
from auteur.genre_packs.loader import load_built_in_pack
from auteur.genre_packs.models import GenrePackError
from auteur.genre_packs.recommendation import recommend_genre_profile
from auteur.genre_packs.registry import CREATIVE_PACK_VERSIONS, GenrePackRegistry
from auteur.genre_packs.validation import reconcile_identity_with_recommendation, validate_pack_schema


@pytest.mark.parametrize("pack_id", sorted(CREATIVE_PACK_VERSIONS))
def test_installed_knowledge_is_versioned_and_complete(pack_id):
    version = CREATIVE_PACK_VERSIONS[pack_id]
    pack, digest = load_built_in_pack(pack_id, version)
    validate_pack_schema(pack)
    raw = files("auteur.genre_packs").joinpath(f"data/{pack_id}/{version}.yaml").read_text(encoding="utf-8").encode("utf-8")
    assert digest == hashlib.sha256(raw).hexdigest()
    assert (pack.pack_id, pack.version) == (pack_id, version)
    for collection in (
        pack.audience_promises, pack.emotional_targets, pack.narrative_engines,
        pack.core_conventions, pack.scene_functions, pack.conflict_families,
        pack.resolution_patterns, pack.escalation_patterns, pack.boundary_rules,
        pack.failure_modes, pack.evaluation_rules, pack.revision_strategies,
    ):
        assert collection
        assert len({item.id for item in collection}) == len(collection)
    assert len(pack.subgenre_profiles) >= 2


def test_registry_exposes_original_and_new_packs_without_new_acceptance():
    entries = {item["pack_id"] for item in GenrePackRegistry().list_packs()}
    assert {"erotic_fiction", *CREATIVE_PACK_VERSIONS} <= entries
    for pack_id in CREATIVE_PACK_VERSIONS:
        recommendation = recommend_genre_profile("A story of wonder, dread and love.", pack_id)
        assert recommendation.mutated_state is False
        assert "creative knowledge pack" in recommendation.message
        with pytest.raises(GenrePackError, match="advisory Studio lenses"):
            reconcile_identity_with_recommendation(None, SimpleNamespace(recommended_pack_id=pack_id))


@pytest.mark.parametrize("vision", [
    "", "A fantasy with mysteries and romance.", "Genre packs: none",
])
def test_no_selection_has_no_projection(vision):
    assert build_genre_pack_context(vision) is None


@pytest.mark.parametrize("vision", [
    "Genre packs:", "Genre packs: fantasy,",
    "Genre packs: fantasy, fantasy@0.1.0",
    "Genre packs: fantasy@9.0.0", "Genre packs: not-installed",
    "Genre packs: ../../fantasy", "Genre packs: none, fantasy",
    "Genre packs: fantasy, mystery, horror, romance",
    "Genre packs: fantasy\nGenre packs: mystery",
])
def test_invalid_selection_is_explained_and_preparation_can_refuse(vision):
    result = build_genre_pack_context(vision)
    assert result["status"] == "invalid"
    assert not result["packs"]
    with pytest.raises(ValueError, match=".+"):
        require_valid_genre_pack_context(result)


@pytest.mark.parametrize("ids", list(itertools.combinations(sorted(CREATIVE_PACK_VERSIONS), 3)))
def test_every_three_pack_composition_is_bounded_and_ordered(ids):
    selected = build_genre_pack_context("Genre packs: " + ", ".join(ids))
    require_valid_genre_pack_context(selected)
    assert [row["pack_id"] for row in selected["packs"]] == list(ids)
    assert selected["authority"] == "derived_genre_guidance_not_author_intent"
    assert len(json.dumps(selected, ensure_ascii=False).encode("utf-8")) <= 40000


def test_explicit_version_and_order_and_capture_distinction():
    live = build_genre_pack_context("Genre packs: superhero@0.1.0, romance")
    assert [p["pack_id"] for p in live["packs"]] == ["superhero", "romance"]
    request = SimpleNamespace(
        request_sha256="a" * 64,
        user=json.dumps({"narrative_design_context": {"genre_pack_context": live}}, sort_keys=True),
    )
    assert captured_genre_pack_context(request) == live
    projection = genre_pack_projection(live, request)
    assert projection["live_matches_applied"] is True
    assert projection["live_matches_pending"] is False
    changed = copy.deepcopy(live)
    changed["packs"][0]["content_hash"] = "b" * 64
    assert not genre_pack_projection(changed, request)["live_matches_applied"]
    assert genre_pack_projection(None, request)["applied"]["context"] == live
    assert genre_pack_projection(live, pending_request=request)["live_matches_pending"]
    assert genre_pack_projection(None) is None


@pytest.mark.parametrize("pack_id", sorted(CREATIVE_PACK_VERSIONS))
def test_enriched_version_is_explicit_and_preserves_original(pack_id):
    original, old_hash = load_built_in_pack(pack_id, "0.1.0")
    enriched, new_hash = load_built_in_pack(pack_id, "0.2.0")
    validate_pack_schema(enriched)
    assert old_hash != new_hash
    assert len(enriched.narrative_engines) > len(original.narrative_engines)
    assert {e.id for e in original.narrative_engines} <= {e.id for e in enriched.narrative_engines}
    for p in enriched.subgenre_profiles:
        assert p.resolution_expectations and p.boundary_warnings and p.evaluation_priorities
        assert p.preferred_framing in enriched.framing_modes
    default = build_genre_pack_context(f"Genre packs: {pack_id}")
    selected = build_genre_pack_context(f"Genre packs: {pack_id}@0.2.0")
    require_valid_genre_pack_context(default)
    require_valid_genre_pack_context(selected)
    assert default["packs"][0]["content_hash"] == old_hash
    assert selected["packs"][0]["content_hash"] == new_hash
    installed = {(p["pack_id"], p["version"]) for p in GenrePackRegistry().list_packs()}
    assert (pack_id, "0.1.0") in installed and (pack_id, "0.2.0") in installed
    assert not recommend_genre_profile("A story", pack_id, "0.2.0").mutated_state


@pytest.mark.parametrize("ids", list(itertools.combinations(sorted(CREATIVE_PACK_VERSIONS), 3)))
def test_mixed_and_enriched_versions_fit_bounded_context(ids):
    for versions in itertools.product(("0.1.0", "0.2.0"), repeat=3):
        selection = ", ".join(f"{i}@{v}" for i, v in zip(ids, versions))
        context = build_genre_pack_context("Genre packs: " + selection)
        require_valid_genre_pack_context(context)
        assert [(p["pack_id"], p["version"]) for p in context["packs"]] == list(zip(ids, versions))
        assert len(json.dumps(context, ensure_ascii=False).encode("utf-8")) <= 60000
