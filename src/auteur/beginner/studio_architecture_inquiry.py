"""Source-checked, noncanonical architecture inquiries via the existing host-agent protocol.

Unlike a holistic revision, an inquiry never produces ArchitectureCandidate or writes
architecture/current.json or architecture/latest_request.json.

Creative deliberation continuity: each inquiry packet carries the author's most recent completed
exchanges for the SAME baseline candidate (noncanonical working context), so follow-up references such as
"the second alternative" can be resolved from the request itself. Exchanges never cross a changed baseline.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from .studio_architecture_graph_intent import (
    GraphIntent, GraphAnchor, resolve_graph_intent, resolve_intent_views,
)

_SYSTEM = """You are the active Auteur narrative-architecture inquiry agent.
Reason about the author's exact question using the existing working architecture,
recorded relationships, explicitly labeled hypotheses and accepted constraints.
Return ONLY a JSON object with schema_version=1, analysis (your interpretation),
recorded_observations (0-8 objects, each with exactly the keys "kind", "id" and "claim": kind is one of node, link,
genre_interaction, emotion_target, complex_emotion, genre_contract, phase or question; id is the recorded identifier
you cite; claim is your attributed statement about it),
hypotheses (0-5 objects, each with the keys "title", "description" and, for explore, "divergence_axis") and
uncertainties (0-8 strings).
Length limits are enforced strictly and an answer that exceeds one is refused as a whole, so count before you answer: analysis at most 5000 characters; at most 8 recorded_observations, each claim at most 700 characters; at most 5 hypotheses, each title at most 120 and each description at most 1400 characters; at most 8 uncertainties.
Do not return an ArchitectureCandidate or claim acceptance. All claims of literary
causality are interpretations, not deterministic graph proof.
prior_exchanges, when present, are the author's earlier questions and your earlier
answers about this same baseline (noncanonical). Use them to resolve references such as
"the second alternative" and to continue the thread rather than repeat it. Never treat
them as accepted canon or as recorded facts.
"""

# Operation-specific obligations. Explore must produce differentiated alternatives, not restatements.
_OPERATION_GUIDANCE = {
    "explain": (
        "Operation explain: explain the narrative function of the selected elements in the author's terms: "
        "what each supports, what it makes possible for the reader, and how it relates to recorded neighbors. "
        "Offer no alternatives; leave hypotheses empty unless one reading is genuinely unresolved."
    ),
    "challenge": (
        "Operation challenge: identify the weakest assumption, an unrecorded dependency, a contradiction or "
        "an artistic cost in the selected elements, relative to the author's question. Name what the record "
        "leaves undecided. Distinguish a problem in the fictional events from a problem in how they are "
        "presented, or in the assumptions of an earlier inquiry. Do not prescribe a plot change for a "
        "presentation problem without a reason. Offer a counter-reading in hypotheses only when it is genuinely "
        "different, and state the uncertainty. If the challenge exposes a more useful investigation, explain "
        "why it serves the original purpose or how that purpose would change; keep it advisory. When examining "
        "a proposed composition, test the compatibility of the conditions that produce its intended merits. "
        "A new artistic cost can justify changing the composition, separating its parts or retaining the "
        "original alternatives. Do not assume the composition is an improvement merely because it combines them."
    ),
    "explore": (
        "Operation explore: propose at least two materially different alternatives, guided by the author's "
        "question and preserving stated commitments. State the common conditions and choose the kind of "
        "variation that serves the artistic purpose. A causal alternative changes a fictional event, "
        "decision or operating condition: explain how it operates, who faces the choice, what it costs and "
        "what the reader must weigh. A presentation alternative may hold the same fictional events fixed "
        "while changing focal access, revelation order, pacing, emphasis or imagery: identify what stays "
        "fixed, what changes in reader access or experience, and the artistic consequence. Do not invent a "
        "new event, clue or decision merely to distinguish presentations. Compose these kinds of variation "
        "when their interaction matters; distinguish the respective changes. Give each hypothesis a distinct "
        "title and description. Name the relevant dimension with divergence_axis, one of causal_engine, "
        "character_agency, reader_emotion, social_scale, structure, theme or genre_relation. The axis is a "
        "reasoning aid: several alternatives may vary the same dimension when their mechanisms or artistic "
        "consequences genuinely differ. Cosmetic reskins and relabelled costs are not substantive alternatives. "
        "State intended reader effects as craft hypotheses, not observed responses. When developing earlier "
        "alternatives, consider recombining their valuable conditions, not their labels. Preserve alternatives "
        "that serve distinct purposes when composition would erase a useful tension."
    ),
    "compare": (
        "Operation compare: contrast the selected elements, or the alternatives identified by the author's "
        "question in supplied prior_exchanges, relative to the stated artistic purpose. Identify common "
        "conditions and distinguish changes to fictional events from changes to their presentation. Compare "
        "only relevant dimensions, such as causal consequences, agency, reader knowledge, emotion, "
        "relationships, thematic meaning or aesthetic effect; explain interactions and tradeoffs when they "
        "matter. An alternative can be stronger for one purpose and weaker for another. Offer a conditional "
        "preference when justified; do not invent a universal quality ranking, author commitment or observed "
        "reader response. If the comparison changes the creative problem, name the useful next investigation "
        "without invoking it or revising the story. When a constructive comparison would serve the author's "
        "question, explain the conditions responsible for each alternative's merits, and test whether those "
        "conditions can coexist. A new composition may be proposed in hypotheses: state what it preserves, "
        "transforms or gives up, how it would work concretely, what new costs or dependencies it creates, "
        "and why it is not just a compromise or relabelling. Identify contributing prior alternatives by "
        "their inquiry request_sha256 and hypothesis id in the analysis; these are attributed references "
        "to proposals, not verified causal evidence. Do not invent a missing alternative. If their merits "
        "depend on incompatible conditions, explain the conflict instead of forcing a hybrid. A simple "
        "comparison can have no hypotheses; do not expand it gratuitously. Keep new hypotheses noncanonical."
    ),
    "connect_to_ask": (
        "Operation connect_to_ask: the two anchors may have no recorded relation. State whether a recorded relation "
        "exists. Propose possible relations as labeled hypotheses; never present a possible relation as recorded."
    ),
}

_INTENTION_GUIDANCE = (
    "creative_intentions is the author's recorded, noncanonical continuing direction, read from the canvas. "
    "Active intentions guide the work; provisional ones are directions still being examined. Superseded and "
    "withdrawn intentions are historical, not current instructions. A directive_is_excerpt flag means the "
    "full text was not supplied; do not invent its missing conditions. Keep the exact current author question, "
    "recorded intentions, accepted Identity and agent interpretations distinct. An intention never makes "
    "a fictional event true or authorizes changing canon. Surface conflicts rather than silently resolving them. "
    "The intention_standing of a prior exchange is current, changed, or not_recorded: it describes the "
    "intention snapshot, not the truth or artistic merit of that answer. Reconsider changed or unrecorded "
    "purposes against the current author direction; do not inherit them as commitments."
)

_VALUE_FORMATION_GUIDANCE = (
    "When the author's constructive question warrants it, creative development can disclose a more valuable "
    "or more precise artistic purpose than the starting aim. In analysis, distinguish the given purpose, "
    "the artistic merit noticed through the actual proposal or comparison, and any newly proposed purpose. "
    "Explain what in the construction makes the merit possible, how it differs from or relates to the existing "
    "intentions, which commitments and competing values would be preserved or strained, and what further "
    "construction could test the proposal. Distinguish intended effects from observed reader experience. "
    "Offer a refined purpose as a suggestion for the author, not a newly recorded intention; it may be "
    "rejected, pursued provisionally, or explicitly retained by the author. Do not assume that a concrete "
    "alternative, a previous agent answer, or an author request to explore establishes an enduring commitment. "
    "Use hypotheses for substantive narrative possibilities under the selected operation, not fabricated "
    "author directives. A useful finding may leave the original purpose unchanged."
)

_PENDING_REVIEW_GUIDANCE = (
    "Operation target pending_review: review_context contains the applied baseline and the proposed, "
    "un-applied revision. Examine the proposal itself; do not describe it as applied, accepted or "
    "already true of the baseline. Label each point as one of recorded_change (deterministic "
    "comparison of the two candidates), reasoned_consequence (your interpretation supported by "
    "recorded narrative mechanisms), speculative_possibility (a future effect that needs creative "
    "development), or author_decision (an explicit author selection shown in the review context). "
    "Never modify or apply the proposal."
)

_BOOK_EVIDENCE_GUIDANCE = (
    "book_evidence is one element of a working Book architecture that the author chose to bring to this "
    "inquiry. It is a noncanonical Book-level working proposal with its own attribution and standing: not an "
    "author-declared Architecture fact, not an author intention, not an accepted Series commitment and not "
    "a verified causal relationship. The Architecture concepts it cites are given by recorded node id. Keep "
    "three things apart: what the Book records, what you interpret, and what remains the author's decision. "
    "It is a legitimate answer that the observation should stay local to the Book and needs no "
    "Architecture change; say so when that is your reading. question_associations names the Series questions the element "
    "engages, by identity, with whether each is still open in the current Architecture. An association is engagement only: it "
    "is not an answer, a settlement or an inheritance, and an anchor on an open question names the question it engages."
)

_PRIOR_BOOK_EVIDENCE_GUIDANCE = (
    "A prior exchange with book_evidence was asked with one element of a working Book as evidence. Treat what it "
    "says about that element as the Book's noncanonical working proposal, and as historical when its status is "
    "changed or unreadable: the Book no longer records it that way."
)

_DELIBERATION_GUIDANCE = (
    "deliberation is the recorded history of the selected open questions, read through the owners, for relating or "
    "comparing them. Every item names its basis (basis_legend). Keep three things apart in your answer: what is "
    "recorded, what you interpret, and what remains the author's decision. A changed formulation does not prove a Book "
    "is inconsistent. A Book that records decisions about two questions does not prove they are causally linked. A "
    "recorded reason says what the author asked for, not that the consequence was achieved. A decision whose "
    "identity_basis is resolved_by_owner_from_recorded_version was matched by the Book owner from the version it names, "
    "not asserted by the author; say so when you rely on it. A named_gap is missing history: never fill it in. An answer "
    "that the questions should stay independent, or have no meaningful connection, is a legitimate outcome: say so plainly. "
    "A book_element_association says that one element of a Working Book engages a question, with that element's own "
    "attribution, epistemic status and commitment authority. It is evidence of engagement, not of significance, and it does "
    "not establish that the element answers, settles, develops or inherits from the question; a shared association is not a "
    "relation between two questions, and a recorded_element_co_reference is a fact about one element's record only. Several "
    "Books that engage one question may repeat it, develop different dimensions of it, complement or contradict one another, "
    "or be better understood apart: say which the records support, and what they leave undecided. A positional_observation "
    "reads a Book's prose by position at the version it was written against. It is an observation, never a reference, and "
    "you may cite it only as an uncertainty about that Book."
)

_MAX_PRIOR_IN_REQUEST = 3
_MAX_HISTORY_PROJECTED = 8


class InquiryObservation(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    kind: Literal['node','link','genre_interaction','emotion_target','complex_emotion','genre_contract','phase','question']
    id: str = Field(min_length=1,max_length=80)
    claim: str = Field(min_length=1,max_length=700)

# Same divergence vocabulary as Studio Mentor directions, so creative operations share one language.
DivergenceAxis = Literal[
    'causal_engine','character_agency','reader_emotion','social_scale','structure','theme','genre_relation',
]

class InquiryHypothesis(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    title: str = Field(min_length=1,max_length=120)
    description: str = Field(min_length=1,max_length=1400)
    divergence_axis: DivergenceAxis | None = None

class BookEvidenceRef(BaseModel):
    """The working Book element the author brings to an inquiry, as the author read it."""
    model_config = ConfigDict(extra='forbid', strict=True)
    book_number: int = Field(ge=1, le=60)
    element_id: str = Field(min_length=1, max_length=120)
    expected_book_request_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    expected_element_content_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


def _book_evidence(store, ref: BookEvidenceRef) -> dict:
    """The Book owner's read of the element; ValueError when the Book or element cannot be read."""
    from auteur.series.working_book_architecture import book_element_evidence
    try:
        return book_element_evidence(store, ref.book_number, ref.element_id)
    except (KeyError, OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Book {ref.book_number}'s working record cannot be read ({type(exc).__name__}); "
                         "nothing was prepared") from None


