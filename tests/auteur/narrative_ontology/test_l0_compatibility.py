"""Pre-migration observations at f6e1e149. Review intentional changes per consumer.

The typed losses, empty CLI themes and permissive checks are known limitations,
not requirements for a future canonical reader. See the baseline note for scope.
"""

import hashlib
import json
from argparse import Namespace
from collections import Counter
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from auteur.beginner.studio_genre_context import build_genre_pack_context
from auteur.beginner.studio_ontology_context import build_relevant_ontology_context
from auteur.narrative_ontology.cli_ontology import handle_ontology_themes
from auteur.narrative_ontology.core.narrative_concepts import ALL_CONCEPTS
from auteur.narrative_ontology.loader import OntologyLoader
from auteur.narrative_ontology.schema.ontology_types import Concept
from auteur.narrative_ontology.style_linter import load_style_rules
from auteur.narrative_ontology.validator import OntologyValidator

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data/ontology"
BASELINE = json.loads(Path(__file__).with_name("l0_baseline.json").read_text(encoding="utf-8"))
GENRES = {
    "mystery": (
        {"Investigation Arc", "Clue", "Red Herring"},
        {"doubt", "conspiracy", "deception", "investigation", "revelation"},
    ),
    "netorare": (
        {"Cuckoldry Arc", "Humiliation Progression", "Consent Boundary"},
        {"shame", "exposure", "cuckoldry", "degradation", "humiliation"},
    ),
    "gentlefemdom": (
        {"Authority Arc", "Surrender Beat", "Trust Checkpoint"},
        {"dominance", "control", "surrender", "authority", "trust"},
    ),
}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@pytest.fixture(scope="module")
def sources():
    return {p.name: yaml.safe_load(p.read_text(encoding="utf-8")) for p in DATA.glob("*.yaml")}


def test_source_inventory_and_structural_acceptance(sources):
    assert {k: fingerprint(v) for k, v in sources.items()} == BASELINE["catalogs"]
    records = {}
    for source in sources.values():
        concepts = source.get("concepts", {})
        assert not records.keys() & concepts.keys()
        records.update(concepts)
    assert len(records) == 120
    assert OntologyLoader().validate_ontology_structure(records) == []
    assert sum(len(v["relationships"]) for v in records.values()) == 113
    assert sum(len(v["parent_concepts"]) for v in records.values()) == 49
    rules = [rule["rule_id"] for v in records.values() for rule in v["validation_rules"]]
    assert len(rules) == len(set(rules)) == 158
    for key, model in ALL_CONCEPTS.items():
        for field, value in model.model_dump().items():
            assert records[key][field] == value, (key, field)
    assert set(ALL_CONCEPTS) == sources["base_ontology.yaml"]["concepts"].keys()


def test_legacy_typed_boundary(sources):
    accepted = []
    errors = Counter()
    for source in sources.values():
        for key, record in source.get("concepts", {}).items():
            try:
                model = Concept.model_validate(record)
            except ValidationError as exc:
                errors.update(error["loc"][-1] for error in exc.errors())
            else:
                accepted.append(key)
                assert set(model.model_dump()) == {"name", "definition", "relationships", "validation_rules"}
    assert sorted(accepted) == BASELINE["typed_ids"]
    assert errors == {"cardinality": 26, "applies_to": 102}
    original = sources["base_ontology.yaml"]["concepts"]["Character"]
    assert "claims" not in Concept.model_validate({**original, "claims": ["probe"]}).model_dump()


def test_packaged_mirrors_and_case_sensitive_lookup(sources):
    package = ROOT / "src/auteur/data/ontology"
    expected = {f"{key}_ontology.yaml" for key in ("base", *GENRES)}
    assert {p.name for p in package.glob("*.yaml")} == expected
    for filename in expected:
        assert (package / filename).read_bytes() == (DATA / filename).read_bytes()
    loader = OntologyLoader()
    base = sources["base_ontology.yaml"]["concepts"]
    assert loader.load_base_ontology() == base
    assert loader.get_concept_names() == sorted(base)
    assert loader.get_concept("character") == {}
    assert loader.get_concept("EngineMode") == {}
    assert loader.get_concept("Recognition") == {}
    assert OntologyValidator().get_concept("Unknown", "mystery") is None
    assert loader.merge_ontologies({"X": {"a": 1}}, {"X": {"b": 2}}) == {"X": {"b": 2}}


