from pathlib import Path

import pytest
import yaml

from auteur.narrative_ontology.knowledge import UnknownReference, load
from auteur.narrative_ontology.knowledge.query import Query

REFERENCE = Path(__file__).parent / "fixtures/l0_reference.yaml"
ENGINE = "concept:NarrativeEngine"
WISH = "concept:WishFulfillment"
DRAMA = "concept:DramaticSituation"
RECOGNITION = "concept:Recognition"
UPDATE = "concept:EpistemicRecognition"
LOW = "concept:Underestimation"


@pytest.fixture(scope="module")
def query():
    return Query(load([REFERENCE]))


def test_direction_sense_and_evidence(query):
    assert not query.relationships(subject=RECOGNITION, relation="resolves")
    assert not query.relationships(subject=LOW, relation="enables")
    assert not query.relationships(subject=LOW, target=UPDATE)
    (result,) = query.relationships(subject=UPDATE, relation="resolves", target=LOW)
    assert result.claim.ref == "claim:correction"
    assert result.subject.ref == UPDATE and result.target.ref == LOW
    assert result.via.ref == "configuration:CorrectiveDiscovery"
    claim = result.claim.record
    assert claim.conditions and claim.explanation and claim.modality == "possible"
    assert result.claim.source.path == REFERENCE
    claim.conditions.clear()
    assert query.relationships(relation="resolves")[0].claim.record.conditions


def test_contextual_contributions_and_aliases(query):
    assert [r.relation for r in query.relationships(subject=DRAMA, target=WISH)] == ["intensifies", "undermines"]
    assert query.relationships(target=WISH, relation="invites")[0].subject.ref == "configuration:IndependentDiscovery"
    assert query.relationships(subject=LOW, relation="contributes_to")[0].target.ref == DRAMA
    assert query.relationships(relation="undermine") == query.relationships(relation="undermines")
    (hit,) = query.relationships(relation="preserves")
    assert hit.claim.record.relation == "preserve"
    assert hit.diagnostics[0].code == "alias"


def test_engine_evidence(query):
    engines = query.realizations(ENGINE)
    assert [e.configuration.ref for e in engines] == [
        "configuration:DiscoveryChain",
        "configuration:EverydayMastery",
        "configuration:ResponsibilityChain",
    ]
    assert all(e.declared for e in engines)
    assert [len(e.claims) for e in engines] == [0, 1, 0]
    chain = engines[0].configuration
    assert chain.record.generativity.continuation and chain.record.generativity.exhaustion
    assert query.relationships(target=chain.ref, relation="exhausts")[0].subject.ref == UPDATE


def test_claim_only_realization_and_invalid_evidence(tmp_path):
    data = yaml.safe_load(REFERENCE.read_text())
    data["claims"]["reward"]["relation"] = "unregistered"
    data["claims"]["contrast"]["subject"] = "claim:reward"
    data["claims"]["privacy"]["relation"] = "realizes"
    data["claims"]["lost_public_credit"].update(relation="realizes", modality="impossible")
    path = tmp_path / "variant.yaml"
    path.write_text(yaml.safe_dump(data))
    q = Query(load([path]))
    (result,) = q.realizations(WISH)
    assert not result.declared and [c.claim.ref for c in result.claims] == ["claim:privacy"]
    assert not q.relationships(relation="intensifies")
    assert q.entry("claim:reward").root.record.relation == "unregistered"


def test_assessment_path_and_budget(query):
    page = query.entry(RECOGNITION, purpose="assessment", depth=2, budget=50)
    assert [h.entry.ref for h in page.direct] == ["claim:meaningful_credit"]
    assert page.direct[0].entry.record.diagnosis.hypothesis
    candidate = next(h for h in page.linked if h.entry.ref == "configuration:RestrictDisclosure")
    assert [(step.direction, step.ref) for step in candidate.path] == [
        ("incoming", "claim:meaningful_credit"),
        ("outgoing", candidate.entry.ref),
    ]
    short = query.entry(RECOGNITION, purpose="assessment", depth=1)
    assert short.depth_limited and not short.linked
    small = query.entry(RECOGNITION, budget=1)
    assert small.budget_limited and len(small.direct) == 1 and not small.linked


def test_paths_terminate_and_are_stable(query):
    page = query.entry(ENGINE, depth=100, budget=100)
    refs = [h.entry.ref for h in page.direct + page.linked]
    assert len(refs) == len(set(refs)) and ENGINE not in refs
    assert not page.depth_limited and not page.budget_limited
    assert page == query.entry(ENGINE, depth=100, budget=100)


def test_bad_queries(query):
    with pytest.raises(UnknownReference):
        query.relationships(subject="recognition")
    with pytest.raises(ValueError):
        query.relationships(relation="unknown")
    for args in ({"purpose": "bad"}, {"budget": -1}, {"depth": -1}):
        with pytest.raises(ValueError):
            query.entry(WISH, **args)


def test_cross_file_origins_and_optional_isolation(tmp_path):
    data = yaml.safe_load(REFERENCE.read_text())
    claim = data["claims"].pop("correction")
    # Keep profiles that reference the claim in the same optional selection.
    pack = {
        "metadata": dict(data["metadata"], id="extra"),
        "claims": {"correction": claim},
        "profiles": data.pop("profiles"),
    }
    core, extra = tmp_path / "core.yaml", tmp_path / "extra.yaml"
    core.write_text(yaml.safe_dump(data), encoding="utf-8")
    extra.write_text(yaml.safe_dump(pack), encoding="utf-8")
    base = Query(load([core]))
    extended = Query(load([core], optional=[extra]))
    (hit,) = extended.relationships(subject=UPDATE, target=LOW)
    assert hit.claim.source.path == extra
    assert hit.via.source.path == hit.subject.source.path == hit.target.source.path == core
    assert not base.relationships(subject=UPDATE, target=LOW)
    assert not base.entry(RECOGNITION, purpose="profiles").direct
    assert extended.entry(RECOGNITION, purpose="profiles").direct
