"""Opt-in review of directed L0 claims. No story evaluation or inference."""

from collections import defaultdict
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from ..schema.canonical import Configuration, RelationalClaim
from . import Index

_CONCEPT = ("concept",)
_CONFIG = ("configuration",)
_BOTH = _CONCEPT + _CONFIG


@dataclass(frozen=True)
class Relation:
    """The subject acts on the object in the direction given by the definition."""

    definition: str
    subjects: tuple[str, ...] = _BOTH
    objects: tuple[str, ...] = _BOTH
    qualifications: tuple[str, ...] = ("conditions",)


_CONTEXTUAL = {
    "bears_on": "The evidence informs an inquiry without guaranteeing a correct inference.",
    "received_by": "The material reaches the recipient through discovery or delivery.",
    "presented_in": "The content appears in the indicated presentation unit or medium.",
    "updates_access_to": "An epistemic change concerns access to or belief about the proposition.",
    "updates_awareness_of": "An epistemic change affects the specified observer.",
    "guides_progression_of": "A chosen mode guides the progression of the target within a scope.",
}

VOCABULARY = MappingProxyType(
    {
        **{name: Relation(text, _CONCEPT, _CONCEPT, ("domain", "conditions")) for name, text in _CONTEXTUAL.items()},
        "resolves": Relation("The subject settles an open issue represented by the object."),
        "invites": Relation(
            "The subject offers an occasion to experience the object.",
            objects=_CONCEPT,
            qualifications=("domain", "conditions"),
        ),
        "enables": Relation("The subject makes the object possible."),
        "contributes_to": Relation("The subject helps bring about the object."),
        "intensifies": Relation("The subject increases the strength of the object."),
        "undermines": Relation("The subject weakens or disrupts the object."),
        "preserves": Relation("The subject maintains the object through change."),
        "exhausts": Relation("The subject uses up a source of further development."),
        "realizes": Relation("The configuration instantiates the target concept.", _CONFIG, _CONCEPT, ()),
        "specializes": Relation("The narrower concept is a subtype of the broader concept.", _CONCEPT, _CONCEPT, ()),
    }
)
ALIASES = MappingProxyType({"preserve": "preserves", "undermine": "undermines"})


@dataclass(frozen=True, order=True)
class Diagnostic:
    ref: str
    code: str
    severity: Literal["error", "review"]
    message: str


def _qualifications(ref: str, claim: RelationalClaim, name: str, rule: Relation):
    for field in rule.qualifications:
        if not getattr(claim, field):
            yield Diagnostic(ref, "missing_" + field, "review", f"Consider specifying {field} for {name}.")
    if claim.modality == "unspecified":
        yield Diagnostic(ref, "unspecified_modality", "review", "Clarify the force of this assertion.")
    if name == "invites" and claim.modality == "necessary":
        yield Diagnostic(
            ref, "audience_certainty", "review", "Distinguish a necessary invitation from a guaranteed response."
        )
    if name == "resolves" and bool(claim.subject_binding) != bool(claim.object_binding):
        yield Diagnostic(ref, "partial_binding", "review", "Check which roles connect the resolution to its target.")


def _reaches(edges: dict[str, set[str]], start: str, target: str) -> bool:
    pending = [start]
    visited = set()
    while pending:
        node = pending.pop()
        if node == target:
            return True
        if node not in visited:
            visited.add(node)
            pending.extend(edges.get(node, ()))
    return False


def _scope(c: RelationalClaim, name: str) -> tuple:
    # Compare authored qualifiers literally. No interpretation of prose.
    return (
        c.subject,
        name,
        c.object,
        c.domain,
        tuple(c.conditions),
        tuple(c.applicability),
        c.via,
        c.subject_binding,
        c.object_binding,
        c.function,
    )


def validate(index: Index) -> tuple[Diagnostic, ...]:
    """Review all linked relational claims, keeping source spellings intact."""
    findings = []
    specializations = defaultdict(set)
    edges = []
    scopes = defaultdict(dict)
    for ref in index.refs:
        if not ref.startswith("claim:"):
            continue
        claim = index.resolve(ref).record
        if not isinstance(claim, RelationalClaim):
            continue
        name = ALIASES.get(claim.relation, claim.relation)
        rule = VOCABULARY.get(name)
        if rule is None:
            findings.append(Diagnostic(ref, "unknown_relation", "error", f"Unregistered relation {name}."))
            continue
        if name != claim.relation:
            findings.append(Diagnostic(ref, "alias", "review", f"Canonical spelling for {claim.relation} is {name}."))
        invalid = False
        for field, allowed in (("subject", rule.subjects), ("object", rule.objects)):
            endpoint = getattr(claim, field)
            if endpoint.partition(":")[0] not in allowed:
                invalid = True
                findings.append(
                    Diagnostic(
                        ref,
                        field + "_family",
                        "error",
                        f"{name} expects {' or '.join(allowed)} as {field}, got {endpoint}.",
                    )
                )
        if invalid:
            continue
        if name == "specializes":
            if claim.modality != "necessary" or claim.conditions or claim.applicability or claim.via:
                findings.append(
                    Diagnostic(ref, "specialization_scope", "error", "Specialization requires unconditional necessity.")
                )
                continue
            specializations[claim.subject].add(claim.object)
            edges.append((ref, claim.subject, claim.object))
        if (
            name == "realizes"
            and claim.object == "concept:NarrativeEngine"
            and claim.modality in ("necessary", "possible", "contingent")
        ):
            config = index.resolve(claim.subject).record
            if isinstance(config, Configuration) and not config.generativity:
                findings.append(
                    Diagnostic(ref, "engine_structure", "error", f"{claim.subject} lacks a generative description.")
                )
        findings.extend(_qualifications(ref, claim, name, rule))
        if claim.modality != "unspecified":
            scopes[_scope(claim, name)].setdefault(claim.modality, []).append(ref)

    for ref, subject, target in edges:
        if _reaches(specializations, target, subject):
            findings.append(
                Diagnostic(
                    ref, "specialization_cycle", "error", f"{target} also specializes {subject} through this chain."
                )
            )
    for group in scopes.values():
        for left, right in (
            ("impossible", "possible"),
            ("impossible", "necessary"),
            ("impossible", "contingent"),
            ("necessary", "contingent"),
        ):
            if right not in group:
                continue
            others = ", ".join(group[right])
            for ref in group.get(left, ()):
                findings.append(
                    Diagnostic(
                        ref,
                        "modality_conflict",
                        "review",
                        f"Compare {left} with {right} in {others} under matching qualifications.",
                    )
                )
    return tuple(sorted(findings))