def _book_evidence_status(store, settings: dict) -> str:
    """current, changed (the Book or the element is no longer what the inquiry was asked about) or unreadable."""
    recorded = settings.get('book_evidence')
    if not recorded:
        return 'none'
    try:
        live = _book_evidence(store, BookEvidenceRef(
            book_number=recorded['book_number'], element_id=recorded['element_id'],
            expected_book_request_sha256=recorded['book_request_sha256'],
            expected_element_content_sha256=recorded['element_content_sha256']))
    except ValueError:
        return 'unreadable'
    same = (live['book_request_sha256'] == recorded['book_request_sha256']
            and live['element']['content_sha256'] == recorded['element_content_sha256'])
    return 'current' if same else 'changed'


class ArchitectureInquiryResult(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: Literal[1]
    analysis: str = Field(min_length=1,max_length=5000)
    recorded_observations: list[InquiryObservation] = Field(default_factory=list,max_length=8)
    hypotheses: list[InquiryHypothesis] = Field(default_factory=list,max_length=5)
    uncertainties: list[str] = Field(default_factory=list,max_length=8)


def _helpers():
    from auteur.host_agent import (
        build_host_agent_request, load_host_agent_request, validate_host_agent_response,
        write_host_agent_request, write_host_agent_response, _atomic_json_write,
    )
    from . import studio_architecture as arch
    return arch,build_host_agent_request,load_host_agent_request,validate_host_agent_response,write_host_agent_request,write_host_agent_response,_atomic_json_write


def _inquiry_root(store):
    from . import studio_architecture as arch
    return arch._root(store)/'inquiries'


def _normalized_title(title: str) -> str:
    return " ".join(title.casefold().split())


def _with_ids(hypotheses: list[dict]) -> list[dict]:
    """Stable, server-assigned alternative IDs (h1, h2, ...); older results receive the same order-derived IDs."""
    return [
        {"id": row.get("id") or f"h{index}", "title": row["title"], "description": row["description"],
         "divergence_axis": row.get("divergence_axis")}
        for index, row in enumerate(hypotheses, start=1)
    ]


def _exchange_book_evidence(store, result: dict) -> dict | None:
    """An earlier answer's Book evidence, labelled, with whether it is still the Book's current record."""
    evidence = result.get("book_evidence")
    if not evidence or store is None:
        return None
    book, element = evidence.get("book") or {}, evidence.get("element") or {}
    status = _book_evidence_status(store, {"book_evidence": {
        "book_number": book.get("book_number"), "element_id": element.get("id"),
        "book_request_sha256": book.get("request_sha256"), "element_content_sha256": element.get("content_sha256")}})
    return {"book_number": book.get("book_number"), "element_id": element.get("id"),
            "revision_number": book.get("revision_number"), "status": status,
            "authority": "working_book_observation_noncanonical"}


def _exchange_view(
    result: dict, request_created_at: str, request_sha: str, store=None, *, for_reasoning: bool = False,
) -> dict:
    """Keep the display excerpt compact; constructive follow-ups get bounded fuller alternatives."""
    intent = result.get("intent") or {}
    analysis = str(result.get("analysis", ""))
    hypotheses = _with_ids(result.get("hypotheses") or [])
    uncertainties = result.get("uncertainties") or []
    analysis_limit, hypothesis_limit, uncertainty_count = (
        (5000, 1400, 8) if for_reasoning else (1200, 500, 4)
    )
    excerpted = []
    if for_reasoning:
        if len(analysis) > analysis_limit:
            excerpted.append("analysis")
        if any(len(h["description"]) > hypothesis_limit for h in hypotheses):
            excerpted.append("hypotheses")
        if len(uncertainties) > uncertainty_count or any(
            len(str(item)) > 300 for item in uncertainties[:uncertainty_count]
        ):
            excerpted.append("uncertainties")
    anchors = []
    for anchor in intent.get("anchors", []):
        view = {"kind": anchor.get("kind"), "id": anchor.get("id")}
        if anchor.get("field"):
            view["field"] = anchor["field"]
        if anchor.get("reference"):
            view["reference"] = anchor["reference"]
        anchors.append(view)
    return {
        "request_sha256": request_sha,
        "created_at": request_created_at,
        "baseline_candidate_request_sha256": result.get("baseline_candidate_request_sha256"),
        "target": intent.get("target", "current"),
        **({"scope": "whole_architecture"} if intent.get("scope") == "whole_architecture" else {}),
        "operation": intent.get("operation"),
        "author_question": intent.get("author_text", ""),
        "anchors": anchors,
        "analysis": analysis[:analysis_limit],
        "hypotheses": [
            {"id": h["id"], "title": h["title"], "description": h["description"][:hypothesis_limit],
             "divergence_axis": h.get("divergence_axis")}
            for h in hypotheses
        ],
        "uncertainties": [str(item)[:300] for item in uncertainties[:uncertainty_count]],
        **({"excerpted_fields": excerpted} if excerpted else {}),
        **({"book_evidence": book} if (book := _exchange_book_evidence(store, result)) else {}),
    }


def _intention_standing(settings: dict, live_sha256: str) -> str:
    """Historical requests never acquire an intention snapshot retroactively."""
    if "intention_sha256" not in settings:
        return "not_recorded"
    return "current" if settings["intention_sha256"] == live_sha256 else "changed"


def _all_completed_exchanges(
    store, *, for_reasoning: bool = False, intention_sha256: str | None = None,
) -> list[dict]:
    """Every completed inquiry on this canvas, oldest first, each labelled with its baseline."""
    from auteur.host_agent import load_host_agent_request
    from . import studio_architecture as arch
    requests_root = _inquiry_root(store)/'requests'
    if not requests_root.is_dir():
        return []
    rows = []
    for folder in requests_root.iterdir():
        result = arch._read(folder/'result.json')
        if not result:
            continue
        request = load_host_agent_request(folder/'request.json')
        view = _exchange_view(
            result, request.created_at, folder.name, store, for_reasoning=for_reasoning,
        )
        if intention_sha256 is not None:
            view["intention_standing"] = _intention_standing(request.settings, intention_sha256)
        rows.append((request.created_at, view))
    rows.sort(key=lambda row: (row[0], row[1]['request_sha256']))
    return [view for _, view in rows]


def _completed_exchanges(
    store, baseline_sha: str | None, *, for_reasoning: bool = False,
    intention_sha256: str | None = None,
) -> list[dict]:
    """Completed inquiries for exactly this applied baseline, oldest first.

    Pending-review inquiries examine a proposal rather than this baseline, so they never become
    prompt context here; once the revision is applied they remain historical lineage.
    """
    if not baseline_sha:
        return []
    return [view for view in _all_completed_exchanges(
                store, for_reasoning=for_reasoning, intention_sha256=intention_sha256,
            )
            if view['baseline_candidate_request_sha256'] == baseline_sha
            and view.get('target', 'current') == 'current']


def _history_for(store, baseline_sha: str | None) -> list[dict]:
    return list(reversed(_completed_exchanges(store, baseline_sha)))[:_MAX_HISTORY_PROJECTED]


def superseded_history(store, baseline_sha: str | None) -> list[dict]:
    """Earlier-baseline exchanges, newest first: historical lineage for recovery, never prompt context."""
    if not baseline_sha:
        return []
    earlier = [view for view in _all_completed_exchanges(store)
               if view['baseline_candidate_request_sha256'] != baseline_sha]
    return list(reversed(earlier))[:_MAX_HISTORY_PROJECTED]


def _parse_anchor(text: str) -> dict:
    kind, separator, rest = text.partition(":")
    if not separator or not rest:
        raise ValueError("anchor must be kind:id, kind:id@field, kind:id@field#index or kind:id@ref:field:target_kind:target_id")
    if "@" not in rest:
        return {"kind": kind, "id": rest}
    identifier, _, spec = rest.partition("@")
    if spec.startswith("ref:"):
        _, field, target_kind, target_id = spec.split(":", 3)
        return {"kind": kind, "id": identifier,
                "reference": {"field": field, "target_kind": target_kind, "target_id": target_id}}
    field, hashmark, index = spec.partition("#")
    if hashmark:  # one entry of a recorded list, numbered from 0 as in its source reference
        if not field or not index.isdigit():
            raise ValueError("an entry anchor is kind:id@field#index with a whole-number index")
        return {"kind": kind, "id": identifier, "field": field, "index": int(index)}
    return {"kind": kind, "id": identifier, "field": spec}


def prepare_architecture_inquiry(store,graph_intent:dict,*,question_history:bool=True) -> dict:
    """Prepare a read-only inquiry. Two or three question anchors also carry the questions' recorded history
    (``deliberation``) unless ``question_history`` is False: the current-state baseline used for comparison."""
    arch,build_request,_,_,write_request,_,atomic_write=_helpers()
    graph_intent=dict(graph_intent)
    evidence_ref=graph_intent.pop('book_evidence',None)
    discovery_origin_ref=graph_intent.pop('from_discovery',None)
    consequence_origin_ref=graph_intent.pop('from_consequence',None)
    if discovery_origin_ref is not None and consequence_origin_ref is not None:
        raise ValueError('an investigation takes one origin: a discovered possibility or an analysed alternative')
    intent=GraphIntent.model_validate(graph_intent)
    whole = intent.whole_architecture
    if whole and any(value is not None for value in (evidence_ref, discovery_origin_ref, consequence_origin_ref)):
        raise ValueError('whole-architecture inquiry does not take a focused evidence or discovery origin')
    evidence_ref=BookEvidenceRef.model_validate(evidence_ref) if evidence_ref is not None else None
    if evidence_ref is not None and intent.target!='current':
        raise ValueError('Book evidence is brought to the current working architecture, not to a pending revision')
    if intent.operation=='revise':raise ValueError('inquiry must not be a revision')
    if intent.canvas_id!=store.canvas_id:raise ValueError('graph intent canvas ID mismatch')
    with arch._FilesystemLock(store._path('.canvas.lock')):
        current=arch._candidate(store)
        if not current:raise ValueError('no current working architecture')
        if arch._current_candidate_freshness(store,current)!='ready':
            raise arch.BeginnerConcurrencyError('architecture source or guidance is stale')
        review=None
        proposed=current['candidate']
        if intent.target=='pending_review':
            if intent.expected_candidate_request_sha256 != current['request_sha256']:
                raise ValueError('current candidate request SHA mismatch')
            projection=arch.project_architecture(store)
            review=projection.get('review')
            if projection.get('status')!='review_ready' or not review:
                raise ValueError('no pending architecture revision to examine')
            proposed=review['candidate']
            resolved={'version':1,'target':'pending_review','operation':intent.operation,
                'canvas_id':intent.canvas_id,
                'expected_candidate_request_sha256':current['request_sha256'],
                'review_request_sha256':review['request_sha256'],
                'author_text':intent.author_text,
                **resolve_intent_views(proposed,intent.anchors)}
        else:
            # Book evidence is checked first, so an anchor the Book cites but the Architecture lost is named as such.
            book_packet=_book_evidence_packet(store,current,intent,evidence_ref) if evidence_ref is not None else None
            resolved=resolve_graph_intent(current['candidate'],current['request_sha256'],intent)
        if intent.target=='pending_review':
            book_packet=None
        context=arch._source(store,previous=current['candidate'])
        _,guidance,design_context=arch._design_context_parts(store,context)
        intention_sha256 = arch._intention_fingerprint(store)
        constructive_thread = intent.target == 'current' and intent.operation in ('explore', 'compare', 'challenge')
        prior=_completed_exchanges(
            store,current['request_sha256'],for_reasoning=constructive_thread,
            intention_sha256=intention_sha256,
        )
        if whole:
            # A focused exchange must not crowd an earlier whole design out of the comparison.
            prior = [entry for entry in prior if entry.get('scope') == 'whole_architecture']
        prior = prior[-_MAX_PRIOR_IN_REQUEST:]
        payload={
            'operation':'architecture_inquiry','author_question':intent.author_text,
            'graph_intent':resolved,'working_candidate':proposed,
            'narrative_design_context':design_context,'prior_exchanges':prior,
            'creative_intentions':context.get('creative_intentions', []),
        }
        if whole:
            # Read the original author purpose, not just the agent's interpretation of it.
            # Vision is already a governing source; do not add mutable downstream prose here.
            payload['story_vision'] = context['vision']
        if book_packet:
            payload['book_evidence']=book_packet
        origin_summary=None
        if discovery_origin_ref is not None:
            # A possibility taken into deliberation: its questions are the anchors, and it must still be transferable.
            from .studio_architecture_discovery import discovery_origin
            if intent.target!='current' or any(a.kind!='question' for a in intent.anchors):
                raise ValueError('a discovered possibility is investigated on its own questions, as the current working architecture')
            origin_summary=discovery_origin(store,discovery_origin_ref,[a.id for a in intent.anchors])
            payload['from_discovery']=origin_summary
        consequence_summary=None
        if consequence_origin_ref is not None:
            # An alternative an analysis of a pending revision proposed: investigated on exactly its own anchors (questions and,
            # for a version 3 alternative, mechanisms), on the current working architecture. The owner checks the match.
            from .studio_architecture_consequence import consequence_origin
            if intent.target!='current':
                raise ValueError('an analysed alternative is investigated on the current working architecture')
            consequence_summary=consequence_origin(store,consequence_origin_ref,[{'kind':a.kind,'id':a.id} for a in intent.anchors])
            payload['from_consequence']=consequence_summary
        deliberation=None
        question_ids=[a.id for a in intent.anchors if a.kind=='question']
        if question_history and intent.target=='current' and len(question_ids)>=2:
            from .studio_architecture_deliberation import build_question_deliberation
            deliberation=build_question_deliberation(store,question_ids)
            payload['deliberation']=deliberation
        if review:
            payload['review_context']={
                'request_sha256':review['request_sha256'],
                'requested_change':review.get('requested_change',''),
                'baseline_candidate':current['candidate'],
                'proposed_candidate':proposed,
                'changes':review.get('changes'),
                'changed_components':review.get('changed_components'),
                'selected_creative_alternative':review.get('selected_creative_alternative'),
                'preserved':review.get('preserved'),
                'authority':'pending_unapplied_working_revision',
            }
        user=json.dumps(payload,ensure_ascii=False,sort_keys=True)
        system=_SYSTEM+'\n'+_OPERATION_GUIDANCE[intent.operation]+'\n'+_INTENTION_GUIDANCE
        if intent.operation in ('explore', 'compare', 'challenge'):
            system += '\n'+_VALUE_FORMATION_GUIDANCE
        if constructive_thread and prior:
            system += (
                "\nThe supplied prior_exchanges are at most three same-baseline completed inquiries, "
                "not a complete history. excerpted_fields, when present, identifies shortened material. "
                "Do not infer omitted conditions or uncertainty. Prior Book evidence standing is shown "
                "when available; historical observations are not current facts."
            )
        from .studio_engine_composition import has_engine_composition, PROSPECTIVE_GUIDANCE, WHOLE_ARCHITECTURE_GUIDANCE
        if whole:
            system+='\n'+WHOLE_ARCHITECTURE_GUIDANCE
        if has_engine_composition(proposed) or (review and has_engine_composition(current['candidate'])):
            system+='\n'+PROSPECTIVE_GUIDANCE
        if review:
            system+='\n'+_PENDING_REVIEW_GUIDANCE
        if book_packet:
            system+='\n'+_BOOK_EVIDENCE_GUIDANCE
        if deliberation:
            system+='\n'+_DELIBERATION_GUIDANCE
        if any(p.get('book_evidence') for p in prior):
            system+='\n'+_PRIOR_BOOK_EVIDENCE_GUIDANCE
        settings={'operation':'inquire','canvas_id':store.canvas_id,
            'baseline_candidate_request_sha256':current['request_sha256'],
            'source_sha256':current['source_sha256'],
            'design_guidance_sha256':current.get('design_guidance_sha256'),
            'freshness_format':2,'inquiry_schema_version':1,
            'inquiry_target':intent.target,
            'intention_sha256':intention_sha256}
        if review:
            settings['review_request_sha256']=review['request_sha256']
        if deliberation:
            settings['deliberation_evidence_sha256']=deliberation['evidence_sha256']
        if origin_summary:
            settings['from_discovery']=origin_summary
        if consequence_summary:
            settings['from_consequence']=consequence_summary
        if book_packet:
            settings['book_evidence']={'book_number':evidence_ref.book_number,'element_id':evidence_ref.element_id,
                'book_request_sha256':book_packet['book']['request_sha256'],
                'element_content_sha256':book_packet['element']['content_sha256']}
        # The answer's authoritative contract is generated from the model the owner validates the answer against.
        from auteur.host_agent import model_output_contract
        request=build_request(candidate_id='studio-inquiry-'+arch._digest({'settings':settings,'user':user})[:24],
            role='studio_architecture_inquiry',system=system,user=user,settings=settings,
            output_contract=model_output_contract(ArchitectureInquiryResult))
        base=_inquiry_root(store)
        write_request(base/'requests'/request.request_sha256/'request.json',request)
        atomic_write(base/'latest_request.json',{'request_sha256':request.request_sha256})
    return project_architecture_inquiry(store)


def _book_evidence_packet(store, current: dict, intent: GraphIntent, ref: BookEvidenceRef) -> dict:
    """Verify the Book element is what the author read, and anchor only on concepts it records."""
    arch,*_=_helpers()
    evidence=_book_evidence(store,ref)
    if evidence['book_request_sha256']!=ref.expected_book_request_sha256:
        raise arch.BeginnerConcurrencyError(
            f"working Book {ref.book_number} changed since you read it (it is now revision "
            f"{evidence['revision_number']}); read it again before asking about it")
    element=evidence['element']
    if element.get('collection')=='typed_edges':
        raise ValueError(f"{ref.element_id} is a typed link of Book {ref.book_number}, not an observation with a "
                         "standing of its own; bring the element it starts from")
    if element['content_sha256']!=ref.expected_element_content_sha256:
        raise arch.BeginnerConcurrencyError(
            f"the element {ref.element_id} of working Book {ref.book_number} changed since you read it")
    present={c['node_id'] for c in evidence['cited_architecture_concepts'] if c['present']}
    # A decision that names an open question by identity may anchor an inquiry on that question, but only while the
    # question still exists. A removed question is historical evidence, never an anchor.
    dq=evidence.get('decision_question') or {}
    anchorable_question=dq.get('question_id') if dq.get('state') in ('current_wording','moved','reworded','moved_and_reworded') else None
    # The questions the element is associated with (by identity) that the current Architecture still holds: an association is
    # engagement, and an element may be investigated on the questions it engages. A question no longer open is never an anchor.
    associations=_question_associations(current,element)
    anchorable_questions={row['question_id'] for row in associations if row['standing']=='open_in_current_architecture'}
    if anchorable_question:
        anchorable_questions.add(anchorable_question)
    if not present and not anchorable_questions:
        raise ValueError(
            f"Book {ref.book_number}'s element {ref.element_id} records no reference to a concept the current "
            "working architecture has, so there is no recorded concept to ask about; a concept it names only in "
            "its wording is not a recorded reference")
    removed=[c['node_id'] for c in evidence['cited_architecture_concepts'] if not c['present']]
    gone=[a.id for a in intent.anchors if a.kind=='node' and a.id in removed]
    if gone:
        raise ValueError(
            f"Book {ref.book_number} records a reference to {', '.join(gone)}, which the current working "
            "architecture no longer has; it can be read as historical evidence but cannot anchor an inquiry. "
            "Anchor on a current concept the element records: " + ', '.join(sorted(present)))
    stray=[a.id for a in intent.anchors if not (
        (a.kind=='node' and a.id in present) or (a.kind=='question' and a.id in anchorable_questions))]
    if stray:
        raise ValueError(
            "with Book evidence, every anchor must be a current Architecture concept the element records a "
            "reference to (" + ', '.join(sorted(present)) + "); not: " + ', '.join(stray))
    return {
        'authority':'working_book_observation_noncanonical',
        'note':('One element of a working Book architecture, brought by the author for this inquiry. It is a '
                'noncanonical Book-level proposal: not author-declared Architecture context, not an accepted '
                'commitment, and not a verified relationship. Only the cited concepts are recorded links.'),
        'book':{'book_number':evidence['book_number'],'title':evidence['title'],
                'revision_number':evidence['revision_number'],'request_sha256':evidence['book_request_sha256'],
                'content_sha256':evidence['book_content_sha256'],'freshness':evidence['freshness'],
                'written_against_architecture_request_sha256':evidence['written_against_architecture_request_sha256'],
                'written_against_current_architecture':
                    evidence['written_against_architecture_request_sha256']==current['request_sha256']},
        'element':element,
        'question_associations':associations,
        'cited_architecture_concepts':[{**c,'used_as_anchor':c['node_id'] in {a.id for a in intent.anchors}}
                                       for c in evidence['cited_architecture_concepts']],
    }


ASSOCIATION_NOTE=('The element engages these questions, named by identity. An association records engagement only: it is not an '
                  'answer, a settlement or an inheritance, and two questions an element engages are not thereby related.')


def _question_associations(current: dict, element: dict) -> list[dict]:
    """The Series questions an element is associated with, each read against the current Architecture's open questions."""
    candidate=current.get('candidate') or {}
    identities=candidate.get('open_question_ids') or []
    wording=dict(zip(identities,candidate.get('open_questions') or []))
    rows=[]
    for identifier in element.get('question_refs') or []:
        if identifier in wording:
            rows.append({'question_id':identifier,'standing':'open_in_current_architecture',
                         'current_wording':wording[identifier],'note':ASSOCIATION_NOTE})
        else:
            rows.append({'question_id':identifier,'standing':'not_open_in_current_architecture',
                         'current_wording':None,'note':ASSOCIATION_NOTE})
    return rows


def _live_matches(store,current,request,arch) -> bool:
    if not current or current['request_sha256']!=request.settings['baseline_candidate_request_sha256']:
        return False
    if arch._current_candidate_freshness(store,current)!='ready':return False
    if current.get('source_sha256')!=request.settings.get('source_sha256'):return False
    if current.get('design_guidance_sha256')!=request.settings.get('design_guidance_sha256'):return False
    if ('intention_sha256' in request.settings
            and _intention_standing(request.settings, arch._intention_fingerprint(store)) == 'changed'):
        return False
    if request.settings.get('inquiry_target')=='pending_review':
        review=arch.project_architecture(store).get('review') or {}
        if review.get('request_sha256')!=request.settings.get('review_request_sha256'):
            return False
    return True


def project_architecture_inquiry(store)->dict:
    arch,_,load_request,_,_,_,_=_helpers()
    current=arch._candidate(store)
    baseline=current['request_sha256'] if current else None
    history=_history_for(store,baseline)
    lineage=superseded_history(store,baseline)
    base=_inquiry_root(store);pointer=arch._read(base/'latest_request.json')
    if not pointer:
        return {'status':'not_started','request':None,'result':None,'history':history,
                'superseded_history':lineage}
    import re
    sha=pointer.get('request_sha256','')
    if not isinstance(sha,str) or not re.fullmatch(r'[0-9a-f]{64}',sha):
        raise ValueError('invalid architecture inquiry pointer')
    request=load_request(base/'requests'/sha/'request.json')
    if request.role!='studio_architecture_inquiry':raise ValueError('unexpected inquiry host role')
    result=arch._read(base/'requests'/sha/'result.json')
    valid=_live_matches(store,current,request,arch)
    evidence=_book_evidence_status(store,request.settings)
    if result is None and evidence in ('changed','unreadable'):
        valid=False
    return {'status':('ready' if valid else 'stale') if result else
            ('awaiting_host_agent' if valid else 'stale'),
            'book_evidence_status':evidence,
            'request':request.model_dump() if result is None and valid else None,
            'result':result if valid else None,
            'request_sha256':sha,
            'baseline_candidate_request_sha256':request.settings['baseline_candidate_request_sha256'],
            'history':history,
            'superseded_history':lineage,
            'authority':'noncanonical_inquiry_not_working_architecture'}


def complete_architecture_inquiry(store,payload:dict)->dict:
    arch,_,load_request,validate_response,_,write_response,atomic_write=_helpers()
    with arch._FilesystemLock(store._path('.canvas.lock')):
        base=_inquiry_root(store)
        pointer=arch._read(base/'latest_request.json')
        if not pointer:raise ValueError('no architecture inquiry request exists')
        sha=pointer['request_sha256'];folder=base/'requests'/sha
        request=load_request(folder/'request.json')
        if request.role!='studio_architecture_inquiry':raise ValueError('wrong inquiry role')
        response=validate_response(request,payload)
        prior=arch._read(folder/'response.json')
        if prior:
            if prior!=response.model_dump():raise arch.BeginnerConcurrencyError('different inquiry response already completed')
            return project_architecture_inquiry(store)
        current=arch._candidate(store)
        if not _live_matches(store,current,request,arch):
            write_response(folder/'stale_response.json',response)
            raise arch.BeginnerConcurrencyError(
                'inquiry baseline, intentions or design context changed; retained stale response')
        if _book_evidence_status(store,request.settings) in ('changed','unreadable'):
            write_response(folder/'stale_response.json',response)
            raise arch.BeginnerConcurrencyError(
                'the working Book element this inquiry was asked about changed or cannot be read; '
                'retained stale response')
        result=ArchitectureInquiryResult.model_validate_json(response.text)
        submitted=json.loads(request.user)
        operation=submitted['graph_intent']['operation']
        review=None
        target_candidate=current['candidate']
        target_sha=current['request_sha256']
        if request.settings.get('inquiry_target')=='pending_review':
            review=arch.project_architecture(store).get('review') or {}
            if review.get('request_sha256')!=request.settings.get('review_request_sha256'):
                raise arch.BeginnerConcurrencyError('pending revision changed; inquiry result retained as historical')
            target_candidate=review['candidate']
            target_sha=review['request_sha256']
        if operation=='explore':
            if len(result.hypotheses)<2:
                raise ValueError('explore requires at least two alternative hypotheses; ask explain or challenge for a single reading')
            titles=[_normalized_title(h.title) for h in result.hypotheses]
            if len(set(titles))!=len(titles):
                raise ValueError('explore alternatives must have distinct titles')
            # The axis is a descriptive reasoning aid: several alternatives may vary the same dimension
            # when their mechanisms or artistic consequences differ. Identical descriptions are never distinct.
            descriptions=[_normalized_title(h.description) for h in result.hypotheses]
            if len(set(descriptions))!=len(descriptions):
                raise ValueError('explore alternatives must have distinct descriptions')
            if any(h.divergence_axis is None for h in result.hypotheses):
                raise ValueError('explore alternatives must each name the dimension they vary as divergence_axis')
        # Verify recorded-observation anchors exist. Source address is computed server-side,
        # while the agent's proposed causal interpretation remains explicitly unverified.
        validated_observations=[]
        for obs in result.recorded_observations:
            an=GraphAnchor(kind=obs.kind,id=obs.id)
            one=GraphIntent(canvas_id=store.canvas_id,operation='explain',
                expected_candidate_request_sha256=target_sha,
                author_text='Verify inquiry observation identity.',anchors=[an])
            resolved=resolve_graph_intent(target_candidate,target_sha,one)
            validated_observations.append({'kind':obs.kind,'id':obs.id,'claim':obs.claim,
                'sourceRef':resolved['anchors'][0]['sourceRef'],
                'observed_in':'proposed_revision' if review else 'current_architecture',
                'interpretation_status':'agent_claim_not_causal_proof'})
        saved={**result.model_dump(mode='json'),'recorded_observations':validated_observations,
            'hypotheses':_with_ids([h.model_dump(mode='json') for h in result.hypotheses]),
            'authority':'noncanonical_inquiry','baseline_candidate_request_sha256':current['request_sha256'],
            'review_request_sha256':review['request_sha256'] if review else None,
            'inquiry_target':request.settings.get('inquiry_target','current'),
            'intent':submitted['graph_intent']}
        if submitted.get('book_evidence'):
            saved['book_evidence']=submitted['book_evidence']
        if submitted.get('from_discovery'):
            saved['from_discovery']=submitted['from_discovery']
        if submitted.get('from_consequence'):
            saved['from_consequence']=submitted['from_consequence']
        if submitted.get('deliberation'):
            from .studio_architecture_deliberation import deliberation_standing
            saved['deliberation']=submitted['deliberation']
            saved['deliberation_standing']=deliberation_standing(store,submitted['deliberation'])
        write_response(folder/'response.json',response)
        atomic_write(folder/'result.json',saved)
    return project_architecture_inquiry(store)


def realization_inquiry_alternative(store, reference: str) -> dict:
    """Resolve one current, completed inquiry alternative for provisional realization.

    Read under the caller's canvas lock. Earlier discovery, consequence and question
    history are the evidence the inquiry actually read, not freshly inferred authority.
    """
    import re

    match = re.fullmatch(r"([0-9a-f]{64})#(h[1-9][0-9]{0,2})", reference) if isinstance(reference, str) else None
    if not match:
        raise ValueError("inquiry reference must be request-sha256#hypothesis-id")
    sha, hypothesis_id = match.groups()
    arch, _, load_request, validate_response, _, _, _ = _helpers()
    folder = _inquiry_root(store) / "requests" / sha
    saved = arch._read(folder / "result.json")
    raw_response = arch._read(folder / "response.json")
    if not saved or not raw_response:
        raise ValueError("selected inquiry has no completed result")
    try:
        request = load_request(folder / "request.json")
    except FileNotFoundError as exc:
        raise ValueError("selected inquiry request is unavailable") from exc
    if (request.request_sha256 != sha or request.role != "studio_architecture_inquiry"
            or request.settings.get("canvas_id") != store.canvas_id
            or request.settings.get("inquiry_target", "current") != "current"):
        raise ValueError("selected inquiry must concern this canvas's current architecture")
    if not _live_matches(store, arch._candidate(store), request, arch):
        raise ValueError("selected inquiry is historical; investigate the current architecture again")
    if _book_evidence_status(store, request.settings) not in ("none", "current"):
        raise ValueError("selected inquiry's direct Book evidence changed; investigate it again")
    response = validate_response(request, raw_response)
    answer = ArchitectureInquiryResult.model_validate_json(response.text)
    submitted = json.loads(request.user)
    hypotheses = _with_ids([row.model_dump(mode="json") for row in answer.hypotheses])
    # Completion keeps the exact answer and the resolved owner projection.
    # Refuse mismatched copies rather than promoting arbitrary result.json text.
    observations = [row.model_dump(mode="json") for row in answer.recorded_observations]
    saved_observations = saved.get("recorded_observations")
    saved_hypotheses = saved.get("hypotheses")
    if (not isinstance(saved_observations, list) or not all(isinstance(row, dict) for row in saved_observations)
            or not isinstance(saved_hypotheses, list)
            or not all(isinstance(row, dict) and "title" in row and "description" in row
                       for row in saved_hypotheses)):
        raise ValueError("selected inquiry result has malformed observation or hypothesis records")
    recorded_claims = [{key: row.get(key) for key in ("kind", "id", "claim")}
                       for row in saved_observations]
    if (saved.get("schema_version") != answer.schema_version
            or saved.get("authority") != "noncanonical_inquiry"
            or saved.get("baseline_candidate_request_sha256") != request.settings["baseline_candidate_request_sha256"]
            or saved.get("inquiry_target", "current") != "current"
            or saved.get("intent") != submitted.get("graph_intent")
            or saved.get("analysis") != answer.analysis
            or saved.get("uncertainties") != answer.uncertainties
            or recorded_claims != observations
            or _with_ids(saved_hypotheses) != hypotheses
            or any(saved.get(key) != submitted.get(key) for key in
                   ("book_evidence", "from_discovery", "from_consequence", "deliberation"))):
        raise ValueError("selected inquiry result does not match its recorded request and response")
    hypothesis = next((row for row in hypotheses if row["id"] == hypothesis_id), None)
    if hypothesis is None:
        raise ValueError("selected hypothesis does not exist in the completed inquiry")
    return {
        "kind": "inquiry_alternative",
        "source_ref": reference,
        "ref": f"inquiry_alternative:{reference}",
        "authority": "noncanonical_creative_alternative",
        "request_sha256": sha,
        "baseline_candidate_request_sha256": request.settings["baseline_candidate_request_sha256"],
        "result_view_sha256": arch._digest(saved),
        "response_view_sha256": arch._digest(response.model_dump()),
        "alternative": hypothesis,
        "intent_as_read": submitted["graph_intent"],
        "analysis": answer.analysis,
        "uncertainties": answer.uncertainties,
        "recorded_observations_as_claims": observations,
        **{f"{key}_as_read": submitted[key] for key in
           ("book_evidence", "from_discovery", "from_consequence", "deliberation") if submitted.get(key)},
    }


def main(argv: list[str] | None = None) -> int:
    """Host coding-agent bridge for read-only inquiries; prepares or completes, never mutates architecture."""
    from .studio_store import CanvasStore
    from auteur.host_agent import build_host_agent_response
    from . import studio_architecture as arch

    parser = argparse.ArgumentParser(description="Auteur Studio read-only architecture inquiry bridge")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--canvas", required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("show")
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--op", required=True,
                         choices=("explain", "challenge", "explore", "compare", "connect_to_ask"))
    prepare.add_argument("--target", choices=("current", "pending_review"), default="current",
                         help="Examine the applied architecture or the pending un-applied revision")
    prepare.add_argument("--anchor", action="append", default=[],
                         help="kind:id, kind:id@field, kind:id@field#index, or kind:id@ref:field:target_kind:target_id")
    prepare.add_argument("--whole-architecture", action="store_true",
                         help="Explicitly explore or compare the whole current Architecture without graph anchors")
    prepare.add_argument("--text-file", type=Path, required=True)
    prepare.add_argument("--book", type=int, help="Bring one working Book element as evidence (with --element)")
    prepare.add_argument("--element", help="The working Book element id")
    complete = commands.add_parser("complete-file")
    complete.add_argument("--response-file", type=Path, required=True)
    args = parser.parse_args(argv)
    store = CanvasStore(args.project, args.canvas)
    if args.action == "prepare":
        if args.whole_architecture and (args.target != "current" or args.op not in ("explore", "compare")
                                        or args.anchor or args.book is not None or args.element is not None):
            parser.error("--whole-architecture requires current Explore or Compare without anchors or Book evidence")
        if args.target == "current" and not args.anchor and not args.whole_architecture:
            parser.error("select --anchor or explicitly use --whole-architecture")
        text = args.text_file.read_text(encoding="utf-8").rstrip("\r\n")
        current = arch.project_architecture(store)
        intent = {
            "version": 1, "canvas_id": store.canvas_id, "operation": args.op,
            "target": args.target,
            "expected_candidate_request_sha256": current["candidate_request_sha256"],
            "anchors": [_parse_anchor(item) for item in args.anchor], "author_text": text,
        }
        if (args.book is None) != (args.element is None):
            parser.error("--book and --element go together")
        if args.book is not None:
            from auteur.series.working_book_architecture import book_element_evidence
            try:
                seen = book_element_evidence(store, args.book, args.element)
            except (ValueError, KeyError, OSError) as exc:
                print(json.dumps({"result": "rejected", "error": f"Book {args.book}'s element cannot be read: {exc}"},
                                 ensure_ascii=False, indent=2))
                return 1
            intent["book_evidence"] = {"book_number": args.book, "element_id": args.element,
                                       "expected_book_request_sha256": seen["book_request_sha256"],
                                       "expected_element_content_sha256": seen["element"]["content_sha256"]}
        result = prepare_architecture_inquiry(store, intent)
    elif args.action == "complete-file":
        pending = project_architecture_inquiry(store)
        if pending["status"] != "awaiting_host_agent" or not pending["request"]:
            raise ValueError("no pending architecture inquiry request to complete")
        from auteur.host_agent import HostAgentRequest
        request = HostAgentRequest(**pending["request"])
        response = build_host_agent_response(request, args.response_file.read_text(encoding="utf-8"))
        result = complete_architecture_inquiry(store, response.model_dump())
    else:
        result = project_architecture_inquiry(store)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
