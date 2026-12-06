"""Noncanonical Story Realization proposals linked to established *working architecture*.

Story Realization is an author-facing workspace, not the canonical Realization layer.
No Scene/Identity/Structure/Bible data is created or accepted here.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from auteur.host_agent import (
    _atomic_json_write, HostAgentRequest, build_host_agent_request,
    build_host_agent_response, load_host_agent_request,
    validate_host_agent_response, write_host_agent_request, write_host_agent_response,
)
from .persistence import BeginnerConcurrencyError, _FilesystemLock
from .studio_store import CanvasStore
from .studio_architecture import (
    _candidate as architecture_current, _current_candidate_is_stale, _dependency_parts, _digest, _read,
    architecture_genre_pack_context,
    _recorded_scene_ids, _source,
)
from .studio_architecture_graph_intent import GraphAnchor, resolve_anchors
from .studio_realization_context import context_packet, select_context


class RealizationElement(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,79}$")
    kind: Literal["character", "location", "faction", "world_system",
                  "plot_arc", "event", "scene"]
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=2000)
    scope: str = Field(default="whole_story", max_length=100)
    architecture_refs: list[str] = Field(min_length=1, max_length=12)
    # Optional citation of supplied creative anchors (emotional targets, relationships, components).
    anchor_refs: list[str] = Field(default_factory=list, max_length=12)


class RealizationLink(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,79}$")
    source: str
    target: str
    function: str = Field(min_length=1, max_length=120)


class ArchitectureFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,79}$")
    architecture_node_id: str
    observation: str = Field(min_length=1, max_length=900)
    proposed_change: str = Field(min_length=1, max_length=900)


class RealizationCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal[1]
    summary: str = Field(min_length=1, max_length=3000)
    elements: list[RealizationElement] = Field(min_length=1, max_length=48)
    links: list[RealizationLink] = Field(default_factory=list, max_length=120)
    architecture_feedback: list[ArchitectureFeedback] = Field(default_factory=list, max_length=12)
    open_questions: list[str] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def coherent_candidate(self) -> "RealizationCandidate":
        ids = {element.id for element in self.elements}
        if len(ids) != len(self.elements) or len({link.id for link in self.links}) != len(self.links):
            raise ValueError("duplicate realization element or link id")
        if any(edge.source not in ids or edge.target not in ids or edge.source == edge.target
               for edge in self.links):
            raise ValueError("realization link references missing or identical elements")
        if len({item.id for item in self.architecture_feedback}) != len(self.architecture_feedback):
            raise ValueError("duplicate architecture feedback id")
        return self


class ContextualRealizationElement(RealizationElement):
    context_refs: list[str] = Field(default_factory=list, max_length=12)


class ContextualRealizationCandidate(BaseModel):
    """Version 2 is used only for explicitly contextual requests.

    Keep the v1 model and its serialized shape unchanged for historical results.
    """
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal[2]
    summary: str = Field(min_length=1, max_length=3000)
    elements: list[ContextualRealizationElement] = Field(min_length=1, max_length=48)
    links: list[RealizationLink] = Field(default_factory=list, max_length=120)
    architecture_feedback: list[ArchitectureFeedback] = Field(default_factory=list, max_length=12)
    open_questions: list[str] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def coherent_candidate(self) -> "ContextualRealizationCandidate":
        ids = {element.id for element in self.elements}
        if len(ids) != len(self.elements) or len({link.id for link in self.links}) != len(self.links):
            raise ValueError("duplicate realization element or link id")
        if any(edge.source not in ids or edge.target not in ids or edge.source == edge.target
               for edge in self.links):
            raise ValueError("realization link references missing or identical elements")
        if len({item.id for item in self.architecture_feedback}) != len(self.architecture_feedback):
            raise ValueError("duplicate architecture feedback id")
        if any(len(set(item.context_refs)) != len(item.context_refs) for item in self.elements):
            raise ValueError("duplicate supplementary realization reference")
        return self


_GENRE_PACK_REALIZATION_GUIDANCE = """If source.genre_pack_context is present, use its captured, advisory knowledge
to construct relevant concrete choices and experiences. It is not a new story
commitment or a live pack lookup. Respect the usage and preserve the author's
purpose, local experiential value, and meaningful costs; propose rather than
impose genre conventions."""


_SYSTEM = """You are Auteur's STORY REALIZATION agent. Create optional concrete
fictional elements ONLY when the author requests realization. Use the source-bound
Narrative Architecture as design guidance, not as a ready-made plot.
Working items may contain only the first 1,000 characters of longer prose.
Respect content_is_excerpt, content_characters and omitted_working_item_count;
source fingerprints show freshness, not content the agent has actually read.
When interpreting existing manuscript fragments, cite visible working item IDs,
separate observed text from proposed story mechanisms, and never invent facts
from missing text. All inferred character motives and outcomes stay provisional.
Return candidates for characters, locations, factions, world systems, plot arcs,
events or scenes, with explicit architecture_refs for EVERY concrete element.
Construct causally different alternatives if appropriate. When source.focus_ids
is nonempty, include at least one concrete element referencing EACH selected
architecture node; other relevant nodes may also be used. An empty focus_ids
means whole-story development. For each selected focus, make its causal or
thematic function visible in a concrete element description: show what it
causes, constrains, enables, or changes in characters' actions or conflicts.
Do not merely attach a focus ID to an unrelated element to satisfy validation.
creative_anchors, when present, are the author's selected architectural meanings:
an emotional target, a recorded relationship or one recorded component. Treat each
as design guidance for concrete possibilities and cite its ref in anchor_refs when
an element expresses it. Never claim an anchor's meaning is already a realized event,
an accepted story fact, or a reason to invent a particular plot. An anchor does not
replace architecture_refs: every concrete element still references existing
architecture node IDs.
If an abstract focus has multiple plausible realizations, offer them as
provisional alternatives or open questions, not accepted story facts.
Keep link function labels within 120 characters.
Do not assume a specific realization has already been accepted or exists in canon.
If concrete discoveries suggest changing the governing architecture, put them
in architecture_feedback as proposed changes, not silent accepted edits.
Do not revise the architecture proposal yourself. Preserve stable IDs in a revision.
Return ONLY JSON {schema_version:1,summary,elements,links,
architecture_feedback,open_questions}.
element:{id,kind,title,description,scope,architecture_refs,anchor_refs};
kind: character/location/faction/world_system/plot_arc/event/scene.
anchor_refs must use only the ref values supplied in creative_anchors.
link:{id,source,target,function}; endpoints must be realization element IDs.
architecture_feedback:{id,architecture_node_id,observation,proposed_change}.
All elements are working proposals. Never accept story Identity, Structure,
Realization, Expression or relationship state."""


_SYSTEM_CONTEXTUAL = _SYSTEM.replace("schema_version:1", "schema_version:2").replace(
    "architecture_refs,anchor_refs};", "architecture_refs,anchor_refs,context_refs};",
) + """