@pytest.mark.parametrize("genre", GENRES)
def test_distinct_genre_sources(genre, sources, capsys):
    loader = OntologyLoader()
    validator = OntologyValidator()
    extension = sources[f"{genre}_ontology.yaml"]["concepts"]
    assert loader.load_genre_ontology(genre.upper()) == extension
    assert loader.get_genre_extensions(genre) == sorted(extension)
    for key, record in extension.items():
        assert loader.get_concept(key, genre.upper()) == record
    names, themes = GENRES[genre]
    assert set(validator.get_genre_specific_concepts(genre)) == names
    assert set(validator.get_genre_themes(genre)) == themes
    registry = validator.get_all_concepts_for_genre(genre)
    assert {key: fingerprint(registry[key].to_dict()) for key in names} == BASELINE["registries"][genre]
    missing = {(key, rel.target) for key in names for rel in registry[key].relationships if rel.target not in registry}
    assert missing == (
        {("Surrender Beat", "Emotion"), ("Trust Checkpoint", "Consent Boundary")} if genre == "gentlefemdom" else set()
    )
    handle_ontology_themes(Namespace(genre=genre, json=True))
    assert json.loads(capsys.readouterr().out) == {"genre": genre, "themes": {}, "concept_themes": {}}


def test_legacy_checks_do_not_prove_semantic_validity():
    validator = OntologyValidator()
    assert validator.enforce_validation_rules("Character", {}, "mystery") == (True, [])
    assert validator.validate_arc_properties("Character", "mystery") is True


def test_style_rule_lookup(sources):
    style = sources["writing_style_ontology.yaml"]["concepts"]
    assert load_style_rules() == {r["rule_id"]: r for v in style.values() for r in v["validation_rules"]}


def test_studio_identity_shape_and_bounded_projection(monkeypatch):
    context = build_relevant_ontology_context
    assert context("garden", {"story_type": {"subgenres": ["mystery"]}}) == context("garden", None)
    selected = context("mystery", {"story_type": {"subgenre": "mystery"}})
    assert selected["selection"]["genre_extensions"][0]["source"] == "accepted_story_identity"
    assert build_genre_pack_context("mystery") is None
    assert len(context("Genre packs: fantasy", None)["concepts"]) == 12
    record = {"definition": "x" * 1201, "relationships": [{"description": str(i), "private": True} for i in range(13)]}
    monkeypatch.setattr(OntologyLoader, "load_base_ontology", lambda self: {"Character": record})
    projected = context("garden", None)["concepts"][0]
    assert projected["definition"] == "x" * 1200
    assert projected["relationships"] == [{"description": str(i)} for i in range(12)]


@pytest.mark.parametrize("pack_id", ["fantasy", "horror", "mystery", "romance", "superhero"])
def test_versioned_selection_and_content_witness(pack_id):
    for version in ("0.1.0", "0.2.0"):
        key = f"{pack_id}@{version}"
        context = build_genre_pack_context(f"Genre packs: {key}")
        assert context["status"] == "ready"
        if version == "0.1.0":
            assert build_genre_pack_context(f"Genre packs: {pack_id}") == context
        (pack,) = context["packs"]
        assert (pack["pack_id"], pack["version"]) == (pack_id, version)
        assert pack["content_hash"] == BASELINE["packs"][key]


@pytest.mark.parametrize(
    "genre,themes,valid,violations",
    [
        ("mystery", ["unrelated", "deception"], True, 0),
        ("mystery", ["unrelated"], False, 1),
        ("unknown", ["deception"], False, 0),
    ],
)
def test_arc_and_orchestration_treat_unknown_genres_differently(genre, themes, valid, violations):
    from types import SimpleNamespace

    from auteur.narrative_blueprint.validator.arc_validator import ArcValidator
    from auteur.narrative_orchestration.validator.contradiction_validator import (
        ContradictionSeverity,
        ContradictionValidator,
    )

    # Only the theme boundary reads the arc. No outline validation in this probe.
    arc = SimpleNamespace(genre_themes=themes)
    assert ArcValidator().validate_arc_themes(arc, genre)[0] is valid
    check = ContradictionValidator(object(), {"chapter": object()}, genre, character_arcs={"arc": arc})
    check.validate_arc_theme_genre_alignment()
    assert [(v.contradiction_type, v.severity) for v in check.contradictions] == [
        ("arc_theme_genre_violation", ContradictionSeverity.HARD)
    ] * violations
