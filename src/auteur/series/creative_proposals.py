"""Series-level creative proposals a Working Book may inherit (2026-11-28, Series-scale inheritance increment).

A Series construction (its artistic proposals, placements, dependencies, relationships, alternatives and unresolved assumptions)
is recorded here as one immutable set of noncanonical proposals. A Working Book develop names the proposals it needs; the owner
carries only those into the packet, and a Book element cites one with a `creative_proposal` reference that the owner checks.

The set's authority is fixed by the owner. An input cannot declare it, and a set is never author material or accepted canon.
A set is identified by the sha256 of its canonical JSON; a proposal is cited as `<set digest>#<proposal id>`.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator, model_validator

from auteur.beginner.persistence import _FilesystemLock
from auteur.beginner.studio_architecture import _root as architecture_root
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import _atomic_json_write

AUTHORITY = "noncanonical_creative_proposal"
MAX_PROPOSALS = 40
SourceLabel = Literal["proposed", "recorded", "inferred", "author-fixed"]
_ID = r"^[a-z][a-z0-9-]{1,39}$"
_SET_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_NOTE = ("Series-level creative proposals from a recorded construction: noncanonical working ideas. They are not author "
         "material, not Book content and not accepted. Cite a proposal by its ref. A dependency that is not listed in this "
         "packet is not in it.")


class CreativeSource(BaseModel):
    """Where a proposal came from in its construction, and how the construction labelled it."""

    model_config = ConfigDict(extra="forbid")

    section: str = Field(min_length=1, max_length=160)
    label: SourceLabel


class CreativeProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=_ID)
    label: str = Field(min_length=1, max_length=120)
    statement: str = Field(min_length=1, max_length=4000)
    artistic_purpose: str = Field(min_length=1, max_length=2000)
    # The synthesis placement union (a Book, a range, after another stage, or open). Validated lazily in the validator below.
    placement: dict[str, Any]
    source: CreativeSource
    depends_on: list[str] = Field(default_factory=list, max_length=12)
    relationships: list[str] = Field(default_factory=list, max_length=12)
    alternatives: list[str] = Field(default_factory=list, max_length=12)
    future_significance: str = Field(default="", max_length=2000)
    unresolved: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("placement")
    @classmethod
    def placement_is_a_prospective_placement(cls, value: dict[str, Any]) -> dict[str, Any]:
        # Imported here: the synthesis owner imports the Working Book owner, which imports this module.
        from auteur.beginner.studio_architecture_synthesis import ProspectivePlacement

        placement = TypeAdapter(ProspectivePlacement).validate_python(value)
        if placement.kind == "after":
            # A relative placement names a stage of a synthesis trajectory; a creative proposal has no stages.
            raise ValueError("a creative proposal's placement is a Book, a range or open; a relative placement belongs to a "
                             "synthesis stage")
        return placement.model_dump(mode="json")

    @model_validator(mode="after")
    def not_its_own_dependency(self) -> "CreativeProposal":
        if self.id in self.depends_on:
            raise ValueError(f"{self.id} depends on itself")
        return self


class CreativeProposalSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    construction: str = Field(min_length=1, max_length=200)
    proposals: list[CreativeProposal] = Field(min_length=1, max_length=MAX_PROPOSALS)

    @model_validator(mode="after")
    def coherent(self) -> "CreativeProposalSet":
        ids = [proposal.id for proposal in self.proposals]
        duplicates = sorted({identifier for identifier in ids if ids.count(identifier) > 1})
        if duplicates:
            raise ValueError(f"duplicate proposal id: {', '.join(duplicates)}")
        known = set(ids)
        for proposal in self.proposals:
            missing = [identifier for identifier in proposal.depends_on if identifier not in known]
            if missing:
                raise ValueError(f"{proposal.id} depends on {missing[0]}, which is not in this set")
        return self


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _folder(store: CanvasStore) -> Path:
    return architecture_root(store) / "creative"


def _read(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def record_creative_proposals(store: CanvasStore, payload: dict) -> dict:
    """Validate and record one construction's proposals. Recording the same set again changes nothing."""
    parsed = CreativeProposalSet.model_validate(payload)
    body = parsed.model_dump(mode="json")
    digest = _digest(body)
    record = {"authority": AUTHORITY, "set_sha256": digest, "set": body}
    path = _folder(store) / f"{digest}.json"
    with _FilesystemLock(store._path(".canvas.lock")):
        if _read(path) is None:
            _atomic_json_write(path, record)
    return {
        "set_sha256": digest,
        "authority": AUTHORITY,
        "refs": [f"{digest}#{proposal['id']}" for proposal in body["proposals"]],
    }


def creative_packet(store: CanvasStore, refs: tuple[str, ...]) -> dict:
    """The named proposals, in ref order, as a Book develop packet carries them. Unknown or unlisted refs are refused."""
    loaded: dict[str, dict] = {}
    rows = []
    for ref in sorted(dict.fromkeys(refs)):
        digest, separator, proposal_id = ref.partition("#")
        if not _SET_DIGEST.fullmatch(digest) or not separator or not proposal_id:
            raise ValueError(f"{ref!r} is not a creative proposal reference")
        if digest not in loaded:
            record = _read(_folder(store) / f"{digest}.json")
            if record is None:
                raise ValueError(f"no Series creative proposal set is recorded under {digest}")
            # The stored body must still be the set the digest names: a changed file is refused, not read.
            if _digest(record["set"]) != digest:
                raise ValueError(f"the creative proposal set recorded under {digest} does not match its digest")
            loaded[digest] = record["set"]
        by_id = {proposal["id"]: proposal for proposal in loaded[digest]["proposals"]}
        if proposal_id not in by_id:
            raise ValueError(f"no creative proposal {proposal_id} in set {digest}")
        proposal = by_id[proposal_id]
        rows.append({
            "ref": ref,
            "construction": loaded[digest]["construction"],
            "label": proposal["label"],
            "statement": proposal["statement"],
            "artistic_purpose": proposal["artistic_purpose"],
            "placement": proposal["placement"],
            "source": proposal["source"],
            "depends_on": [f"{digest}#{identifier}" for identifier in proposal["depends_on"]],
            "relationships": proposal["relationships"],
            "alternatives": proposal["alternatives"],
            "future_significance": proposal["future_significance"],
            "unresolved": proposal["unresolved"],
        })
    return {"authority": AUTHORITY, "note": _NOTE, "proposals": rows}