Supplementary creative context is in source.creative_context.sources. It contains
only selected, source-qualified noncanonical creative proposals or accepted
working Book elements. A Book record is not realized prose. Its attribution,
epistemic status, direct_refs and recorded identity describe its working basis;
they do not establish author adoption or transitive authority. Even a creative
proposal source.label of author-fixed does not adopt the proposal. Develop
concrete scenes, choices and possible state changes from these materials, retaining
conditions and unresolved author decisions. For each selected source, make its
creative significance visible in a concrete element; cite its exact qualified ref
in context_refs. Do not invent or cite unsupplied context refs. When the list is
empty, leave context_refs empty. The required architecture_refs and existing
anchor_refs rules still apply. Suggest architecture feedback rather than silently
changing the architecture. All results remain provisional working proposals."""


_SYSTEM_INQUIRY_CONTEXTUAL = _SYSTEM_CONTEXTUAL.replace(
    "only selected, source-qualified noncanonical creative proposals or accepted\nworking Book elements.",
    "selected, source-qualified noncanonical creative proposals, accepted\nworking Book elements, or completed inquiry alternatives.",
) + """

For an inquiry_alternative, develop the selected alternative as an optional
creative possibility, not as an answered author question or accepted fact.
Read intent_as_read and, when supplied, deliberation_as_read: preserve the
creative purpose and earlier wording, distinguish them from the narrower
alternative, and retain unresolved questions. The selected interpretation,
observations and analysis are attributed agent claims. Earlier discovery,
consequence and deliberation context are historical as read by that inquiry;
their references do not prove causal relationships or currentness. Explore
a concrete consequence, and use architecture_feedback to propose repairs or
transformations only when warranted. Do not canonize the selected answer."""


_COMPARATIVE_REALIZATION_GUIDANCE = """

The author explicitly selected multiple sibling whole-architecture alternatives.
Develop a small scene prototype for EACH selected alternative, not one scene
that quietly assumes all the alternatives coexist. Keep the author-specified
common premise, world conditions and relevant commitments fixed; distinguish
hypothetical branch-specific events from those shared commitments. Show a
particular action, response, changed possibility or experience in each scene
description (up to 2,000 characters), not just a promise that the engine works.
Use the exact selected inquiry context ref on each respective scene; a scene
must cite exactly one of those alternatives, with other supplied context refs
where useful. Identify the branch in its title or description. Other elements
may be genuinely shared. Do not join incompatible branches into a single causal
sequence or imply that any has happened. Reference actual architecture nodes
whose purpose or mechanism the scene examines, even if the alternative proposes
changing that mechanism; never invent references to a hypothetical architecture.
In summary, compare what the concrete construction makes possible, what it
costs, whether an intended experience survives, and which uncertainty matters
for further development. When useful, hold fictional events fixed and vary
reader access or presentation; do not add an event merely to make a contrast.
Retain an alternative separately when its valuable conditions are incompatible.
A finite completed experience is a valid result. Use architecture_feedback for
specific proposed changes exposed by the prototypes, not automatic revision.
These are optional working scene sketches, not canonical Expression, finished
prose or measured reader responses. Keep the existing contextual JSON contract.
"""


_CREATIVE_GOAL_GUIDANCE = """

The explicit creative_goal is the author's present artistic inquiry or aim,
not an accepted story fact, supplementary source reference or revision order.
Honor its exact wording alongside the selected architectural focuses and any
pinned context. If revising, distinguish the retained creative purpose from the
specific revision_instruction; identify rather than silently resolve a tension
between them. Choose the smallest useful creative construction for that aim.
When relevant, distinguish a changed fictional event from a different rendering
or reader access to the same event, and develop the causal, emotional, thematic,
epistemic, relational or aesthetic consequences that actually matter. Do not
force all dimensions or alternatives, invent prerequisites, or claim observed
reader effects. Keep the existing authority, source and output rules."""


def _resolve_creative_goal(value: str | None, previous: str | None) -> str | None:
    """Omission retains a revision's aim; empty text explicitly releases it."""
    if value is None:
        return previous
    if not isinstance(value, str) or len(value) > 4000 or (value and not value.strip()):
        raise ValueError("creative goal must be nonblank text of at most 4000 characters, or empty to clear")
    return value or None


def _root(store: CanvasStore) -> Path:
    return store.directory / "realization"


def _current(store: CanvasStore) -> dict | None:
    return _read(_root(store) / "current.json")


def _anchor_ref(anchor: dict) -> str:
    ref = f"{anchor['kind']}:{anchor['id']}"
    if anchor.get("field"):
        ref += "@" + anchor["field"]
        if anchor.get("index") is not None:
            ref += f"#{anchor['index']}"
    if anchor.get("reference"):
        record = anchor["reference"]
        ref += f"@{record['field']}:{record['target_kind']}:{record['target_id']}"
    return ref


def _anchor_views(candidate: dict, anchors: list[dict]) -> list[dict]:
    """Validated typed anchors resolved to current source locations, each with a citable ref."""
    typed = [GraphAnchor.model_validate(anchor) for anchor in anchors]
    return [{**resolved, "ref": _anchor_ref(resolved)} for resolved in resolve_anchors(candidate, typed)]


