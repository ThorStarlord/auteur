"""Opt-in purpose-specific projections of canonical L0 knowledge."""

from collections.abc import Iterable
from dataclasses import asdict, dataclass, field

from ..knowledge import Entry, Index
from ..knowledge.query import Query
from ..knowledge.semantics import Diagnostic
from ..schema.canonical import AssessmentClaim, Concept, Configuration, DescriptiveClaim

_PURPOSES = {"understanding", "construction", "composition", "evaluation", "revision"}


@dataclass(frozen=True)
class View:
    root: str
    purpose: str
    sections: dict[str, tuple[str, ...]]
    records: dict[str, Entry]
    truncated: bool
    diagnostics: dict[str, tuple[Diagnostic, ...]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Return a detached JSON payload with one authored record per identity."""
        records = {}
        for ref, entry in self.records.items():
            source = asdict(entry.source)
            del source["path"]
            records[ref] = {
                "source": source,
                "data": entry.record.model_dump(mode="json", by_alias=True, exclude_unset=True),
                "diagnostics": [asdict(d) for d in self.diagnostics.get(ref, ())],
            }
        return {
            "version": "0.1",
            "root": self.root,
            "purpose": self.purpose,
            "sections": {key: list(refs) for key, refs in self.sections.items()},
            "records": records,
            "truncated": self.truncated,
        }


class Views:
    """Assemble independent views from a single explicit snapshot."""

    def __init__(self, index: Index):
        self._index = index
        self._query = Query(index)

    def concept(self, ref: str, purpose: str, *, budget: int = 32) -> View:
        if purpose not in _PURPOSES:
            raise ValueError(f"Unknown view {purpose!r}")
        if type(budget) is not int or budget < 0:
            raise ValueError("budget must be a nonnegative integer")
        root = self._index.resolve(ref)
        if not isinstance(root.record, Concept):
            raise TypeError(f"{ref} is not a concept")

        records = {ref: root}
        sections = {}
        diagnostics = {}
        truncated = False

        def add(section: str, refs: Iterable[str]) -> None:
            nonlocal truncated
            selected = []
            for key in dict.fromkeys(refs):
                if key not in records:
                    if len(records) - 1 >= budget:
                        truncated = True
                        continue
                    records[key] = self._index.resolve(key)
                selected.append(key)
            sections[section] = tuple(selected)

        neighbors = {key: self._index.resolve(key).record for key in self._index.incoming(ref)}
        configs = {
            key: c
            for key, c in neighbors.items()
            if isinstance(c, Configuration) and (ref in c.about or c.realizes == ref)
        }
        assessments = {key: c for key, c in neighbors.items() if isinstance(c, AssessmentClaim) and c.subject == ref}

        if purpose == "understanding":
            add("senses", root.record.senses)
            add("descriptions", (key for key, c in neighbors.items() if isinstance(c, DescriptiveClaim)))
        elif purpose == "evaluation":
            add("assessments", assessments)
            add("limits", (key for key, c in configs.items() if c.limit))
        else:
            if purpose == "revision":
                add("assessments", assessments)
                candidates = [c.candidate for c in assessments.values() if c.candidate]
                add("candidates", candidates)
                add("related", (key for key, c in configs.items() if c.transformation and key not in candidates))
                relationships = tuple(
                    hit
                    for change in sections["candidates"] + sections["related"]
                    for hit in self._query.relationships(subject=change)
                )
                add("effects", (r.claim.ref for r in relationships))
            else:
                outgoing = self._query.relationships(subject=ref)
                incoming = self._query.relationships(target=ref)
                relationships = outgoing + incoming
            if purpose == "construction":
                add("realizations", (r.configuration.ref for r in self._query.realizations(ref)))
                add("affordances", (r.claim.ref for r in relationships))
                add("mechanisms", (r.via.ref for r in relationships if r.via))
                add("methods", (key for key, c in configs.items() if c.operation or c.structure))
            elif purpose == "composition":
                add("outgoing", (r.claim.ref for r in outgoing))
                add("incoming", (r.claim.ref for r in incoming))
                add("configurations", (key for key, c in configs.items() if c.uses))
                add("dependencies", (dep for c in configs.values() for dep in c.uses))
                add("profiles", self._index.profiles_for(ref))
            diagnostics = {
                r.claim.ref: r.diagnostics for r in relationships if r.claim.ref in records and r.diagnostics
            }
        return View(ref, purpose, sections, records, truncated, diagnostics)
