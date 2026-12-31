from pathlib import Path

import pytest

from auteur.narrative_ontology.knowledge import load
from auteur.narrative_ontology.knowledge.query import Query
from auteur.narrative_ontology.knowledge.semantics import validate
from auteur.narrative_ontology.loader.migration import rehearse
from auteur.narrative_ontology.loader.relationship_migration import assess, refine
from auteur.narrative_ontology.loader.semantic_migration import reconstruct
from auteur.narrative_ontology.projections import Views

ROOT = Path(__file__).resolve().parents[3]
FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def drafts():
    previous = reconstruct(rehearse(ROOT / "data/ontology", revision="test"))
    return previous, refine(previous)


@pytest.fixture(scope="module")
def index(drafts, tmp_path_factory):
    import yaml

    path = tmp_path_factory.mktemp("pilot") / "refined.yaml"
    path.write_text(yaml.safe_dump(drafts[1].draft.model_dump(mode="json", by_alias=True, exclude_unset=True)))
    assert not validate(load([path]))
    return load([path, FIX / "l0_reference.yaml"], optional=[FIX / "legacy_examples.yaml"])


def test_ledger_and_baseline(drafts):
    previous, current = drafts
    current.verify(current.archive())
    assert previous.archive() == reconstruct(rehearse(ROOT / "data/ontology", revision="test")).archive()
    assert not assess(previous.draft, current.draft)
    assert previous.report["decisions"] == current.report["decisions"]
    assert len(current.report["relationships"]) == 35
    assert len(current.draft.claims) == 48
    assert sum(hasattr(c, "relation") for c in current.draft.claims.values()) == 12
    assert current.draft.claims["RedHerring_Clue"] == previous.draft.claims["RedHerring_Clue"]
    with pytest.raises(ValueError):
        refine(current)


@pytest.mark.parametrize(
    "subject,relation,target",
    [
        ("Clue", "bears_on", "MysteryProblem"),
        ("Clue", "received_by", "Character"),
        ("Clue", "presented_in", "Beat"),
        ("Revelation", "presented_in", "Beat"),
        ("Payoff", "presented_in", "EventCG"),
        ("Fact", "presented_in", "StateOverlay"),
        ("KnowledgeDelta", "updates_access_to", "Fact"),
        ("KnowledgeDelta", "updates_awareness_of", "Character"),
        ("EngineMode", "guides_progression_of", "Arc"),
    ],
)
def test_author_questions(index, subject, relation, target):
    query = Query(index)
    a, b = "concept:" + subject, "concept:" + target
    (hit,) = query.relationships(subject=a, relation=relation, target=b)
    assert hit.claim.record.conditions and hit.claim.record.modality == "possible"
    assert hit.via.record.roles[hit.claim.record.subject_binding] == a
    assert hit.via.record.roles[hit.claim.record.object_binding] == b
    assert not query.relationships(subject=b, relation=relation, target=a)


@pytest.mark.parametrize(
    "field,value",
    [
        ("modality", "necessary"),
        ("conditions", ["Always"]),
        ("object", "concept:Fact"),
        ("function", "Altered meaning"),
        ("relation", "enables"),
        ("subject_binding", None),
    ],
)
def test_detects_structurally_plausible_drift(drafts, field, value):
    old, new = drafts
    modified = new.draft
    setattr(modified.claims["Clue_MysteryProblem"], field, value)
    assert any("Clue_MysteryProblem" in issue for issue in assess(old.draft, modified))


def test_temporal_scope_and_five_references(index):
    query = Query(index)
    views = Views(index)
    assert [d.code for d in validate(index)] == ["alias", "alias"]
    (delivery,) = query.relationships(subject="concept:Setup", target="concept:Payoff")
    assert delivery.via.record.roles["promise"] == "concept:Promise"
    assert delivery.via.record.conditions
    assert not query.relationships(subject="concept:Clue", target="concept:Recognition")
    assert not query.relationships(subject="concept:KnowledgeDelta", target="concept:Underestimation")
    (correction,) = query.relationships(subject="concept:EpistemicRecognition", target="concept:Underestimation")
    assert ["estimate.estimator", "update.observer"] in correction.via.record.same
    assert len(query.realizations("concept:NarrativeEngine")) == 3
    assert not query.relationships(subject="concept:EngineMode", relation="realizes")
    assert len(query.relationships(subject="concept:DramaticSituation", target="concept:WishFulfillment")) == 2
    assert len(views.concept("concept:Recognition", "understanding").sections["senses"]) == 5
    assert "claim:setup_must_be_resolved" in views.concept("concept:Setup", "evaluation").records


def test_preserves_source_and_rule_meaning(drafts):
    previous, current = drafts
    old, new = previous.draft, current.draft
    new.metadata.origin = "alternate"
    new.claims["setup_must_be_resolved"].guidance = "Force closure."
    issues = assess(old, new)
    assert any("metadata" in issue for issue in issues)
    assert any("setup_must_be_resolved" in issue for issue in issues)


def test_dispositions_cover_exact_source_links(drafts):
    report = drafts[1].report
    rows = report["relationships"]
    assert {k for k, v in rows.items() if v.get("reversed")} == {
        "EventCG_Payoff",
        "StateOverlay_Fact",
        "Fact_KnowledgeDelta",
    }
    retained = {k: v for k, v in rows.items() if "description" in v}
    assert len(retained) == 24
    assert len({v["reason"] for v in retained.values()}) >= 3
    assert report["parent_interpretation"]["relation"] == "presented_in"


def test_new_predicates_require_context(index):
    view = Views(index).concept("concept:KnowledgeDelta", "composition")
    assert "claim:Fact_KnowledgeDelta" in view.sections["outgoing"]
    assert "claim:KnowledgeDelta_Character" in view.sections["outgoing"]
    assert "claim:Fact_KnowledgeDelta" not in view.sections["incoming"]