def _source_snapshot(
    store: CanvasStore, focus_ids: list[str], previous: dict | None,
    *, source_format: int = 2, anchors: list[dict] | None = None,
    creative_context: dict | None = None,
) -> dict:
    architecture = architecture_current(store)
    if not architecture:
        raise ValueError("develop Narrative Architecture before generating Story Realization")
    nodes = architecture["candidate"]["nodes"]
    known_ids = {node["id"] for node in nodes}
    if len(focus_ids) > 12 or any(not isinstance(ref, str) for ref in focus_ids):
        raise ValueError("realization focus must contain architecture identifiers")
    if len(set(focus_ids)) != len(focus_ids) or any(ref not in known_ids for ref in focus_ids):
        raise ValueError("realization focus must contain distinct existing architecture IDs")
    working = _source(store, source_format=source_format)
    visible_items = working["working_items"][:12]
    result = {
        "architecture_request_sha256": architecture["request_sha256"],
        "architecture": architecture["candidate"],
        "focus_ids": focus_ids,
        "working_vision": working["vision"],
        "working_items": visible_items,
        "previous_realization": previous,
    }
    # The applied Architecture request is the source of the craft knowledge,
    # not a live registry lookup. This preserves the baseline even after a
    # derived guidance change. Historical no-pack packets retain their shape.
    genre_context = architecture_genre_pack_context(store, architecture["request_sha256"])
    if genre_context is not None:
        result["genre_pack_context"] = genre_context
    if anchors:
        result["creative_anchors"] = anchors
    if creative_context is not None:
        result["creative_context"] = creative_context
    if source_format == 2:
        dropped_items = working["working_items"][12:]
        omitted = working["omitted_working_item_count"] + len(dropped_items)
        result["working_source_format"] = 2
        result["omitted_working_item_count"] = omitted
        if omitted:
            result["omitted_working_items_sha256"] = _digest({
                "dropped_visible_items": dropped_items,
                "already_omitted": working.get("omitted_working_items_sha256"),
            })
    return result


def _dependencies(
    store: CanvasStore, focus_ids: list[str], previous: dict | None, anchors: list[dict] | None,
    source_scene_ids: list[str] | None = None,
) -> dict[str, str]:
    """Freshness format 3: the Architecture baseline, request scope and governing sources only.

    Copying a proposal into the working canvas or writing scene prose is downstream
    development of this candidate and never makes it stale.
    """
    architecture = architecture_current(store)
    if not architecture:
        raise ValueError("develop Narrative Architecture before generating Story Realization")
    components, _ = _dependency_parts(store, source_scene_ids)
    return {"architecture": architecture["request_sha256"],
            "scope": _digest({"focus_ids": focus_ids, "previous": previous, "anchors": anchors}),
            **components}


def _dependencies_changed(
    store: CanvasStore, settings: dict, source: dict, previous: dict | None,
) -> list[str]:
    """Names of the recorded dependencies that changed; empty when the candidate is fresh."""
    recorded = settings["dependency_components"]
    try:
        now = _dependencies(store, source["focus_ids"], previous, source.get("creative_anchors"),
                            _recorded_scene_ids(recorded))
    except ValueError:
        return ["architecture"]
    if "creative_context" in source:
        old_context = source["creative_context"]
        try:
            fresh_context = context_packet(
                store, old_context["creative_refs"], old_context["book_element_refs"],
                old_context.get("inquiry_refs"),
            )
            now["creative_context"] = _digest(fresh_context)
        except (OSError, ValueError, KeyError, TypeError):
            # A missing or damaged selected source cannot silently rebind a result.
            now.pop("creative_context", None)
    return [name for name, digest in recorded.items() if now.get(name) != digest]


def _source_format(original: dict) -> int:
    """Honor the source projection used when a prior agent request was staged."""
    return 2 if original.get("working_source_format") == 2 else 1


def _diff(old: dict, new: dict) -> dict:
    result = {}
    for field in ("elements", "links", "architecture_feedback"):
        before = {x["id"]: x for x in old.get(field, [])}
        after = {x["id"]: x for x in new.get(field, [])}
        result[field] = {
            "added": sorted(after.keys() - before.keys()),
            "removed": sorted(before.keys() - after.keys()),
            "changed": sorted(k for k in before.keys() & after.keys() if before[k] != after[k]),
        }
    result["summary_changed"] = old["summary"] != new["summary"]
    return result


def realization_proposal_source(store: CanvasStore, request_sha256: str) -> dict | None:
    """The exact, immutable Story Realization response a working copy came from; None when unavailable.

    Read-only: copied items resolve their proposed relationships here by origin identity, never by title.
    """
    if not re.fullmatch(r"[a-f0-9]{64}", request_sha256 or ""):
        raise ValueError("valid realization request SHA is required")
    store.load()
    response = _read(_root(store) / "requests" / request_sha256 / "response.json")
    if not response:
        return None
    try:
        body = json.loads(response["text"])
        contextual = isinstance(body, dict) and body.get("schema_version") == 2
        model = ContextualRealizationCandidate if contextual else RealizationCandidate
        candidate = model.model_validate_json(response["text"])
        origin = {"request_sha256": request_sha256}
        context = _recorded_context(store, origin) if contextual else None
        try:
            goal = _recorded_goal(store, origin)
        except FileNotFoundError:
            if contextual:
                raise
            # Historical v1 origins were readable from their response alone.
            # No missing request can establish a creative goal.
            goal = None
        if contextual and context is None:
            return None
    except (OSError, KeyError, TypeError, ValueError):
        return None  # a damaged source is reported as unavailable, never guessed at
    return {
        "request_sha256": request_sha256,
        "authority": "noncanonical_working_proposal",
        "elements": [
            {"id": item.id, "kind": item.kind, "title": item.title,
             **({"context_refs": item.context_refs} if isinstance(item, ContextualRealizationElement) else {})}
            for item in candidate.elements
        ],
        "links": [link.model_dump(mode="json") for link in candidate.links],
        **({"creative_context": context} if context is not None else {}),
        **({"creative_goal": goal} if goal is not None else {}),
    }


def _recorded_goal(store: CanvasStore, current: dict) -> str | None:
    sha = current["request_sha256"]
    request = load_host_agent_request(_root(store) / "requests" / sha / "request.json")
    if request.role != "studio_realization" or request.request_sha256 != sha:
        raise ValueError("creative goal request identity does not match its recorded origin")
    return _resolve_creative_goal(json.loads(request.user).get("creative_goal"), None)


