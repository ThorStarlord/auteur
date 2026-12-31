"""Optional relationship refinement and preservation checks for the 0.2 pilot."""

import json
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import yaml

from ..schema.canonical import Collection, parse_collection
from .migration import Rehearsal


def _context(name, structure, condition, **roles):
    return dict(
        name=name,
        structure=[structure],
        conditions=[condition],
        about=["concept:" + key for key in roles.values()],
        roles={role: "concept:" + key for role, key in roles.items()},
    )


_CONTEXTS = {
    "InquiryEvidence": _context(
        "Evidence in an inquiry",
        "Separate what the clue bears on from who encounters it. A recipient may misread it.",
        "Use a recipient only where someone actually encounters the material.",
        evidence="Clue",
        inquiry="MysteryProblem",
        recipient="Character",
    ),
    "EpistemicUpdate": _context(
        "Tracking an update",
        "Compare access, belief or concealment before and after an update about the same proposition.",
        "Bind a character only for a character update. Reader access can change independently.",
        update="KnowledgeDelta",
        proposition="Fact",
        observer="Character",
    ),
    "StagedDisclosure": _context(
        "Presenting information in a beat",
        "A beat can present evidence, a disclosure or both. The recipient may already know the answer.",
        "Trace each item to its own beat before treating the presentations as simultaneous.",
        evidence="Clue",
        disclosure="Revelation",
        unit="Beat",
    ),
    "VisualDelivery": _context(
        "Illustrating a payoff",
        "An image can present a moment of delivery.",
        "The selected medium includes an event image.",
        delivery="Payoff",
        image="EventCG",
    ),
    "DisplayedState": _context(
        "Displaying fictional state",
        "A display communicates a fact to an audience.",
        "The display represents established state.",
        proposition="Fact",
        display="StateOverlay",
    ),
    "ScopedProgression": _context(
        "Selecting progression within a scope",
        "An arc can renew or terminate within a larger continuing sequence.",
        "Identify the relevant book, series or arc before applying the mode.",
        mode="EngineMode",
        development="Arc",
    ),
    "PreparedDelivery": _context(
        "Delivery across a narrative horizon",
        "Trace each delivery back to the preparation or promise it answers. A promise can span several deliveries.",
        "Where preparation is intended to precede delivery, compare presentation order within the chosen horizon independently of story chronology.",
        preparation="Setup",
        promise="Promise",
        delivery="Payoff",
    ),
}

# Keys preserve source identity even when the useful question reverses the legacy link.
# Each row specifies predicate, domain, context and the two roles to project.
_BINDINGS = {
    "Clue_MysteryProblem": ("bears_on", "evidence", "InquiryEvidence", "evidence", "inquiry"),
    "Clue_Character": ("received_by", "fiction", "InquiryEvidence", "evidence", "recipient"),
    "Fact_KnowledgeDelta": ("updates_access_to", "epistemic", "EpistemicUpdate", "update", "proposition"),
    "KnowledgeDelta_Character": ("updates_awareness_of", "epistemic", "EpistemicUpdate", "update", "observer"),
    "Revelation_Beat": ("presented_in", "presentation", "StagedDisclosure", "disclosure", "unit"),
    "Clue_parent_Beat": ("presented_in", "presentation", "StagedDisclosure", "evidence", "unit"),
    "EventCG_Payoff": ("presented_in", "presentation", "VisualDelivery", "delivery", "image"),
    "StateOverlay_Fact": ("presented_in", "presentation", "DisplayedState", "proposition", "display"),
    "EngineMode_Arc": ("guides_progression_of", "composition", "ScopedProgression", "mode", "development"),
    "Setup_Payoff": ("enables", "composition", "PreparedDelivery", "preparation", "delivery"),
    "Promise_Payoff": ("enables", "composition", "PreparedDelivery", "promise", "delivery"),
    "Payoff_Setup": ("resolves", "composition", "PreparedDelivery", "delivery", "preparation"),
}


def _binding(key):
    relation, domain, context, left, right = _BINDINGS[key]
    roles = _CONTEXTS[context]["roles"]
    return dict(
        subject=roles[left],
        relation=relation,
        object=roles[right],
        domain=domain,
        via="configuration:" + context,
        subject_binding=left,
        object_binding=right,
    )


def _dump(collection):
    return collection.model_dump(mode="json", by_alias=True, exclude_unset=True)


