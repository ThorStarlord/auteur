"""Explicit canonical snapshots, independent of legacy ontology discovery."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import yaml

from ..schema.canonical import (
    AssessmentClaim,
    Collection,
    Concept,
    Configuration,
    DescriptiveClaim,
    Profile,
    RelationalClaim,
    parse_collection,
)

Record = Concept | Configuration | Profile | AssessmentClaim | DescriptiveClaim | RelationalClaim
_FAMILIES = ("concept", "claim", "configuration", "profile")


class CollectionError(ValueError):
    """The selected files cannot form a complete snapshot."""


class UnknownReference(KeyError):
    """An exact typed key is absent from this snapshot."""


@dataclass(frozen=True)
class Source:
    path: Path
    collection_id: str
    version: str
    origin: str
    digest: str


@dataclass(frozen=True)
class Entry:
    ref: str
    record: Record
    source: Source


@dataclass(frozen=True, order=True)
class Match:
    ref: str
    reason: str
    term: str


def discover(directory: Path) -> tuple[Path, ...]:
    """List immediate YAML files without parsing or activating them."""
    return tuple(sorted(p for p in directory.iterdir() if p.suffix.lower() in {".yaml", ".yml"} and p.is_file()))


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def _links(record: Record) -> Iterator[str]:
    """Only declared reference fields participate in the graph."""
    if isinstance(record, Concept):
        yield from record.senses
    elif isinstance(record, Configuration):
        yield from record.about
        yield from record.roles.values()
        yield from record.uses
        if record.realizes:
            yield record.realizes
    elif isinstance(record, Profile):
        yield from (member.ref for member in record.includes)
    else:
        if record.via:
            yield record.via
        if record.candidate:
            yield record.candidate
        if isinstance(record, DescriptiveClaim):
            yield from record.references
        else:
            yield record.subject
            if isinstance(record, RelationalClaim):
                yield record.object


class Index:
    """Read-only queries over a validated selection. Record results are detached."""

    def __init__(self, entries: dict[str, Entry]):
        self._entries = dict(sorted(entries.items()))
        self._terms = defaultdict(set)
        self._incoming = defaultdict(list)
        self._outgoing = {}
        self._relations = defaultdict(list)
        self._roles = defaultdict(set)
        self._profiles = defaultdict(set)
        self._collections = defaultdict(list)
        for ref, entry in self._entries.items():
            record = entry.record
            self._collections[entry.source.collection_id].append(ref)
            self._outgoing[ref] = tuple(sorted(set(_links(record))))
            for target in self._outgoing[ref]:
                self._incoming[target].append(ref)
            if isinstance(record, Concept):
                for reason, terms in (("name", [record.name]), ("alias", record.aliases), *record.terminology.items()):
                    for term in terms:
                        self._terms[_normalize(term)].add(Match(ref, reason, term))
            elif isinstance(record, RelationalClaim):
                self._relations[record.relation].append(ref)
            elif isinstance(record, Configuration):
                for role in record.roles:
                    self._roles[role].add(ref)
            elif isinstance(record, Profile):
                for member in record.includes:
                    self._profiles[member.ref].add(ref)
                    self._roles[member.role].add(ref)

    @property
    def refs(self) -> tuple[str, ...]:
        return tuple(self._entries)

    def _entry(self, ref: str) -> Entry:
        if ref not in self._entries:
            raise UnknownReference(ref)
        return self._entries[ref]

    def resolve(self, ref: str) -> Entry:
        entry = self._entry(ref)
        return Entry(ref, entry.record.model_copy(deep=True), entry.source)

    def terms(self, text: str) -> tuple[Match, ...]:
        return tuple(sorted(self._terms.get(_normalize(text), ())))

    def senses(self, ref: str) -> tuple[str, ...]:
        record = self._entry(ref).record
        if not isinstance(record, Concept):
            raise TypeError(f"{ref} is not a concept")
        return tuple(record.senses)

    def incoming(self, ref: str) -> tuple[str, ...]:
        self._entry(ref)
        return tuple(self._incoming.get(ref, ()))

    def outgoing(self, ref: str) -> tuple[str, ...]:
        self._entry(ref)
        return self._outgoing[ref]

    def profiles_for(self, ref: str) -> tuple[str, ...]:
        self._entry(ref)
        return tuple(sorted(self._profiles.get(ref, ())))

    def by_relation(self, relation: str) -> tuple[str, ...]:
        return tuple(self._relations.get(relation, ()))

    def by_role(self, role: str) -> tuple[str, ...]:
        return tuple(sorted(self._roles.get(role, ())))

    def from_collection(self, collection_id: str) -> tuple[str, ...]:
        return tuple(self._collections.get(collection_id, ()))


def _read(path: Path) -> tuple[Collection, Source]:
    try:
        raw = path.read_bytes()
        doc = parse_collection(raw.decode("utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        detail = getattr(exc, "problem", None) or str(exc)
        raise CollectionError(f"{path}: {detail}") from exc
    meta = doc.metadata
    return doc, Source(path, meta.id, meta.version, meta.origin, sha256(raw).hexdigest())


def load(core: Iterable[Path], *, optional: Iterable[Path] = ()) -> Index:
    """Validate core, then the complete selection, before publishing any index."""
    entries = {}
    sources = {}
    families = {family + "s": {} for family in _FAMILIES}
    for paths in (core, optional):
        selected = sorted(paths)
        if not selected:
            if not entries:
                raise CollectionError("empty core selection")
            continue
        for path in selected:
            doc, source = _read(path)
            key = source.collection_id
            if key in sources:
                raise CollectionError(f"duplicate collection {key}: {sources[key]} and {path}")
            sources[key] = path
            for family in _FAMILIES:
                field = family + "s"
                for name, record in getattr(doc, field).items():
                    ref = f"{family}:{name}"
                    if ref in entries:
                        raise CollectionError(f"duplicate {ref}: {entries[ref].source.path} and {path}")
                    entries[ref] = Entry(ref, record, source)
                    families[field][name] = record
        # Temporary union only for the existing structural and binding checks.
        # Each published entry retains its own metadata.
        try:
            Collection(metadata=doc.metadata, **families).validate_links()
        except ValueError as exc:
            raise CollectionError(str(exc)) from exc
    return Index(entries)