def _recorded_context(store: CanvasStore, current: dict) -> dict | None:
    request = load_host_agent_request(_root(store) / "requests" / current["request_sha256"] / "request.json")
    return json.loads(request.user)["source"].get("creative_context")


def _built_on_architecture(store: CanvasStore, current: dict | None) -> str | None:
    if not current:
        return None
    request = load_host_agent_request(_root(store) / "requests" / current["request_sha256"] / "request.json")
    return json.loads(request.user)["source"]["architecture_request_sha256"]


REALIZATION_GUIDE = "docs/agents/studio-architecture-bridge.md"


def realization_handoff(store: CanvasStore, *, status: str, request: HostAgentRequest | None) -> dict:
    """The owner's own realization bridge commands and the message the author can give a coding agent.

    It names commands and runs nothing. A first realization becomes the current proposal when submitted; a revision is
    stored as a review that the author applies in Studio. Applying never accepts prose.
    """
    base = (
        f'python -m auteur.beginner.studio_realization --project "{store.project_root}" --canvas {store.canvas_id}'
    )
    handoff: dict[str, str] = {
        "show": f"{base} show",
        "guide": REALIZATION_GUIDE,
    }
    if status == "awaiting_host_agent":
        handoff["check"] = f"{base} check-file --candidate <realization.json>"
        handoff["complete"] = f"{base} complete-file --candidate <realization.json>"
        revision = bool(request and request.settings.get("operation") == "revise")
        outcome = (
            "A revision is stored as a review; the author applies it in Studio, and applying changes only the "
            "working proposal."
            if revision else
            "A first realization becomes the current proposal when submitted."
        )
        handoff["message"] = (
            f'Please fulfil the pending Story Realization request for the Auteur canvas "{store.canvas_id}".\n'
            f"1. Read the request: {handoff['show']}\n"
            f"2. Write the complete realization candidate as ONE JSON object, following the request's instructions "
            f"and {REALIZATION_GUIDE}.\n"

            f"3. Check it, and fix every reported error: {handoff['check']}\n"
            f"4. Submit only when the check exits 0: {handoff['complete']}\n"
            f"{outcome} Every realization is a noncanonical proposal and never accepts prose. "
            "Stop after submitting; do not apply or accept it yourself."

        )
    elif status == "review_ready":
        handoff["message"] = (
            f'A realization revision for the Auteur canvas "{store.canvas_id}" is ready for the author to review. '
            f"Read it with: {handoff['show']}\n"
            "The author applies it in Studio; the coding agent does not apply it. Applying never accepts prose."
        )
    return handoff