def assess(previous: Collection, candidate: Collection) -> tuple[str, ...]:
    """Check whether removing the reviewed enrichment recovers the 0.2 content."""
    before, after = _dump(previous), _dump(candidate)
    issues = []
    if after["metadata"] != {**before["metadata"], "version": "0.3"}:
        issues.append("changed source metadata")
    if after.get("configurations") != _CONTEXTS:
        issues.append("changed role configurations")
    for field in ("concepts", "profiles"):
        if before.get(field) != after.get(field):
            issues.append(f"changed {field}")
    old, new = before["claims"], after.get("claims", {})
    for key in sorted(old.keys() | new.keys() | _BINDINGS.keys()):
        if key not in old or key not in new:
            issues.append(f"{key}: missing or additional claim")
            continue
        original, recovered = old[key], new[key].copy()
        if key in _BINDINGS:
            for field, value in _binding(key).items():
                if recovered.get(field) != value:
                    issues.append(f"{key}: changed {field}")
                if field not in original:
                    recovered.pop(field, None)
            if "references" in original:
                endpoints = [new[key].get("subject"), new[key].get("object")]
                if endpoints != original["references"] and endpoints[::-1] != original["references"]:
                    issues.append(f"{key}: changed participants")
                recovered["references"] = original["references"]
                recovered["statement"] = recovered.pop("function", None)
        if recovered != original:
            issues.append(f"{key}: changed source content or qualifications")
    return tuple(issues)


# A description can carry an analogy or dependency without asserting a new causal edge.
_RETAINED = {
    "MysteryProblem_Revelation": "A solution may require several disclosures and an inference.",
    "RedHerring_Clue": "Apparent evidential status depends on the interpretation being tested.",
    "RedHerring_Revelation": "Disclosure can defeat a particular inference without invalidating the evidence.",
    "InvestigativeArc_Clue": "An arc contains a discovery event. The clue itself is evidence.",
    "BSSPriorClaim_KnowledgeDelta": "Unequal awareness can persist without an update.",
    "BSSPriorClaim_Promise": "A missed opportunity need not constitute a promise.",
    "DeceptionLayer_KnowledgeDelta": "A deception may maintain an existing gap without changing knowledge.",
    "HiddennessBarrier_KnowledgeDelta": "The effect of concealment depends on the chosen epistemic mode.",
    "DiscoveryVector_KnowledgeDelta": "Suspicion and proof require distinct evidential thresholds.",
    "DramaticIronyWall_KnowledgeDelta": "Informational advantage is a state and can outlast an update.",
    "CounterTrapParanoia_KnowledgeDelta": "Suspicion changes perceived danger without establishing a fact.",
    "ReclamationOrAftermath_Payoff": "Emotional accounting functions as delivery only against a specific preparation.",
    "BranchPoint_KnowledgeDelta": "The selected branch determines access. A choice alone establishes no update.",
    "IntimateSceneFunction_Promise": "The specific premise and expected delivery must be identified.",
    "SubtextDensity_KnowledgeDelta": "Double meaning can depend on a stable knowledge difference.",
    "NarratorReliability_KnowledgeDelta": "The inference depends on both presentation and reader interpretation.",
    "RenewableProgression_Promise": "Renewal can extend an expectation or raise a different one.",
    "NestedSeries_EngineMode": "Distinct progression choices belong to different nested scopes.",
    "EscalationTier_EngineMode": "A threshold marks progress within a mode without selecting the mode.",
    "EscalationCycle_KnowledgeDelta": "Tracking a shift across cycles requires separate temporal positions.",
    "Conflict_Payoff": "Resolving opposition counts as delivery only against an expectation.",
    "CuckoldryArc_Setup": "The preparation concerns a particular reveal inside the arc.",
    "HumiliationProgression_Setup": "The intended escalation depends on the selected progression pattern.",
    "DesireManipulation_Revelation": "Later disclosure depends on the recipient and what was concealed.",
}


def refine(previous: Rehearsal) -> Rehearsal:
    """Refine a Phase 8.8 archive without changing the original adapter."""
    report = previous.report
    if report["adapter_version"] != "0.2":
        raise ValueError("expected a 0.2 semantic rehearsal")
    original = previous.draft
    data = _dump(original)
    data["metadata"]["version"] = "0.3"
    data["configurations"] = _CONTEXTS
    ledger = {}
    for key, decision in report["decisions"].items():
        if "/relationships/" not in decision["path"] and "/parent_concepts/" not in decision["path"]:
            continue
        claim = data["claims"][key]
        if key in _BINDINGS:
            if "references" in claim:
                del claim["references"]
                claim["function"] = claim.pop("statement")
            claim.update(_binding(key))
            item = _binding(key)
            source = decision["path"].split("/")[2]
            item["reversed"] = item["subject"] != "concept:" + source
        else:
            item = {"description": claim["statement"], "reason": _RETAINED[key]}
        if "/parent_concepts/" in decision["path"]:
            report["parent_interpretation"] = item
        else:
            ledger[key] = item
    encoded = yaml.safe_dump(data, sort_keys=False, allow_unicode=True).encode()
    candidate = parse_collection(encoded.decode())
    candidate.validate_links()
    if issues := assess(original, candidate):
        raise ValueError(issues)
    report.update(adapter_version="0.3", relationships=ledger, draft_sha256=sha256(encoded).hexdigest())
    with ZipFile(BytesIO(previous.archive())) as archive:
        members = [(name, archive.read(name)) for name in archive.namelist() if name.startswith("sources/")]
    members.extend(
        [("draft.yaml", encoded), ("report.json", json.dumps(report, indent=2, ensure_ascii=False).encode())]
    )
    return Rehearsal(tuple(members))
