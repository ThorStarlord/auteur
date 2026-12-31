"""Semantic review acts on linked snapshots without changing them."""

from pathlib import Path

import pytest
import yaml

from auteur.narrative_ontology.knowledge import load
from auteur.narrative_ontology.knowledge.semantics import VOCABULARY, validate

REFERENCE = Path(__file__).parent / "fixtures/l0_reference.yaml"


def snapshot(tmp_path, **changes):
    data = yaml.safe_load(REFERENCE.read_text(encoding="utf-8"))
    for key, patch in changes.items():
        claim = data["claims"][key]
        for field, value in patch.items():
            if value is None:
                claim.pop(field)
            else:
                claim[field] = value
    path = tmp_path / "modified.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return load([path])


def test_pilot_preserves_original_terms_and_relationships():
    index = load([REFERENCE])
    assert validate(index) == validate(index)
    assert [(d.ref, d.code, d.severity) for d in validate(index)] == [
        ("claim:lost_public_credit", "alias", "review"),
        ("claim:privacy", "alias", "review"),
    ]
    assert index.by_relation("preserve") == ("claim:privacy",)
    assert index.by_relation("preserves") == ()
    assert index.resolve("claim:reward").record.object == "concept:WishFulfillment"
    assert all(rule.definition for rule in VOCABULARY.values())


@pytest.mark.parametrize(
    "key,patch,code",
    [
        ("reward", {"relation": "guarantees"}, "unknown_relation"),
        ("exposure", {"subject": "profile:RecognitionRevision"}, "subject_family"),
        ("error", {"object": "claim:reward"}, "object_family"),
        (
            "continuation",
            {"subject": "concept:NarrativeEngine", "object": "configuration:EverydayMastery"},
            "subject_family",
        ),
        ("continuation", {"subject": "configuration:RestrictDisclosure"}, "engine_structure"),
        ("contrast", {"relation": "specializes"}, "specialization_scope"),
    ],
)
def test_invalid_semantics_still_load(tmp_path, key, patch, code):
    index = snapshot(tmp_path, **{key: patch})
    assert any(d.ref == "claim:" + key and d.severity == "error" and d.code == code for d in validate(index))


@pytest.mark.parametrize(
    "key,patch,code",
    [
        ("reward", {"domain": None}, "missing_domain"),
        ("correction", {"object_binding": None}, "partial_binding"),
        ("contrast", {"conditions": None}, "missing_conditions"),
        ("reward", {"modality": "necessary"}, "audience_certainty"),
        ("exposure", {"modality": "unspecified"}, "unspecified_modality"),
    ],
)
def test_review_is_advisory(tmp_path, key, patch, code):
    findings = validate(snapshot(tmp_path, **{key: patch}))
    assert all(d.severity == "review" for d in findings)
    assert any(d.ref == "claim:" + key and d.code == code for d in findings)


def test_feedback_and_specialization_have_different_cycle_rules(tmp_path):
    a = {
        "subject": "concept:Recognition",
        "object": "concept:Underestimation",
        "conditions": None,
        "modality": "necessary",
    }
    b = {**a, "subject": a["object"], "object": a["subject"]}
    for relation, cycle in [("enables", False), ("specializes", True)]:
        index = snapshot(tmp_path, error=dict(a, relation=relation), contrast=dict(b, relation=relation))
        assert any(d.code == "specialization_cycle" for d in validate(index)) == cycle


def test_conflict_requires_same_scope_and_respects_aliases(tmp_path):
    original = load([REFERENCE]).resolve("claim:lost_public_credit").record
    for conditions, conflict in [(original.conditions, True), (["Different circumstances."], False)]:
        index = snapshot(tmp_path, privacy=dict(relation="undermines", modality="impossible", conditions=conditions))
        assert any(d.code == "modality_conflict" for d in validate(index)) == conflict


def test_all_conflicting_sources_are_identifiable(tmp_path):
    data = yaml.safe_load(REFERENCE.read_text(encoding="utf-8"))
    claim = data["claims"]["contrast"]
    for key in ("first", "second"):
        data["claims"][key] = dict(claim, modality="impossible")
    path = tmp_path / "conflicts.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    conflicts = [d for d in validate(load([path])) if d.code == "modality_conflict"]
    assert {d.ref for d in conflicts} == {"claim:first", "claim:second"}
    assert all("claim:contrast" in d.message for d in conflicts)
