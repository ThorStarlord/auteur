"""Read-only evidence retrieval from one canonical snapshot."""

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Literal

from ..schema.canonical import AssessmentClaim, Concept, Configuration, Profile, RelationalClaim
from . import Entry, Index
from .semantics import ALIASES, VOCABULARY, Diagnostic, validate


@dataclass(frozen=True)
class Relationship:
    relation: str
    claim: Entry
    subject: Entry
    target: Entry
    via: Entry | None
    diagnostics: tuple[Diagnostic, ...]


@dataclass(frozen=True)
class Realization:
    configuration: Entry
    declared: bool
    claims: tuple[Relationship, ...]


@dataclass(frozen=True)
class Step:
    direction: Literal["incoming", "outgoing"]
    ref: str


@dataclass(frozen=True)
class Hit:
    entry: Entry
    path: tuple[Step, ...]


@dataclass(frozen=True)
class Page:
    root: Entry
    direct: tuple[Hit, ...]
    linked: tuple[Hit, ...]
    depth_limited: bool
    budget_limited: bool


_PURPOSES = {
    "all": object,
    "relationships": RelationalClaim,
    "assessment": AssessmentClaim,
    "construction": Configuration,
    "profiles": Profile,
}


class Query:
    """Reuse snapshot diagnostics across queries. Resolve fresh copies for each result."""

    def __init__(self, index: Index):
        self._index = index
        self._diagnostics = defaultdict(list)
        for diagnostic in validate(index):
            self._diagnostics[diagnostic.ref].append(diagnostic)

    def relationships(
        self, *, subject: str | None = None, relation: str | None = None, target: str | None = None
    ) -> tuple[Relationship, ...]:
        """Return semantically valid directed claims, including negative modalities."""
        index = self._index
        candidates = None
        if relation is not None:
            relation = ALIASES.get(relation, relation)
            if relation not in VOCABULARY:
                raise ValueError(f"Unknown relation {relation!r}")
            candidates = set(index.by_relation(relation))
            for alias, canonical in ALIASES.items():
                if canonical == relation:
                    candidates.update(index.by_relation(alias))
        for endpoint in (subject, target):
            if endpoint is not None:
                refs = set(index.incoming(endpoint))
                candidates = refs if candidates is None else candidates & refs

        results = []
        for ref in index.refs if candidates is None else sorted(candidates):
            if not ref.startswith("claim:"):
                continue
            entry = index.resolve(ref)
            claim = entry.record
            if not isinstance(claim, RelationalClaim):
                continue
            if subject is not None and claim.subject != subject:
                continue
            if target is not None and claim.object != target:
                continue
            diagnostics = tuple(self._diagnostics.get(ref, ()))
            if any(d.severity == "error" for d in diagnostics):
                continue
            results.append(
                Relationship(
                    ALIASES.get(claim.relation, claim.relation),
                    entry,
                    index.resolve(claim.subject),
                    index.resolve(claim.object),
                    index.resolve(claim.via) if claim.via else None,
                    diagnostics,
                )
            )
        return tuple(results)

    def realizations(self, concept: str) -> tuple[Realization, ...]:
        """Group declarations and positive claims without treating 'about' as evidence."""
        if not isinstance(self._index.resolve(concept).record, Concept):
            raise TypeError(f"{concept} is not a concept")
        declared = set()
        claims = defaultdict(list)
        for ref in self._index.incoming(concept):
            if ref.startswith("configuration:"):
                config = self._index.resolve(ref).record
                if isinstance(config, Configuration) and config.realizes == concept:
                    declared.add(ref)
        for hit in self.relationships(relation="realizes", target=concept):
            if hit.claim.record.modality in ("necessary", "possible", "contingent"):
                claims[hit.subject.ref].append(hit)
        return tuple(
            Realization(self._index.resolve(ref), ref in declared, tuple(claims.get(ref, ())))
            for ref in sorted(declared.union(claims))
        )

    def entry(self, ref: str, *, purpose: str = "all", depth: int = 1, budget: int = 32) -> Page:
        """Browse direct records first, then one shortest path per linked record."""
        if purpose not in _PURPOSES:
            raise ValueError(f"Unknown purpose {purpose!r}")
        if any(type(n) is not int or n < 0 for n in (depth, budget)):
            raise ValueError("depth and budget must be nonnegative integers")
        root = self._index.resolve(ref)
        seen = {ref}
        pending = deque([(ref, ())])
        direct, linked = [], []
        depth_limited = False
        while pending:
            current, path = pending.popleft()
            for direction, neighbors in (("outgoing", self._index.outgoing), ("incoming", self._index.incoming)):
                for neighbor in neighbors(current):
                    if neighbor in seen:
                        continue
                    entry = self._index.resolve(neighbor)
                    if not path and not isinstance(entry.record, _PURPOSES[purpose]):
                        continue
                    if len(path) == depth:
                        depth_limited = True
                        continue
                    if len(seen) - 1 >= budget:
                        return Page(root, tuple(direct), tuple(linked), depth_limited, True)
                    seen.add(neighbor)
                    route = (*path, Step(direction, neighbor))
                    hits = linked if path else direct
                    hits.append(Hit(entry, route))
                    pending.append((neighbor, route))
        return Page(root, tuple(direct), tuple(linked), depth_limited, False)
