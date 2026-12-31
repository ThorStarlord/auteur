"""Read-only rehearsal for checkout L0 resources. Never registers a provider."""

import json
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile, ZipInfo

import yaml

from ..knowledge import discover
from ..schema.canonical import Collection, _Loader, parse_collection


@dataclass(frozen=True)
class Rehearsal:
    """Keep the baseline immutable even when callers edit a returned draft."""

    _members: tuple[tuple[str, bytes], ...]

    @property
    def draft(self) -> Collection:
        return parse_collection(dict(self._members)["draft.yaml"].decode())

    @property
    def report(self) -> dict:
        return json.loads(dict(self._members)["report.json"])

    def archive(self) -> bytes:
        data = BytesIO()
        with ZipFile(data, "w") as archive:
            for name, raw in self._members:
                archive.writestr(ZipInfo(name), raw)
        return data.getvalue()

    def verify(self, payload: bytes) -> None:
        """Compare every member with the captured bytes, without extracting paths."""
        try:
            with ZipFile(BytesIO(payload)) as archive:
                if sorted(archive.namelist()) != sorted(key for key, _ in self._members):
                    raise ValueError("missing, duplicate or unexpected archive member")
                for name, raw in self._members:
                    if archive.getinfo(name).file_size != len(raw) or archive.read(name) != raw:
                        raise ValueError(f"changed member {name}")
        except BadZipFile as exc:
            raise ValueError(f"invalid migration archive: {exc}") from exc


def _pointer(*parts: str) -> str:
    return "".join("/" + key.replace("~", "~0").replace("/", "~1") for key in parts)


def _catalog(doc, fields, concepts):
    if not isinstance(doc["concepts"], dict):
        raise ValueError("invalid concepts mapping")
    for key, record in doc["concepts"].items():
        if key in concepts:
            raise ValueError(f"duplicate concept {key}")
        if not isinstance(record, dict) or not {"name", "definition"} <= record.keys():
            raise ValueError(f"incomplete concept {key}")
        concepts[key] = {field: record[field] for field in ("name", "definition")}
        for field in record:
            path = _pointer("concepts", key, field)
            if field in concepts[key]:
                fields[path] = {"status": "mapped", "target": path}
            elif field in ("category", "parent_concepts", "relationships", "validation_rules"):
                fields[path] = {"status": "review", "reason": "legacy semantics require editorial review"}
            else:
                fields[path] = {"status": "unmapped"}


def _wish_map(doc, fields, concepts, profiles, unresolved):
    if not isinstance(doc["engines"], dict):
        raise ValueError("invalid engines mapping")
    for key, engine in doc["engines"].items():
        if not isinstance(engine, dict) or not {"name", "core_reward"} <= engine.keys():
            raise ValueError(f"incomplete engine {key}")
        terms = engine.get("fitting_tropes")
        if not isinstance(terms, list) or not all(isinstance(term, str) for term in terms):
            raise ValueError(f"invalid fitting_tropes for {key}")
        missing = sorted(set(terms) - concepts.keys())
        unresolved.update(missing)
        targets = {"name": "name", "core_reward": "organizing_interest", "fitting_tropes": "includes"}
        if not missing and terms:
            if key in profiles:
                raise ValueError(f"duplicate profile {key}")
            profiles[key] = {
                "name": engine["name"],
                "organizing_interest": engine["core_reward"],
                "includes": [{"ref": f"concept:{term}", "role": "fitting trope"} for term in terms],
            }
        for field in engine:
            path = _pointer("engines", key, field)
            if field in targets and terms and not missing:
                fields[path] = {"status": "mapped", "target": _pointer("profiles", key, targets[field])}
            elif field in targets:
                fields[path] = {"status": "review", "reason": "incomplete trope links", "missing": missing}
            elif field in ("escalation_direction", "key_risk"):
                fields[path] = {"status": "review", "reason": "requires qualified construction knowledge"}
            else:
                fields[path] = {"status": "unmapped"}


def rehearse(directory: Path, *, revision: str) -> Rehearsal:
    """Capture explicit files first. Resolve advisory references only after catalog collection."""
    if not revision.strip():
        raise ValueError("missing source revision")
    members = []
    sources = {}
    concepts, profiles = {}, {}
    maps = []
    unresolved = set()
    for path in discover(directory):
        raw = path.read_bytes()
        members.append(("sources/" + path.name, raw))
        try:
            doc = yaml.load(raw.decode("utf-8"), Loader=_Loader)
        except (yaml.YAMLError, UnicodeError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
        if not isinstance(doc, dict):
            raise ValueError(f"{path.name}: expected a mapping")
        if not isinstance(doc.get("metadata", {}), dict):
            raise ValueError(f"{path.name}: invalid metadata")
        fields = {}
        adapter = "archive"
        for section in doc:
            if section == "concepts":
                adapter = "catalog"
                _catalog(doc, fields, concepts)
            elif section == "engines" and path.name == "wish_fulfillment_map.yaml":
                adapter = "wish_map"
                maps.append((doc, fields))
            else:
                status = {
                    "metadata": "compatibility",
                    "extends": "review",
                    "combos": "review",
                    "polarity_modes": "review",
                    "story_packs": "workflow",
                    "structures": "workflow",
                    "scene_card": "workflow",
                    "author_brief": "workflow",
                }.get(section, "unmapped")
                fields[_pointer(section)] = {"status": status}
        sources[path.name] = {
            "adapter": adapter,
            "version": doc.get("metadata", {}).get("version"),
            "sha256": sha256(raw).hexdigest(),
            "fields": fields,
        }
    for doc, fields in maps:
        _wish_map(doc, fields, concepts, profiles, unresolved)
    draft = Collection(
        metadata={"id": "legacy_draft", "schema_version": "0.1", "version": "0.1", "origin": revision},
        concepts=concepts,
        profiles=profiles,
    )
    data = draft.model_dump(mode="json", by_alias=True, exclude_unset=True)
    encoded = yaml.safe_dump(data, allow_unicode=True, sort_keys=False).encode()
    restored = parse_collection(encoded.decode())
    restored.validate_links()
    if restored != draft:
        raise ValueError("draft changed during serialization")
    report = {
        "revision": revision,
        "adapter_version": "0.1",
        "status": "draft",
        "counts": dict(Counter(item["status"] for source in sources.values() for item in source["fields"].values())),
        "sources": sources,
        "unresolved_terms": sorted(unresolved),
        "draft_sha256": sha256(encoded).hexdigest(),
    }
    members.extend(
        [("draft.yaml", encoded), ("report.json", json.dumps(report, indent=2, ensure_ascii=False).encode())]
    )
    return Rehearsal(tuple(members))