def project_realization(store: CanvasStore) -> dict:
    store.load()
    pointer = _read(_root(store) / "latest_request.json")
    current = _current(store)
    request = None
    if pointer:
        sha = pointer.get("request_sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha):
            raise ValueError("invalid realization request identity")
        request = load_host_agent_request(_root(store) / "requests" / sha / "request.json")
    pending = bool(request and (not current or current["request_sha256"] != request.request_sha256))
    review = _read(_root(store) / "requests" / request.request_sha256 / "review.json") if pending else None
    stale, changed = False, []
    if current and not pending:
        source_request = load_host_agent_request(
            _root(store) / "requests" / current["request_sha256"] / "request.json"
        )
        original = json.loads(source_request.user)["source"]
        if source_request.settings.get("freshness_format") == 3:
            changed = _dependencies_changed(
                store, source_request.settings, original, original["previous_realization"],
            )
            stale = bool(changed)
        else:
            try:
                latest = _source_snapshot(
                    store, original["focus_ids"], original["previous_realization"],
                    source_format=_source_format(original),
                    anchors=original.get("creative_anchors"),
                )
                stale = _digest(latest) != current["source_sha256"]
            except ValueError:
                stale = True
    context = _recorded_context(store, current) if current else None
    goal = _recorded_goal(store, current) if current else None
    status = ("review_ready" if review else "awaiting_host_agent" if pending
              else "stale" if stale else "ready" if current else "not_started")
    return {
        "status": status,
        "request": request.model_dump() if pending and not review else None,
        "handoff": realization_handoff(store, status=status, request=request if pending else None),
        # Format 3 only: which recorded dependency made the candidate stale.
        "changed_sources": changed,
        "candidate": current["candidate"] if current else None,
        "candidate_request_sha256": current["request_sha256"] if current else None,
        # The exact Architecture response the current candidate was built on, for adoption provenance.
        "candidate_architecture_request_sha256": _built_on_architecture(store, current),
        **({"candidate_creative_context": context} if context is not None else {}),
        **({"candidate_creative_goal": goal} if goal is not None else {}),
        "review": review,
    }


def prepare_realization(
    store: CanvasStore, focus_ids: list[str] | None = None, instruction: str = "",
    anchors: list[dict] | None = None,
    *, creative_refs: list[str] | None = None, book_element_refs: list[str] | None = None,
    inquiry_refs: list[str] | None = None,
    creative_goal: str | None = None,
) -> dict:
    if not isinstance(instruction, str) or len(instruction) > 4000:
        raise ValueError("realization instruction must be text under 4000 characters")
    if not isinstance(focus_ids or [], list):
        raise ValueError("focus_ids must be a list of architecture identifiers")
    if anchors is not None and (not isinstance(anchors, list) or not 1 <= len(anchors) <= 3):
        raise ValueError("creative anchors must contain one to three typed anchors")
    with _FilesystemLock(store._path(".canvas.lock")):
        architecture = architecture_current(store)
        if _current_candidate_is_stale(store, architecture):
            raise ValueError("narrative architecture is stale; develop or revise it before realization")
        current = _current(store)
        if instruction.strip() and not current:
            raise ValueError("no existing realization candidate to revise")
        previous = current["candidate"] if instruction.strip() and current else None
        goal = _resolve_creative_goal(
            creative_goal, _recorded_goal(store, current) if previous is not None else None,
        )
        anchor_views = (
            _anchor_views(architecture["candidate"], anchors)
            if anchors and architecture else None
        )
        prior_context = _recorded_context(store, current) if previous is not None else None
        creative_context = select_context(store, prior_context, creative_refs, book_element_refs, inquiry_refs)
        context = _source_snapshot(
            store, focus_ids or [], previous, anchors=anchor_views, creative_context=creative_context,
        )
        dependencies = _dependencies(store, context["focus_ids"], previous, context.get("creative_anchors"))
        if creative_context is not None:
            dependencies["creative_context"] = _digest(creative_context)
        sha = _digest(context)
        user = json.dumps({
            "source": context, "revision_instruction": instruction,
            **({"creative_goal": goal} if goal is not None else {}),
        }, sort_keys=True, ensure_ascii=False)
        system = (_SYSTEM if creative_context is None else _SYSTEM_INQUIRY_CONTEXTUAL
                  if creative_context.get("inquiry_refs") else _SYSTEM_CONTEXTUAL)
        if goal is not None:
            system += _CREATIVE_GOAL_GUIDANCE
        if creative_context is not None and len(creative_context.get("inquiry_refs", [])) > 1:
            system += _COMPARATIVE_REALIZATION_GUIDANCE
        request = build_host_agent_request(
            candidate_id="realization-" + _digest({"source": sha, "user": user})[:24],
            role="studio_realization",
            system=system + ("\n" + _GENRE_PACK_REALIZATION_GUIDANCE if "genre_pack_context" in context else ""),
            user=user,
            settings={"canvas_id": store.canvas_id, "source_sha256": sha,
                      "freshness_format": 3,
                      "dependency_components": dependencies,
                      "operation": "revise" if instruction.strip() else "develop"},
        )
        path = _root(store)
        write_host_agent_request(path / "requests" / request.request_sha256 / "request.json", request)
        _atomic_json_write(path / "latest_request.json",
                           {"request_sha256": request.request_sha256})
    return project_realization(store)


def _reference_errors(
    proposal: RealizationCandidate | ContextualRealizationCandidate, source: dict
) -> list[dict[str, str]]:
    """Reference/coverage checks shared by submit and pre-submission check."""
    errors: list[dict[str, str]] = []
    valid = {node["id"] for node in source["architecture"]["nodes"]}
    if any(ref not in valid for item in proposal.elements for ref in item.architecture_refs):
        errors.append({
            "code": "ARCHITECTURE_REF_UNKNOWN",
            "message": "realization elements must link to existing architecture nodes",
        })
    covered = {ref for item in proposal.elements for ref in item.architecture_refs}
    if not set(source["focus_ids"]).issubset(covered):
        errors.append({
            "code": "FOCUS_NOT_COVERED",
            "message": "realization elements must cover each selected architecture focus",
        })
    anchor_keys = {anchor["ref"] for anchor in source.get("creative_anchors", [])}
    if any(ref not in anchor_keys for item in proposal.elements for ref in item.anchor_refs):
        errors.append({
            "code": "ANCHOR_REF_UNSUPPLIED",
            "message": "realization elements may only cite supplied creative anchors",
        })
    if any(x.architecture_node_id not in valid for x in proposal.architecture_feedback):
        errors.append({
            "code": "FEEDBACK_REF_UNKNOWN",
            "message": "architecture feedback must reference an existing architecture node",
        })
    if isinstance(proposal, ContextualRealizationCandidate):
        supplied = {row["ref"] for row in source["creative_context"]["sources"]}
        cited = {ref for item in proposal.elements for ref in item.context_refs}
        if not cited.issubset(supplied):
            errors.append({
                "code": "CONTEXT_REF_UNSUPPLIED",
                "message": "realization elements may only cite supplied supplementary context",
            })
        if not supplied.issubset(cited):
            errors.append({
                "code": "CONTEXT_NOT_COVERED",
                "message": "realization elements must cover each selected supplementary context source",
            })
        alternatives = {row["ref"] for row in source["creative_context"]["sources"]
                        if row["kind"] == "inquiry_alternative"}
        if len(alternatives) > 1:
            # A comparative request needs separately attributable concrete scenes.
            # This is a coverage/identity check, not a verdict on artistic merit.
            scene_coverage: set[str] = set()
            for item in proposal.elements:
                if item.kind != "scene":
                    continue
                branch = alternatives.intersection(item.context_refs)
                if len(branch) > 1:
                    errors.append({
                        "code": "COMPARATIVE_SCENE_CONFLICT",
                        "message": "a comparative scene must not conflate inquiry alternatives",
                    })
                scene_coverage.update(branch)
            if scene_coverage != alternatives:
                errors.append({
                    "code": "COMPARATIVE_SCENE_MISSING",
                    "message": "comparative realization requires a separate scene for each inquiry alternative",
                })
    return errors


def _assert_refs(
    proposal: RealizationCandidate | ContextualRealizationCandidate, source: dict
) -> None:
    errors = _reference_errors(proposal, source)
    if errors:
        raise ValueError(errors[0]["message"])


def _check_failure(
    code: str, message: str, request_sha256: str | None = None
) -> dict:
    return {
        "ok": False,
        "request_sha256": request_sha256,
        "errors": [{"code": code, "message": message}],
    }


class RealizationApplyConflict(BeginnerConcurrencyError):
    """A state conflict that prevents applying a stored realization review."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        errors: list[dict] | None = None,
        changed_sources: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.errors = errors or []
        self.changed_sources = changed_sources or []


class _SourceStateError(ValueError):
    """The realized source snapshot cannot be rebuilt from the current state."""


@dataclass(frozen=True)
class _CandidateEvaluation:
    proposal: RealizationCandidate | ContextualRealizationCandidate
    submitted: dict
    original_source: dict
    source: dict
    current: dict | None
    instruction: str
    previous: dict | None
    changed: list[str]
    reference_errors: list[dict[str, str]]


def _evaluate_response(
    store: CanvasStore, request: HostAgentRequest, response
) -> _CandidateEvaluation:
    """Shared candidate evaluation used by submit, bridge check and review check.

    It raises the model's own ``ValidationError`` for schema/reference shape, and
    ``_SourceStateError`` when the current source snapshot cannot be rebuilt.
    It never writes.
    """
    submitted = json.loads(request.user)
    original_source = submitted["source"]
    model = ContextualRealizationCandidate if "creative_context" in original_source else RealizationCandidate
    proposal = model.model_validate_json(response.text)
    current = _current(store)
    instruction = submitted.get("revision_instruction", "")
    previous = current["candidate"] if instruction.strip() and current else None
    try:
        source = _source_snapshot(
            store, original_source["focus_ids"], previous,
            source_format=_source_format(original_source),
            anchors=original_source.get("creative_anchors"),
            creative_context=original_source.get("creative_context"),
        )
    except (ValueError, KeyError, OSError) as exc:
        raise _SourceStateError(str(exc)) from exc
    changed = (_dependencies_changed(store, request.settings, original_source, previous)
               if request.settings.get("freshness_format") == 3
               else ["working_story"] if _digest(source) != request.settings["source_sha256"] else [])
    errors = _reference_errors(
        proposal, original_source if "creative_context" in original_source else source
    )
    return _CandidateEvaluation(
        proposal=proposal, submitted=submitted, original_source=original_source,
        source=source, current=current, instruction=instruction, previous=previous,
        changed=changed, reference_errors=errors,
    )


def check_realization_candidate(store: CanvasStore, candidate_text: str) -> dict:
    """Validate a candidate exactly as submit would, without writing anything."""
    pointer = _read(_root(store) / "latest_request.json")
    if not pointer:
        return _check_failure("NO_PENDING_REQUEST", "no Story Realization request exists")
    sha = pointer.get("request_sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha):
        return _check_failure("NO_PENDING_REQUEST", "invalid realization request identity")
    try:
        request = load_host_agent_request(_root(store) / "requests" / sha / "request.json")
    except (FileNotFoundError, ValueError):
        return _check_failure("NO_PENDING_REQUEST", "no Story Realization request exists")
    try:
        response = build_host_agent_response(request, candidate_text)
        response = validate_host_agent_response(request, response.model_dump())
    except ValueError as exc:
        return _check_failure("RESPONSE_INVALID", str(exc), sha)
    try:
        evaluation = _evaluate_response(store, request, response)
    except ValidationError as exc:
        return _check_failure("CANDIDATE_SCHEMA_INVALID", str(exc), sha)
    except _SourceStateError as exc:
        return _check_failure("SOURCE_UNAVAILABLE", str(exc), sha)
    if evaluation.changed:
        return {
            "ok": False,
            "request_sha256": sha,
            "errors": [{
                "code": "SOURCE_STALE",
                "message": "a source this realization depends on changed (" + ", ".join(evaluation.changed) + ")",
            }],
            "changed_sources": evaluation.changed,
        }
    if evaluation.reference_errors:
        return {"ok": False, "request_sha256": sha, "errors": evaluation.reference_errors}
    return {"ok": True, "request_sha256": sha, "errors": []}


def complete_realization(store: CanvasStore, payload: dict) -> dict:
    with _FilesystemLock(store._path(".canvas.lock")):
        pointer = _read(_root(store) / "latest_request.json")
        if not pointer:
            raise ValueError("no Story Realization request exists")
        sha = pointer["request_sha256"]
        base = _root(store) / "requests" / sha
        request = load_host_agent_request(base / "request.json")
        response = validate_host_agent_response(request, payload)
        previous_response = _read(base / "response.json")
        if previous_response:
            if previous_response != response.model_dump():
                raise BeginnerConcurrencyError("realization request already completed differently")
            return project_realization(store)
        try:
            evaluation = _evaluate_response(store, request, response)
        except _SourceStateError as exc:
            raise ValueError(str(exc)) from exc
        if evaluation.changed:
            write_host_agent_response(base / "stale_response.json", response)
            raise BeginnerConcurrencyError(
                "Story Vision or architecture changed; stale realization retained"
                if evaluation.changed == ["working_story"] else
                "a source this realization depends on changed ("
                + ", ".join(evaluation.changed) + "); stale realization retained"
            )
        _assert_refs(
            evaluation.proposal,
            evaluation.original_source if "creative_context" in evaluation.original_source
            else evaluation.source,
        )
        write_host_agent_response(base / "response.json", response)
        candidate = evaluation.proposal.model_dump(mode="json")
        if evaluation.instruction.strip():
            _atomic_json_write(base / "review.json", {
                "request_sha256": sha, "prior_request_sha256": evaluation.current["request_sha256"],
                "source_sha256": request.settings["source_sha256"],
                "candidate": candidate, "changes": _diff(evaluation.current["candidate"], candidate),
                **({"creative_context": evaluation.original_source["creative_context"]}
                   if "creative_context" in evaluation.original_source else {}),
                **({"creative_goal": evaluation.submitted.get("creative_goal")}
                   if "creative_goal" in evaluation.submitted
                   or _recorded_goal(store, evaluation.current) is not None else {}),
            })
        else:
            _atomic_json_write(_root(store) / "current.json", {
                "request_sha256": sha, "source_sha256": request.settings["source_sha256"],
                "candidate": candidate,
            })
    return project_realization(store)


_CHECK_ADVISORY = (
    "The check established only that the stored revision still satisfies the same "
    "checks against the current working state at {checked_at}. Applying re-validates "
    "authoritatively and can still refuse."
)
_CHECK_REFUSAL_ADVISORY = (
    "The check refused the stored revision ({status}) at {checked_at}; it established "
    "no application guarantee. Applying re-validates authoritatively and can still refuse."
)
_CHECK_UNASSESSED = [
    "Concurrent working-state changes after this check are not covered; apply re-reads "
    "the stored review and re-checks under its own lock.",
    "Apply also rereads the exact stored review bytes; a passing check is not proof "
    "that application will succeed.",
]


def _application_state_token(
    current: dict | None, review: dict | None, checked_source_sha256: str | None = None
) -> str:
    payload = {
        "current_request_sha256": current.get("request_sha256") if current else None,
        "current_source_sha256": current.get("source_sha256") if current else None,
        "checked_source_sha256": checked_source_sha256,
        "review_source_sha256": review.get("source_sha256") if review else None,
    }
    if current and isinstance(current.get("candidate"), dict):
        payload["current_candidate_sha256"] = _digest(current["candidate"])
    if review and isinstance(review.get("candidate"), dict):
        payload["review_candidate_sha256"] = _digest(review["candidate"])
    return _digest(payload)


def _application_result(
    request_sha256: str, current: dict | None, review: dict | None
) -> dict:
    checked_at = datetime.now(timezone.utc).isoformat()
    return {
        "ok": False,
        "request_sha256": request_sha256,
        "status": "",
        "checked_at": checked_at,
        "errors": [],
        "advisory": _CHECK_ADVISORY.format(checked_at=checked_at),
        "unassessed": list(_CHECK_UNASSESSED),
        "state": {
            "current_request_sha256": current.get("request_sha256") if current else None,
            "current_source_sha256": current.get("source_sha256") if current else None,
            "current_candidate_sha256": (
                _digest(current["candidate"])
                if current and isinstance(current.get("candidate"), dict) else None
            ),
            "checked_source_sha256": None,
            "review_prior_request_sha256": review.get("prior_request_sha256") if review else None,
            "review_source_sha256": review.get("source_sha256") if review else None,
            "state_token": _application_state_token(current, review),
        },
    }


def _refuse(
    result: dict,
    status: str,
    code: str,
    message: str,
    hint: str,
    *,
    changed_sources: list[str] | None = None,
) -> dict:
    result["status"] = status
    result["advisory"] = _CHECK_REFUSAL_ADVISORY.format(
        status=status, checked_at=result["checked_at"]
    )
    result["errors"] = [{"code": code, "message": message, "hint": hint}]
    if changed_sources:
        result["changed_sources"] = changed_sources
    return result


def check_realization_application(store: CanvasStore, request_sha256: str) -> dict:
    """Advisory check of a stored review against the current working state.

    It reuses the conditions ``apply_realization_review`` enforces, never writes,
    and is not an application authority. ``apply_realization_review`` remains the
    gate and re-reads the stored bytes under its lock.
    """
    if not isinstance(request_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", request_sha256):
        raise ValueError("valid realization request SHA is required")
    store.load()
    pointer = _read(_root(store) / "latest_request.json")
    current = _current(store)
    result = _application_result(request_sha256, current, None)
    if not pointer or pointer.get("request_sha256") != request_sha256:
        return _refuse(
            result, "superseded", "SUPERSEDED",
            "a newer realization request superseded this review",
            "Refresh or reload the working canvas to see the current review.",
        )

    review = _read(_root(store) / "requests" / request_sha256 / "review.json")
    result = _application_result(request_sha256, current, review)
    if not review:
        if current and current.get("request_sha256") == request_sha256:
            result["ok"] = True
            result["status"] = "already_applied"
            return result
        return _refuse(
            result, "no_review", "NO_REVIEW",
            "no completed realization revision to apply",
            "Submit the first realization through the coding agent before applying.",
        )

    if not current or current.get("request_sha256") != review.get("prior_request_sha256"):
        return _refuse(
            result, "baseline_changed", "BASELINE_CHANGED",
            "realization baseline changed; review again",
            "Prepare the revision again against the current working realization.",
        )

    request = load_host_agent_request(_root(store) / "requests" / request_sha256 / "request.json")
    source = json.loads(request.user)["source"]
    live_source_sha256 = None
    try:
        live_source = _source_snapshot(
            store, source["focus_ids"], current["candidate"],
            source_format=_source_format(source),
            anchors=source.get("creative_anchors"),
            creative_context=source.get("creative_context"),
        )
        live_source_sha256 = _digest(live_source)
        result["state"]["checked_source_sha256"] = live_source_sha256
        result["state"]["state_token"] = _application_state_token(
            current, review, live_source_sha256
        )
    except (ValueError, KeyError, OSError):
        pass
    try:
        if request.settings.get("freshness_format") == 3:
            changed = _dependencies_changed(store, request.settings, source, current["candidate"])
        else:
            latest = _source_snapshot(
                store, source["focus_ids"], current["candidate"],
                source_format=_source_format(source),
                anchors=source.get("creative_anchors"),
            )
            changed = ["working_story"] if _digest(latest) != request.settings["source_sha256"] else []
    except (ValueError, KeyError, OSError):
        changed = ["source_unavailable"]
    if changed:
        return _refuse(
            result, "source_stale", "SOURCE_STALE",
            "architecture or working source changed; review again",
            "Prepare a new revision or ask the coding agent to redo the request.",
            changed_sources=changed,
        )

    model = ContextualRealizationCandidate if "creative_context" in source else RealizationCandidate
    try:
        proposal = model.model_validate(review["candidate"])
    except (ValidationError, ValueError, TypeError) as exc:
        return _refuse(
            result, "candidate_invalid", "CANDIDATE_INVALID",
            "the stored proposal violates the contract: " + str(exc),
            "Give these errors to the coding agent and resubmit the revision.",
        )
    errors = _reference_errors(proposal, source)
    if errors:
        refused = _refuse(
            result, "candidate_invalid", "CANDIDATE_INVALID",
            "the stored proposal violates the contract",
            "Give these errors to the coding agent and resubmit the revision.",
        )
        refused["errors"].extend(errors)
        return refused
    result["ok"] = True
    result["status"] = "ready"
    return result


def _apply_conflict(
    code: str,
    message: str,
    hint: str,
    *,
    errors: list[dict] | None = None,
    changed_sources: list[str] | None = None,
) -> RealizationApplyConflict:
    entry = {"code": code, "message": message, "hint": hint}
    return RealizationApplyConflict(
        code, message, errors=errors or [entry], changed_sources=changed_sources
    )


def apply_realization_review(store: CanvasStore, request_sha256: str) -> dict:
    if not isinstance(request_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", request_sha256):
        raise ValueError("valid realization request SHA is required")
    with _FilesystemLock(store._path(".canvas.lock")):
        pointer = _read(_root(store) / "latest_request.json")
        if not pointer or pointer["request_sha256"] != request_sha256:
            raise _apply_conflict(
                "REALIZATION_SUPERSEDED",
                "a newer realization request superseded this review",
                "Refresh or reload the working canvas to see the current review.",
            )
        review = _read(_root(store) / "requests" / request_sha256 / "review.json")
        if not review:
            current = _current(store)
            if current and current["request_sha256"] == request_sha256:
                return project_realization(store)
            raise _apply_conflict(
                "REALIZATION_NO_REVIEW",
                "no completed realization revision to apply",
                "Submit the first realization through the coding agent before applying.",
            )
        current = _current(store)
        if not current or current["request_sha256"] != review["prior_request_sha256"]:
            raise _apply_conflict(
                "REALIZATION_BASELINE_CHANGED",
                "realization baseline changed; review again",
                "Prepare the revision again against the current working realization.",
            )
        request = load_host_agent_request(_root(store) / "requests" / request_sha256 / "request.json")
        source = json.loads(request.user)["source"]
        try:
            changed = (_dependencies_changed(store, request.settings, source, current["candidate"])
                       if request.settings.get("freshness_format") == 3
                       else ["working_story"] if _digest(_source_snapshot(
                           store, source["focus_ids"], current["candidate"],
                           source_format=_source_format(source),
                           anchors=source.get("creative_anchors"),
                       )) != request.settings["source_sha256"] else [])
        except (ValueError, KeyError, OSError):
            changed = ["source_unavailable"]
        if changed:
            raise _apply_conflict(
                "REALIZATION_SOURCE_STALE",
                "architecture or working source changed; review again",
                "Prepare a new revision or ask the coding agent to redo the request.",
                changed_sources=changed,
            )
        try:
            response = build_host_agent_response(request, json.dumps(review["candidate"]))
            evaluation = _evaluate_response(store, request, response)
        except ValidationError as exc:
            raise _apply_conflict(
                "REALIZATION_CANDIDATE_INVALID",
                "the stored proposal violates the contract: " + str(exc),
                "Give these errors to the coding agent and resubmit the revision.",
            ) from exc
        except _SourceStateError as exc:
            raise _apply_conflict(
                "REALIZATION_SOURCE_STALE",
                "architecture or working source changed; review again",
                "Prepare a new revision or ask the coding agent to redo the request.",
                changed_sources=["source_unavailable"],
            ) from exc
        except ValueError as exc:
            raise _apply_conflict(
                "REALIZATION_CANDIDATE_INVALID",
                "the stored proposal violates the contract: " + str(exc),
                "Give these errors to the coding agent and resubmit the revision.",
            ) from exc
        if evaluation.reference_errors:
            raise _apply_conflict(
                "REALIZATION_CANDIDATE_INVALID",
                "the stored proposal violates the contract",
                "Give these errors to the coding agent and resubmit the revision.",
                errors=[{
                    "code": "REALIZATION_CANDIDATE_INVALID",
                    "message": "the stored proposal violates the contract",
                    "hint": "Give these errors to the coding agent and resubmit the revision.",
                }, *evaluation.reference_errors],
            )
        _atomic_json_write(_root(store) / "current.json", {
            "request_sha256": request_sha256, "source_sha256": review["source_sha256"],
            "candidate": review["candidate"],
        })
    return project_realization(store)


def _parse_anchor_arg(text: str) -> dict:
    kind, separator, rest = text.partition(":")
    if not separator or not rest:
        raise ValueError("anchor must be kind:id, kind:id@field or kind:id@ref:field:target_kind:target_id")
    if "@" not in rest:
        return {"kind": kind, "id": rest}
    identifier, _, spec = rest.partition("@")
    if spec.startswith("ref:"):
        _, field, target_kind, target_id = spec.split(":", 3)
        return {"kind": kind, "id": identifier,
                "reference": {"field": field, "target_kind": target_kind, "target_id": target_id}}
    return {"kind": kind, "id": identifier, "field": spec}


def main(argv: list[str] | None = None) -> int:
    """A local coding agent supplies candidate JSON; this CLI never calls a provider."""
    parser = argparse.ArgumentParser(description="Auteur Story Realization host-agent bridge")
    parser.add_argument("--project", required=True)
    parser.add_argument("--canvas", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show")
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--focus", action="append", default=[])
    prepare.add_argument("--anchor", action="append", default=[],
                         help="Typed creative anchor, e.g. emotion_target:dread or link:id")
    creative_selection = prepare.add_mutually_exclusive_group()
    creative_selection.add_argument("--creative-ref", dest="creative_refs", action="append",
                                    help="Selected creative proposal set digest#id")
    creative_selection.add_argument("--clear-creative-refs", dest="creative_refs", action="store_const", const=[])
    book_selection = prepare.add_mutually_exclusive_group()
    book_selection.add_argument("--book-element-ref", dest="book_element_refs", action="append",
                                help="Selected working element book-N#id")
    book_selection.add_argument("--clear-book-element-refs", dest="book_element_refs", action="store_const", const=[])
    inquiry_selection = prepare.add_mutually_exclusive_group()
    inquiry_selection.add_argument("--inquiry-ref", dest="inquiry_refs", action="append",
                                   help="Completed inquiry digest#hypothesis-id; repeat for up to three sibling whole-architecture alternatives")
    inquiry_selection.add_argument("--clear-inquiry-refs", dest="inquiry_refs", action="store_const", const=[])
    prepare.add_argument("--instruction", default="")
    prepare.add_argument("--creative-goal", default=None,
                         help="Artistic aim for development or revision; empty text clears a retained aim")
    finish = commands.add_parser("complete-file")
    finish.add_argument("--candidate", required=True)
    check = commands.add_parser("check-file")
    check.add_argument("--candidate", required=True)
    args = parser.parse_args(argv)
    store = CanvasStore(Path(args.project), args.canvas)
    if args.command == "prepare":
        anchors = [_parse_anchor_arg(item) for item in args.anchor] if args.anchor else None
        result = prepare_realization(
            store, args.focus, args.instruction, anchors,
            creative_refs=args.creative_refs, book_element_refs=args.book_element_refs,
            inquiry_refs=args.inquiry_refs, creative_goal=args.creative_goal,
        )
    elif args.command == "check-file":
        result = check_realization_candidate(
            store, Path(args.candidate).read_text(encoding="utf-8")
        )
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0 if result["ok"] else 1
    elif args.command == "complete-file":
        pending = project_realization(store)
        if pending["status"] != "awaiting_host_agent" or not pending["request"]:
            raise ValueError("no pending realization request to complete")
        request = HostAgentRequest(**pending["request"])
        reply = build_host_agent_response(
            request, Path(args.candidate).read_text(encoding="utf-8")
        )
        result = complete_realization(store, reply.model_dump())
    else:
        result = project_realization(store)
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
