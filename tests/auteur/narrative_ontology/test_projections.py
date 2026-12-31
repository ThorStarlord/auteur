import json
from pathlib import Path

import pytest
import yaml

from auteur.narrative_ontology.knowledge import UnknownReference, load
from auteur.narrative_ontology.projections import Views

REFERENCE = Path(__file__).parent / "fixtures/l0_reference.yaml"
ROOTS = ("WishFulfillment", "DramaticSituation", "Underestimation", "Recognition", "NarrativeEngine")


@pytest.fixture(scope="module")
def views():
    return Views(load([REFERENCE]))


@pytest.mark.parametrize("name", ROOTS)
def test_complete_consumer_payloads(views, name):
    ref = "concept:" + name
    for purpose in ("understanding", "construction", "composition", "evaluation", "revision"):
        view = views.concept(ref, purpose)
        payload = json.loads(json.dumps(view.to_dict()))
        assert payload["version"] == "0.1" and payload["purpose"] == purpose
        assert payload["root"] == ref and not payload["truncated"]
        assert payload["records"][ref]["data"]["definition"]
        assert set(payload["records"]) == {ref, *[r for group in payload["sections"].values() for r in group]}
        assert all(row["source"]["digest"] and "path" not in row["source"] for row in payload["records"].values())
        assert payload == views.concept(ref, purpose).to_dict()


def test_understanding_is_not_sense_selection(views):
    page = views.concept("concept:Recognition", "understanding")
    assert page.sections["senses"] == tuple(page.records[page.root].record.senses)
    assert len(page.sections["senses"]) == 5
    assert "claim:correction" not in page.records
    assert page.records[page.root].record.distinction


def test_construction_and_composition(views):
    page = views.concept("concept:NarrativeEngine", "construction")
    assert len(page.sections["realizations"]) == 3
    assert page.records["configuration:DiscoveryChain"].record.generativity.continuation
    assert "claim:continuation" in page.sections["affordances"]
    assert "configuration:ShareTheMethod" not in page.records
    comp = views.concept("concept:NarrativeEngine", "composition")
    assert "configuration:IndependentDiscovery" in comp.sections["dependencies"]
    drama = views.concept("concept:DramaticSituation", "composition")
    assert {"claim:contrast", "claim:displacement"} <= set(drama.sections["outgoing"])
    assert "claim:error" in drama.sections["incoming"]
    assert drama.records["claim:contrast"].record.conditions
    assert drama.records["claim:contrast"].record.modality == "possible"


def test_assessment_and_candidate_preserve_context(views):
    evaluation = views.concept("concept:Underestimation", "evaluation")
    assert evaluation.records["claim:credible_gap"].record.diagnosis.hypothesis
    assert "configuration:CorrectiveDiscovery" in evaluation.sections["limits"]
    assert "configuration:RemovePriorEstimate" not in evaluation.records
    revision = views.concept("concept:WishFulfillment", "revision")
    assert revision.sections["candidates"] == ("configuration:RestrictDisclosure",)
    assert "configuration:RemovePriorEstimate" in revision.sections["related"]
    data = revision.to_dict()["records"]["configuration:RestrictDisclosure"]["data"]
    assert data["transformation"]["from"] and data["preserve"] and data["recheck"]
    assert "claim:privacy" in revision.sections["effects"]
    assert revision.to_dict()["records"]["claim:privacy"]["diagnostics"][0]["code"] == "alias"


def test_budget_and_snapshot_isolation(views):
    ref = "concept:Recognition"
    page = views.concept(ref, "revision", budget=2)
    assert page.truncated and len(page.records) == 3
    assert "configuration:RestrictDisclosure" in page.records
    page.records[ref].record.senses.clear()
    assert len(views.concept(ref, "understanding").sections["senses"]) == 5
    empty = views.concept(ref, "revision", budget=0)
    assert empty.truncated and list(empty.records) == [ref]
    with pytest.raises(UnknownReference):
        views.concept("Recognition", "understanding")
    with pytest.raises(TypeError):
        views.concept("claim:error", "understanding")
    for purpose, budget in [("bad", 2), ("construction", -1), ("evaluation", True)]:
        with pytest.raises(ValueError):
            views.concept(ref, purpose, budget=budget)


def test_optional_sources_and_semantic_filter(tmp_path):
    data = yaml.safe_load(REFERENCE.read_text())
    extra = {
        "metadata": dict(data["metadata"], id="overlay"),
        "claims": {
            "note": {"statement": "An alternative.", "references": ["concept:Recognition"], "basis": "example"},
            "invalid": dict(data["claims"]["contrast"], relation="unregistered"),
        },
    }
    path = tmp_path / "extra.yaml"
    path.write_text(yaml.safe_dump(extra))
    views = Views(load([REFERENCE], optional=[path]))
    page = views.concept("concept:Recognition", "understanding")
    assert page.records["claim:note"].source.collection_id == "overlay"
    assert "claim:invalid" not in views.concept("concept:DramaticSituation", "composition").records


def test_revision_keeps_cross_concept_tradeoffs(views):
    page = views.concept("concept:Recognition", "revision")
    assert set(page.sections["effects"]) == {"claim:privacy", "claim:lost_public_credit"}
    for ref in page.sections["effects"]:
        effect = page.records[ref].record
        assert effect.object == "concept:WishFulfillment"
        assert effect.conditions and effect.modality == "possible"
        assert page.diagnostics[ref][0].code == "alias"
