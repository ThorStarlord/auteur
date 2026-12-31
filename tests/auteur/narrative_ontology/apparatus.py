"""Test-only application of explicit story evidence to the canonical L0 pilot."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from io import BytesIO

from auteur.narrative_ontology.knowledge import Index, load
from auteur.narrative_ontology.knowledge.query import Query
from auteur.narrative_ontology.loader.migration import rehearse
from auteur.narrative_ontology.loader.relationship_migration import refine
from auteur.narrative_ontology.loader.semantic_migration import reconstruct
from auteur.narrative_ontology.projections import Views

ROOT = Path(__file__).resolve().parents[3]
FIX = Path(__file__).parent / "fixtures"


def build_index(directory: Path) -> Index:
    result = refine(reconstruct(rehearse(ROOT / "data/ontology", revision="apparatus acceptance fixture")))
    draft = directory / "draft.yaml"
    with ZipFile(BytesIO(result.archive())) as archive:
        draft.write_bytes(archive.read("draft.yaml"))
    return load([draft, FIX / "l0_reference.yaml"], optional=[FIX / "legacy_examples.yaml"])


@dataclass(frozen=True)
class Case:
    # The original estimate is always Vale's estimate of Iven's repair skill.
    observer: str = "Vale"
    subject: str = "Iven"
    dimension: str = "repair"
    prior: bool | None = True
    current: bool | None = True
    comparable: bool | None = True
    before: int | None = 1
    reference: int | None = 3
    after: int | None = 3
    attributable: bool | None = True
    interpreted: bool | None = True
    legible: bool | None = True
    private: bool | None = None
    credit_goal: str | None = None
    other_path: bool | None = None
    prepared_first: bool | None = True
    last_question: bool | None = None
    new_task: bool | None = None
    allocation_changes: bool | None = None
    voluntary: bool | None = None
    crowded_out: bool | None = None
    ends: tuple[str, ...] = ()
    transferable: bool | None = None
    training_cost_covered: bool | None = None
    mira_consents: bool | None = None
    residual_duty_covered: bool | None = None


def _all(*facts):
    if False in facts:
        return False
    return None if None in facts else True


def _compare(case, discovery, config):
    if discovery is False:
        return "no discovery", None, None
    if discovery is None or case.prior is None:
        return "unresolved", None, None
    if not case.prior:
        return "no prior estimate", None, None
    slots = {
        "estimate.estimator": "Vale",
        "estimate.subject": "Iven",
        "estimate.dimension": "repair",
        "estimate.attributed": case.before,
        "estimate.reference": case.reference,
        "update.observer": case.observer,
        "update.subject": case.subject,
        "update.dimension": case.dimension,
        "update.after": case.after,
    }
    for left, right in config.same:
        if None in (slots[left], slots[right]):
            return "unresolved", None, None
        if slots[left] != slots[right]:
            return "different assessment", None, None
    if case.current is False:
        return "stale estimate", None, None
    if case.comparable is False:
        return "incomparable", None, None
    transition = config.transition
    if not transition or transition.compare != "ordinal_shortfall":
        raise ValueError("Missing ordinal comparison")
    before, after, reference = (slots[key] for key in (transition.before, transition.after, transition.reference))
    if None in (before, after, reference, case.current, case.comparable):
        return "unresolved", None, None
    if before >= reference:
        return "no initial shortfall", None, None
    if after >= reference:
        return ("corrected" if after == reference else "overshoot"), True, after == reference
    return ("narrowed" if after > before else "unchanged" if after == before else "widened"), False, False


def _alternatives(case):
    checks = ("transferable", "training_cost_covered", "mira_consents", "residual_duty_covered")
    missing = [name for name in checks if getattr(case, name) is None]
    failed = [name for name in checks if getattr(case, name) is False]
    feasibility = "blocked" if failed else "unresolved" if missing else "supported"
    shared = "compatible" if feasibility == "supported" else feasibility
    choices = {
        "permanent duty": ("Iven cannot refuse permanent cover. Mira gets relief.", "conflict", "addressed"),
        "return to garden": ("Iven leaves without explaining who covers Mira's shift.", "compatible", "open"),
        "shared teaching": (
            "Iven volunteers to teach. Coverage depends on Mira's choice and the cost of training.",
            shared,
            shared,
        ),
    }
    options = {}
    for name, (text, freedom, burden) in choices.items():
        effects = {"freedom": freedom, "burden": burden}
        options[name] = {"consequences": text, "assessment": {end: effects[end] for end in case.ends}}
    options["shared teaching"].update(feasibility=feasibility, missing=missing, failed=failed)
    return options


# Each group identifies the evidence supporting one part of the application.
SUPPORT = {
    "discovery": (
        "Clue_MysteryProblem",
        "Clue_Character",
        "Clue_parent_Beat",
        "Revelation_Beat",
        "Fact_KnowledgeDelta",
        "KnowledgeDelta_Character",
    ),
    "correction": ("correction",),
    "reward": ("reward", "privacy", "lost_public_credit"),
    "pressure": ("exposure", "contrast", "displacement"),
    "delivery": ("Setup_Payoff", "Promise_Payoff", "Payoff_Setup"),
    "engines": ("EngineMode_Arc", "exhaustion", "continuation"),
}


class Pilot:
    def __init__(self, index: Index):
        query = Query(index)
        self.entries = {}
        hits = {hit.claim.ref: hit for hit in query.relationships() if hit.claim.record.modality == "possible"}
        for names in SUPPORT.values():
            for name in names:
                hit = hits["claim:" + name]
                self.entries[hit.claim.ref] = hit.claim
                if hit.via:
                    self.entries[hit.via.ref] = hit.via
        self.correction = hits["claim:correction"].via.record
        for realization in query.realizations("concept:NarrativeEngine"):
            config = realization.configuration
            self.entries[config.ref] = config
        views = Views(index)
        for concept in ("Recognition", "Underestimation", "WishFulfillment", "DramaticSituation", "NarrativeEngine"):
            page = views.concept("concept:" + concept, "revision")
            for ref in page.sections["candidates"]:
                self.entries[ref] = page.records[ref]

    def apply(self, case: Case):
        discovery = _all(case.attributable, case.interpreted)
        correction, removed, accurate = _compare(case, discovery, self.correction)
        reward = "open"
        if case.private and case.credit_goal == "public":
            reward = "possible loss"
        if case.private and case.credit_goal == "private" and _all(discovery, case.legible):
            reward = "possible preservation"
        pressure = _all(discovery, case.allocation_changes)
        available = {True: "available", False: "unsupported", None: "unresolved"}
        engines = {
            "DiscoveryChain": ("exhausted" if case.last_question else "open")
            if discovery and case.last_question is not None
            else "unresolved",
            "EverydayMastery": available[case.new_task],
            "ResponsibilityChain": available[pressure],
        }
        # These are author-facing possibilities. Both effects can have evidence.
        effects = {}
        if pressure:
            for ref, supported in (("claim:contrast", case.voluntary), ("claim:displacement", case.crowded_out)):
                if supported:
                    effects[ref] = list(self.entries[ref].record.conditions)
        continuation = {
            name: self.entries["configuration:" + name].record.generativity.continuation
            for name, status in engines.items()
            if status in ("available", "open")
        }
        checks = {
            "ShareTheMethod": pressure,
            "ShiftToConsequences": engines["DiscoveryChain"] == "exhausted" and pressure,
            "RemovePriorEstimate": case.prior is False,
            "RestrictDisclosure": case.private,
        }
        return dict(
            possible_effects=effects,
            continuation=continuation,
            revision_checks={
                name: self.entries["configuration:" + name].record.recheck
                for name, applicable in checks.items()
                if applicable
            },
            discovery=discovery,
            correction=correction,
            shortfall_removed=removed,
            accuracy=accurate,
            public_credit=None,
            observed_audience_response=None,
            reward=reward,
            academy_access=case.other_path if case.private else None,
            pressure={True: "possible", False: "unsupported", None: "unresolved"}[pressure],
            delivery={True: "order supported", False: "review order", None: "unresolved"}[case.prepared_first],
            engines=engines,
            alternatives=_alternatives(case),
        )


CASES = {
    "Vale revises his estimate": Case(),
    "Mira learns instead": Case(observer="Mira"),
    "Teaching replaces repair": Case(dimension="teaching"),
    "Vale overshoots": Case(after=4),
    "No earlier judgment": Case(prior=False),
    "Trace cannot yet be attributed": Case(attributable=None),
    "Private appreciation": Case(private=True, credit_goal="private"),
    "Public vindication desired": Case(private=True, credit_goal="public"),
    "Last question answered": Case(last_question=True, new_task=True, allocation_changes=True),
    "Preserve freedom": Case(allocation_changes=True, ends=("freedom",)),
    "Address Mira's workload": Case(allocation_changes=True, ends=("burden",)),
    "Preserve both": Case(allocation_changes=True, ends=("freedom", "burden")),
    "Voluntary help makes freedom salient": Case(allocation_changes=True, voluntary=True, crowded_out=False),
    "Constant demands crowd out mastery": Case(allocation_changes=True, voluntary=False, crowded_out=True),
    "Voluntary help still consumes the day": Case(allocation_changes=True, voluntary=True, crowded_out=True),
    "Mira declines teaching": Case(allocation_changes=True, ends=("freedom", "burden"), mira_consents=False),
    "Shared teaching with evidence": Case(
        allocation_changes=True,
        ends=("freedom", "burden"),
        mira_consents=True,
        transferable=True,
        training_cost_covered=True,
        residual_duty_covered=True,
    ),
    "Undecided": Case(allocation_changes=True),
}


def report(pilot):
    return {
        "premise": "Mira works six hours on the apparatus. Iven turns the brass ring and leaves.",
        "fact": "Iven repaired the apparatus.",
        "clue": "A trace on the brass ring.",
        "inquiry": "Who repaired the apparatus and how?",
        "scope": "Book",
        "interpretation": {
            "levels": "1 to 4 are ordered estimates. Level 3 is the warranted repair skill in the base case.",
            "allocation_changes": "Discovery lets the informed observer request help that could affect Iven’s freedom and Mira’s workload.",
            "new_task": "A fresh task offers an appreciable variation on mastery.",
            "voluntary": "The pressure highlights freedom and Iven experiences helping as voluntary.",
            "crowded_out": "Repeated requests displace the valued experience of unhurried mastery.",
            "unknown": "Null marks absent evidence or an undecided intention. An unselected end receives no verdict.",
            "limits": "The harness supplies case-specific judgments. L0 provides evidence and alternatives. No observed audience response is supplied.",
        },
        "support": {topic: ["claim:" + key for key in keys] for topic, keys in SUPPORT.items()},
        "knowledge": {
            ref: dict(
                digest=entry.source.digest,
                collection=entry.source.collection_id,
                record=entry.record.model_dump(mode="json", by_alias=True, exclude_unset=True),
            )
            for ref, entry in pilot.entries.items()
        },
        "cases": {name: dict(evidence=asdict(case), result=pilot.apply(case)) for name, case in CASES.items()},
    }


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        print(json.dumps(report(Pilot(build_index(Path(directory)))), indent=2, ensure_ascii=False))
