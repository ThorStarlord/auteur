from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
import yaml

from auteur.narrative_ontology.knowledge import load
from auteur.narrative_ontology.knowledge.semantics import validate
from auteur.narrative_ontology.loader.migration import rehearse
from auteur.narrative_ontology.loader.semantic_migration import reconstruct
from auteur.narrative_ontology.projections import Views

DATA = Path(__file__).resolve().parents[3] / "data/ontology"
FIX = Path(__file__).parent / "fixtures"
NAMES = set("Fact KnowledgeDelta Clue Revelation Setup Payoff Promise EngineMode".split())


@pytest.fixture(scope="module")
def baseline():
    return rehearse(DATA, revision="test")


@pytest.fixture(scope="module")
def pilot(baseline):
    return reconstruct(baseline)


def test_accounting(baseline, pilot):
    pilot.verify(pilot.archive())
    assert not baseline.draft.claims
    original = baseline.draft
    draft = pilot.draft
    assert {k for k, c in draft.concepts.items() if c != original.concepts[k]} == NAMES
    assert draft.profiles == original.profiles
    assert len(draft.claims) == 35 + 12 + 1
    with ZipFile(BytesIO(pilot.archive())) as z:
        for p in DATA.glob("*.yaml"):
            assert z.read("sources/" + p.name) == p.read_bytes()
    audit = pilot.report["decisions"]
    assert set(audit) == set(draft.claims)
    documents = {p.name: yaml.safe_load(p.read_bytes()) for p in DATA.glob("*ontology.yaml")}
    for key, decision in audit.items():
        raw = documents[decision["file"]]
        for part in decision["path"].split("/")[1:]:
            raw = raw[int(part)] if isinstance(raw, list) else raw[part]
        assert raw == decision["original"]
        claim = draft.claims[key]
        if "validation_rules" in decision["path"]:
            assert raw["condition"] == claim.explanation
            assert all(scope in claim.applicability[0] for scope in raw["applies_to"])
        if "relationships" in decision["path"]:
            assert raw["description"] == claim.explanation
            assert claim.modality == "possible"
    assert sum("validation_rules" in x["path"] for x in audit.values()) == 12


def test_semantic_boundaries(pilot):
    draft = pilot.draft
    assert draft.claims["Payoff_Setup"].relation == "resolves"
    assert draft.claims["Setup_Payoff"].relation == "enables"
    assert draft.claims["Clue_parent_Beat"].references == ["concept:Clue", "concept:Beat"]
    assert not any(getattr(c, "relation", None) == "specializes" for c in draft.claims.values())
    assert draft.claims["fact_change_flags_downstream_staleness"].domain == "workflow"
    assert draft.claims["clue_is_discoverable"].conditions
    assert draft.claims["KnowledgeDelta_Character"].conditions
    assert draft.claims["Conflict_Payoff"].references == ["concept:Conflict", "concept:Payoff"]
    assert pilot.report["decisions"]["Setup_Payoff"]["original"]["cardinality"] == "one-to-one"
    assert pilot.report["decisions"]["Payoff_Setup"]["original"]["cardinality"] == "many-to-many"


def test_reference_integration(pilot, tmp_path):
    path = tmp_path / "semantic.yaml"
    with ZipFile(BytesIO(pilot.archive())) as z:
        path.write_bytes(z.read("draft.yaml"))
    assert not validate(load([path]))
    index = load([path, FIX / "l0_reference.yaml"], optional=[FIX / "legacy_examples.yaml"])
    assert [d.code for d in validate(index)] == ["alias", "alias"]
    views = Views(index)
    for name in NAMES:
        assert views.concept("concept:" + name, "evaluation").sections["assessments"]
    for name in ("WishFulfillment", "DramaticSituation", "Recognition", "Underestimation", "NarrativeEngine"):
        page = views.concept("concept:" + name, "composition")
        assert any(ref.endswith("Evidence") for ref in page.sections["profiles"])
    assert len(views.concept("concept:NarrativeEngine", "construction").sections["realizations"]) == 3


@pytest.mark.parametrize("key", ["Setup", "Conflict"])
def test_drift_requires_review(tmp_path, key):
    for p in DATA.glob("*.yaml"):
        if p.name == "base_ontology.yaml":
            data = yaml.safe_load(p.read_bytes())
            edges = data["concepts"][key]["relationships"]
            edges[0 if key == "Setup" else next(i for i, e in enumerate(edges) if e["target_concept"] == "Payoff")][
                "description"
            ] = "changed"
            (tmp_path / p.name).write_text(yaml.safe_dump(data))
        else:
            (tmp_path / p.name).write_bytes(p.read_bytes())
    with pytest.raises(ValueError, match=key):
        reconstruct(rehearse(tmp_path, revision="changed"))


def test_evidence_bears_on_a_question_without_causing_it(pilot):
    claim = pilot.draft.claims["Clue_MysteryProblem"]
    assert claim.references == ["concept:Clue", "concept:MysteryProblem"]
    assert claim.conditions


def test_repeatable_from_original_only(baseline, pilot):
    assert reconstruct(baseline).archive() == pilot.archive()
    with pytest.raises(ValueError, match="original"):
        reconstruct(pilot)
