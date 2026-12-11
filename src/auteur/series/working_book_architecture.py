"""Working Book Architecture: one Book's provisional, noncanonical function (develop and resume).

A Book artifact holds the detailed function of one Book: its question and pressure, the Series
conditions it inherits, the engines and agents that drive its conflict, its choice and closure,
its consequences for the Series, its assumptions, rejected alternatives and unknowns. It references
the canvas's working Series architecture by node id and open-question index and text hash. It never
writes that architecture, never writes accepted state, and never reaches an accept path.

Records live under `architecture/books/<n>/` in the canvas directory and share the canvas lock.
This increment provides develop (prepare, complete) and fresh-process resume. Revision, withdrawal
and apply are deferred to the next increment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_serializer, model_validator

from auteur.beginner.persistence import BeginnerConcurrencyError, _FilesystemLock
from auteur.beginner.studio_architecture import _candidate, _current_candidate_freshness, architecture_versions
from auteur.beginner.studio_architecture import _root as architecture_root
from auteur.beginner.studio_architecture_questions import QUESTION_ID_PATTERN, relate_to_current, text_digest
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import (
    HostAgentRequest,
    _atomic_json_write,
    build_host_agent_request,
    build_host_agent_response,
    model_output_contract,
    load_host_agent_request,
    validate_host_agent_response,
    write_host_agent_request,
    write_host_agent_response,
)
from auteur.series.creative_proposals import creative_packet
from auteur.series.models import DependencyType

REQUEST_KIND = "auteur_working_book_architecture_request_v1"
REVISION_KIND = "auteur_working_book_revision_request_v1"
ROLE = "working_book_architecture"
STORY_VISION_ID = "story-vision"

Provenance = Literal[
    "author_fixed", "derived", "agent_proposed", "hypothetical", "unresolved", "accepted", "unlabelled",
]
AGENT_PROVENANCE = frozenset({"derived", "agent_proposed", "hypothetical", "unresolved"})
Attribution = Literal["derived", "agent_proposed", "unattributed"]
EpistemicStatus = Literal["asserted", "hypothetical", "unresolved", "conditional", "rejected"]
_ID = r"^[a-z][a-z0-9_-]{0,79}$"
_MAX_TEXT = 8000  # sanity bound against runaway output, not a content cap


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _text_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


_BINDING_FIELDS = ("series_question_index", "series_question_sha256", "series_question_version")


class Ref(BaseModel):
    """A typed reference: a Series node, a Book element, a visible author-source item, a persistent Series question, or a
    stage of a completed Series-level synthesis carried into this Book as a noncanonical proposal (`series_proposal`).

    A `series_question` reference names the question by its stable identity; the owner records the binding (the
    question's position and wording at one Series version, and that version). The binding fields are owner-recorded:
    a response may repeat them only when they equal what the owner records. They are dropped from the stored JSON
    when unset, so records written before question references existed keep their shape and content digest.
    """
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal[
        "series_node", "book_element", "source_item", "series_question", "series_proposal",
        "creative_proposal", "prior_book_element",
    ]
    id: str = Field(min_length=1, max_length=120)
    series_question_index: int | None = Field(default=None, ge=0, le=63)
    series_question_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    series_question_version: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @model_serializer(mode="wrap")
    def _omit_unset_binding(self, handler):
        data = handler(self)
        for key in _BINDING_FIELDS:
            if data.get(key) is None:
                data.pop(key, None)
        return data

    @model_validator(mode="after")
    def binding_belongs_to_question_references(self) -> "Ref":
        if self.kind != "series_question" and any(getattr(self, key) is not None for key in _BINDING_FIELDS):
            raise ValueError(f"only a series_question reference carries a question binding, not {self.kind}")
        return self


class BookElement(BaseModel):
    """One Book element. Two forms are readable; an element uses only one of them.

    Legacy form (Book records written before this correction): `provenance` alone. Its `unresolved`
    value mixed unknown attribution, genuine open questions and assumptions without a reversal, so
    legacy `unresolved` stays ambiguous and is never reinterpreted.

    Explicit form: `attribution` (what supports the statement) and `epistemic_status` (where the statement
    stands in the working proposal). Commitment authority is projected from these and from the author
    decision list. It is never stored, so no element can carry an authority claim of its own.
    """
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=_ID)
    text: str = Field(min_length=1, max_length=_MAX_TEXT)
    refs: list[Ref] = Field(default_factory=list, max_length=24)
    provenance: Provenance | None = None
    attribution: Attribution | None = None
    epistemic_status: EpistemicStatus | None = None
    interpretation: str | None = Field(default=None, min_length=1, max_length=2000)

    @model_validator(mode="after")
    def one_form_only(self) -> "BookElement":
        if self.provenance is not None:
            if self.attribution is not None or self.epistemic_status is not None or self.interpretation is not None:
                raise ValueError(
                    f"element {self.id!r} mixes the legacy provenance label with explicit attribution or status"
                )
            if self.provenance not in AGENT_PROVENANCE:
                raise ValueError(
                    f"provenance {self.provenance!r} cannot be written by an agent; "
                    f"use one of {sorted(AGENT_PROVENANCE)}"
                )
            return self
        if self.attribution is None or self.epistemic_status is None:
            raise ValueError(f"element {self.id!r} needs attribution and epistemic_status")
        if self.attribution == "derived" and not self._has_source_reference():
            raise ValueError(f"source-derived element {self.id!r} must cite a source reference")
        if self.interpretation is not None and self.attribution != "derived":
            raise ValueError(
                f"element {self.id!r}: an interpretive contribution is recorded only on a source-derived element"
            )
        return self

    def _has_source_reference(self) -> bool:
        return bool(self.refs)


class FunctionBlock(BookElement):
    question: str = Field(min_length=1, max_length=1000)
    pressure: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def cites_series_conditions(self) -> "FunctionBlock":
        if not any(ref.kind == "series_node" for ref in self.refs):
            raise ValueError("the Book function must cite at least one Series node")
        return self


class EngineElement(BookElement):
    condition: str = Field(min_length=1, max_length=1200)
    choice: str | None = Field(default=None, max_length=1200)
    consequence: str = Field(min_length=1, max_length=1200)
    changed_state: str = Field(min_length=1, max_length=1200)
    new_possibility: str | None = Field(default=None, max_length=1200)


class AgentElement(BookElement):
    """A Book-level motive or constraint. A proper name requires a visible source for the name."""
    name: str | None = Field(default=None, min_length=1, max_length=120)
    name_source: Ref | None = None

    @model_validator(mode="after")
    def named_agents_have_a_visible_source(self) -> "AgentElement":
        if self.name is None:
            return self
        if self.name_source is None or self.name_source.kind not in ("source_item", "series_node"):
            raise ValueError(f"named agent {self.id!r} needs a name_source that is a source item or Series node")
        return self


class ChoiceBlock(BookElement):
    options: list[BookElement] = Field(min_length=2, max_length=6)
    chosen_option_id: str = Field(pattern=_ID)
    costs_kept_visible: list[BookElement] = Field(min_length=1, max_length=12)
    transformation: BookElement

    @model_validator(mode="after")
    def chosen_option_exists(self) -> "ChoiceBlock":
        option_ids = [option.id for option in self.options]
        if len(set(option_ids)) != len(option_ids):
            raise ValueError("choice option ids must be unique")
        if self.chosen_option_id not in option_ids:
            raise ValueError("chosen_option_id must name one of the options")
        return self


class ClosureElement(BookElement):
    closure: bool


class ConsequenceElement(BookElement):
    kind: Literal["changes", "preserves", "complicates"]


class PossibilityElement(BookElement):
    kind: Literal["enabled", "closed"]


class AssumptionElement(BookElement):
    """A provisional assumption. An unknown reversal is recorded as unknown; it is not an open author question."""
    reversal: str | None = Field(default=None, min_length=1, max_length=1200)

    @model_validator(mode="after")
    def legacy_agent_assumptions_state_a_reversal(self) -> "AssumptionElement":
        # Rule of the legacy form only, kept so historical records keep their meaning.
        if self.provenance == "agent_proposed" and not self.reversal:
            raise ValueError(f"agent-proposed assumption {self.id!r} must state a reversal condition")
        return self


class AlternativeElement(BookElement):
    title: str = Field(min_length=1, max_length=160)
    status: Literal["hypothetical"]
    rationale: str = Field(min_length=1, max_length=2000)
    responsibility: Literal[
        "in_service", "alternative_responsibility"
    ] = "in_service"

    @model_validator(mode="after")
    def alternatives_are_hypothetical(self) -> "AlternativeElement":
        if self.provenance is not None and self.provenance != "hypothetical":
            raise ValueError(f"alternative {self.id!r} must carry hypothetical provenance")
        if self.provenance is None and self.epistemic_status not in ("hypothetical", "rejected"):
            raise ValueError(f"alternative {self.id!r} must have epistemic_status hypothetical or rejected")
        return self


class DecisionElement(BookElement):
    """An author decision, bound to one Series open question by index and text hash. It stays unresolved."""
    series_question_index: int = Field(ge=0, le=63)
    series_question_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    # The Series question's stable identity, when the Series version records one. Validated against that
    # question at the index; a decision never takes the question that later occupies its former position.
    series_question_id: str | None = Field(default=None, pattern=QUESTION_ID_PATTERN)
    # The Series version this binding was written against. Set by the owner, never taken from a response: a
    # decision keeps it across partial revisions, whose Book-wide baseline may stay older (see _stamp_decision_versions).
    series_question_version: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @model_serializer(mode="wrap")
    def _omit_unset_versioning(self, handler):
        # Records written before these fields existed keep their shape: an unset identity or version is no key.
        data = handler(self)
        for key in ("series_question_id", "series_question_version"):
            if data.get(key) is None:
                data.pop(key, None)
        return data

    def _has_source_reference(self) -> bool:
        return True  # the binding to the Series open question is the source reference

    @model_validator(mode="after")
    def decisions_stay_unresolved(self) -> "DecisionElement":
        if self.provenance is None and (self.epistemic_status != "unresolved" or self.attribution != "derived"):
            raise ValueError(f"author decision {self.id!r} must be derived from its Series question and unresolved")
        return self


class TypedEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=_ID)
    source: str = Field(pattern=_ID)
    target: Ref
    dependency: DependencyType
    function: str = Field(min_length=1, max_length=400)


class WorkingBookArchitecture(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal[1]
    book_number: int = Field(ge=1, le=60)
    title: str = Field(min_length=1, max_length=160)
    function: FunctionBlock
    inherited: list[BookElement] = Field(default_factory=list, max_length=24)
    engines: list[EngineElement] = Field(min_length=1, max_length=12)
    agents: list[AgentElement] = Field(default_factory=list, max_length=16)
    choice: ChoiceBlock
    local_resolution: list[ClosureElement] = Field(min_length=1, max_length=16)
    series_consequences: list[ConsequenceElement] = Field(min_length=1, max_length=16)
    later_possibilities: list[PossibilityElement] = Field(default_factory=list, max_length=16)
    assumptions: list[AssumptionElement] = Field(min_length=1, max_length=24)
    alternatives: list[AlternativeElement] = Field(default_factory=list, max_length=12)
    unresolved: list[BookElement] = Field(default_factory=list, max_length=32)
    open_author_decisions: list[DecisionElement] = Field(default_factory=list, max_length=16)
    typed_edges: list[TypedEdge] = Field(default_factory=list, max_length=120)


def _elements(artifact: WorkingBookArchitecture) -> list[BookElement]:
    """Every element in the artifact, including nested choice parts. Typed edges are not elements."""
    return [element for _collection, element in _labelled_elements(artifact)]


def _labelled_elements(artifact: WorkingBookArchitecture) -> list[tuple[str, BookElement]]:
    """Every element with its collection name, including nested choice parts. Typed edges are not elements."""
    found: list[tuple[str, BookElement]] = [("function", artifact.function)]
    found += [("inherited", item) for item in artifact.inherited]
    found += [("engines", item) for item in artifact.engines]
    found += [("agents", item) for item in artifact.agents]
    found += [("choice", artifact.choice)]
    found += [("choice.options", item) for item in artifact.choice.options]
    found += [("choice.costs_kept_visible", item) for item in artifact.choice.costs_kept_visible]
    found += [("choice.transformation", artifact.choice.transformation)]
    found += [("local_resolution", item) for item in artifact.local_resolution]
    found += [("series_consequences", item) for item in artifact.series_consequences]
    found += [("later_possibilities", item) for item in artifact.later_possibilities]
    found += [("assumptions", item) for item in artifact.assumptions]
    found += [("alternatives", item) for item in artifact.alternatives]
    found += [("unresolved", item) for item in artifact.unresolved]
    found += [("open_author_decisions", item) for item in artifact.open_author_decisions]
    return found


# Legacy `provenance` values, read as what they can establish. `unresolved` is ambiguous on purpose.
_LEGACY_READING = {
    "derived": ("derived", "asserted"),
    "agent_proposed": ("agent_proposed", "asserted"),
    "hypothetical": ("agent_proposed", "hypothetical"),
    "unresolved": ("unknown_legacy", "unknown_legacy"),
}


def project_element(element: BookElement, *, collection: str, decision_ids: set[str]) -> dict:
    """Read one element's attribution, working status and commitment authority without storing authority.

    Commitment authority is never `author_fixed` or `accepted`: Book operations cannot produce either.
    """
    if element.provenance is not None:
        attribution, status = _LEGACY_READING[element.provenance]
        form = "legacy"
    else:
        attribution, status = element.attribution, element.epistemic_status
        form = "explicit"
    if status == "rejected":
        authority = "withdrawn"
    elif element.id in decision_ids:
        authority = "author_reserved"
    elif status == "hypothetical":
        authority = "not_adopted"
    elif status in ("unresolved", "unknown_legacy"):
        authority = "undecided"
    elif attribution == "unattributed":
        authority = "not_established"
    elif attribution == "unknown_legacy":
        authority = "undecided"
    else:
        authority = "agent_working"
    view = {
        "id": element.id,
        "collection": collection,
        "form": form,
        "attribution": attribution,
        "epistemic_status": status,
        "commitment_authority": authority,
        "ambiguous": status == "unknown_legacy",
    }
    if element.interpretation is not None:
        view["interpretation"] = element.interpretation
    if isinstance(element, AssumptionElement):
        view["provisional"] = True
        view["reversal_status"] = "stated" if element.reversal else "unknown"
    return view


def _projected(element: BookElement, collection: str, decision_ids: set[str]) -> dict:
    view = project_element(element, collection=collection, decision_ids=decision_ids)
    view.pop("collection")
    return view


def project_artifact(artifact: WorkingBookArchitecture) -> dict:
    decision_ids = {item.id for item in artifact.open_author_decisions}
    views = [
        project_element(element, collection=collection, decision_ids=decision_ids)
        for collection, element in _labelled_elements(artifact)
    ]
    summary: dict[str, dict[str, int]] = {"attribution": {}, "epistemic_status": {}, "commitment_authority": {}}
    for view in views:
        for field in summary:
            summary[field][view[field]] = summary[field].get(view[field], 0) + 1
    summary["form"] = {
        "legacy": sum(1 for view in views if view["form"] == "legacy"),
        "explicit": sum(1 for view in views if view["form"] == "explicit"),
        "legacy_ambiguous": sum(1 for view in views if view["ambiguous"]),
    }
    return {"elements": views, "summary": summary}


def _check_semantics(artifact: WorkingBookArchitecture) -> None:
    """Explicit-form rules that keep genuine questions, author decisions and assumptions apart."""
    decision_ids = {item.id for item in artifact.open_author_decisions}
    assumption_ids = {item.id for item in artifact.assumptions}
    rejected_ids = {element.id for _collection, element in _labelled_elements(artifact)
                    if element.provenance is None and element.epistemic_status == "rejected"}
    problems: list[str] = []
    for collection, element in _labelled_elements(artifact):
        associated = [ref.id for ref in element.refs if ref.kind == "series_question"]
        if len(set(associated)) != len(associated):
            problems.append(f"{element.id}: the same question is associated with this element more than once")
        if collection == "open_author_decisions" and any(ref.kind == "series_question" for ref in element.refs):
            problems.append(
                f"{element.id}: an author decision cannot carry a question association; its binding is its question"
            )
    for _collection, element in _labelled_elements(artifact):
        if element.provenance is not None:
            continue
        if element.epistemic_status == "asserted":
            for ref in element.refs:
                if ref.kind == "book_element" and ref.id in decision_ids:
                    problems.append(
                        f"{element.id}: asserts a claim that depends on author decision {ref.id}; "
                        "it must be conditional on that decision"
                    )
        if element.epistemic_status == "conditional":
            conditions = [
                ref.id for ref in element.refs
                if ref.kind == "book_element" and (ref.id in assumption_ids or ref.id in decision_ids)
            ]
            if not conditions:
                problems.append(
                    f"{element.id}: conditional status needs a reference to an assumption or author decision"
                )
            for condition in conditions:
                if condition in rejected_ids:
                    problems.append(
                        f"{element.id}: conditional on {condition}, which is rejected; revise this element first"
                    )
    for item in artifact.unresolved:
        if item.provenance is None and item.epistemic_status != "unresolved":
            problems.append(f"{item.id}: an item listed as unresolved must have epistemic_status unresolved")
    if problems:
        raise ValueError("; ".join(problems[:20]))


def _all_refs(artifact: WorkingBookArchitecture) -> list[tuple[str, Ref]]:
    refs: list[tuple[str, Ref]] = []
    for element in _elements(artifact):
        refs += [(element.id, ref) for ref in element.refs]
        if isinstance(element, AgentElement) and element.name_source is not None:
            refs.append((element.id, element.name_source))
    refs += [(edge.id, edge.target) for edge in artifact.typed_edges]
    return refs


def _series_refs(artifact: WorkingBookArchitecture) -> set[str]:
    return {ref.id for _, ref in _all_refs(artifact) if ref.kind == "series_node"}


def _inherited_provenance(
    artifact: WorkingBookArchitecture, series_candidate: dict,
    visible_source_ids: set[str], placeholder_ids: frozenset[str] = frozenset(),
) -> dict:
    """Report what each inherited claim is actually grounded in.

    A construction placeholder is never author source, however it reached the Book.

    Existence of a reference is not authority. A claim grounded only in
    agent-proposed Series nodes is a working proposal, not an author commitment.
    """
    node_ids = {node["id"] for node in series_candidate.get("nodes", [])}
    items = []
    for element in artifact.inherited:
        # A question association is not a basis for an inherited claim: it says the element engages a question.
        grounding = [ref for ref in element.refs if ref.kind != "series_question"]
        author_grounded = any(
            ref.kind == "source_item" and ref.id in visible_source_ids and ref.id not in placeholder_ids
            for ref in grounding
        )
        placeholder_cited = any(ref.kind == "source_item" and ref.id in placeholder_ids for ref in grounding)
        proposal_cited = any(ref.kind == "series_proposal" for ref in grounding)
        creative_cited = any(ref.kind == "creative_proposal" for ref in grounding)
        prior_cited = any(ref.kind == "prior_book_element" for ref in grounding)
        if author_grounded:
            basis = "author_source"
        elif any(ref.kind == "series_node" and ref.id in node_ids for ref in grounding):
            basis = "working_series_proposal"
        elif proposal_cited:
            basis = "series_synthesis_proposal"
        elif creative_cited:
            basis = "creative_proposal"
        elif prior_cited:
            basis = "prior_book_record"
        elif placeholder_cited:
            basis = "operator_construction_placeholder"
        elif grounding:
            basis = "book_element"
        else:
            basis = "unreferenced"
        # The reliance on a proposal or a predecessor record stays visible beside an author source.
        reliance = [name for flag, name in ((proposal_cited, "series_synthesis_proposal"),
                                            (creative_cited, "creative_proposal"),
                                            (prior_cited, "prior_book_record")) if flag]
        if author_grounded and reliance:
            basis = "author_source_and_" + "_and_".join(reliance)
        items.append({
            "id": element.id,
            "source_basis": basis,
            "author_grounded": author_grounded,
            "series_proposal_cited": proposal_cited,
            "creative_proposal_cited": creative_cited,
            "prior_book_cited": prior_cited,
            "placeholder_cited": placeholder_cited,
            "legacy_form": element.provenance is not None,
        })
    return {
        "authority": "derived_projection_not_canon",
        "items": items,
        "note": (
            "Derived from the references and the working Series. A claim grounded only "
            "in agent-proposed Series nodes is a working proposal, not an "
            "author-established commitment."
        ),
    }


def _check_references(
    artifact: WorkingBookArchitecture, series_candidate: dict, visible_source_ids: set[str],
    baseline: WorkingBookArchitecture | None = None, proposal_refs: frozenset[str] = frozenset(),
    creative_refs: frozenset[str] = frozenset(), prior_refs: frozenset[str] = frozenset(),
) -> None:
    """Every reference must resolve against the Series revision this request was built on."""
    ids = [element.id for element in _elements(artifact)] + [edge.id for edge in artifact.typed_edges]
    duplicates = sorted({identifier for identifier in ids if ids.count(identifier) > 1})
    if duplicates:
        raise ValueError(f"duplicate Book element id: {', '.join(duplicates)}")
    element_ids = {element.id for element in _elements(artifact)}
    node_ids = {node["id"] for node in series_candidate.get("nodes", [])}
    problems: list[str] = []
    for owner, ref in _all_refs(artifact):
        if ref.kind == "series_question":
            continue  # checked below: a question association has its own rules
        if ref.kind == "series_node":
            resolved = ref.id in node_ids
        elif ref.kind == "book_element":
            resolved = ref.id in element_ids
        elif ref.kind == "series_proposal":
            resolved = ref.id in proposal_refs
        elif ref.kind == "creative_proposal":
            resolved = ref.id in creative_refs
        elif ref.kind == "prior_book_element":
            resolved = ref.id in prior_refs
        else:
            resolved = ref.id in visible_source_ids
        if not resolved:
            problems.append(f"{owner}: {ref.kind} reference {ref.id!r} does not resolve")
    for edge in artifact.typed_edges:
        if edge.source not in element_ids:
            problems.append(f"{edge.id}: source {edge.source!r} is not a Book element")
        if edge.target.kind not in ("book_element", "series_node"):
            # The instruction's rule (2026-11-28): a dependency names a Book element or a Series node. A question association,
            # a carried proposal or a predecessor record is not a dependency target.
            problems.append(f"{edge.id}: a typed-edge target is a Book element or a Series node, not {edge.target.kind}")
    for element in _elements(artifact):
        if isinstance(element, AgentElement) and element.name_source is not None \
                and element.name_source.kind == "series_question":
            problems.append(f"{element.id}: a name source cannot be a question association")
    problems += _question_association_problems(
        artifact, baseline, list(series_candidate.get("open_questions") or []),
        list(series_candidate.get("open_question_ids") or []),
    )
    prior = {item.id: item for item in baseline.inherited} if baseline is not None else {}
    for element in artifact.inherited:
        if element.provenance is not None:
            continue  # historical form keeps its original meaning
        if baseline is not None and prior.get(element.id) == element:
            continue  # unchanged elements are not re-judged
        if element.attribution != "derived":
            continue
        grounded = any(
            ref.kind == "source_item" and ref.id in visible_source_ids
            for ref in element.refs
        )
        if not grounded:
            problems.append(
                f"{element.id}: inherited claim marked derived is grounded only in "
                "agent-proposed Series material; mark it agent_proposed or cite the "
                "author's source"
            )
    questions = series_candidate.get("open_questions", [])
    identities = series_candidate.get("open_question_ids") or []
    recorded = {item.id: item for item in baseline.open_author_decisions} if baseline is not None else {}
    for decision in artifact.open_author_decisions:
        index = decision.series_question_index
        held = recorded.get(decision.id)
        held_binding = held is not None and (held.series_question_index, held.series_question_sha256) == (
            index, decision.series_question_sha256)
        if held_binding and decision.series_question_id == held.series_question_id:
            # A decision the Book already held keeps the binding it was checked against. The question may have been
            # reworded or moved since: that is reported as a change to the question, and it never refuses the Book.
            continue
        if held_binding and held.series_question_id is not None:
            problems.append(f"{decision.id}: a recorded question identity cannot be changed")
            continue
        # A new decision, or one gaining its identity, is checked against the Series revision the Book is built on.
        if index >= len(questions):
            problems.append(f"{decision.id}: Series open question {index} does not exist")
        elif _text_digest(questions[index]) != decision.series_question_sha256:
            problems.append(f"{decision.id}: Series open question {index} text changed; reference is stale")
        if decision.series_question_id is not None and index < len(questions):
            if index >= len(identities) or identities[index] != decision.series_question_id:
                problems.append(
                    f"{decision.id}: Series open question {index} is not {decision.series_question_id}; "
                    "the identity reference does not match the question it names"
                )
    if problems:
        raise ValueError("; ".join(problems[:20]))


# --- storage and lifecycle -------------------------------------------------------------

def _held_question_associations(record: WorkingBookArchitecture | None) -> dict[tuple[str, str], Ref]:
    """The question associations a Book already holds, keyed by (element id, question identity)."""
    held: dict[tuple[str, str], Ref] = {}
    if record is None:
        return held
    for element in _elements(record):
        for ref in element.refs:
            if ref.kind == "series_question":
                held[(element.id, ref.id)] = ref
    return held


def _question_association_problems(
    artifact: WorkingBookArchitecture, baseline: WorkingBookArchitecture | None,
    questions: list[str], identities: list[str],
) -> list[str]:
    """A new association must name an identity the Series version this Book is built on holds.

    A retained association is not re-judged: its question may have moved, been reworded or been removed, and that never
    refuses the Book. Its binding is kept by `_stamp_question_references`.
    """
    held = _held_question_associations(baseline)
    problems: list[str] = []
    for element in _elements(artifact):
        for ref in element.refs:
            if ref.kind != "series_question" or (element.id, ref.id) in held:
                continue
            if not identities:
                problems.append(
                    f"{element.id}: a question association needs a Series version with open question identities; "
                    "this version has none"
                )
            elif ref.id not in identities:
                problems.append(
                    f"{element.id}: {ref.id!r} is not an open question identity of the Series version this Book "
                    "is built on"
                )
    return problems


def _stamp_question_references(
    artifact: WorkingBookArchitecture, baseline: WorkingBookArchitecture | None,
    questions: list[str], identities: list[str], series_request_sha256: str,
) -> None:
    """Record each question association's binding. The owner sets these fields; a response cannot.

    A retained association keeps the binding it was recorded with, and is never restamped to a later Series version. A
    new association is bound to its identity's position and wording at the Series version it was checked against. A
    binding a response repeats must equal what the owner records, or the response is refused.
    """
    held = _held_question_associations(baseline)
    for element in _elements(artifact):
        for ref in element.refs:
            if ref.kind != "series_question":
                continue
            prior = held.get((element.id, ref.id))
            if prior is not None:
                recorded = {key: getattr(prior, key) for key in _BINDING_FIELDS}
            else:
                index = identities.index(ref.id)
                recorded = {
                    "series_question_index": index,
                    "series_question_sha256": _text_digest(questions[index]),
                    "series_question_version": series_request_sha256,
                }
            for key in _BINDING_FIELDS:
                supplied = getattr(ref, key)
                if supplied is not None and supplied != recorded[key]:
                    raise ValueError(
                        f"{element.id}: the binding of a question association is recorded by the owner; "
                        f"{key} does not match what the owner records"
                    )
                setattr(ref, key, recorded[key])


def _books_root(store: CanvasStore) -> Path:
    return store.directory / "architecture" / "books"


def _book_root(store: CanvasStore, book_number: int) -> Path:
    return _books_root(store) / str(book_number)


def _read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    if not isinstance(data, dict):
        raise ValueError("Book architecture record must be an object")
    return data


def _check_number(book_number: int) -> None:
    if not isinstance(book_number, int) or not 1 <= book_number <= 60:
        raise ValueError("book number must be an integer from 1 to 60")


def _accepted_book_direction(store: CanvasStore, book_number: int) -> dict | None:
    """Read the exact accepted Series Direction for one Book, if its owner verifies it."""
    from auteur.series.vertical_slice_service import SeriesVerticalSliceService

    service = SeriesVerticalSliceService(store.project_root)
    accepted = service.load_accepted_book_direction(book_number)
    metadata = service.load_book_direction_metadata(book_number)
    if accepted is None and metadata is None:
        return None
    if accepted is None or metadata is None:
        raise ValueError(f"Book {book_number}'s accepted Series Direction could not be verified")

    dependency = metadata.dependencies[0] if metadata.dependencies else None
    current_series = service.load_accepted_series_direction()
    current_series_metadata = service.load_series_direction_metadata()
    current_ref = None
    if current_series is not None and current_series_metadata is not None:
        current_ref = {
            "artifact_id": current_series.artifact_id,
            "revision": current_series_metadata.revision,
            "content_hash": current_series_metadata.content_hash,
        }
    accepted_ref = ({
        "artifact_id": dependency.artifact_id,
        "revision": dependency.revision,
        "content_hash": dependency.full_content_hash,
    } if dependency is not None else None)
    is_current = accepted_ref is not None and current_ref == accepted_ref
    snapshot = {
        "authority": "accepted_book_direction_read_only",
        "artifact_id": accepted.artifact_id,
        "proposal_id": accepted.proposal_id,
        "revision": metadata.revision,
        "lifecycle": metadata.lifecycle.value,
        "content_hash": metadata.content_hash,
        "accepted_series_direction": accepted_ref,
        "current_series_direction": current_ref,
        "freshness": "current" if is_current else "series_direction_revised",
        "direction": accepted.direction.model_dump(mode="json"),
        "source_item_id": f"series-book-direction-{book_number}-{metadata.content_hash[7:19]}",
    }
    snapshot["snapshot_sha256"] = _digest(snapshot)
    return snapshot


def book_accepted_direction_context(store: CanvasStore, book_number: int) -> dict:
    """Read-only projection of one Book's verified accepted Series Direction."""
    _check_number(book_number)
    direction = _accepted_book_direction(store, book_number)
    return {"state": "not_planned"} if direction is None else {"state": "accepted", **direction}


def _author_source(store: CanvasStore, book_number: int) -> dict:
    """Source visible to one Book request, including its verified accepted Series Direction."""
    canvas = store.load()
    vision = [
        {"id": item.id, "title": item.title, "content": item.content}
        for item in canvas.items if item.id == STORY_VISION_ID
    ]
    # A construction placeholder is listed only as this Book's source, labelled with its declared authority. Author items keep
    # exactly their earlier shape, so existing source fingerprints do not change.
    book_items = []
    for item in canvas.items:
        if item.group != f"book-{book_number}":
            continue
        entry = {"id": item.id, "title": item.title, "group": item.group, "content": item.content}
        if item.source_authority is not None:
            entry["source_authority"] = item.source_authority
        book_items.append(entry)
    accepted_direction = _accepted_book_direction(store, book_number)
    if accepted_direction is not None:
        book_items.append({
            "id": accepted_direction["source_item_id"],
            "title": f"Accepted Book {book_number} Direction",
            "group": f"book-{book_number}",
            "content": json.dumps(accepted_direction["direction"], ensure_ascii=False, sort_keys=True),
            "accepted_source": {
                key: value for key, value in accepted_direction.items()
                if key not in ("direction", "source_item_id")
            },
        })
    intentions = [
        {"id": item.id, "title": item.title, "status": item.intention_status, "content": item.content}
        for item in canvas.items if item.intention_status is not None and item.source_authority is None
    ]
    source = {"story_vision": vision, "book_source": book_items, "creative_intentions": intentions}
    if accepted_direction is not None:
        source["accepted_book_direction"] = accepted_direction
    return source


def _labelled_book_source(items: list[dict]) -> list[dict]:
    """The Book's source as a packet shows it. A construction placeholder is labelled, never presented as author material.

    The label is added to the packet only: the source fingerprint is computed from the unlabelled source, so the label
    does not stale any existing Book (2026-11-28 provenance increment).
    """
    return [{**item, "authority": "operator_construction_placeholder"}
            if item.get("source_authority") == "operator_placeholder" else item for item in items]


def _visible_source_ids(source: dict) -> list[str]:
    ids = [item["id"] for group in ("story_vision", "book_source", "creative_intentions")
           for item in source[group]]
    return sorted(ids)


def _series_changed(store: CanvasStore, settings: dict) -> bool:
    series = _candidate(store)
    return series is None or series["request_sha256"] != settings["series_request_sha256"]


def _source_changed(store: CanvasStore, book_number: int, settings: dict) -> bool:
    return _digest(_author_source(store, book_number)) != settings["source_sha256"]


def _accepted_series_history(
    store: CanvasStore,
    book_number: int,
    series_decision_id: str | None = None,
) -> dict | None:
    """Return the Series owner's explicit, accepted-history context for one Book request.

    The Book receives a noncanonical snapshot of the saved Series owner output. It never refreshes
    the Series owner's derived context; the Series workflow owns that operation.
    """
    if book_number <= 1:
        return None
    cache = getattr(store, "_accepted_series_history_cache", None)
    cache_key = (book_number, series_decision_id)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    from auteur.series.vertical_slice_models import AcceptedFactRef
    from auteur.series.vertical_slice_service import SeriesVerticalSliceService

    service = SeriesVerticalSliceService(store.project_root)
    intent = service.store.load_book_planning_intent(book_number)
    if intent is None:
        if series_decision_id is not None:
            raise ValueError(
                f"Book {book_number} has no explicit Series planning intent for a selected decision"
            )
        if cache is not None:
            cache[cache_key] = None
        return None
    context = service.store.load_repeated_book_context(book_number)
    refresh_command = (
        f"auteur series journey map <project> --book {book_number} --repeated"
    )
    if context is None:
        raise ValueError(
            f"Book {book_number} has explicit Series planning intent but no saved derived accepted context; "
            f"ask the Series owner to refresh it with '{refresh_command}'"
        )

    history = service.load_repeated_history_for_book(book_number)
    expected_refs = [history.series_ref, *history.book_refs, *history.realization_refs]
    if context.generated_from != expected_refs:
        raise ValueError(
            f"Book {book_number}'s saved Series context does not match current accepted history; "
            f"ask the Series owner to refresh it with '{refresh_command}'"
        )
    if context.trigger_refs != intent.relevance_refs:
        raise ValueError(
            f"Book {book_number}'s saved Series context does not match current planning intent; "
            f"ask the Series owner to refresh it with '{refresh_command}'"
        )
    if not service.repeated_book_context_is_current(book_number, history=history):
        raise ValueError(
            f"Book {book_number}'s saved Series context does not match the current accepted history and planning intent; "
            f"ask the Series owner to refresh it with '{refresh_command}'"
        )

    accepted_sources = []
    for ref in expected_refs:
        metadata = service.store.artifact_store.get_revision(ref.artifact_id, ref.revision)
        accepted_sources.append({
            "artifact_id": ref.artifact_id,
            "revision": ref.revision,
            "artifact_type": metadata.artifact_type,
            "lifecycle": metadata.lifecycle.value,
            "content_hash": metadata.content_hash,
        })
    accepted_facts = []
    for entry in context.items:
        if entry.kind != "fact":
            continue
        for ref in entry.source_refs:
            if isinstance(ref, AcceptedFactRef):
                accepted_facts.append({
                    "ref": ref.model_dump(mode="json"),
                    "entry_id": entry.entry_id,
                    "summary": entry.summary,
                    "why_matters_now": entry.why_matters_now,
                    "disposition": entry.disposition,
                    "is_current_constraint": entry.is_current_constraint,
                })
    snapshot = {
        "authority": "accepted_series_context_not_canon",
        "book_number": book_number,
        "planning_intent": intent.model_dump(mode="json"),
        "repeated_context": context.model_dump(mode="json"),
        "accepted_sources": accepted_sources,
        "accepted_facts": accepted_facts,
    }
    if series_decision_id is not None:
            snapshot["series_planning_choice"] = service.selected_repeated_decision_context(
                series_decision_id, book_number
            )
    snapshot["snapshot_sha256"] = _digest(snapshot)
    if cache is not None:
        cache[cache_key] = snapshot
    return snapshot


def _accepted_series_history_changed(store: CanvasStore, book_number: int, settings: dict) -> bool:
    recorded_sha = settings.get("accepted_series_history_sha256")
    try:
        current = _accepted_series_history(
            store, book_number, settings.get("series_decision_id")
        )
    except (OSError, ValueError, KeyError):
        return True
    current_sha = current["snapshot_sha256"] if current is not None else None
    return recorded_sha != current_sha


def book_accepted_series_history(store: CanvasStore, book_number: int) -> dict:
    """Project the current or Book-captured Series history for read-only author inspection."""
    _check_number(book_number)
    if book_number <= 1:
        return {"state": "not_applicable"}

    refresh_command = f"auteur series journey map <project> --book {book_number} --repeated"
    base = _book_root(store, book_number)
    latest = _read(base / "latest_request.json")
    if latest is not None:
        request = load_host_agent_request(
            base / "requests" / latest["request_sha256"] / "request.json"
        )
        packet = json.loads(request.user)
        captured = packet.get("accepted_series_history")
        if captured is not None:
            stale = _accepted_series_history_changed(store, book_number, request.settings)
            return {
                **captured,
                "state": "stale" if stale else "current",
                **({
                    "reason": "Accepted Series history changed since this Book request was prepared.",
                    "refresh_command": refresh_command,
                } if stale else {}),
            }

    record = _read(base / "current.json")
    if record is not None and "accepted_series_history" in record:
        stale = _accepted_series_history_changed(store, book_number, record)
        return {
            **record["accepted_series_history"],
            "state": "stale" if stale else "current",
            **({
                "reason": "Accepted Series history changed since this Book snapshot was captured.",
                "refresh_command": refresh_command,
            } if stale else {}),
        }

    try:
        history = _accepted_series_history(store, book_number)
    except (OSError, ValueError, KeyError) as exc:
        return {
            "state": "stale",
            "reason": str(exc),
            "refresh_command": refresh_command,
        }
    if history is None:
        return {"state": "not_planned"}
    return {**history, "state": "current"}


def _freshness(store: CanvasStore, book_number: int, record: dict) -> dict:
    series = _candidate(store)
    series_changed = series is None or series["request_sha256"] != record["series_request_sha256"]
    source_changed = _digest(_author_source(store, book_number)) != record["source_sha256"]
    accepted_history_changed = _accepted_series_history_changed(store, book_number, record)
    if series is None:
        impact = "contradictory"
    else:
        current_nodes = {node["id"]: _digest(node) for node in series["candidate"].get("nodes", [])}
        impact = "clear"
        for node_id, fingerprint in (record.get("series_nodes") or {}).items():
            if node_id not in current_nodes:
                impact = "contradictory"
                break
            if current_nodes[node_id] != fingerprint:
                impact = "suspect"
    return {
        "freshness": "stale" if (series_changed or source_changed or accepted_history_changed) else "ready",
        "series_changed": series_changed,
        "source_changed": source_changed,
        "accepted_series_history_changed": accepted_history_changed,
        "semantic_impact": impact,
    }


class RevisionExpectation(BaseModel):
    """What a caller read before asking for a revision, checked under the canvas lock.

    `baseline_request_sha256`: the working Book must still be this revision.
    `pending_request_sha256`: the request waiting now (None when none) must be this one, so a new request
    replaces only a request the caller knows about. `pending_reviewed` must match whether it has a review.
    `current_only`: refuse a partial revision while the Book is out of date with the Series architecture or
    its source. Applying one keeps the Book recorded against its earlier sources (see `book_apply_review`),
    so it cannot bring the Book up to date; a caller that needs that asks for a whole-Book revision.
    """
    model_config = ConfigDict(extra="forbid")
    baseline_request_sha256: str
    pending_request_sha256: str | None
    pending_reviewed: bool = False
    current_only: bool = False


def book_prepare(
    store: CanvasStore, book_number: int, *, instruction: str | None = None,
    targets: tuple[str, ...] = (), holistic: bool = False, expect: RevisionExpectation | None = None,
    associations: tuple[dict, ...] = (), proposals: tuple[str, ...] = (),
    creative: tuple[str, ...] = (), prior: tuple[int, ...] = (),
    series_decision_id: str | None = None, expected_develop_context: dict | None = None,
) -> dict:
    """Develop a Book when none exists. With an instruction or requested associations, prepare a reviewed revision.

    ``associations`` asks that named elements record an association with a named current question, by identity. The owner
    checks each one, adds its element to the revision's scope, and states in the request which associations it asked for.
    The coding agent records one only if the element's own prose engages that question.

    ``proposals`` names completed Series syntheses, ``creative`` names Series creative proposals (`<set>#<id>`), and ``prior``
    names predecessor Books whose accepted working records the Book builds on. All three belong to a develop request only.
    """
    _check_number(book_number)
    if instruction is None and not associations:
        predecessors = _predecessor_numbers(book_number, prior)
        # Sorted, so the same inputs give the same packet and identity whatever order the caller gives them.
        return _prepare_develop(store, book_number, tuple(sorted(dict.fromkeys(proposals))),
                                tuple(sorted(dict.fromkeys(creative))), predecessors,
                                series_decision_id=series_decision_id,
                                expected_context=expected_develop_context)
    if proposals:
        raise ValueError("Series synthesis proposals are carried into a develop request only, not into a revision")
    # A revision may newly engage creative proposals and predecessor records (2026-11-28 lineage increment); those its
    # baseline already carries are kept as well.
    return _prepare_revision(store, book_number, instruction or "", tuple(targets), holistic, expect,
                             tuple(associations), creative=tuple(sorted(dict.fromkeys(creative))),
                             predecessors=_predecessor_numbers(book_number, prior),
                             series_decision_id=series_decision_id)


def _series_proposals(store: CanvasStore, shas: tuple[str, ...]) -> dict:
    """Completed Series-level syntheses carried into one Book's develop request as noncanonical proposals.

    Each stage keeps its prospective placement, and each stage is cited by a `series_proposal` reference whose id is the
    trajectory id listed here (`<synthesis request sha>#s<n>`). The owner checks that citation when the Book is completed.
    """
    rows = []
    synthesis_root = architecture_root(store) / "synthesis"
    for sha in shas:
        folder = synthesis_root / "requests" / sha
        request = _read(folder / "request.json")
        result = _read(folder / "result.json")
        if request is None:
            raise ValueError(f"no Series synthesis is recorded under {sha}")
        if result is None:
            raise ValueError(f"the Series synthesis {sha} is not completed, so it cannot inform a Book")
        inputs = json.loads(request["user"])["inputs"]
        answer = result["answer"]
        culmination = answer.get("culmination")
        settings = request["settings"]
        key = settings.get("configuration_sha256") or settings["developments_sha256"]
        pointer = _read(synthesis_root / "latest_by_developments" / f"{key}.json")
        rows.append({
            "request_sha256": sha,
            # Read, not enforced: a superseded synthesis may still inform a Book, labelled as superseded.
            "standing": "current" if pointer and pointer.get("request_sha256") == sha else "superseded",
            "question": inputs["question"],
            "developments": [{"kind": row["kind"], "ref": row["ref"]} for row in inputs["developments"]],
            "horizon_books": inputs.get("horizon_books"),
            "culmination": None if culmination is None else {
                "statement": culmination["statement"],
                "origin": inputs.get("culmination_origin") or "not_recorded",
                "authority": "not_adopted",
            },
            "trajectory": [{
                "id": f"{sha}#s{index}", "development": stage["development"], "basis": stage["basis"],
                "horizon": stage["horizon"], "book": stage["book"], "placement": stage.get("placement"),
            } for index, stage in enumerate(answer["trajectory"], start=1)],
        })
    return {
        "authority": "noncanonical_series_proposal",
        "note": ("Series-level synthesis judgements: prospective and advisory. They are not author source, not Book content and not "
                 "accepted. A placement names where a development may fall; honour it as a condition to keep, test or leave open. "
                 "Cite one stage with a series_proposal reference whose id is the trajectory id listed here. Do not describe a "
                 "proposal as already in this Book."),
        "syntheses": rows,
    }


def _prepare_develop(
    store: CanvasStore, book_number: int, proposals: tuple[str, ...] = (),
    creative: tuple[str, ...] = (), predecessors: tuple[int, ...] = (),
    *, series_decision_id: str | None = None, expected_context: dict | None = None,
) -> dict:
    """Open a develop request for one Book, built on the current working Series architecture."""
    with _FilesystemLock(store._path(".canvas.lock")):
        base = _book_root(store, book_number)
        if _read(base / "current.json") is not None:
            raise ValueError(
                f"Book {book_number} already has a working architecture; prepare a revision with --instruction and --target"
            )
        if expected_context is not None and _read(base / "latest_request.json") is not None:
            raise BeginnerConcurrencyError(
                f"Book {book_number} already has an open development request; read it before preparing another"
            )
        series = _candidate(store)
        if series is None or _current_candidate_freshness(store, series) != "ready":
            raise BeginnerConcurrencyError(
                "develop and complete the Series working architecture first; it must be current"
            )
        source = _author_source(store, book_number)
        if not source["book_source"]:
            raise ValueError(f"record Book {book_number}'s source as working items in group 'book-{book_number}'")
        accepted_history = _accepted_series_history(store, book_number, series_decision_id)
        if expected_context is not None:
            actual_context = {
                "series_request_sha256": series["request_sha256"],
                "source_sha256": _digest(source),
                "accepted_book_direction_sha256": (source.get("accepted_book_direction") or {}).get("snapshot_sha256"),
                "accepted_series_history_sha256": (accepted_history or {}).get("snapshot_sha256"),
            }
            if actual_context != expected_context:
                raise BeginnerConcurrencyError(
                    f"Book {book_number}'s Series, source or planning context changed since you read it; read it again"
                )
            if not actual_context["accepted_book_direction_sha256"] or not actual_context["accepted_series_history_sha256"]:
                raise ValueError(
                    f"Book {book_number} needs a verified accepted Book Direction and current explicit Series planning intent"
                )
            if source["accepted_book_direction"]["freshness"] != "current":
                raise BeginnerConcurrencyError(
                    f"Book {book_number}'s accepted Book Direction is no longer current; read the Series context again"
                )
        questions = series["candidate"].get("open_questions", [])
        identities = series["candidate"].get("open_question_ids")
        packet = {
            "schema": REQUEST_KIND,
            "operation": "develop",
            "book_number": book_number,
            "series_architecture": {
                "request_sha256": series["request_sha256"],
                "candidate_sha256": _digest(series["candidate"]),
                "candidate": series["candidate"],
                "open_questions": [
                    {"index": index, "text": text, "sha256": _text_digest(text),
                     **({"id": identities[index]} if identities and index < len(identities) else {})}
                    for index, text in enumerate(questions)
                ],
            },
            "author_source": {**source, "book_source": _labelled_book_source(source["book_source"])},
            "visible_source_ids": _visible_source_ids(source),
        }
        if "accepted_book_direction" in source:
            packet["accepted_book_direction"] = source["accepted_book_direction"]
        if accepted_history is not None:
            packet["accepted_series_history"] = accepted_history
        if proposals:
            # Only present when used, so that a Book developed without proposals keeps its identity.
            packet["series_proposals"] = _series_proposals(store, proposals)
        if creative:
            packet["series_creative_proposals"] = creative_packet(store, creative)
        prior_rows, prior_shas = _prior_books(store, predecessors) if predecessors else ([], {})
        if predecessors:
            packet["prior_books"] = prior_rows
        user = json.dumps(packet, ensure_ascii=False, sort_keys=True)
        settings = {
            "book_number": book_number,
            "series_request_sha256": series["request_sha256"],
            "source_sha256": _digest(source),
            "freshness_format": 1,
            # Historical requests retain their own instruction and settings.
            "develop_instruction": 3,
        }
        if accepted_history is not None:
            settings["accepted_series_history_sha256"] = accepted_history["snapshot_sha256"]
        if series_decision_id is not None:
            settings["series_decision_id"] = series_decision_id
        if proposals:
            settings["series_proposals"] = sorted(proposals)
        if creative:
            settings["series_creative_proposals"] = sorted(creative)
        if predecessors:
            settings["prior_books"] = prior_shas
        request = build_host_agent_request(
            candidate_id=f"book-{book_number}-" + _digest({"user": user})[:16],
            role=ROLE, system=_BOOK_SYSTEM, user=user, settings=settings,
            output_contract=model_output_contract(WorkingBookArchitecture),
        )
        base = _book_root(store, book_number)
        write_host_agent_request(base / "requests" / request.request_sha256 / "request.json", request)
        _atomic_json_write(base / "latest_request.json", {"request_sha256": request.request_sha256})
    return book_project(store, book_number)


def book_develop_context(store: CanvasStore, book_number: int) -> dict:
    """Read the exact current sources for a first Book request without preparing one."""
    _check_number(book_number)
    if book_number <= 1:
        return {"state": "blocked", "reason": "This Studio entry path starts a later Book from explicit Series planning."}
    # Read only: the eventual prepare compares all four hashes again under the canvas write lock.
    base = _book_root(store, book_number)
    if _read(base / "current.json") is not None:
        return {"state": "already_started"}
    if _read(base / "latest_request.json") is not None:
        return {"state": "request_open"}
    series = _candidate(store)
    if series is None or _current_candidate_freshness(store, series) != "ready":
        return {"state": "blocked", "reason": "The working Series architecture must be current before developing a Book."}
    source = _author_source(store, book_number)
    if not source["book_source"]:
        return {"state": "blocked", "reason": f"Book {book_number} needs a source item before it can be developed."}
    try:
        history = _accepted_series_history(store, book_number)
    except (OSError, ValueError, KeyError) as exc:
        return {"state": "blocked", "reason": str(exc)}
    direction = source.get("accepted_book_direction")
    if book_number > 1 and (history is None or direction is None):
        return {"state": "blocked", "reason": "A later Book needs a current explicit Series planning intent and an accepted Book Direction."}
    if direction is not None and direction["freshness"] != "current":
        return {"state": "blocked", "reason": "The accepted Book Direction was recorded against an earlier Series Direction."}
    return {
        "state": "ready",
        "expected_context": {
            "series_request_sha256": series["request_sha256"],
            "source_sha256": _digest(source),
            "accepted_book_direction_sha256": (direction or {}).get("snapshot_sha256"),
            "accepted_series_history_sha256": (history or {}).get("snapshot_sha256"),
        },
        "accepted_series_history": history,
        "accepted_book_direction": direction,
    }


_MAX_PREDECESSORS = 4
# Inheritance a Book's accepted record carries forward through every applied revision (2026-11-28).
_CARRIED_RECORD_KEYS = (
    "series_proposals", "series_creative_proposals", "prior_books", "series_decision_id",
)
_CARRIED_LINEAGE_KINDS = ("series_proposal", "creative_proposal", "prior_book_element")


def _predecessor_numbers(book_number: int, numbers: tuple[int, ...]) -> tuple[int, ...]:
    ordered = tuple(sorted(dict.fromkeys(numbers)))
    for number in ordered:
        _check_number(number)
    if book_number in ordered:
        raise ValueError(f"Book {book_number} cannot inherit from itself")
    if len(ordered) > _MAX_PREDECESSORS:
        raise ValueError(f"a Book inherits from at most four predecessor Books, not {len(ordered)}")
    return ordered


def _prior_books(store: CanvasStore, numbers: tuple[int, ...]) -> tuple[list[dict], dict[str, str]]:
    """Accepted working records of predecessor Books, as a develop request carries them: noncanonical, never realized prose."""
    rows: list[dict] = []
    shas: dict[str, str] = {}
    for number in numbers:
        record = _read(_book_root(store, number) / "current.json")
        if record is None:
            raise ValueError(f"Book {number} has no accepted working record to inherit")
        artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
        rows.append({
            "book_number": number,
            "title": artifact.title,
            "revision_number": record.get("revision_number", 0),
            "request_sha256": record["request_sha256"],
            "content_sha256": record["content_sha256"],
            "authority": "accepted_noncanonical_working_record",
            "realization": "not_realized_prose",
            "elements": [{
                "ref": f"book-{number}#{element.id}",
                "id": element.id,
                "text": element.text,
                "attribution": getattr(element, "attribution", None),
                "epistemic_status": getattr(element, "epistemic_status", None),
            } for element in _elements(artifact)],
        })
        shas[str(number)] = record["content_sha256"]
    return rows, shas


def _prior_changed(store: CanvasStore, settings: dict) -> list[int]:
    """Predecessor Books whose accepted record has changed since the request was prepared."""
    changed = []
    for key, sha in sorted((settings.get("prior_books") or {}).items(), key=lambda pair: int(pair[0])):
        record = _read(_book_root(store, int(key)) / "current.json")
        if record is None or record["content_sha256"] != sha:
            changed.append(int(key))
    return changed


def realization_book_elements(store: CanvasStore, refs: tuple[str, ...]) -> list[dict]:
    """Resolve selected accepted working elements, not realized facts or author source.

    Unlike the predecessor packet, this projection is element-selected. Include the
    recorded identity and direct refs; do not infer transitive authority from them.
    """
    records: dict[int, tuple[dict, dict[str, BookElement]]] = {}
    rows: list[dict] = []
    if len(refs) != len(set(refs)):
        raise ValueError("realization Book element references must be distinct")
    for ref in sorted(refs):
        match = re.fullmatch(r"book-([1-9][0-9]*)#([a-z][a-z0-9_-]{0,79})", ref)
        if not match:
            raise ValueError(f"{ref!r} is not a Book element reference")
        number = int(match[1])
        _check_number(number)
        if number not in records:
            record = _read(_book_root(store, number) / "current.json")
            if record is None:
                raise ValueError(f"Book {number} has no accepted working record")
            if _digest(record["artifact"]) != record["content_sha256"]:
                raise ValueError(f"Book {number} working record does not match its content digest")
            artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
            if artifact.book_number != number:
                raise ValueError(f"Book {number} working record has the wrong Book identity")
            records[number] = (record, {element.id: element for element in _elements(artifact)})
        record, elements = records[number]
        element = elements.get(match[2])
        if element is None:
            raise ValueError(f"no accepted working Book element {ref}")
        source_items = {item["id"]: item for item in record.get("source_items", [])}
        direct_refs = []
        for source in element.refs:
            row = source.model_dump(mode="json")
            if source.kind == "source_item":
                item = source_items.get(source.id)
                if item and item.get("source_authority") == "operator_placeholder":
                    row["recorded_source_authority"] = "operator_construction_placeholder"
                elif item and (item.get("accepted_source") or {}).get("authority") == "accepted_book_direction_read_only":
                    row["recorded_source_authority"] = "accepted_series_book_direction"
                else:
                    row["recorded_source_authority"] = "not_classified_here"
            elif source.kind == "prior_book_element":
                predecessor, _, _element = source.id.partition("#")
                number_key = predecessor.removeprefix("book-")
                pinned = (record.get("prior_books") or {}).get(number_key)
                if pinned:
                    row["recorded_predecessor_content_sha256"] = pinned
            direct_refs.append(row)
        rows.append({
            "kind": "book_element", "ref": f"book_element:{ref}", "source_ref": ref,
            "book_number": number, "revision_number": record.get("revision_number", 0),
            "request_sha256": record["request_sha256"], "content_sha256": record["content_sha256"],
            "authority": "accepted_noncanonical_working_record", "realization": "not_realized_prose",
            "text": element.text, "attribution": element.attribution,
            "epistemic_status": element.epistemic_status, "legacy_provenance": element.provenance,
            "direct_refs": direct_refs,
        })
    return rows


def _inheritance_currentness(store: CanvasStore, record: dict | None) -> dict:
    """An advisory currentness signal; keep the historical record and its status."""
    if not record or not record.get("prior_books"):
        return {}
    changed = _prior_changed(store, record)
    return {"inheritance_currentness": {
        "status": "needs_reconsideration" if changed else "current",
        "changed_predecessors": changed,
        "recorded_predecessors": dict(record["prior_books"]),
    }}


def _carried_refs(packet: dict) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """The references a packet lists, by kind: synthesis stages, creative proposals and predecessor elements."""
    proposal_refs = frozenset(
        row["id"] for synthesis in (packet.get("series_proposals") or {}).get("syntheses", [])
        for row in synthesis["trajectory"]
    )
    creative_refs = frozenset(row["ref"] for row in (packet.get("series_creative_proposals") or {}).get("proposals", []))
    prior_refs = frozenset(element["ref"] for book in packet.get("prior_books") or [] for element in book["elements"])
    return proposal_refs, creative_refs, prior_refs


def _carried_inheritance(
    store: CanvasStore, current: dict, newly_engaged: tuple[str, ...] = (), newly_predecessors: tuple[int, ...] = (),
) -> tuple[dict, dict]:
    """The inheritance a Book's accepted record carries, rebuilt for a revision request: its packet sections and settings.

    Creative proposals and predecessor records the record carries are kept; ``newly_engaged`` and ``newly_predecessors``
    add the ones this revision names.
    """
    packet: dict = {}
    settings: dict = {}
    if current.get("series_proposals"):
        packet["series_proposals"] = _series_proposals(store, tuple(current["series_proposals"]))
        settings["series_proposals"] = sorted(current["series_proposals"])
    creative = tuple(sorted(set(current.get("series_creative_proposals") or ()) | set(newly_engaged)))
    if creative:
        packet["series_creative_proposals"] = creative_packet(store, creative)
        settings["series_creative_proposals"] = list(creative)
    predecessors = tuple(sorted(set(int(key) for key in (current.get("prior_books") or {})) | set(newly_predecessors)))
    if predecessors:
        rows, shas = _prior_books(store, predecessors)
        packet["prior_books"] = rows
        settings["prior_books"] = shas
    return packet, settings


def _carried_lineage(before: WorkingBookArchitecture, after: WorkingBookArchitecture) -> list[dict]:
    """How each carried reference the baseline cited stands in the revision: continued, released or introduced."""
    cited_before = {(ref.kind, ref.id) for _, ref in _all_refs(before) if ref.kind in _CARRIED_LINEAGE_KINDS}
    cited_after = {(ref.kind, ref.id) for _, ref in _all_refs(after) if ref.kind in _CARRIED_LINEAGE_KINDS}
    rows = []
    for kind, identifier in sorted(cited_before | cited_after):
        if (kind, identifier) in cited_before and (kind, identifier) in cited_after:
            state = "continued"
        elif (kind, identifier) in cited_before:
            state = "released"
        else:
            state = "introduced"
        rows.append({"kind": kind, "ref": identifier, "state": state})
    return rows


def book_project(store: CanvasStore, book_number: int) -> dict:
    _check_number(book_number)
    base = _book_root(store, book_number)
    pointer = _read(base / "latest_request.json")
    record = _read(base / "current.json")
    pending = None
    review = None
    if pointer and (record is None or record["request_sha256"] != pointer["request_sha256"]):
        sha = pointer["request_sha256"]
        pending = load_host_agent_request(base / "requests" / sha / "request.json")
        review = _read(base / "requests" / sha / "review.json")
    if pending is not None and review is not None:
        status = "review_ready" if review["applicable"] else "review_blocked"
    elif pending is not None:
        status = "awaiting_host_agent"
    elif record is None:
        status = "not_started"
    else:
        status = _freshness(store, book_number, record)["freshness"]
    return {
        "book_number": book_number,
        "status": status,
        "authority": "working_noncanonical",
        "freshness_details": _freshness(store, book_number, record) if record else None,
        "accepted_book_direction": book_accepted_direction_context(store, book_number),
        "request": pending.model_dump() if pending is not None and review is None else None,
        "request_sha256": record["request_sha256"] if record else None,
        "pending_request_sha256": pending.request_sha256 if pending is not None else None,
        "review": {key: value for key, value in review.items() if key != "candidate"} if review else None,
        "artifact": record["artifact"] if record else None,
        **_inheritance_currentness(store, record),
    }


def book_complete(store: CanvasStore, book_number: int, payload: dict) -> dict:
    """Validate and persist a host-agent response to the pending Book request. Never accepts."""
    _check_number(book_number)
    with _FilesystemLock(store._path(".canvas.lock")):
        base = _book_root(store, book_number)
        pointer = _read(base / "latest_request.json")
        if not pointer:
            raise ValueError(f"no Book {book_number} architecture request exists")
        sha = pointer["request_sha256"]
        request = load_host_agent_request(base / "requests" / sha / "request.json")
        response = validate_host_agent_response(request, payload)
        prior = _read(base / "requests" / sha / "response.json")
        if prior:
            if prior != response.model_dump():
                raise BeginnerConcurrencyError("a different response already completed this Book request")
            return book_project(store, book_number)
        operation = request.settings.get("operation", "develop")
        if operation == "revise":
            return _complete_revision(store, book_number, base, sha, request, response)
        if operation != "develop":
            raise ValueError(f"a {operation} request does not accept a candidate")
        settings = request.settings
        if _series_changed(store, settings) or _source_changed(store, book_number, settings):
            write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
            raise BeginnerConcurrencyError(
                "the Series architecture or the Book's source changed after this request; "
                "response retained as stale evidence"
            )
        if _accepted_series_history_changed(store, book_number, settings):
            write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
            raise BeginnerConcurrencyError(
                "accepted Series history changed after this request; response retained as stale evidence"
            )
        changed = _prior_changed(store, settings)
        if changed:
            write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
            raise BeginnerConcurrencyError(
                f"predecessor Book {changed[0]} changed after this request; response retained as stale evidence"
            )
        packet = json.loads(request.user)
        artifact = WorkingBookArchitecture.model_validate_json(response.text)
        if artifact.book_number != book_number:
            raise ValueError("the artifact's book_number does not match the request")
        proposal_refs, creative_refs, prior_refs = _carried_refs(packet)
        _check_references(
            artifact, packet["series_architecture"]["candidate"], set(packet["visible_source_ids"]),
            proposal_refs=proposal_refs, creative_refs=creative_refs, prior_refs=prior_refs,
        )
        _check_semantics(artifact)
        _stamp_decision_versions(
            artifact, None, None, settings["series_request_sha256"], rebases_book=True,
            series_questions=packet["series_architecture"]["candidate"].get("open_questions", []),
        )
        _stamp_question_references(
            artifact, None, packet["series_architecture"]["candidate"].get("open_questions") or [],
            packet["series_architecture"]["candidate"].get("open_question_ids") or [],
            settings["series_request_sha256"],
        )
        write_host_agent_response(base / "requests" / sha / "response.json", response)
        series_nodes = {node["id"]: _digest(node) for node in packet["series_architecture"]["candidate"]["nodes"]}
        artifact_json = artifact.model_dump(mode="json")
        _atomic_json_write(base / "current.json", {
            "book_number": book_number,
            "request_sha256": sha,
            "series_request_sha256": settings["series_request_sha256"],
            "source_sha256": settings["source_sha256"],
            "series_nodes": {
                node_id: series_nodes[node_id] for node_id in sorted(_series_refs(artifact))
            },
            "content_sha256": _digest(artifact_json),
            "authority": "working_noncanonical",
            "artifact": artifact_json,
            **({"series_decision_id": settings["series_decision_id"]}
               if "series_decision_id" in settings else {}),
            **({
                "accepted_series_history": packet["accepted_series_history"],
                "accepted_series_history_sha256": settings["accepted_series_history_sha256"],
            } if "accepted_series_history" in packet else {}),
            # The Series proposals this Book was developed from, by synthesis request, so the lineage stays inspectable.
            **({"series_proposals": settings["series_proposals"]} if "series_proposals" in settings else {}),
            **({"series_creative_proposals": settings["series_creative_proposals"]}
               if "series_creative_proposals" in settings else {}),
            **({"prior_books": settings["prior_books"]} if "prior_books" in settings else {}),
            # The Book's own source, verbatim, so recovery does not depend on the canvas item still existing.
            "source_items": packet["author_source"]["book_source"],
            **({"accepted_book_direction": packet["author_source"]["accepted_book_direction"]}
               if "accepted_book_direction" in packet["author_source"] else {}),
        })
    return book_project(store, book_number)


def _decision_question_reference(decision: DecisionElement, record: dict, versions: dict, current: dict | None) -> dict:
    """Which Series question version a decision was written against, and how it relates to the current question.

    The Book's record names the Series version it was written against. The decision's index and digest must match
    that exact version; nothing resolves to whatever question occupies the index now.
    """
    version_sha = decision.series_question_version or record.get("series_request_sha256")
    return _question_standing(
        index=decision.series_question_index, digest=decision.series_question_sha256, version_sha=version_sha,
        recorded_id=decision.series_question_id, versions=versions, current=current,
    )


def _question_standing(
    *, index: int | None, digest: str | None, version_sha: str | None, recorded_id: str | None,
    versions: dict, current: dict | None,
) -> dict:
    """How one recorded question binding stands now. Shared by decisions and element associations.

    The binding must match the exact Series version it names: the position holds a question with the recorded wording,
    and, when an identity was recorded, that identity. Nothing resolves to whatever question occupies the position now.
    """
    version = versions.get(version_sha)
    if version is None:
        return {"state": "version_unavailable", "version_request_sha256": version_sha, "question_id": recorded_id}
    questions = version.get("open_questions") or []
    if index is None or index >= len(questions) or text_digest(questions[index]) != digest:
        return {"state": "binding_mismatch", "version_request_sha256": version_sha, "question_id": recorded_id}
    identities = version.get("open_question_ids") or []
    identifier = identities[index] if index < len(identities) else None
    if recorded_id is not None and identifier != recorded_id:
        return {"state": "binding_mismatch", "version_request_sha256": version_sha, "question_id": recorded_id}
    relation = relate_to_current(identifier, {"index": index, "text": questions[index]}, current)
    return {
        "state": relation["status"],
        "question_id": identifier,
        "version_request_sha256": version_sha,
        "recorded_index": index,
        "recorded_text": questions[index],
        "current_index": relation["current_index"],
        "current_text": relation["current_text"],
    }


def book_resume(store: CanvasStore, book_number: int) -> dict:
    """Read-only recovery of one Book's working architecture in a fresh process."""
    _check_number(book_number)
    record = _read(_book_root(store, book_number) / "current.json")
    if record is None:
        return {"book_number": book_number, "status": "not_started", "authority": "working_noncanonical"}
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
    decision_ids = {item.id for item in artifact.open_author_decisions}
    series = _candidate(store)
    series_nodes = {node["id"]: node for node in (series or {}).get("candidate", {}).get("nodes", [])}
    questions = (series or {}).get("candidate", {}).get("open_questions", [])
    constraints = []
    for node_id in sorted(_series_refs(artifact)):
        node = series_nodes.get(node_id)
        constraints.append({
            "id": node_id,
            "status": "present" if node else "missing",
            "title": node.get("title") if node else None,
            "category": node.get("category") if node else None,
            "summary": node.get("summary") if node else None,
        })
    source = _author_source(store, book_number)
    vision = source["story_vision"][0]["content"] if source["story_vision"] else ""
    packet = {
        "identity": {
            "book_number": book_number,
            "title": artifact.title,
            "question": artifact.function.question,
            "pressure": artifact.function.pressure,
        },
        "author_fixed_context": {
            "story_vision_excerpt": vision[:600],
            "story_vision_characters": len(vision),
            "story_vision_excerpt_is_truncated": len(vision) > 600,
            "creative_intentions": [
                {"id": item["id"], "title": item["title"], "status": item["status"]}
                for item in source["creative_intentions"]
            ],
        },
        "series_constraints": constraints,
        "exports": {
            "series_consequences": [
                {**_projected(item, "series_consequences", decision_ids), "kind": item.kind, "text": item.text}
                for item in artifact.series_consequences
            ],
            "later_possibilities": [
                {**_projected(item, "later_possibilities", decision_ids), "kind": item.kind, "text": item.text}
                for item in artifact.later_possibilities
            ],
            "assumptions": [
                {**_projected(item, "assumptions", decision_ids), "text": item.text, "reversal": item.reversal}
                for item in artifact.assumptions
            ],
            "alternatives": [
                {**_projected(item, "alternatives", decision_ids), "title": item.title}
                for item in artifact.alternatives
            ],
        },
        "open_author_decisions": [
            {
                "id": decision.id,
                "series_question_index": decision.series_question_index,
                "question": _decision_question_reference(
                    decision, record, {sha: version for sha, version in architecture_versions(store)},
                    (series or {}).get("candidate"),
                ),
                "current_text": questions[decision.series_question_index]
                if decision.series_question_index < len(questions) else None,
                "reference_stale": (
                    decision.series_question_index >= len(questions)
                    or _text_digest(questions[decision.series_question_index]) != decision.series_question_sha256
                ),
            }
            for decision in artifact.open_author_decisions
        ],
        "unresolved": [
            {**_projected(item, "unresolved", decision_ids), "text": item.text} for item in artifact.unresolved
        ],
        "semantics": project_artifact(artifact)["summary"],
        "revision_identity": {
            "book_request_sha256": record["request_sha256"],
            "series_request_sha256": record["series_request_sha256"],
            "source_sha256": record["source_sha256"],
            "content_sha256": record["content_sha256"],
        },
    }
    if "accepted_series_history" in record:
        packet["accepted_series_history"] = {
            **record["accepted_series_history"],
            "freshness": "stale" if _accepted_series_history_changed(store, book_number, record) else "current",
        }
    current_direction = _accepted_book_direction(store, book_number)
    recorded_direction = record.get("accepted_book_direction")
    if recorded_direction is not None:
        packet["accepted_book_direction"] = {
            **recorded_direction,
            "freshness": (
                "stale" if current_direction is None
                or current_direction["snapshot_sha256"] != recorded_direction["snapshot_sha256"]
                else recorded_direction["freshness"]
            ),
        }
    elif current_direction is not None:
        packet["accepted_book_direction"] = {
            **current_direction,
            "freshness": "stale",
            "reason": "This accepted Book Direction was not included when the working Book was developed.",
        }
    lineage = record.get("lineage") or []
    added_revisions = 0
    advanced_revisions = 0
    for entry in lineage:
        if entry.get("operation") != "revise":
            continue
        review = _read(
            _book_root(store, book_number) / "requests" / entry["request_sha256"]
            / "review.json"
        )
        block = (review or {}).get("responsibility") or {}
        if block.get("alternative_responsibilities_added"):
            added_revisions += 1
        if (block.get("deliverable") or {}).get("advanced"):
            advanced_revisions += 1
    alternative_responsibilities = [
        {"id": item.id, "title": item.title, "rationale": item.rationale}
        for item in artifact.alternatives
        if item.responsibility == "alternative_responsibility"
    ]
    responsibility = {
        "authority": "working_noncanonical",
        "delegated": {
            "book_number": artifact.book_number,
            "title": artifact.title,
            "question": artifact.function.question,
            "pressure": artifact.function.pressure,
        },
        "progress": {
            "revision_number": record.get("revision_number", 0),
            "revision_count": len(lineage),
            "local_resolution_count": len(artifact.local_resolution),
            "freshness": _freshness(store, book_number, record)["freshness"],
        },
        "in_service": {
            "alternatives": [
                item.id for item in artifact.alternatives
                if item.responsibility == "in_service"
            ],
            "assumption_count": len(artifact.assumptions),
        },
        "alternative_responsibilities": alternative_responsibilities,
        "unresolved": {
            "elements": [item.id for item in artifact.unresolved],
            "author_decisions": [item.id for item in artifact.open_author_decisions],
            "later_possibilities": [
                {"id": item.id, "kind": item.kind} for item in artifact.later_possibilities
            ],
        },
        "cumulative_displacement": {
            "revisions_adding_alternative_responsibility": added_revisions,
            "revisions_advancing_deliverable": advanced_revisions,
            "signal": (
                "none" if not alternative_responsibilities and not added_revisions
                else "review_required" if added_revisions > advanced_revisions
                else "in_service"
            ),
            "note": (
                "A signal is evidence to inspect, not a verdict. Successive revisions that add "
                "alternative responsibilities without advancing the Book deliverable are the "
                "cumulative-displacement case; a broad Series delegation may legitimately do more."
            ),
        },
    }
    return {
        "book_number": book_number,
        "authority": "working_noncanonical",
        **_freshness(store, book_number, record),
        **_inheritance_currentness(store, record),
        "packet": packet,
        "inherited_provenance": _inherited_provenance(
            artifact, (series or {}).get("candidate", {}),
            set(_visible_source_ids(source)),
            placeholder_ids=frozenset(item["id"] for item in source["book_source"] if item.get("source_authority")),
        ),
        "responsibility": responsibility,
        "artifact": record["artifact"],
        "verbatim_source": record.get("source_items", []),
        "revision": {
            "number": record.get("revision_number", 0),
            "lineage": record.get("lineage", []),
            "applied_review": record.get("applied_review"),
        },
    }


def book_numbers(store: CanvasStore) -> list[int]:
    """Book numbers that have a stored working Book architecture in this canvas (read-only)."""
    root = _books_root(store)
    if not root.is_dir():
        return []
    numbers = []
    for child in root.iterdir():
        if child.is_dir() and child.name.isdigit() and 1 <= int(child.name) <= 60 \
                and (child / "current.json").is_file():
            numbers.append(int(child.name))
    return sorted(numbers)


def book_series_references(store: CanvasStore, book_number: int, *,
                           versions: list[tuple[str, dict | None]] | None = None) -> dict:
    """Read-only: what one working Book records about each Series node it references.

    A reference is recorded only by a typed `series_node` ref on an element, an agent's name source,
    or a typed edge target. For each referenced node this says whether the canvas's current working
    Series architecture still has it and whether it changed since the Book record was written, from
    the node fingerprint the record keeps. Nothing is inferred from wording and nothing is written.
    """
    _check_number(book_number)
    record = _read(_book_root(store, book_number) / "current.json")
    if record is None:
        return {"book_number": book_number, "status": "not_started", "authority": "working_noncanonical"}
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
    decision_ids = {item.id for item in artifact.open_author_decisions}
    series = _candidate(store)
    current_nodes = {node["id"]: node for node in (series or {}).get("candidate", {}).get("nodes", [])}
    recorded = record.get("series_nodes") or {}
    by_node: dict[str, dict] = {}

    def entry(node_id: str) -> dict:
        if node_id not in by_node:
            node = current_nodes.get(node_id)
            fingerprint = recorded.get(node_id)
            status = ("architecture_unavailable" if series is None else "removed" if node is None
                      else "unrecorded" if fingerprint is None
                      else "changed" if _digest(node) != fingerprint else "unchanged")
            by_node[node_id] = {
                "node_id": node_id,
                "present": node is not None,
                "title": node.get("title") if node else None,
                "changed_since_book": (None if node is None or fingerprint is None
                                       else _digest(node) != fingerprint),
                "status": status,
                "current": _node_view(node) if node else None,
                "recorded": None,
                "fields_changed": [],
                "elements": [],
                "edges": [],
            }
        return by_node[node_id]

    for collection, element in _labelled_elements(artifact):
        refs = [("refs", ref) for ref in element.refs]
        if isinstance(element, AgentElement) and element.name_source is not None:
            refs.append(("name_source", element.name_source))
        for via, ref in refs:
            if ref.kind != "series_node":
                continue
            view = project_element(element, collection=collection, decision_ids=decision_ids)
            entry(ref.id)["elements"].append({
                "id": element.id, "collection": collection, "via": via,
                "text": element.text, "commitment_authority": view["commitment_authority"],
                "attribution": view["attribution"], "epistemic_status": view["epistemic_status"],
            })
    for edge in artifact.typed_edges:
        if edge.target.kind == "series_node":
            entry(edge.target.id)["edges"].append({
                "id": edge.id, "source_element": edge.source,
                "dependency": edge.dependency.value, "function": edge.function,
            })
    wanted = {key: recorded[key] for key, item in by_node.items()
              if item["status"] in ("changed", "removed") and recorded.get(key)}
    for key, (node, where) in _recorded_versions(store, book_number, record, wanted, versions).items():
        item = by_node[key]
        item["recorded"] = {**_node_view(node), "found_in": where}
        if item["current"]:
            item["fields_changed"] = sorted(field for field in set(node) | set(current_nodes[key])
                                            if node.get(field) != current_nodes[key].get(field))
    # Each author decision says which open question it refers to, and how that question now stands. A question
    # change is reported here even when no node changed; it never changes the Book's own freshness status.
    version_map = {sha: version for sha, version in (versions if versions is not None else architecture_versions(store))}
    question_references = [
        {"decision_id": decision.id, "decision_text": decision.text,
         "decision_records_identity": decision.series_question_id is not None,
         **_decision_question_reference(decision, record, version_map, (series or {}).get("candidate"))}
        for decision in artifact.open_author_decisions
    ]
    # Each element's question association, with what it establishes (an association only) and the element's own authority.
    element_question_references = []
    for collection, element in _labelled_elements(artifact):
        for ref in element.refs:
            if ref.kind != "series_question":
                continue
            view = project_element(element, collection=collection, decision_ids=decision_ids)
            element_question_references.append({
                "element_id": element.id,
                "collection": collection,
                "text": element.text,
                "attribution": view["attribution"],
                "epistemic_status": view["epistemic_status"],
                "commitment_authority": view["commitment_authority"],
                **_question_standing(
                    index=ref.series_question_index, digest=ref.series_question_sha256,
                    version_sha=ref.series_question_version, recorded_id=ref.id,
                    versions=version_map, current=(series or {}).get("candidate"),
                ),
                "question_id": ref.id,
                "dependencies": _element_dependencies(artifact, element.id),
            })
    return {
        "book_number": book_number,
        "authority": "working_noncanonical",
        "title": artifact.title,
        "question": artifact.function.question,
        "question_references": question_references,
        "element_question_references": element_question_references,
        "pressure": artifact.function.pressure,
        **_freshness(store, book_number, record),
        "request_sha256": record["request_sha256"],
        "series_request_sha256": record["series_request_sha256"],
        "content_sha256": record.get("content_sha256"),
        "revision_number": record.get("revision_number", 0),
        "open_author_decisions": len(artifact.open_author_decisions),
        "references": [by_node[key] for key in sorted(by_node)],
        # The digest of the whole Architecture version this Book is recorded against, as the Book's own
        # request recorded it; None when no kept request records it. Lets a caller verify a stored version.
        "series_candidate_sha256": _recorded_candidate_sha(store, book_number, record),
        "last_applied": _last_applied(record),
    }


# A positional name in Book prose. Book prose numbers open questions from one, as the Atelier shows them in its own order.
_POSITIONAL_QUESTION = re.compile(r"\bopen questions? (\d{1,2})\b", re.IGNORECASE)
_PROSE_FIELDS = ("text", "title", "question", "pressure", "condition", "choice", "consequence", "changed_state",
                 "new_possibility", "rationale", "reversal", "interpretation")
_ASSOCIATION_LIMIT = 6


def _prose_sources(artifact: WorkingBookArchitecture) -> list[tuple[str, str, str, str]]:
    """(element id, collection, field, text) for every prose field a Book states, typed-edge functions included."""
    sources: list[tuple[str, str, str, str]] = []
    for collection, element in _labelled_elements(artifact):
        dumped = element.model_dump(mode="json")
        for field in _PROSE_FIELDS:
            if isinstance(dumped.get(field), str):
                sources.append((element.id, collection, field, dumped[field]))
    for edge in artifact.typed_edges:
        sources.append((edge.id, "typed_edges", "function", edge.function))
    return sources


def _prose_text(artifact: WorkingBookArchitecture, identifier: str, field: str) -> str | None:
    for source_id, _collection, name, text in _prose_sources(artifact):
        if source_id == identifier and name == field:
            return text
    return None


def _kept_version(base: Path, sha: str, revision: int | None) -> dict:
    """One applied version of a Book as the owner kept it. An unreadable one is marked, never guessed at."""
    row: dict[str, Any] = {"request_sha256": sha, "revision_number": revision, "readable": False,
                           "series_request_sha256": None, "artifact": None}
    try:
        request = load_host_agent_request(base / "requests" / sha / "request.json")
        review = _read(base / "requests" / sha / "review.json")
        if review is not None and review.get("candidate") is not None:
            artifact_json = review["candidate"]
        else:  # a develop request keeps its response only; its artifact is what that response said
            response = _read(base / "requests" / sha / "response.json")
            artifact_json = json.loads(response["text"])
        artifact = WorkingBookArchitecture.model_validate_json(json.dumps(artifact_json))
        series = request.settings.get("series_request_sha256")
    except (OSError, KeyError, TypeError, ValueError):
        return row
    if not isinstance(series, str):
        return row
    row.update(readable=True, series_request_sha256=series, artifact=artifact)
    return row


def _applied_chain(store: CanvasStore, book_number: int, record: dict) -> list[dict]:
    """Oldest first: each version this Book has held, the current one last.

    The current version's prose was written against the Series version its own request named, which a partial revision of
    an out-of-date Book does not record on the Book: the record keeps the baseline it was written against. So the current
    entry reads its series from that request, and falls back to the record only when the request cannot be read.
    """
    base = _book_root(store, book_number)
    current = _kept_version(base, record["request_sha256"], record.get("revision_number", 0))
    current.update(readable=True, artifact=WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"])))
    if current["series_request_sha256"] is None:
        # The request cannot be read: the record's Book-wide version stands in, and the origin is marked as not established.
        current["series_request_sha256"] = record["series_request_sha256"]
        current["series_from_record"] = True
    earlier = [entry for entry in (record.get("lineage") or [])
               if entry.get("request_sha256") != record["request_sha256"]]
    return [_kept_version(base, entry["request_sha256"], entry.get("revision")) for entry in earlier] + [current]


def _prose_origin(chain: list[dict], identifier: str, field: str, text: str) -> dict | None:
    """The applied version that wrote this exact prose, counting back from the current version.

    The prose is compared exactly, never by similarity. The walk stops at the first older version that read differently
    (so the version after it wrote this text), at the first version that cannot be read (so an earlier writer may exist
    that the record cannot show), or at the oldest version the record holds.
    """
    origin = None
    stopped = "start"
    for entry in reversed(chain):
        if not entry["readable"]:
            stopped = "unreadable"
            break
        if _prose_text(entry["artifact"], identifier, field) != text:
            stopped = "mismatch"
            break
        origin = entry
    if origin is None:
        return None
    if origin.get("series_from_record"):
        basis, complete = "current_series_not_recorded", False
    elif stopped == "unreadable":
        basis, complete = "earlier_version_unreadable", False
    else:
        basis, complete = "written_in_this_version", True
    return {"request_sha256": origin["request_sha256"], "revision_number": origin["revision_number"],
            "series_request_sha256": origin["series_request_sha256"], "basis": basis, "complete": complete}


def book_positional_observations(store: CanvasStore, book_number: int, *, versions=None) -> dict:
    """Read-only: positional question names in one Book's prose, read at the Series version that prose was written against.

    The read version is the one the element's own prose first read in, where the owner's records show it. The Book-wide
    version can be later than the version the prose came from, so it is used only where that history cannot be read, and
    the observation says which. An observation is never a binding. It reports the referent a position named at that version,
    the identity recorded there (if any) and the other reading of the number. Attaching a typed association is a reviewed
    revision that names a current identity; the owner never infers one from a position.
    """
    _check_number(book_number)
    record = _read(_book_root(store, book_number) / "current.json")
    if record is None:
        return {"book_number": book_number, "status": "not_started", "authority": "read_only_owner_records",
                "observations": []}
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
    book_version = record["series_request_sha256"]
    known = dict(versions if versions is not None else architecture_versions(store))
    chain = _applied_chain(store, book_number, record)
    observations: list[dict] = []
    for element_id, collection, field, text in _prose_sources(artifact):
        matches = list(_POSITIONAL_QUESTION.finditer(text))
        if not matches:
            continue
        origin = _prose_origin(chain, element_id, field, text)
        read_sha = origin["series_request_sha256"] if origin else book_version
        version = known.get(read_sha)
        questions = list((version or {}).get("open_questions") or [])
        identities = list((version or {}).get("open_question_ids") or [])
        for match in matches:
            position = int(match.group(1))
            row: dict[str, Any] = {
                "element_id": element_id, "collection": collection, "field": field,
                "phrase": match.group(0).lower(), "position": position, "numbering": "one_based",
                "binding": "none",
                "recorded_version_request_sha256": book_version,
                "read_at_request_sha256": read_sha,
                "read_basis": "element_origin" if origin else "book_recorded_version",
                "origin": ({"request_sha256": origin["request_sha256"], "revision_number": origin["revision_number"],
                            "basis": origin["basis"], "complete": origin["complete"]} if origin else None),
            }
            if version is None:
                row.update(state="read_version_unavailable", referent_index=None, referent_text=None,
                           identity_at_read_version=None)
            elif not 1 <= position <= len(questions):
                row.update(state="position_out_of_range", referent_index=None, referent_text=None,
                           identity_at_read_version=None)
            else:
                row.update(
                    state="resolved", referent_index=position - 1, referent_text=questions[position - 1],
                    identity_at_read_version=identities[position - 1] if position <= len(identities) else None,
                )
            other = questions[position] if version is not None and position < len(questions) else None
            row["other_reading"] = {"numbering": "zero_based", "referent_index": position, "referent_text": other}
            observations.append(row)
    return {
        "book_number": book_number,
        "authority": "read_only_owner_records",
        "recorded_version_request_sha256": book_version,
        "observations": observations,
        "note": ("A positional name is a qualified observation of the version its prose was written against. It is not a "
                 "typed reference, and the owner records nothing from it. Attach an association through a reviewed revision "
                 "that names the question's current identity."),
    }


_NOT_RECORDABLE = {
    "typed_edge": "This phrase is in a typed edge's function. An edge cannot carry a question association, and the owner "
                  "does not attach one to another element on its behalf.",
    "element_missing": "The element that states this phrase is no longer in this Book, so there is nothing to associate.",
    "decision_binding": "A decision's binding is the question it asks. A decision cannot carry a second, element association.",
}


def _adoption_view(row: dict, entry: dict | None, current_ids: list[str], choices: list[dict]) -> dict:
    """What an author can do with one observation, in the owner's terms. Nothing is inferred from wording or position."""
    held: list[str] = []
    if entry is not None and entry.get("element") is not None:
        held = [ref.id for ref in entry["element"].refs if ref.kind == "series_question"]
    identity = row.get("identity_at_read_version")
    view: dict[str, Any] = {"identity_at_read_version": identity, "held_question_ids": held, "choices": [],
                            "proposed_question_id": None, "recordable": False}
    choices = [choice for choice in choices if choice["id"] not in held]
    if row["collection"] == "typed_edges":
        return {**view, "state": "not_recordable", "reason": _NOT_RECORDABLE["typed_edge"]}
    if entry is None:
        return {**view, "state": "not_recordable", "reason": _NOT_RECORDABLE["element_missing"]}
    if row["collection"] == "open_author_decisions":
        return {**view, "state": "not_recordable", "reason": _NOT_RECORDABLE["decision_binding"]}
    if not current_ids:
        return {**view, "state": "no_current_identities",
                "reason": "The working Architecture gives its open questions no stable identities, so an association cannot "
                          "name one yet. Give them identities through an Architecture revision first."}
    origin = row.get("origin")
    if origin is not None and not origin.get("complete"):
        # An earlier version the record cannot show may have written this prose, so the identity it read is not this prose's.
        return {**view, "state": "origin_not_established", "recordable": True, "choices": list(choices),
                "reason": "The version this prose was written against cannot be established from the record: an earlier version "
                          "cannot be read. Its recorded identity is not offered. Choose the current question this element "
                          "engages; the owner records your choice."}
    if identity is None:
        return {**view, "state": "identity_not_recorded_at_read_version", "recordable": True, "choices": list(choices),
                "reason": "The version this prose was written against records no identity for the question it names. Choose "
                          "the current question this element engages; the owner records your choice, and the historical "
                          "wording stays a reading of that version."}
    if identity in current_ids:
        state = "already_recorded" if identity in held else "recordable"
        return {**view, "state": state, "recordable": state == "recordable", "choices": list(choices),
                "proposed_question_id": identity,
                "reason": ("This element already records an association with that question." if state == "already_recorded"
                           else "The version this prose was written against records this identity for the question it "
                                "names, and it is still open. Confirm it, or choose another current question.")}
    return {**view, "state": "question_no_longer_open", "recordable": True, "choices": list(choices),
            "reason": "The question recorded at that version is no longer open, so no current question carries its identity. "
                      "Choosing a current question is your judgement; the owner does not carry the old reference across."}


def book_observation_stewardship(store: CanvasStore, book_number: int, *, versions=None) -> dict:
    """The positional observations, each with what an author can do about it. Read-only."""
    observed = book_positional_observations(store, book_number, versions=versions)
    if not observed["observations"]:
        return observed
    record = _read(_book_root(store, book_number) / "current.json")
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
    index = _index_elements(artifact)
    series = (_candidate(store) or {}).get("candidate") or {}
    current_ids = list(series.get("open_question_ids") or [])
    current_questions = list(series.get("open_questions") or [])
    choices = [{"id": identity, "index": position, "text": current_questions[position]}
               for position, identity in enumerate(current_ids) if position < len(current_questions)]
    for row in observed["observations"]:
        row["adoption"] = _adoption_view(row, index.get(row["element_id"]), current_ids, choices)
    return observed


def _requested_associations(store: CanvasStore, index: dict[str, dict], associations: tuple[dict, ...],
                            observed: dict) -> list[dict]:
    """Check the author's requested associations against the owner's records. Raises ValueError with the reason."""
    if len(associations) > _ASSOCIATION_LIMIT:
        raise ValueError(f"at most {_ASSOCIATION_LIMIT} associations can be requested in one revision")
    series = (_candidate(store) or {}).get("candidate") or {}
    identities = list(series.get("open_question_ids") or [])
    questions = list(series.get("open_questions") or [])
    seen: set[tuple[str, str]] = set()
    requested: list[dict] = []
    for item in associations:
        if not isinstance(item, dict) or not isinstance(item.get("element_id"), str) \
                or not isinstance(item.get("question_id"), str):
            raise ValueError("each association names an element_id and a question_id")
        element_id, question_id = item["element_id"], item["question_id"]
        if (element_id, question_id) in seen:
            raise ValueError("the same association is requested twice")
        seen.add((element_id, question_id))
        entry = index.get(element_id)
        if entry is None:
            raise ValueError(f"unknown element for an association: {element_id}")
        if entry["collection"] == "open_author_decisions":
            raise ValueError(f"{element_id} is a decision: a decision's binding is its question, not an association")
        if not identities:
            raise ValueError("the working Architecture gives its open questions no identities, so no association can name one")
        if question_id not in identities:
            raise ValueError(f"{question_id} is not an open question of the current working Architecture")
        held = [ref.id for ref in entry["element"].refs if ref.kind == "series_question"] if entry["element"] else []
        if question_id in held:
            raise ValueError(f"{element_id} already records an association with {question_id}")
        position = identities.index(question_id)
        observed_here = [{key: row.get(key) for key in ("phrase", "position", "state", "referent_text",
                                                        "identity_at_read_version", "read_at_request_sha256", "read_basis")}
                         for row in observed["observations"] if row["element_id"] == element_id]
        requested.append({
            "element_id": element_id, "question_id": question_id, "question_index": position,
            "question_text": questions[position] if position < len(questions) else None,
            "question_text_sha256": _text_digest(questions[position]) if position < len(questions) else None,
            "observed_positions": observed_here,
        })
    return sorted(requested, key=lambda row: (row["element_id"], row["question_id"]))


def _association_instruction(requested: list[dict]) -> str:
    lines = ["The author asked for these question associations. Record each one only if the element's own prose engages "
             "that question: compare the element's prose with the question's current wording and with any historical reading "
             "in observed_positions. If the element engages the question, add a series_question reference with exactly that "
             "identity to the element's refs. If it does not, add no reference and leave the element as it is.",
             "Do not add an association to any other element for this request, and do not change any element's prose."]
    lines += [f"- {row['element_id']} may record an association with {row['question_id']}." for row in requested]
    lines.append("A changed element uses the explicit form: restate any legacy provenance field as attribution and "
                 "epistemic_status, as the owner requires for a changed element.")
    return "\n".join(lines)


def _records_association(index: dict[str, dict], element_id: str, question_id: str) -> bool:
    entry = index.get(element_id)
    if not entry or entry.get("element") is None:
        return False
    return any(ref.kind == "series_question" and ref.id == question_id for ref in entry["element"].refs)


_MAX_DEPENDENCIES = 3


def _element_dependencies(artifact: WorkingBookArchitecture, identifier: str) -> list[dict]:
    """The typed edges that start at or end on one element: the Book's own recorded dependencies for it. Bounded."""
    rows: list[dict] = []
    for edge in artifact.typed_edges:
        if edge.source == identifier:
            rows.append({"edge_id": edge.id, "direction": "to", "other": edge.target.id,
                         "other_kind": edge.target.kind, "dependency": edge.dependency.value, "function": edge.function})
        elif edge.target.kind == "book_element" and edge.target.id == identifier:
            rows.append({"edge_id": edge.id, "direction": "from", "other": edge.source, "other_kind": "book_element",
                         "dependency": edge.dependency.value, "function": edge.function})
    return rows[:_MAX_DEPENDENCIES]


def _node_view(node: dict) -> dict:
    return {field: node.get(field) for field in ("title", "category", "summary", "scope", "parent_id")}


def _book_packets(store: CanvasStore, book_number: int, record: dict):
    """The Book's own kept request packets along its lineage, newest first; unreadable ones are skipped."""
    base = _book_root(store, book_number)
    shas = [entry.get("request_sha256") for entry in reversed(record.get("lineage") or [])] \
        or [record.get("request_sha256")]
    for sha in shas:
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            continue
        try:
            packet = json.loads(load_host_agent_request(base / "requests" / sha / "request.json").user)
        except (OSError, ValueError, TypeError):
            continue
        if isinstance(packet, dict):
            yield sha, packet


def _recorded_candidate_sha(store: CanvasStore, book_number: int, record: dict) -> str | None:
    for _, packet in _book_packets(store, book_number, record):
        arch = packet.get("series_architecture")
        if isinstance(arch, dict) and arch.get("request_sha256") == record.get("series_request_sha256"):
            value = arch.get("candidate_sha256")
            if isinstance(value, str):
                return value
    return None


def _recorded_versions(store: CanvasStore, book_number: int, record: dict, wanted: dict[str, str],
                       versions: list[tuple[str, dict | None]] | None = None) -> dict[str, tuple[dict, dict]]:
    """Read-only: each wanted concept as the Book recorded it, identified by the fingerprint it kept.

    A version counts only when its fingerprint equals the one recorded, so nothing is reconstructed or
    guessed. It is looked for in the Book's own requests (which carry the Architecture they were
    prepared on), then along the working Architecture's applied revision chain. A concept whose
    recorded version is not found there is reported without one.
    """
    found: dict[str, tuple[dict, dict]] = {}
    if not wanted:
        return found

    def offer(nodes: Any, where: dict) -> None:
        for node in nodes if isinstance(nodes, list) else []:
            key = node.get("id") if isinstance(node, dict) else None
            if key in wanted and key not in found and _digest(node) == wanted[key]:
                found[key] = (node, where)

    for sha, packet in _book_packets(store, book_number, record):
        arch = packet.get("series_architecture")
        if not isinstance(arch, dict):
            continue
        where = {"record": "book_request", "request_sha256": sha}
        offer((arch.get("candidate") or {}).get("nodes"), where)
        offer(arch.get("referenced_nodes"), where)
        if len(found) == len(wanted):
            return found
    try:
        for sha, candidate in (versions if versions is not None else architecture_versions(store)):
            if candidate is None:
                continue
            offer(candidate.get("nodes"), {"record": "architecture_revision", "request_sha256": sha})
            if len(found) == len(wanted):
                break
    except (OSError, ValueError):
        pass
    return found


def book_requested_numbers(store: CanvasStore) -> list[int]:
    """Book numbers with a prepared request but no working Book yet (read-only)."""
    root = _books_root(store)
    if not root.is_dir():
        return []
    return sorted(int(child.name) for child in root.iterdir()
                  if child.is_dir() and child.name.isdigit() and 1 <= int(child.name) <= 60
                  and not (child / "current.json").is_file() and (child / "latest_request.json").is_file())


def _last_applied(record: dict) -> dict | None:
    """The latest applied revision's own summary, as the record keeps it. None for a Book never revised."""
    applied = record.get("applied_review")
    if not applied:
        return None
    return {
        "revision_number": record.get("revision_number", 0),
        "request_sha256": record["request_sha256"],
        "mode": applied.get("mode"),
        "added": list(applied.get("added") or []),
        "changed": list(applied.get("changed") or []),
        "removed": list(applied.get("removed") or []),
        "withdrawal": applied.get("withdrawal"),
        "currentness": applied.get("currentness"),  # None: applied before this was recorded
    }


def book_elements(store: CanvasStore, book_number: int) -> list[dict]:
    """Read-only: every element and typed edge of the working Book, with its standing and references."""
    _check_number(book_number)
    record = _read(_book_root(store, book_number) / "current.json")
    if record is None:
        return []
    return _element_rows(WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"])))


def book_element_evidence(store: CanvasStore, book_number: int, element_id: str) -> dict:
    """Read-only: one working Book element as evidence, with the exact Book identity it was read from.

    It is what the Book records, labelled with its own attribution and standing: a working proposal, never
    an accepted fact, an author intention or a verified relationship. Each Architecture concept it cites is
    given by its recorded node id and its status against the current working Architecture (unchanged,
    changed, removed or unrecorded). Raises ValueError when the Book or the element cannot be read.
    """
    _check_number(book_number)
    record = _read(_book_root(store, book_number) / "current.json")
    if record is None:
        raise ValueError(f"Book {book_number} has no working architecture")
    rows = {row["id"]: row for row in book_elements(store, book_number)}
    row = rows.get(element_id)
    if row is None:
        raise ValueError(f"Book {book_number} has no element {element_id!r}")
    references = {ref["node_id"]: ref for ref in book_series_references(store, book_number)["references"]}
    cited = []
    for node_id in row["series_refs"]:
        ref = references.get(node_id) or {}
        cited.append({"node_id": node_id, "status": ref.get("status", "unknown"),
                      "present": bool(ref.get("present")),
                      "title": (ref.get("current") or {}).get("title") or (ref.get("recorded") or {}).get("title")})
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
    decision = next((item for item in artifact.open_author_decisions if item.id == element_id), None)
    decision_question = None
    if decision is not None:
        versions = {sha: version for sha, version in architecture_versions(store)}
        decision_question = _decision_question_reference(decision, record, versions, (_candidate(store) or {}).get("candidate"))
    return {
        "book_number": book_number,
        "title": artifact.title,
        "revision_number": record.get("revision_number", 0),
        "book_request_sha256": record["request_sha256"],
        "decision_question": decision_question,
        "book_content_sha256": record.get("content_sha256"),
        "written_against_architecture_request_sha256": record["series_request_sha256"],
        "freshness": _freshness(store, book_number, record)["freshness"],
        "element": {key: row.get(key) for key in (
            "id", "collection", "content_sha256", "text", "title", "attribution", "epistemic_status",
            "commitment_authority", "form", "book_refs", "question_refs")},
        "cited_architecture_concepts": cited,
        "authority": "working_noncanonical",
    }


def book_review_elements(store: CanvasStore, book_number: int) -> list[dict] | None:
    """Read-only: the elements of the pending review's candidate, in the shape `book_elements` uses.

    The review keeps the complete candidate; its projection leaves it out. This lets a reader compare
    each changed or added element with the working Book without reading the owner's files itself.
    """
    _check_number(book_number)
    base = _book_root(store, book_number)
    pointer = _read(base / "latest_request.json")
    if not pointer:
        return None
    review = _read(base / "requests" / pointer["request_sha256"] / "review.json")
    if review is None or "candidate" not in review:
        return None
    return _element_rows(WorkingBookArchitecture.model_validate_json(json.dumps(review["candidate"])))


def _element_rows(artifact: WorkingBookArchitecture) -> list[dict]:
    decision_ids = {item.id for item in artifact.open_author_decisions}
    index = _index_elements(artifact)
    rows = []
    for identifier, entry in index.items():
        element = entry["element"]
        row = {
            "id": identifier,
            "collection": entry["collection"],
            "content_sha256": entry["hash"],
            "book_refs": sorted(_references_of(index, identifier)),
            "series_refs": sorted(_series_refs_of(index, identifier)),
            # The Series questions this element is associated with, by identity. An association, not an answer.
            "question_refs": sorted({ref.id for ref in (element.refs if element is not None else [])
                                     if ref.kind == "series_question"}),
            # Every worded field, so a reader can show exactly what a revision changed.
            "fields": {key: value for key, value in entry["own"].items()
                       if isinstance(value, str) and key not in ("id", "attribution", "epistemic_status", "provenance")},
        }
        if element is None:
            edge = entry["edge"]
            row.update({"text": edge.function, "dependency": edge.dependency.value, "source_element": edge.source,
                        "target": edge.target.model_dump(mode="json")})
        else:
            view = project_element(element, collection=entry["collection"], decision_ids=decision_ids)
            row.update({"text": getattr(element, "text", None) or getattr(element, "question", None),
                        "title": getattr(element, "title", None),
                        "attribution": view["attribution"], "epistemic_status": view["epistemic_status"],
                        "commitment_authority": view["commitment_authority"], "form": view["form"]})
        rows.append(row)
    return rows


def book_revision_scope(store: CanvasStore, book_number: int, targets: tuple[str, ...]) -> dict:
    """Read-only preview of what a targeted revision would permit: the targets and the elements that refer to them.

    It uses the same rule `book_prepare` applies, so the preview and the request agree.
    """
    _check_number(book_number)
    record = _read(_book_root(store, book_number) / "current.json")
    if record is None:
        raise ValueError(f"Book {book_number} has no working architecture to revise; develop it first")
    artifact = WorkingBookArchitecture.model_validate_json(json.dumps(record["artifact"]))
    index = _index_elements(artifact)
    unknown = sorted(identifier for identifier in targets if identifier not in index)
    if unknown:
        raise ValueError(f"unknown target elements: {', '.join(unknown)}")
    dependents = _dependents_of(index, set(targets))
    return {"targets": sorted(set(targets)), "dependents": sorted(dependents),
            "permitted_ids": sorted(set(targets) | dependents)}


def book_pending_state(store: CanvasStore, book_number: int) -> dict:
    """Read-only: the pending Book request, if any, and whether it still matches the Book and its context.

    A pending request is the latest prepared request that is not the applied working Book. It is out of
    date when the working Book it revises changed, or when the Series architecture or the Book's source
    changed; `book_complete` and `book_apply_review` refuse it then. This reports the same conditions.
    """
    _check_number(book_number)
    base = _book_root(store, book_number)
    pointer = _read(base / "latest_request.json")
    current = _read(base / "current.json")
    if not pointer or (current is not None and current["request_sha256"] == pointer["request_sha256"]):
        return {"book_number": book_number, "pending": None}
    sha = pointer["request_sha256"]
    request = load_host_agent_request(base / "requests" / sha / "request.json")
    settings = request.settings
    operation = settings.get("operation", "develop")
    packet = json.loads(request.user)
    book_changed = operation != "develop" and (
        current is None or current["request_sha256"] != settings.get("baseline_request_sha256"))
    return {
        "book_number": book_number,
        "pending": {
            "request_sha256": sha,
            "operation": operation,
            "mode": settings.get("mode"),
            "instruction": packet.get("instruction") if operation == "revise" else packet.get("rationale"),
            "targets": list(settings.get("targets") or []),
            "dependents": list(settings.get("dependents") or []),
            "permitted_ids": settings.get("allowed_ids"),
            "attempt": settings.get("attempt"),
            "baseline": {
                "request_sha256": settings.get("baseline_request_sha256"),
                "content_sha256": settings.get("baseline_content_sha256"),
                "revision_number": settings.get("baseline_revision_number"),
            },
            "book_changed": book_changed,
            "context_changed": _series_changed(store, settings) or _source_changed(store, book_number, settings),
            # The Book was out of date with the Series architecture or its source when this request was
            # prepared. Applying a partial request then keeps the Book recorded against its earlier sources.
            "baseline_out_of_date": operation != "develop" and current is not None and (
                current.get("series_request_sha256") != settings.get("series_request_sha256")
                or current.get("source_sha256") != settings.get("source_sha256")),
            "completed": (base / "requests" / sha / "review.json").is_file(),
            "stale_response_kept": (base / "requests" / sha / "stale_response.json").is_file(),
        },
    }


# --- CLI --------------------------------------------------------------------------------

_NESTED_FIELDS = frozenset({"options", "costs_kept_visible", "transformation"})
_CHANGE_FIELDS = ("attribution", "epistemic_status", "provenance", "reversal", "interpretation")
_TOP_LEVEL = ("title", "book_number", "schema_version")


def _holds_at(decision: DecisionElement, questions: list[str]) -> bool:
    """Whether the Series question a decision is bound to still carries the wording it recorded, at its position."""
    index = decision.series_question_index
    return index < len(questions) and _text_digest(questions[index]) == decision.series_question_sha256


def _stamp_decision_versions(
    artifact: WorkingBookArchitecture, recorded: WorkingBookArchitecture | None,
    recorded_version: str | None, series_version: str, *, rebases_book: bool, series_questions: list[str],
) -> None:
    """Record the Series version each author decision's question binding was written against.

    When the revision moves the Book onto the validated Series version (a holistic revision, or a targeted one of a
    Book that was current), every decision was checked against that version, so each takes it: the index and wording
    were verified there, and that is what makes an identity-bearing version establish a legacy decision's question.
    A partial revision of an out-of-date Book keeps the Book's older baseline for what it does not touch, so a
    decision keeps the version it already had; one stored before this field existed takes the recorded baseline.
    A new decision is bound to the version the revision was validated against. The owner sets this; a response cannot.
    """
    known = {item.id: item for item in (recorded.open_author_decisions if recorded else [])}
    for decision in artifact.open_author_decisions:
        prior = known.get(decision.id)
        if prior is None or decision.series_question_id != prior.series_question_id:
            decision.series_question_version = series_version
        elif rebases_book and _holds_at(decision, series_questions):
            decision.series_question_version = series_version
        else:
            decision.series_question_version = prior.series_question_version or recorded_version


def _index_elements(artifact: WorkingBookArchitecture) -> dict[str, dict]:
    """Identity and content of every element and typed edge.

    A choice block's own hash excludes its parts, which are indexed on their own, so a change to one
    option is attributed to that option. Each entry keeps the parsed element for reference reads.
    """
    index: dict[str, dict] = {}
    for collection, element in _labelled_elements(artifact):
        exclude = _NESTED_FIELDS if isinstance(element, ChoiceBlock) else None
        if isinstance(element, DecisionElement):
            exclude = {"series_question_version"}
        own = element.model_dump(mode="json", exclude=exclude)
        index[element.id] = {"collection": collection, "own": own, "hash": _digest(own),
                             "element": element, "edge": None}
    for edge in artifact.typed_edges:
        own = edge.model_dump(mode="json")
        index[edge.id] = {"collection": "typed_edges", "own": own, "hash": _digest(own),
                          "element": None, "edge": edge}
    return index


def _entry_refs(entry: dict) -> list[Ref]:
    element = entry["element"]
    if element is None:
        edge = entry["edge"]
        return [Ref(kind="book_element", id=edge.source), edge.target]
    refs = list(element.refs)
    if isinstance(element, AgentElement) and element.name_source is not None:
        refs.append(element.name_source)
    return refs


def _references_of(index: dict[str, dict], identifier: str) -> set[str]:
    """Book elements that this element references, explicitly and mechanically."""
    return {ref.id for ref in _entry_refs(index[identifier]) if ref.kind == "book_element"}


def _series_refs_of(index: dict[str, dict], identifier: str) -> set[str]:
    return {ref.id for ref in _entry_refs(index[identifier]) if ref.kind == "series_node"}


def _dependents_of(index: dict[str, dict], targets: set[str]) -> set[str]:
    """Elements that reference a target by an explicit reference or a typed edge. Nothing is inferred."""
    return {
        identifier for identifier in index
        if identifier not in targets and _references_of(index, identifier) & targets
    }


def _compare(base_index: dict, cand_index: dict, allowed: set[str] | None) -> tuple[dict, list[str], list[dict]]:
    base_ids, cand_ids = set(base_index), set(cand_index)
    both = base_ids & cand_ids
    changed = sorted(
        identifier for identifier in both
        if base_index[identifier]["hash"] != cand_index[identifier]["hash"]
        or base_index[identifier]["collection"] != cand_index[identifier]["collection"]
    )
    preserved = sorted(identifier for identifier in both if identifier not in set(changed))
    changes: dict[str, list[dict]] = {"added": [], "changed": [], "removed": []}
    unexpected: list[dict] = []

    for identifier in sorted(cand_ids - base_ids):
        refs = _references_of(cand_index, identifier)
        changes["added"].append({"id": identifier, "collection": cand_index[identifier]["collection"],
                                 "references": sorted(refs)})
        if allowed is not None and not (refs & allowed):
            unexpected.append({"id": identifier, "change": "added",
                               "reason": "adds an element that references no permitted element"})

    for identifier in sorted(base_ids - cand_ids):
        changes["removed"].append({"id": identifier, "collection": base_index[identifier]["collection"]})
        if allowed is not None and identifier not in allowed:
            unexpected.append({"id": identifier, "change": "removed", "reason": "not a permitted element"})

    for identifier in changed:
        before, after = base_index[identifier]["own"], cand_index[identifier]["own"]
        fields = sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))
        changes["changed"].append({
            "id": identifier,
            "collection": cand_index[identifier]["collection"],
            "classification": _classify_change(before, after),
            "fields_changed": fields,
            "before_text": before.get("text") if "text" in fields else None,
            "after_text": after.get("text") if "text" in fields else None,
        })
        if allowed is not None and identifier not in allowed:
            unexpected.append({"id": identifier, "change": "changed", "reason": "not a permitted element"})
    return changes, preserved, unexpected


def _classify_change(before: dict, after: dict) -> str:
    """What kind of change this is. A working decision is not a representation change, and neither is a rewording.

    interpretive: the statement's words or the agent's interpretation changed.
    withdrawal / working_status: the working epistemic status changed (rejected, or otherwise).
    representation_reclassified_from_legacy: a legacy label was restated in the explicit form.
    representation: only attribution or the reversal's form changed.
    mechanical: only structural references changed.
    """
    if before.get("text") != after.get("text") or before.get("interpretation") != after.get("interpretation"):
        return "interpretive"
    if before.get("provenance") is not None and after.get("provenance") is None:
        return "representation_reclassified_from_legacy"
    if before.get("epistemic_status") != after.get("epistemic_status"):
        return "withdrawal" if after.get("epistemic_status") == "rejected" else "working_status"
    if before.get("attribution") != after.get("attribution") or before.get("reversal") != after.get("reversal"):
        return "representation"
    return "mechanical"


def _enforce_revision_rules(base_index: dict, cand_index: dict) -> None:
    """Rules a revision cannot break whatever its scope: explicit form for changes, and fixed questions."""
    problems: list[str] = []
    for identifier, entry in cand_index.items():
        base_entry = base_index.get(identifier)
        if base_entry is not None and base_entry["hash"] == entry["hash"] and base_entry["collection"] == entry["collection"]:
            continue
        element = entry["element"]
        if element is not None and element.provenance is not None:
            problems.append(f"{identifier}: a new or changed element must use explicit attribution and epistemic_status")
    for identifier, entry in base_index.items():
        base_element = entry["element"]
        if base_element is None:
            continue
        is_decision = isinstance(base_element, DecisionElement)
        explicit_unresolved = base_element.provenance is None and base_element.epistemic_status == "unresolved"
        if not (is_decision or explicit_unresolved):
            continue
        cand_element = cand_index.get(identifier, {}).get("element")
        if cand_element is None:
            problems.append(f"{identifier}: an open question or author decision cannot be removed by a revision")
            continue
        if cand_element.provenance is None and cand_element.epistemic_status != "unresolved":
            problems.append(f"{identifier}: an unresolved question cannot be settled by a working revision")
        if is_decision and (
            cand_element.series_question_index != base_element.series_question_index
            or cand_element.series_question_sha256 != base_element.series_question_sha256
        ):
            problems.append(f"{identifier}: an author decision's Series binding is fixed")
    if problems:
        raise ValueError("; ".join(problems[:20]))


def _question_associations(base_index: dict, cand_index: dict, question_texts: dict[str, str]) -> dict:
    """Each question association the revision adds, removes or keeps, with the element that holds it.

    An association records that an element engages a question. This lists what the Book engages. It never states that
    the element answers, settles, develops or inherits from the question.
    """
    def held(index: dict) -> dict[tuple[str, str], Ref]:
        found: dict[tuple[str, str], Ref] = {}
        for identifier, entry in index.items():
            element = entry["element"]
            if element is None:
                continue
            for ref in element.refs:
                if ref.kind == "series_question":
                    found[(identifier, ref.id)] = ref
        return found

    def row(key: tuple[str, str], ref: Ref, index: dict) -> dict:
        entry = index[key[0]]
        decision_ids = {identifier for identifier, item in index.items() if isinstance(item["element"], DecisionElement)}
        view = project_element(entry["element"], collection=entry["collection"], decision_ids=decision_ids)
        return {
            "element_id": key[0], "collection": entry["collection"], "question_id": key[1],
            "recorded_index": ref.series_question_index, "recorded_sha256": ref.series_question_sha256,
            "version_request_sha256": ref.series_question_version, "question_text": question_texts.get(key[1]),
            "attribution": view["attribution"], "epistemic_status": view["epistemic_status"],
            "commitment_authority": view["commitment_authority"],
        }

    before, after = held(base_index), held(cand_index)
    return {
        "added": [row(key, after[key], cand_index) for key in sorted(set(after) - set(before))],
        "removed": [row(key, before[key], base_index) for key in sorted(set(before) - set(after))],
        "retained": [row(key, after[key], cand_index) for key in sorted(set(after) & set(before))],
        "authority": "association_only",
        "note": ("An association records that an element engages a question. It does not establish that the element "
                 "answers, settles, develops or inherits from the question, and it changes no element's authority."),
    }


def _build_review(
    *, baseline: WorkingBookArchitecture, candidate: WorkingBookArchitecture, base_index: dict,
    cand_index: dict, settings: dict, instruction: str, series_node_ids: set[str], request_sha256: str,
    withdrawal: dict | None = None, question_texts: dict[str, str] | None = None,
) -> dict:
    allowed = None if settings["mode"] == "holistic" else set(settings["allowed_ids"])
    changes, preserved, unexpected = _compare(base_index, cand_index, allowed)
    if allowed is not None:
        for field in _TOP_LEVEL:
            if getattr(baseline, field) != getattr(candidate, field):
                unexpected.append({"id": field, "change": "changed",
                                   "reason": "top-level fields change only in a holistic revision"})
    changed_ids = {entry["id"] for entry in changes["changed"]}
    added_ids = {entry["id"] for entry in changes["added"]}
    removed_ids = {entry["id"] for entry in changes["removed"]}
    affected = changed_ids | removed_ids

    consequence_candidates = []
    implications = []
    for identifier in preserved:
        via = sorted(_references_of(cand_index, identifier) & affected)
        if via:
            consequence_candidates.append({
                "id": identifier, "via": via, "classification": "mechanical_link", "basis": "explicit_book_reference",
                "reason": "unchanged element references an element this revision changed; inspect whether it still holds",
            })
    for identifier in sorted(changed_ids | added_ids):
        for target in sorted(_references_of(cand_index, identifier)):
            if target in set(preserved):
                implications.append({"from": identifier, "to": target, "relation": "reference",
                                     "classification": "mechanical_link", "basis": "explicit_book_reference"})

    touched = affected | added_ids | {entry["id"] for entry in consequence_candidates}
    series_map: dict[str, set[str]] = {}
    for identifier in touched:
        refs = _series_refs_of(cand_index, identifier) if identifier in cand_index else set()
        refs |= _series_refs_of(base_index, identifier) if identifier in base_index else set()
        for node in refs:
            series_map.setdefault(node, set()).add(identifier)
    series_consequences = [
        {"series_node_id": node, "cited_by": sorted(ids), "exists_in_series": node in series_node_ids,
         "basis": "explicit_series_reference", "series_state": "unchanged",
         "status": "inspection_recommended" if node in series_node_ids else "missing_in_series"}
        for node, ids in sorted(series_map.items())
    ]

    decision_ids = {identifier for identifier, entry in base_index.items()
                    if isinstance(entry["element"], DecisionElement)}
    decision_map: dict[str, set[str]] = {}
    for identifier in touched | removed_ids:
        refs = _references_of(cand_index, identifier) if identifier in cand_index else set()
        refs |= _references_of(base_index, identifier) if identifier in base_index else set()
        for decision in (refs | ({identifier} if identifier in decision_ids else set())) & decision_ids:
            decision_map.setdefault(decision, set()).add(identifier)
    author_decisions = [
        {"decision_id": decision, "touched_by": sorted(ids), "status": "remains_author_reserved"}
        for decision, ids in sorted(decision_map.items())
    ]

    base_views = {view["id"]: view for view in project_artifact(baseline)["elements"]}
    cand_views = {view["id"]: view for view in project_artifact(candidate)["elements"]}
    authority_changes = [
        {"id": identifier, "before": base_views[identifier]["commitment_authority"],
         "after": cand_views[identifier]["commitment_authority"]}
        for identifier in sorted(changed_ids | added_ids)
        if identifier in base_views and identifier in cand_views
        and base_views[identifier]["commitment_authority"] != cand_views[identifier]["commitment_authority"]
    ]

    edge_sources = {edge.source for edge in candidate.typed_edges} | {edge.target.id for edge in candidate.typed_edges}
    unresolved_effects = [
        {"id": entry["id"],
         "note": "interpretive change with no recorded typed dependency; the representation does not establish its consequences"}
        for entry in changes["changed"]
        if entry["classification"] == "interpretive"
        and not _references_of(cand_index, entry["id"]) and entry["id"] not in edge_sources
    ]
    deliverable_collections = {"function", "choice", "local_resolution"}
    advanced_ids = [
        identifier for identifier in sorted(added_ids | changed_ids)
        if (cand_index.get(identifier) or {}).get("collection") in deliverable_collections
    ]
    alternative_responsibilities_added = [
        identifier for identifier in sorted(added_ids)
        if isinstance(cand_index[identifier]["element"], AlternativeElement)
        and cand_index[identifier]["element"].responsibility == "alternative_responsibility"
    ]
    responsibility = {
        "delegated": {
            "book_number": candidate.book_number,
            "question": candidate.function.question,
            "pressure": candidate.function.pressure,
        },
        "deliverable": {
            "advanced": bool(advanced_ids),
            "advanced_ids": advanced_ids,
            "local_resolution_count": len(candidate.local_resolution),
        },
        "alternative_responsibilities_added": alternative_responsibilities_added,
        "alternative_responsibility_total": sum(
            1 for item in candidate.alternatives
            if item.responsibility == "alternative_responsibility"
        ),
        "note": (
            "The delegated Book deliverable is its function, choice and local resolution. "
            "An alternative responsibility is a direction discovered while doing that work; "
            "adding one is reported, and it is never by itself a reason to abandon the Book."
        ),
    }
    return {
        "authority": "working_revision_review_not_acceptance",
        "request_sha256": request_sha256,
        "book_number": candidate.book_number,
        "baseline": {
            "request_sha256": settings["baseline_request_sha256"],
            "content_sha256": settings["baseline_content_sha256"],
            "revision_number": settings["baseline_revision_number"],
        },
        "revision_number": settings["baseline_revision_number"] + 1,
        "mode": settings["mode"],
        "instruction": instruction,
        "permitted_ids": settings["allowed_ids"],
        "changes": changes,
        "preserved": {"ids": preserved, "count": len(preserved)},
        "unexpected_changes": unexpected,
        "dependency_implications": implications,
        "consequence_candidates": consequence_candidates,
        "series_consequences": series_consequences,
        "author_decisions": author_decisions,
        "question_associations": _question_associations(base_index, cand_index, question_texts or {}),
        "authority_changes": authority_changes,
        "unresolved_effects": unresolved_effects,
        "withdrawal": withdrawal,
        "responsibility": responsibility,
        "applicable": not unexpected,
        "applied": False,
        "note": ("Mechanical references are dependencies to inspect, not evidence of a narrative contradiction. "
                 "This is a working proposal. It changes no Series, accepted, or intention state."),
        "candidate": candidate.model_dump(mode="json"),
    }


def _revision_packet(
    artifact: WorkingBookArchitecture, index: dict, book_number: int, current: dict, series: dict,
    source: dict, targets: set[str], dependents: set[str], holistic: bool, instruction: str,
    requested: list[dict] | None = None,
) -> dict:
    in_scope = set(index) if holistic else targets | dependents
    views = {view["id"]: view for view in project_artifact(artifact)["elements"]}

    def scoped_record(identifier: str) -> dict:
        entry = index[identifier]
        full = entry["element"].model_dump(mode="json") if entry["element"] is not None else entry["own"]
        return {"id": identifier, "collection": entry["collection"], "content_sha256": entry["hash"], "record": full}

    manifest = [] if holistic else [
        {"id": identifier, "collection": index[identifier]["collection"],
         "content_sha256": index[identifier]["hash"],
         "attribution": views[identifier]["attribution"] if identifier in views else None,
         "epistemic_status": views[identifier]["epistemic_status"] if identifier in views else None}
        for identifier in sorted(index) if identifier not in in_scope
    ]
    nodes = {node["id"]: node for node in series["candidate"].get("nodes", [])}
    referenced = sorted({node for identifier in in_scope for node in _series_refs_of(index, identifier)})
    questions = series["candidate"].get("open_questions", [])
    identities = series["candidate"].get("open_question_ids")
    return {
        "schema": REVISION_KIND,
        "operation": "revise",
        "book_number": book_number,
        "baseline": {
            "request_sha256": current["request_sha256"],
            "content_sha256": current["content_sha256"],
            "revision_number": current.get("revision_number", 0),
        },
        "instruction": instruction,
        "mode": "holistic" if holistic else "targeted",
        "permitted_ids": None if holistic else sorted(in_scope),
        "scoped_elements": [scoped_record(identifier) for identifier in sorted(in_scope)],
        "unchanged_elements": manifest,
        "governing": {
            "function": {"question": artifact.function.question, "pressure": artifact.function.pressure},
            "book_source": _labelled_book_source(source["book_source"]),
            "story_vision": source["story_vision"],
            "creative_intentions": source["creative_intentions"],
            "assumptions": [item.model_dump(mode="json") for item in artifact.assumptions],
            "alternatives": [item.model_dump(mode="json") for item in artifact.alternatives],
        },
        **({"accepted_book_direction": source["accepted_book_direction"]}
           if "accepted_book_direction" in source else {}),
        "series_architecture": {
            "request_sha256": series["request_sha256"],
            "candidate_sha256": _digest(series["candidate"]),
            "referenced_nodes": [nodes[node] for node in referenced if node in nodes],
            "node_index": [{"id": node["id"], "category": node["category"], "title": node["title"]}
                           for node in series["candidate"].get("nodes", [])],
            "open_questions": [
                {"index": i, "text": text, "sha256": _text_digest(text),
                 **({"id": identities[i]} if identities and i < len(identities) else {})}
                for i, text in enumerate(questions)
            ],
        },
        "visible_source_ids": _visible_source_ids(source),
        **({"requested_question_associations": requested} if requested else {}),
    }


def _revision_attempt(base: Path, baseline_sha: str) -> int:
    """Each deliberate prepare against one baseline is a new attempt, so its request identity differs.

    Requests are content-addressed. Without an attempt number, re-preparing the same scope after a blocked
    review would return the blocked request and refuse a corrected candidate.
    """
    count = 0
    for request_file in (base / "requests").glob("*/request.json"):
        settings = json.loads(request_file.read_text(encoding="utf-8")).get("settings", {})
        if settings.get("baseline_request_sha256") == baseline_sha:
            count += 1
    return count + 1


def _check_expectation(store: CanvasStore, book_number: int, base: Path, current: dict,
                       expect: RevisionExpectation, holistic: bool) -> None:
    if current["request_sha256"] != expect.baseline_request_sha256:
        raise BeginnerConcurrencyError(
            f"the working Book {book_number} changed since you read it (it is now revision "
            f"{current.get('revision_number', 0)}); read it again before preparing a revision")
    pointer = _read(base / "latest_request.json")
    pending = pointer["request_sha256"] if pointer and pointer["request_sha256"] != current["request_sha256"] else None
    reviewed = bool(pending) and (base / "requests" / pending / "review.json").is_file()
    if pending and expect.pending_request_sha256 is None:
        raise BeginnerConcurrencyError(
            f"another request for Book {book_number} is still waiting "
            + ("for your review" if reviewed else "for the coding agent")
            + "; confirm that this request replaces it")
    if pending != expect.pending_request_sha256 or (pending and reviewed != expect.pending_reviewed):
        raise BeginnerConcurrencyError(
            f"the request waiting for Book {book_number} changed since you read it"
            + (" (your coding agent's review of it is now ready)" if reviewed and not expect.pending_reviewed else "")
            + "; read it again before replacing it")
    if expect.current_only and not holistic:
        settings = {"series_request_sha256": current["series_request_sha256"], "source_sha256": current["source_sha256"]}
        settings["accepted_series_history_sha256"] = current.get("accepted_series_history_sha256")
        settings["series_decision_id"] = current.get("series_decision_id")
        if (_series_changed(store, settings) or _source_changed(store, book_number, settings)
                or _accepted_series_history_changed(store, book_number, settings)):
            raise BeginnerConcurrencyError(
                f"Book {book_number} is out of date with the working Architecture or its source; only a "
                "whole-Book revision can bring it up to date, so only a whole-Book revision can be prepared")


def _prepare_revision(
    store: CanvasStore, book_number: int, instruction: str, targets: tuple[str, ...], holistic: bool,
    expect: RevisionExpectation | None = None, associations: tuple[dict, ...] = (),
    creative: tuple[str, ...] = (), predecessors: tuple[int, ...] = (),
    series_decision_id: str | None = None,
) -> dict:
    if not instruction.strip() and not associations:
        raise ValueError("a revision needs a non-empty instruction")
    if len(instruction) > 4000:
        raise ValueError("revision instruction must be under 4000 characters")
    if holistic and targets:
        raise ValueError("choose either --target elements or --holistic, not both")
    if not holistic and not targets and not associations:
        raise ValueError("name the elements to revise with --target, or use --holistic")
    with _FilesystemLock(store._path(".canvas.lock")):
        base = _book_root(store, book_number)
        current = _read(base / "current.json")
        if current is None:
            raise ValueError(f"Book {book_number} has no working architecture to revise; develop it first")
        effective_decision_id = series_decision_id or current.get("series_decision_id")
        if (series_decision_id is not None
                and series_decision_id != current.get("series_decision_id")
                and not holistic):
            raise ValueError("changing the Series planning choice requires a holistic Book revision")
        if expect is not None:
            _check_expectation(store, book_number, base, current, expect, holistic)
        artifact = WorkingBookArchitecture.model_validate_json(json.dumps(current["artifact"]))
        index = _index_elements(artifact)
        unknown = sorted(identifier for identifier in targets if identifier not in index)
        if unknown:
            raise ValueError(f"unknown target elements: {', '.join(unknown)}")
        requested = (_requested_associations(store, index, associations, book_positional_observations(store, book_number))
                     if associations else [])
        target_set = set(targets) | {row["element_id"] for row in requested}
        if not holistic and not target_set:
            raise ValueError("name the elements to revise with --target, or use --holistic")
        if requested:
            instruction = (instruction.strip() + "\n\n" if instruction.strip() else "") + _association_instruction(requested)
            if len(instruction) > 4000:
                raise ValueError("the revision instruction with the requested associations must be under 4000 characters")
        dependents = set() if holistic else _dependents_of(index, target_set)
        series = _candidate(store)
        if series is None or _current_candidate_freshness(store, series) != "ready":
            raise BeginnerConcurrencyError("the Series working architecture must be current before a Book revision")
        source = _author_source(store, book_number)
        packet = _revision_packet(artifact, index, book_number, current, series, source,
                                  target_set, dependents, holistic, instruction, requested)
        accepted_history = _accepted_series_history(
            store, book_number, effective_decision_id
        )
        if accepted_history is not None:
            packet["accepted_series_history"] = accepted_history
        # The inheritance the Book was developed from stays citable through a revision (2026-11-28 lineage increment).
        carried_packet, carried_settings = _carried_inheritance(store, current, creative, predecessors)
        packet.update(carried_packet)
        user = json.dumps(packet, ensure_ascii=False, sort_keys=True)
        settings = {
            "book_number": book_number,
            "operation": "revise",
            "baseline_request_sha256": current["request_sha256"],
            "baseline_content_sha256": current["content_sha256"],
            "baseline_revision_number": current.get("revision_number", 0),
            "series_request_sha256": series["request_sha256"],
            "source_sha256": _digest(source),
            "mode": "holistic" if holistic else "targeted",
            "targets": sorted(target_set),
            "dependents": sorted(dependents),
            "allowed_ids": None if holistic else sorted(target_set | dependents),
            "attempt": _revision_attempt(base, current["request_sha256"]),
            "freshness_format": 2,
            "revision_instruction": 2,
            **({"requested_question_associations": [
                {"element_id": row["element_id"], "question_id": row["question_id"]} for row in requested]}
               if requested else {}),
        }
        if accepted_history is not None:
            settings["accepted_series_history_sha256"] = accepted_history["snapshot_sha256"]
        if effective_decision_id is not None:
            settings["series_decision_id"] = effective_decision_id
        settings.update(carried_settings)
        request = build_host_agent_request(
            candidate_id=f"book-{book_number}-rev{settings['baseline_revision_number'] + 1}-"
                         + _digest({"user": user})[:16],
            role=ROLE, system=_BOOK_REVISION_SYSTEM, user=user, settings=settings,
            output_contract=model_output_contract(WorkingBookArchitecture),
        )
        write_host_agent_request(base / "requests" / request.request_sha256 / "request.json", request)
        _atomic_json_write(base / "latest_request.json", {"request_sha256": request.request_sha256})
    return book_project(store, book_number)


def _series_view(packet: dict) -> dict:
    """The Series facts a revision was built on, as reference checks need them: node ids and question texts."""
    series = packet["series_architecture"]
    view = {"nodes": series["node_index"], "open_questions": [item["text"] for item in series["open_questions"]]}
    identities = [item.get("id") for item in series["open_questions"]]
    if identities and all(identities):
        view["open_question_ids"] = identities
    return view


def _complete_revision(
    store: CanvasStore, book_number: int, base: Path, sha: str,
    request: HostAgentRequest, response: Any,
) -> dict:
    """Store a reviewed proposal. Never replaces current.json; only book_apply_review does that."""
    settings = request.settings
    current = _read(base / "current.json")
    if current is None or current["request_sha256"] != settings["baseline_request_sha256"]:
        write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
        raise BeginnerConcurrencyError(
            "the working Book changed after this revision was prepared; response retained as stale evidence"
        )
    if _series_changed(store, settings) or _source_changed(store, book_number, settings):
        write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
        raise BeginnerConcurrencyError(
            "the Series architecture or the Book's source changed after this request; "
            "response retained as stale evidence"
        )
    if _accepted_series_history_changed(store, book_number, settings):
        write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
        raise BeginnerConcurrencyError(
            "accepted Series history changed after this revision was prepared; response retained as stale evidence"
        )
    changed = _prior_changed(store, settings)
    if changed:
        write_host_agent_response(base / "requests" / sha / "stale_response.json", response)
        raise BeginnerConcurrencyError(
            f"predecessor Book {changed[0]} changed after this request; response retained as stale evidence"
        )
    packet = json.loads(request.user)
    candidate = WorkingBookArchitecture.model_validate_json(response.text)
    if candidate.book_number != book_number:
        raise ValueError("the artifact's book_number does not match the request")
    baseline = WorkingBookArchitecture.model_validate_json(json.dumps(current["artifact"]))
    series_view = _series_view(packet)
    proposal_refs, creative_refs, prior_refs = _carried_refs(packet)
    _check_references(
        candidate, series_view, set(packet["visible_source_ids"]), baseline=baseline,
        proposal_refs=proposal_refs, creative_refs=creative_refs, prior_refs=prior_refs,
    )
    _check_semantics(candidate)
    _stamp_question_references(
        candidate, baseline, series_view.get("open_questions") or [], series_view.get("open_question_ids") or [],
        settings["series_request_sha256"],
    )
    partial = settings["mode"] != "holistic" and (
        current["series_request_sha256"] != settings["series_request_sha256"]
        or current["source_sha256"] != settings["source_sha256"]
        or current.get("accepted_series_history_sha256") != settings.get("accepted_series_history_sha256"))
    # What each decision was bound to before this revision: its own version, or for one stored before versions
    # were recorded, the Book's baseline. Recorded in the review so a re-validation never erases the earlier binding.
    bound_before = {item.id: item.series_question_version or current["series_request_sha256"]
                    for item in baseline.open_author_decisions}
    _stamp_decision_versions(
        candidate, baseline, current["series_request_sha256"], settings["series_request_sha256"],
        rebases_book=not partial, series_questions=series_view.get("open_questions", []),
    )
    versions = dict(architecture_versions(store))
    earlier = {item.id: item for item in baseline.open_author_decisions}

    def question_at(sha: str | None, index: int) -> str | None:
        ids = ((versions.get(sha) or {}).get("open_question_ids") or []) if sha is not None else []
        return ids[index] if index < len(ids) else None

    decision_versions = [
        {"decision_id": item.id, "from_request_sha256": bound_before.get(item.id),
         "to_request_sha256": item.series_question_version,
         "question_id_before": (question_at(bound_before.get(item.id), earlier[item.id].series_question_index)
                                 if item.id in earlier else None),
         "question_id_after": question_at(item.series_question_version, item.series_question_index)}
        for item in candidate.open_author_decisions
        if bound_before.get(item.id) != item.series_question_version
    ]
    base_index = _index_elements(baseline)
    cand_index = _index_elements(candidate)
    _enforce_revision_rules(base_index, cand_index)
    series_node_ids = {node["id"] for node in series_view["nodes"]}
    question_texts = dict(zip(series_view.get("open_question_ids") or [], series_view["open_questions"]))
    review = _build_review(
        baseline=baseline, candidate=candidate, base_index=base_index, cand_index=cand_index,
        settings=settings, instruction=packet["instruction"], series_node_ids=series_node_ids,
        request_sha256=sha, question_texts=question_texts,
    )
    review["decision_versions"] = decision_versions
    requested_rows = settings.get("requested_question_associations") or []
    if requested_rows:
        # Whether this response established each association the author asked for. Not established is reported, and it
        # does not change what else the revision proposes: Apply stays the author's explicit choice.
        wording = {(row["element_id"], row["question_id"]): row.get("question_text")
                   for row in packet.get("requested_question_associations") or []}
        review["requested_question_associations"] = [
            {**item, "question_text": wording.get((item["element_id"], item["question_id"])),
             "established": _records_association(cand_index, item["element_id"], item["question_id"])}
            for item in requested_rows
        ]
        asked = {(item["element_id"], item["question_id"]) for item in requested_rows}
        review["unrequested_question_associations"] = [
            {"element_id": row["element_id"], "question_id": row["question_id"]}
            for row in review["question_associations"]["added"]
            if (row["element_id"], row["question_id"]) not in asked
        ]
    # Each association's standing now, read against the Series version this revision was checked on. Without identities in
    # that version, no identity can be read as present, so the standing says so rather than calling the question removed.
    for block in ("added", "retained"):
        for row in review["question_associations"][block]:
            row["standing"] = (
                _question_standing(
                    index=row["recorded_index"], digest=row["recorded_sha256"],
                    version_sha=row["version_request_sha256"], recorded_id=row["question_id"],
                    versions=versions, current=series_view,
                )
                if series_view.get("open_question_ids") else {"state": "identity_not_established"}
            )
    write_host_agent_response(base / "requests" / sha / "response.json", response)
    _atomic_json_write(base / "requests" / sha / "review.json", review)
    return book_project(store, book_number)


def _set_epistemic_status(node: Any, identifier: str, status: str) -> bool:
    """Set the explicit status on the one element with this id, wherever it sits in the record."""
    if isinstance(node, dict):
        if node.get("id") == identifier and "epistemic_status" in node:
            node["epistemic_status"] = status
            return True
        return any(_set_epistemic_status(value, identifier, status) for value in node.values())
    if isinstance(node, list):
        return any(_set_epistemic_status(value, identifier, status) for value in node)
    return False


def book_withdraw(store: CanvasStore, book_number: int, element_id: str, rationale: str) -> dict:
    """Propose a working withdrawal. It is a reviewed revision: nothing changes until it is applied."""
    _check_number(book_number)
    if not rationale.strip() or len(rationale) > 2000:
        raise ValueError("a withdrawal needs a rationale under 2000 characters")
    with _FilesystemLock(store._path(".canvas.lock")):
        base = _book_root(store, book_number)
        current = _read(base / "current.json")
        if current is None:
            raise ValueError(f"Book {book_number} has no working architecture to withdraw from")
        artifact = WorkingBookArchitecture.model_validate_json(json.dumps(current["artifact"]))
        index = _index_elements(artifact)
        if element_id not in index:
            raise ValueError(f"unknown element {element_id!r}")
        entry = index[element_id]
        element = entry["element"]
        if element is None:
            raise ValueError("typed edges are withdrawn with the elements they connect, not on their own")
        if isinstance(element, FunctionBlock):
            raise ValueError("the Book's function cannot be withdrawn; revise it instead")
        if isinstance(element, DecisionElement) or element.epistemic_status in ("unresolved", "rejected"):
            raise ValueError("author decisions, open questions and rejected items cannot be withdrawn by a working operation")
        if element.provenance is not None:
            raise ValueError("re-label this legacy element with a revision before withdrawing it")
        cand_json = json.loads(json.dumps(current["artifact"]))
        _set_epistemic_status(cand_json, element_id, "rejected")
        candidate = WorkingBookArchitecture.model_validate_json(json.dumps(cand_json))
        _check_semantics(candidate)
        cand_index = _index_elements(candidate)
        _enforce_revision_rules(index, cand_index)
        series_decision_id = current.get("series_decision_id")
        accepted_history = _accepted_series_history(
            store, book_number, series_decision_id
        )
        settings = {
            "book_number": book_number,
            "operation": "withdraw",
            "baseline_request_sha256": current["request_sha256"],
            "baseline_content_sha256": current["content_sha256"],
            "baseline_revision_number": current.get("revision_number", 0),
            "series_request_sha256": current["series_request_sha256"],
            "source_sha256": current["source_sha256"],
            "mode": "targeted",
            "targets": [element_id],
            "dependents": sorted(_dependents_of(index, {element_id})),
            "allowed_ids": [element_id],
            "attempt": _revision_attempt(base, current["request_sha256"]),
            "freshness_format": 2,
            "revision_instruction": 2,
        }
        if accepted_history is not None:
            settings["accepted_series_history_sha256"] = accepted_history["snapshot_sha256"]
        if series_decision_id is not None:
            settings["series_decision_id"] = series_decision_id
        user = json.dumps({
            "schema": REVISION_KIND, "operation": "withdraw", "book_number": book_number,
            "element": entry["element"].model_dump(mode="json"), "rationale": rationale,
            "baseline": {"request_sha256": current["request_sha256"], "content_sha256": current["content_sha256"]},
            **({"accepted_series_history": accepted_history} if accepted_history is not None else {}),
        }, ensure_ascii=False, sort_keys=True)
        request = build_host_agent_request(
            candidate_id=f"book-{book_number}-withdraw-" + _digest({"user": user})[:16],
            role=ROLE, system=_BOOK_REVISION_SYSTEM, user=user, settings=settings,
            output_contract=model_output_contract(WorkingBookArchitecture),
        )
        request_dir = base / "requests" / request.request_sha256
        write_host_agent_request(request_dir / "request.json", request)
        _atomic_json_write(base / "latest_request.json", {"request_sha256": request.request_sha256})
        review = _build_review(
            baseline=artifact, candidate=candidate, base_index=index, cand_index=cand_index,
            settings=settings, instruction=f"withdraw {element_id}: {rationale}",
            series_node_ids={node["id"] for node in (_candidate(store) or {}).get("candidate", {}).get("nodes", [])},
            request_sha256=request.request_sha256,
            withdrawal={"element_id": element_id, "rationale": rationale},
        )
        _atomic_json_write(request_dir / "review.json", review)
    return book_project(store, book_number)


def book_apply_review(store: CanvasStore, book_number: int, request_sha256: str) -> dict:
    """Apply one completed, applicable review. Repeated application is an explicit no-op."""
    _check_number(book_number)
    if not isinstance(request_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", request_sha256):
        raise ValueError("valid request_sha256 is required")
    with _FilesystemLock(store._path(".canvas.lock")):
        base = _book_root(store, book_number)
        pointer = _read(base / "latest_request.json")
        review = _read(base / "requests" / request_sha256 / "review.json")
        current = _read(base / "current.json")
        if review is None:
            raise ValueError("this request has no completed review")
        if pointer is None or pointer["request_sha256"] != request_sha256:
            raise BeginnerConcurrencyError("a newer Book request superseded this review")
        if current is not None and current["request_sha256"] == request_sha256:
            return {"result": "already_applied", **book_project(store, book_number)}
        if current is None or current["request_sha256"] != review["baseline"]["request_sha256"]:
            raise BeginnerConcurrencyError("the working Book changed after this review was prepared; review again")
        request = load_host_agent_request(base / "requests" / request_sha256 / "request.json")
        settings = request.settings
        packet = json.loads(request.user)
        if _series_changed(store, settings) or _source_changed(store, book_number, settings):
            raise BeginnerConcurrencyError(
                "working context changed: the Series architecture or the Book's source changed; review again"
            )
        if _accepted_series_history_changed(store, book_number, settings):
            raise BeginnerConcurrencyError(
                "working context changed: accepted Series history changed; review again"
            )
        changed_predecessors = _prior_changed(store, settings)
        if changed_predecessors:
            raise BeginnerConcurrencyError(
                f"working context changed: predecessor Book {changed_predecessors[0]} changed after this review was "
                "prepared; review again"
            )
        if not review["applicable"]:
            problems = "; ".join(f"{item['id']} ({item['change']}: {item['reason']})"
                                 for item in review["unexpected_changes"][:10])
            raise ValueError(f"unexpected changes block application: {problems}")
        artifact_json = review["candidate"]
        artifact = WorkingBookArchitecture.model_validate_json(json.dumps(artifact_json))
        series = _candidate(store)
        series_nodes = {node["id"]: _digest(node) for node in (series or {}).get("candidate", {}).get("nodes", [])}
        # Only a whole-Book revision was free to bring every element up to date. A partial revision of a
        # Book that was already out of date when it was prepared changes its elements, and the Book stays
        # recorded against the sources it was written against: those, and every concept fingerprint it
        # already kept, are carried forward. A concept it newly refers to is recorded as it is now.
        partial_on_stale = review["mode"] != "holistic" and (
            current.get("series_request_sha256") != settings["series_request_sha256"]
            or current.get("source_sha256") != settings["source_sha256"]
            or current.get("accepted_series_history_sha256") != settings.get("accepted_series_history_sha256"))
        recorded_series = current["series_request_sha256"] if partial_on_stale else settings["series_request_sha256"]
        recorded_source = current["source_sha256"] if partial_on_stale else settings["source_sha256"]
        kept = (current.get("series_nodes") or {}) if partial_on_stale else {}
        # Concepts the Book already cited keep what was recorded for them, including nothing: only a concept
        # the revision newly cites is recorded as it is now.
        cited_before = _series_refs(WorkingBookArchitecture.model_validate_json(json.dumps(current["artifact"]))) \
            if partial_on_stale else set()
        currentness = "kept_baseline" if partial_on_stale else "current"
        lineage = current.get("lineage") or [{
            "revision": 0, "request_sha256": current["request_sha256"],
            "content_sha256": current["content_sha256"], "operation": "develop",
        }]
        baseline_artifact = WorkingBookArchitecture.model_validate_json(json.dumps(current["artifact"]))
        lineage = [*lineage, {
            "revision": review["revision_number"], "request_sha256": request_sha256,
            "content_sha256": _digest(artifact_json), "operation": "revise",
            "baseline_request_sha256": review["baseline"]["request_sha256"],
            "currentness": currentness,
            # Each carried reference the baseline cited: continued, released (not classified as accidental or deliberate) or introduced.
            "carried_lineage": _carried_lineage(baseline_artifact, artifact),
        }]
        # The inheritance the record was developed from is carried forward; the revision's own settings take precedence.
        carried = {key: current[key] for key in _CARRIED_RECORD_KEYS if key in current}
        carried.update({key: settings[key] for key in _CARRIED_RECORD_KEYS if key in settings})
        if partial_on_stale or packet.get("operation") == "withdraw":
            source_items = current.get("source_items", [])
            accepted_direction = current.get("accepted_book_direction")
        else:
            author_source = packet.get("author_source") or {}
            source_items = author_source.get("book_source", current.get("source_items", []))
            accepted_direction = (
                packet.get("accepted_book_direction")
                or author_source.get("accepted_book_direction")
                or current.get("accepted_book_direction")
            )
        changed_ids = [entry["id"] for entry in review["changes"]["changed"]]
        _atomic_json_write(base / "current.json", {
            "book_number": book_number,
            "request_sha256": request_sha256,
            "series_request_sha256": recorded_series,
            "source_sha256": recorded_source,
            "series_nodes": {node: kept[node] if node in cited_before else series_nodes[node]
                             for node in sorted(_series_refs(artifact))
                             if (node in kept if node in cited_before else node in series_nodes)},
            "content_sha256": _digest(artifact_json),
            "authority": "working_noncanonical",
            "artifact": artifact_json,
            "source_items": source_items,
            **({"accepted_book_direction": accepted_direction} if accepted_direction is not None else {}),
            **({
                "accepted_series_history": current["accepted_series_history"],
                "accepted_series_history_sha256": current["accepted_series_history_sha256"],
            } if partial_on_stale and "accepted_series_history" in current else {}),
            **({
                "accepted_series_history": packet["accepted_series_history"],
                "accepted_series_history_sha256": settings["accepted_series_history_sha256"],
            } if not partial_on_stale and "accepted_series_history" in packet else {}),
            **carried,
            "revision_number": review["revision_number"],
            "lineage": lineage,
            "applied_review": {
                "mode": review["mode"],
                "decision_versions": review.get("decision_versions", []),
                "added": [entry["id"] for entry in review["changes"]["added"]],
                "changed": changed_ids,
                "removed": [entry["id"] for entry in review["changes"]["removed"]],
                "preserved_count": review["preserved"]["count"],
                "representation_only": [entry["id"] for entry in review["changes"]["changed"]
                                        if entry["classification"].startswith("representation")],
                "consequence_candidates": [entry["id"] for entry in review["consequence_candidates"]],
                "author_decisions": [entry["decision_id"] for entry in review["author_decisions"]],
                "question_associations": review.get("question_associations"),
                "requested_question_associations": review.get("requested_question_associations"),
                "withdrawal": review.get("withdrawal"),
                "currentness": currentness,
            },
        })
    return {"result": "applied", "currentness": currentness, **book_project(store, book_number)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auteur working Book architecture (noncanonical)")
    parser.add_argument("--project", required=True, help="Local Auteur project root")
    parser.add_argument("--canvas", required=True, help="Canvas id")
    actions = parser.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser("book-prepare", help="Develop a Book, or prepare a revision with --instruction")
    prepare.add_argument("--book", type=int, required=True)
    prepare.add_argument("--instruction", default=None, help="Revision instruction. Omit to develop.")
    prepare.add_argument("--target", action="append", default=[], help="Element id to revise (repeatable)")
    prepare.add_argument("--holistic", action="store_true", help="Permit changes to any element")
    complete = actions.add_parser("book-complete-file", help="Validate and store the host agent's Book JSON")
    complete.add_argument("--book", type=int, required=True)
    complete.add_argument("--candidate", required=True, help="Path to Book architecture JSON")
    withdraw = actions.add_parser("book-withdraw", help="Propose withdrawing one working element (a reviewed revision)")
    withdraw.add_argument("--book", type=int, required=True)
    withdraw.add_argument("--element", required=True)
    withdraw.add_argument("--rationale", required=True)
    apply_review = actions.add_parser("book-apply-review", help="Apply one completed, applicable review")
    apply_review.add_argument("--book", type=int, required=True)
    apply_review.add_argument("--request-sha256", required=True, help="Exact reviewed request SHA-256")
    resume = actions.add_parser("book-resume", help="Read-only re-entry for one Book")
    resume.add_argument("--book", type=int, required=True)
    show = actions.add_parser("book-show", help="Read-only: the pending request (with its packet) or review for one Book")
    show.add_argument("--book", type=int, required=True)
    args = parser.parse_args(argv)
    store = CanvasStore(Path(args.project), args.canvas)
    try:
        if args.action == "book-prepare":
            result = book_prepare(
                store, args.book, instruction=args.instruction, targets=tuple(args.target), holistic=args.holistic,
            )
        elif args.action == "book-complete-file":
            pending = book_project(store, args.book)
            if pending["status"] != "awaiting_host_agent" or not pending["request"]:
                raise ValueError("no pending Book architecture request to complete")
            request = HostAgentRequest(**pending["request"])
            text = Path(args.candidate).read_text(encoding="utf-8")
            response = build_host_agent_response(request, text)
            result = book_complete(store, args.book, response.model_dump())
        elif args.action == "book-withdraw":
            result = book_withdraw(store, args.book, args.element, args.rationale)
        elif args.action == "book-apply-review":
            result = book_apply_review(store, args.book, args.request_sha256)
        elif args.action == "book-show":
            result = book_project(store, args.book)
        else:
            result = book_resume(store, args.book)
    except (ValueError, BeginnerConcurrencyError) as exc:
        print(json.dumps({"result": "rejected", "error": str(exc)}, indent=2, ensure_ascii=True))
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


# Version 1 of the develop instruction. Stored requests keep the text they were built with; it is not rebound.
_BOOK_SYSTEM_V1 = """You are developing ONE Book's working architecture for a long-form Series. Output exactly one JSON object, schema_version 1, and nothing else. This is a noncanonical proposal: never accept, never write prose or chapters, never create character identities, character commitments or relationship states.

Top level: schema_version, book_number, title, function, inherited, engines, agents, choice, local_resolution, series_consequences, later_possibilities, assumptions, alternatives, unresolved, open_author_decisions, typed_edges.
Every element: id (lowercase, starts with a letter), attribution, epistemic_status, text (the substance, as long as it needs to be, under 8000 characters), refs, and interpretation only where the element is source-derived.
- attribution: derived (cite the source in refs; put your own contribution in interpretation), agent_proposed (your own working inference), or unattributed (the source asserts it without naming a source; do not guess one). Never author_fixed, accepted, unlabelled, author-declared or author-supplied.
- epistemic_status: asserted (the working proposal states it), hypothetical (an alternative not taken), unresolved (a genuinely open question or missing information), conditional (depends on an assumption or author decision you cite in refs; never assert a claim that depends on an author decision), rejected.
- An assumption may state no reversal (reversal null) when none is known. That leaves the reversal unknown; it does not make the assumption unresolved.
- refs: {kind, id}. kind series_node (an id in series_architecture.candidate.nodes), book_element (an id you define in this object), source_item (an id listed in visible_source_ids). Every ref must resolve.
- refs of kind series_question: {kind, id} where id is the identity of an open question (the id of an entry in series_architecture.open_questions; a version without identities offers none). Use it only when this element itself engages that continuing question. It records an association, not an answer: it does not say the element settles, develops, inherits from or agrees with the question. Place it on an element's refs (not on open_author_decisions, a typed edge target or a name source). Give only kind and id: the owner records the question's position, wording and Series version.
- function: question, pressure, and at least one series_node ref.
- engines: condition, consequence, changed_state (required); choice, new_possibility (optional).
- agents: motives, institutions and constraints. Give a proper name only when a visible source item states it; then name_source must be a source_item or series_node ref. Never invent a name.
- choice: two to six options (each an element), chosen_option_id, costs_kept_visible (one or more elements), transformation (an element).
- local_resolution: items with closure true or false. series_consequences: items with kind changes, preserves or complicates. later_possibilities: items with kind enabled or closed.
- assumptions: agent_proposed assumptions MUST state a reversal condition. If you cannot state one, mark the assumption unresolved with reversal null.
- alternatives: title, status "hypothetical", rationale, attribution "agent_proposed", epistemic_status "hypothetical".
- unresolved: missing information and author-reserved decisions.
- open_author_decisions: series_question_index and series_question_sha256, copied exactly from series_architecture.open_questions. Use them only for a Series open question this Book must leave to the author.
- typed_edges: {id, source (a Book element id), target (a ref), dependency (sets_up, pays_off, depends_on, pressures, contradicts or transforms), function}.
Preserve the source's causal, motivational and prospective substance; do not compress it into labels. Do not fabricate attribution, reversal conditions or references to make the object valid. Cite what the source says and mark what it does not say."""

# Version 2 of the develop instruction (2026-11-28). It states the rules the owner enforces on a first-pass answer, the
# reference kinds the packet carries, and the honest status of a construction placeholder. Every new develop request
# recorded `develop_instruction: 2`. Keep this text for historical requests.
_BOOK_SYSTEM_V2 = """You are developing ONE Book's working architecture for a long-form Series. Output exactly one JSON object, schema_version 1, and nothing else. This is a noncanonical proposal: never accept, never write prose or chapters, never create character identities, character commitments or relationship states.

Top level: schema_version, book_number, title, function, inherited, engines, agents, choice, local_resolution, series_consequences, later_possibilities, assumptions, alternatives, unresolved, open_author_decisions, typed_edges.
Every element: id (lowercase, starts with a letter), attribution, epistemic_status, text (the substance, as long as it needs to be, under 8000 characters), refs, and interpretation only where the element is source-derived.
- attribution: derived (cite the source in refs; put your own contribution in interpretation), agent_proposed (your own working inference), or unattributed (the source asserts it without naming a source; do not guess one). Never author_fixed, accepted, unlabelled, author-declared or author-supplied.
- epistemic_status: asserted (the working proposal states it), hypothetical (an alternative not taken), unresolved (a genuinely open question or missing information), conditional (depends on an assumption or author decision you cite in refs; never assert a claim that depends on an author decision), rejected.
- Conditional: a conditional element cites the assumption or author decision it depends on in refs, as a book_element reference to an assumption or to an open_author_decisions item of this Book.
- An assumption may state no reversal (reversal null) when none is known. That leaves the reversal unknown; it does not make the assumption unresolved.
- Unresolved: every element listed under unresolved has epistemic_status unresolved.
- refs: {kind, id}. kind series_node (an id in series_architecture.candidate.nodes), book_element (an id you define in this object), source_item (an id listed in visible_source_ids), series_proposal (a trajectory id listed in series_proposals), creative_proposal (a ref listed in series_creative_proposals), prior_book_element (a ref listed in prior_books). Every ref must resolve; cite a kind only from the list the packet carries for it.
- refs of kind series_question: {kind, id} where id is the identity of an open question (the id of an entry in series_architecture.open_questions; a version without identities offers none). Use it only when this element itself engages that continuing question. It records an association, not an answer: it does not say the element settles, develops, inherits from or agrees with the question. Place it on an element's refs (not on open_author_decisions, a typed edge target or a name source). Give only kind and id: the owner records the question's position, wording and Series version.
- function: question, pressure, and at least one series_node ref.
- engines: condition, consequence, changed_state (required); choice, new_possibility (optional).
- agents: motives, institutions and constraints. Give a proper name only when a visible source item states it; then name_source must be a source_item or series_node ref. Never invent a name.
- choice: two to six options (each an element), chosen_option_id, costs_kept_visible (one or more elements), transformation (an element).
- local_resolution: items with closure true or false. series_consequences: items with kind changes, preserves or complicates. later_possibilities: items with kind enabled or closed.
- assumptions: agent_proposed assumptions MUST state a reversal condition. If you cannot state one, mark the assumption unresolved with reversal null.
- alternatives: title, status "hypothetical", rationale, attribution "agent_proposed", epistemic_status "hypothetical".
- unresolved: missing information and author-reserved decisions.
- open_author_decisions: attribution derived and epistemic_status unresolved; series_question_index and series_question_sha256 copied exactly from series_architecture.open_questions. Use them only for a Series open question this Book must leave to the author. A working Book does not settle an author decision.
- typed_edges: {id, source (a Book element id), target (a ref), dependency (sets_up, pays_off, depends_on, pressures, contradicts or transforms), function}; a typed edge target is a Book element or a Series node, never a series_question.
- A source_item whose source_authority is operator_placeholder is a construction placeholder, never author material. Cite it for what its text says, label your use of it as your own inference or derivation, and never describe its text as the author's words.
- A creative_proposal is a noncanonical working idea from a Series construction. When this element develops it, say in interpretation what this Book makes of it. Do not describe it as already in the Book, and do not describe it as author-adopted.
- A prior_book_element is an accepted noncanonical working record of an earlier Book, not realized prose. Build on it, and do not describe it as shown on the page.
Preserve the source's causal, motivational and prospective substance; do not compress it into labels. Do not fabricate attribution, reversal conditions or references to make the object valid. Cite what the source says and mark what it does not say."""


_BOOK_REVISION_SYSTEM_V1 = """You are revising ONE existing working Book architecture. Output exactly one JSON object with schema_version 1 and nothing else. It is the COMPLETE revised Book object, not a patch. This is a noncanonical working proposal: never accept, never write prose or chapters, never create character identities, character commitments or relationship states.

Scope. Change only the elements whose ids appear in permitted_ids. Copy every other element exactly as it appears in the baseline (the record you are given in full for scoped elements, and the unchanged_elements manifest for the rest). You may refer to unchanged elements by id in refs. Keep a stable id wherever the same narrative responsibility continues. Introduce a new id only for a genuinely new element, and make it reference a permitted element.

Form. Every element you change or add uses the explicit form: attribution (derived, with at least one ref to the source; agent_proposed; or unattributed when the source gives no attribution) and epistemic_status (asserted, hypothetical, unresolved, conditional or rejected). Put your own contribution to a source-derived statement in interpretation. Never write provenance, author_fixed, accepted, unlabelled, author-declared or author-supplied. An element that depends on an assumption or an author decision is conditional and cites it in refs. An assumption may state no reversal (reversal null) when none is known.

Fixed. Open questions and author decisions stay unresolved and keep their Series binding. A working revision does not settle an open question or an author decision. Never assert a claim that depends on an author decision. Do not invent names, character commitments or relationship states.

Question associations. An element may carry a series_question reference (kind series_question, id = a question identity from series_architecture.open_questions) when it engages that continuing question. Keep an association a fact of engagement: it never means the element answers, settles or inherits from the question. Keep each existing association unchanged unless the instruction changes that element's engagement. Give only kind and id; the owner records the position, wording and version. Do not add one for a question the element does not engage, and do not use a position number in prose as a reference.

Instruction. The instruction is a working revision requested by the operator. Treat it as a hypothetical working change to develop and test, not as canon or an author decision. When it changes a mechanism, state the changed condition as an assumption, and record the condition it replaces as its reversal where you know it. Reflect the consequences inside the permitted elements, and record each dependency you establish as a typed edge. Do not rewrite the Series architecture and do not choose an accepted ending.

Carried citations. The packet lists the series_proposal, creative_proposal and prior_book_element references this Book was developed from. Cite those kinds only from the lists the packet carries. Keep an existing citation on an element that still engages what it cites; a citation you remove is recorded as released, and you should say in the element's text why it no longer applies. Do not attach a proposal's citation to a new element merely because the two resemble each other.
"""


# Version 3 repairs the inherited-source and interpretation omissions observed in PR #660.
# These instructions do not extend deterministic authority or rebind stored requests.
_INHERITED_SOURCE_RULE = (
    "\n- Inherited claims marked derived require a visible source_item from the author's source. "
    "A series_node, series_proposal, creative_proposal, prior_book_element, book_element, or "
    "series_question alone is not author source. A source_item marked operator_placeholder "
    "is not author material even if its id is visible. For inherited material grounded only "
    "in these working sources, use agent_proposed and retain its references and uncertainty. "
    "Never cite an unrelated author source merely to satisfy the rule. This rule concerns "
    "inherited claims; an open_author_decisions item is derived from its exact question binding."
    "\n- Only a derived element may contain interpretation. Put your contribution to an "
    "agent_proposed or unattributed element in text; omit interpretation. A creative proposal's "
    "source.label (including author-fixed) does not adopt the proposal or establish an author fact."
)

_ACCEPTED_SERIES_HISTORY_RULE = (
    "\n- When accepted_series_history is present, its planning_intent and repeated_context are a read-only, "
    "source-bound view supplied by the Series owner. The selected context may inform this provisional Book "
    "proposal, but it is not author prose, a Book outcome, or a requirement to incorporate every entry. Keep "
    "the Book's interpretation and consequences provisional. Do not invent a Ref kind for accepted facts; "
    "when useful, name their exact artifact_id, revision, and fact_id in the element text, and label the Book "
    "inference agent_proposed. Preserve uncertainty and the planning intent's stated relevance."
)

_SERIES_PLANNING_CHOICE_RULE = (
    "\n- When accepted_series_history.series_planning_choice is present, it is one explicitly selected, "
    "noncanonical Series planning choice. It can inform this working Book proposal as a possibility the "
    "author chose to explore; do not describe it as accepted Book direction, Story Identity, or established "
    "story canon. Keep any consequences provisional and preserve every still-open Book decision."
)

_ACCEPTED_BOOK_DIRECTION_RULE = (
    "\n- When accepted_book_direction is present, it is the Series owner's verified accepted direction for this exact Book, "
    "not this Project's accepted Identity and not Book prose. The matching source_item is the one whose id equals the "
    "accepted_book_direction.source_item_id field in the packet; it contains the same exact direction and is the only "
    "source_item basis for its names and commitments. Preserve its title "
    "and central engine in this working proposal; develop consequences provisionally, retain unresolved choices, and cite "
    "the source item when an element depends on a direction detail. Do not write story_identity.yaml or accept any layer. "
    "If freshness is series_direction_revised, identify it as a historical source rather than implying it follows the current "
    "Series Direction."
)

_BOOK_SYSTEM = _BOOK_SYSTEM_V2.replace(
    "When this element develops it, say in interpretation what this Book makes of it.",
    "When this element develops it, explain in text what this Book makes of it; "
    "use interpretation only for a genuinely derived element.",
).replace(
    "label your use of it as your own inference or derivation",
    "label an inherited claim based only on it as agent_proposed",
) + _INHERITED_SOURCE_RULE + _ACCEPTED_SERIES_HISTORY_RULE + _SERIES_PLANNING_CHOICE_RULE

_BOOK_SYSTEM = _BOOK_SYSTEM + _ACCEPTED_BOOK_DIRECTION_RULE

_BOOK_REVISION_SYSTEM = _BOOK_REVISION_SYSTEM_V1 + _INHERITED_SOURCE_RULE + (
    "\nFor a changed conditional element, cite an assumption or open author decision as "
    "a book_element ref; keep every unresolved item unresolved. Open author decisions "
    "are derived and unresolved with their exact question binding, not series_question "
    "associations. A typed edge targets a Book element or Series node only. "
    "Unchanged historical elements retain their exact representation."
) + _ACCEPTED_SERIES_HISTORY_RULE + _SERIES_PLANNING_CHOICE_RULE

_BOOK_REVISION_SYSTEM = _BOOK_REVISION_SYSTEM + _ACCEPTED_BOOK_DIRECTION_RULE


if __name__ == "__main__":
    raise SystemExit(main())
