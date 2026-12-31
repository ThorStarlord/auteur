"""Opt-in canonical collections, independent of legacy discovery."""

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from auteur.narrative_ontology.schema.canonical import (
    AssessmentClaim,
    Collection,
    DescriptiveClaim,
    RelationalClaim,
    parse_collection,
)

REFERENCE = (Path(__file__).parent / "fixtures/l0_reference.yaml").read_text(encoding="utf-8")
META = {"id": "example", "schema_version": "0.1", "version": "1.0.0", "origin": "test"}


def test_reference_round_trip_and_meanings():
    doc = parse_collection(REFERENCE)
    doc.validate_links()
    assert doc.model_dump(mode="json", by_alias=True, exclude_unset=True) == yaml.safe_load(REFERENCE)
    assert [len(x) for x in (doc.concepts, doc.claims, doc.configurations, doc.profiles)] == [14, 15, 9, 4]
    assert "concept:EpistemicRecognition" in doc.concepts["Recognition"].senses
    assert isinstance(doc.claims["correction"], RelationalClaim)
    assert isinstance(doc.claims["meaningful_credit"], AssessmentClaim)
    assert doc.claims["correction"].object == "concept:Underestimation"
    assert doc.claims["reward"].object == "concept:WishFulfillment"
    assert doc.claims["exposure"].object == "concept:DramaticSituation"
    assert doc.configurations["DiscoveryChain"].realizes == "concept:NarrativeEngine"
    assert doc.configurations["RestrictDisclosure"].transformation is not None
    assert len(doc.profiles["RecognitionRevision"].includes) == 5


def test_descriptive_claim_and_structural_configuration():
    doc = Collection(
        metadata=META,
        concepts={"A": {"name": "A", "definition": "Example."}},
        configurations={"B": {"name": "B", "about": ["concept:A"], "structure": ["An arrangement."]}},
        claims={"note": {"statement": "An application.", "basis": "hypothesis", "references": ["configuration:B"]}},
    )
    assert isinstance(doc.claims["note"], DescriptiveClaim)
    doc.validate_links()
    assert Collection.model_json_schema()["additionalProperties"] is False


@pytest.mark.parametrize(
    "text", ["concepts: {}\nconcepts: {}", "concepts:\n  A: {}\n  A: {}", "concepts:\n  A: {name: B, name: C}"]
)
def test_duplicate_keys_rejected_before_yaml_can_overwrite(text):
    with pytest.raises(yaml.YAMLError, match="duplicate"):
        parse_collection(text)


@pytest.mark.parametrize(
    "path,value",
    [
        ("metadata.schema_version", "0.2"),
        ("metadata.origin", " "),
        ("concepts.Recognition.senses", ["profile:ProgressiveDiscovery"]),
        ("concepts.Underestimation.slots", ["subject", "subject"]),
        ("claims.correction.modality", "recommended"),
        ("claims.reward.enforce", True),
        ("claims.reward.statement", "Ambiguous form"),
        ("claims.reward.object", "Recognition"),
        ("claims.correction.via", None),
        ("configurations.CorrectiveDiscovery.same", [["invalid"]]),
        ("configurations.CorrectiveDiscovery.transition.compare", "eval"),
        ("configurations.DiscoveryChain.generativity", None),
        ("configurations.DiscoveryChain.generativity.continuation", ""),
        ("profiles.RecognitionRevision.includes", []),
        ("profiles.ProgressiveDiscovery.adopt", True),
    ],
)
def test_malformed_records(path, value):
    data = yaml.safe_load(REFERENCE)
    item = data
    *parts, key = path.split(".")
    for part in parts:
        item = item[part]
    item[key] = value
    with pytest.raises(ValidationError):
        Collection.model_validate(data)


@pytest.mark.parametrize(
    "before,after,expected",
    [
        ("concept:Agent", "concept:Absent", "concept:Absent"),
        ("estimate.estimator", "estimate.missing", "estimate.missing"),
        ("update.observer", "absent.observer", "absent.observer"),
        ("subject_binding: update", "subject_binding: estimate", "subject_binding"),
        ("estimate.reference", "estimate.unknown", "estimate.unknown"),
        ("configuration:IndependentDiscovery", "configuration:Unknown", "configuration:Unknown"),
        ("claim:credible_gap", "claim:missing", "claim:missing"),
    ],
)
def test_unresolved_links_are_distinct_from_invalid_shape(before, after, expected):
    assert before in REFERENCE
    doc = parse_collection(REFERENCE.replace(before, after))
    with pytest.raises(ValueError, match=expected):
        doc.validate_links()


def test_empty_and_incomplete_records():
    for fields in (
        {},
        {"concepts": {"bad key": {"name": "A", "definition": "B"}}},
        {"configurations": {"A": {"name": "A", "about": ["concept:B"]}}},
        {"claims": {"a": {"basis": "test", "subject": "concept:A", "relation": "requires"}}},
    ):
        with pytest.raises(ValidationError):
            Collection(metadata=META, **fields)


def test_export_requires_content_and_constrains_record_keys():
    schema = Collection.model_json_schema()
    assert len(schema["anyOf"]) == 4
    assert schema["properties"]["concepts"]["additionalProperties"] is False
    assert len(schema["$defs"]["Configuration"]["anyOf"]) == 3


def test_collection_id_is_provenance_not_a_record_key():
    doc = Collection(metadata={**META, "id": "auteur.reference-1"}, concepts={"A": {"name": "A", "definition": "A."}})
    assert doc.metadata.id == "auteur.reference-1"


def test_loader_rejects_unsafe_tags_and_yaml_merges():
    for text in ("!!python/name:builtins.str", "metadata: {<<: {id: a}}"):
        with pytest.raises(yaml.YAMLError):
            parse_collection(text)
