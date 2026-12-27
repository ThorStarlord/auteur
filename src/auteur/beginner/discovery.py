"""Adapter from existing Story Discovery into the beginner journey."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from typing import Protocol

from auteur.blueprint import Genre, StoryMode, TargetExperience
from auteur.cli_handlers import RecommendOpenEndedData, handle_identity_recommend
from auteur.identity import (
    HighLevelCentralEngine,
    RecommendationMode,
    StoryIdentity,
    StoryType,
)
from auteur.llm import LLMClient, RetriableError
from auteur.llm import LLMRequest
from auteur.story_discovery_recommend import recommend_candidate_outputs
from auteur.host_agent import (
    HostAgentRequest,
    build_host_agent_request,
    model_output_contract,
)

from .architecture_analysis import analysis_basis_fingerprint
from .architecture_models import (
    ArchitectureActivation,
    ArchitectureCertainty,
    ArchitectureFacet,
    ArchitectureRole,
    NarrativeArchitectureAnalysis,
)
from .contracts import WorkingComposition
from .discovery_models import (
    DiscoveryDirection,
    DiscoveryRecommendation,
    DiscoveryRecommendationStatus,
    HostAgentSourceDiscoveryOutput,
    LiterarySourceReading,
)
from .literary_formalization import LiterarySourceManifest


def discovery_basis_fingerprint(
    analysis: NarrativeArchitectureAnalysis,
    composition: WorkingComposition | None,
    guidance_genre: str | None = None,
    literary_source_sha256: str | None = None,
) -> str:
    """Fingerprint only material inputs that may change Discovery guidance."""
    dimensions = []
    if composition is not None:
        dimensions = [
            {
                "dimension_id": item.dimension_id,
                "category": item.category.value,
                "origin": item.origin.value,
                "status": item.status.value,
                "activation": item.activation.value,
                "label": item.label,
                "author_rationale": item.author_rationale,
                "source_provenance": [
                    source.model_dump(mode="json")
                    for source in item.source_provenance
                ],
            }
            for item in sorted(
                composition.dimensions,
                key=lambda dimension: dimension.dimension_id,
            )
        ]
    payload = {
        "analysis_id": analysis.analysis_id,
        "analysis_basis": analysis_basis_fingerprint(analysis),
        "guidance_genre": guidance_genre,
        "literary_source_sha256": literary_source_sha256,
        "dimensions": dimensions,
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class DiscoveryRecommender(Protocol):
    def recommend(
        self,
        *,
        premise: str,
        analysis: NarrativeArchitectureAnalysis,
        guidance_genre: str | None = None,
    ) -> DiscoveryRecommendation:
        raise NotImplementedError


class UnavailableDiscoveryRecommender:
    def __init__(self, reason: str = "No reasoning provider configured.") -> None:
        self.reason = reason

    def recommend(
        self,
        *,
        premise: str,
        analysis: NarrativeArchitectureAnalysis,
        guidance_genre: str | None = None,
    ) -> DiscoveryRecommendation:
        del premise
        basis = discovery_basis_fingerprint(analysis, None, guidance_genre)
        return DiscoveryRecommendation(
            recommendation_id=f"discovery:unavailable:{basis[:16]}",
            source_analysis_id=analysis.analysis_id,
            source_basis_fingerprint=basis,
            status=DiscoveryRecommendationStatus.UNAVAILABLE,
            recommended_direction_id=None,
            rationale=self.reason,
            directions=(),
        )


def _design_context(
    analysis: NarrativeArchitectureAnalysis,
    guidance_genre: str | None = None,
) -> dict[str, object]:
    active = [
        {
            "component_id": component.component_id,
            "facet": component.facet.value,
            "label": component.label,
            "role": component.role.value,
            "certainty": component.certainty.value,
            "derivation": component.derivation.value,
            "rationale": component.rationale,
            "evidence": [
                {
                    "label": evidence.label,
                    "excerpt": evidence.excerpt,
                    "source_kind": evidence.source_kind,
                }
                for evidence in component.evidence
            ],
        }
        for component in analysis.components
        if component.activation is ArchitectureActivation.ACTIVE
    ]
    unresolved = [
        {
            "component_id": component.component_id,
            "facet": component.facet.value,
            "label": component.label,
            "alternatives": [alternative.label for alternative in component.alternatives],
            "rationale": component.rationale,
        }
        for component in analysis.components
        if component.certainty is ArchitectureCertainty.UNCERTAIN
    ]
    context: dict[str, object] = {
        "architecture_summary": analysis.summary,
        "active_interpretation": active,
        "consequential_unresolved_interpretation": unresolved,
        "instruction": (
            "Treat active interpretation as derived working guidance, not canon. "
            "When unresolved components are coupled and materially change the engine, target experience, "
            "payoff, or Story Identity, resolve them as distinct coherent directions rather than independent checkboxes."
        ),
    }
    if guidance_genre:
        context["author_guidance"] = {
            "genre": guidance_genre,
            "authority_status": "AUTHOR-SUPPLIED GUIDANCE / NOT ACCEPTED IDENTITY",
            "instruction": (
                "Use this genre guidance as relevant creative context while developing options. "
                "Keep it open to author review and do not treat it as accepted canon."
            ),
        }
    return context


def _architecture_summary(analysis: NarrativeArchitectureAnalysis) -> str:
    primary = [
        component.label
        for component in analysis.components
        if component.activation is ArchitectureActivation.ACTIVE and component.role.value == "primary"
    ]
    supporting = [
        component.label
        for component in analysis.components
        if component.activation is ArchitectureActivation.ACTIVE and component.role.value == "supporting"
    ]
    pieces: list[str] = []
    if primary:
        pieces.append("Primary: " + ", ".join(primary))
    if supporting:
        pieces.append("Supporting: " + ", ".join(supporting))
    return "; ".join(pieces) if pieces else analysis.summary


def _recommendation_id(
    basis: str,
    directions: tuple[DiscoveryDirection, ...],
    recommended_direction_id: str | None,
) -> str:
    payload = json.dumps(
        {
            "basis": basis,
            "directions": [direction.direction_id for direction in directions],
            "recommended": recommended_direction_id,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return f"discovery:{digest}"


def prepare_host_agent_source_discovery_request(
    *,
    workspace_id: str,
    command_id: str,
    expected_session_version: int,
    premise: str,
    analysis: NarrativeArchitectureAnalysis,
    source: LiterarySourceManifest,
    composition: WorkingComposition | None = None,
    guidance_genre: str | None = None,
) -> HostAgentRequest:
    """Prepare an exact host-agent packet for the existing source-aware Discovery contract."""
    from .literary_formalization import source_chapter_sections

    basis = discovery_basis_fingerprint(
        analysis, composition, guidance_genre, source.manifest_sha256
    )
    sections = source_chapter_sections(source)
    user = {
        "operation": "source_grounded_story_discovery",
        "workspace_id": workspace_id,
        "expected_session_version": expected_session_version,
        "author_intention": premise,
        "guidance_genre": guidance_genre,
        "source_manifest_sha256": source.manifest_sha256,
        "discovery_basis_fingerprint": basis,
        "architecture_analysis": analysis.model_dump(mode="json"),
        "working_composition": (
            composition.model_dump(mode="json") if composition is not None else None
        ),
        "studio_working_architecture": (
            source.studio_architecture.model_dump(mode="json")
            if source.studio_architecture is not None else None
        ),
        "selected_source_items": [
            {
                "item_id": item.item_id,
                "title": item.canvas_item.title,
                "content_sha256": item.content_sha256,
                "content": item.canvas_item.content,
            }
            for item in source.items
        ],
        "source_divisions": [
            {
                "chapter_index": alignment.chapter_index,
                "source_item_id": alignment.source_item_id,
                "source_heading": alignment.source_heading,
                "source_section_sha256": alignment.source_section_sha256,
                "content": text,
            }
            for alignment, text in sections
        ],
        "design_context": _design_context(analysis, guidance_genre),
    }
    system = (
        "You are Auteur's literary source reader and Story Identity collaborator. "
        "Return exactly one JSON object matching the supplied output contract. First interpret the selected source "
        "in four distinct categories: explicit meanings, supported interpretations, uncertain inferences, and "
        "proposed developments. Every claim must cite one selected source item and quote an exact contiguous passage "
        "from that item. For each supplied source division, return one chapter_reading in order, preserving its exact "
        "heading, item id, and section digest; distinguish literary function, advancing threads, character pressure, "
        "setups/payoffs, intended reader transformation, interpretation, uncertainty, and proposed development. "
        "The optional Studio Architecture snapshot is working context only, not source evidence or accepted native "
        "Identity/Structure; use it selectively, preserve open questions, and allow later author decisions to revise it. "
        "Then propose one faithful working Identity direction from the author's intention and this reading. "
        "When the source leaves a major causal or dramatic fork open, name the materially distinct alternative "
        "readings in tradeoffs or risks rather than silently collapsing them. Do not "
        "summarize the manuscript in place of interpretation, turn an inference or proposal into established fact, "
        "resolve stated uncertainty, invent an ending, enlarge the selected scope, or overwrite independent character "
        "purposes. Preserve source-established meanings and make consequential tradeoffs and risks legible. The result "
        "is for author review only: do not select or accept the Identity."
    )
    settings = {
        "operation": "source_grounded_story_discovery",
        "workspace_id": workspace_id,
        "command_id": command_id,
        "expected_session_version": expected_session_version,
        "source_manifest_sha256": source.manifest_sha256,
        "source_analysis_id": analysis.analysis_id,
        "analysis_basis_fingerprint": analysis_basis_fingerprint(analysis),
        "discovery_basis_fingerprint": basis,
    }
    user_text = json.dumps(user, ensure_ascii=False, sort_keys=True)
    output_contract = model_output_contract(HostAgentSourceDiscoveryOutput)
    return build_host_agent_request(
        candidate_id="beginner-source-discovery-" + hashlib.sha256(
            json.dumps(settings, sort_keys=True).encode("utf-8")
            + user_text.encode("utf-8")
        ).hexdigest()[:24],
        role="beginner_source_grounded_discovery",
        system=system,
        user=user_text,
        settings=settings,
        output_contract=output_contract,
    )



def without_assumed_story_type(
    identity: StoryIdentity, guidance_genre: str | None = None
) -> StoryIdentity:
    """Replace StoryType model defaults the proposer never stated.

    ``StoryType`` defaults to ``mode=tragic`` / ``genre=grimdark_fantasy`` for
    legacy compatibility. A Discovery proposal that omits them must not
    silently commit the Book to a tragic ending or a grimdark genre contract
    (T4 trial), so unstated values become ``other`` (or the guidance genre).
    """
    explicit = (
        identity.story_type.model_fields_set
        if "story_type" in identity.model_fields_set
        else set()
    )
    update: dict[str, object] = {}
    if "mode" not in explicit:
        update["mode"] = StoryMode.OTHER
    if "genre" not in explicit:
        try:
            update["genre"] = Genre(guidance_genre) if guidance_genre else Genre.OTHER
        except ValueError:
            update["genre"] = Genre.OTHER
    if not update:
        return identity
    story_type = identity.story_type.model_copy(update=update)
    changes: dict[str, object] = {"story_type": story_type}
    if story_type.genre != identity.story_type.genre:
        from auteur.genres.registry import load_genre_contract

        changes["genre_contract_snapshot"] = load_genre_contract(story_type.genre)
    return identity.model_copy(update=changes)


def host_agent_source_discovery_recommendation(
    *,
    response_text: str,
    analysis: NarrativeArchitectureAnalysis,
    source: LiterarySourceManifest,
    composition: WorkingComposition | None = None,
    guidance_genre: str | None = None,
) -> DiscoveryRecommendation:
    """Validate an agent's reading and turn it into a derived, unselected Discovery direction."""
    from .literary_formalization import source_chapter_sections

    output = HostAgentSourceDiscoveryOutput.model_validate_json(response_text)
    output = output.model_copy(
        update={
            "identity_candidate": without_assumed_story_type(
                output.identity_candidate, guidance_genre
            )
        }
    )
    if output.source_manifest_sha256 != source.manifest_sha256:
        raise ValueError("host-agent Discovery refers to a different literary source snapshot")
    sources = {item.item_id: item.canvas_item.content for item in source.items}
    output.literary_source_reading.validate_against_sources(
        sources, source_chapter_sections(source)
    )
    basis = discovery_basis_fingerprint(
        analysis, composition, guidance_genre, source.manifest_sha256
    )
    direction = DiscoveryDirection(
        direction_id="direction:" + hashlib.sha256(
            json.dumps(
                {
                    "basis": basis,
                    "identity": output.identity_candidate.model_dump(mode="json"),
                },
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()[:16],
        title=output.identity_candidate.title,
        summary=output.identity_candidate.core_answer,
        identity_candidate=output.identity_candidate,
        architecture_summary=_architecture_summary(analysis),
        tradeoffs=output.tradeoffs,
        risks=output.risks,
        source_analysis_id=analysis.analysis_id,
        source_component_ids=tuple(component.component_id for component in analysis.components),
    )
    return DiscoveryRecommendation(
        recommendation_id=_recommendation_id(basis, (direction,), None),
        source_analysis_id=analysis.analysis_id,
        source_basis_fingerprint=basis,
        status=DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE,
        recommended_direction_id=None,
        rationale=(
            "A source-grounded Story Identity proposal is ready for author review. "
            "The reading separates established meaning, interpretation, uncertainty, and proposed development. "
            "Nothing has been selected or accepted."
        ),
        directions=(direction,),
        literary_source_manifest_sha256=source.manifest_sha256,
        literary_source_reading=output.literary_source_reading,
    )


def _read_literary_source(
    client: LLMClient,
    *,
    premise: str,
    source: LiterarySourceManifest,
) -> LiterarySourceReading:
    from .literary_formalization import source_chapter_sections

    source_text = {
        item.item_id: item.canvas_item.content for item in source.items
    }
    chapter_sections = source_chapter_sections(source)
    request = LLMRequest(
        system=(
            "You are a literary reader preparing a working interpretation for an author. "
            "Return one JSON object with four arrays: explicit_meanings, supported_interpretations, "
            "uncertain_inferences, proposed_developments. Each claim has statement, evidence, "
            "source_item_ids. Evidence must be an exact contiguous quotation from one cited item. "
            "Explicit meaning is directly established by the prose. Supported interpretation is "
            "a defensible reading, not a fact. Uncertain inference must say what remains unknown. "
            "Proposed development is new and must not be attributed to the manuscript or author. "
            "Preserve distinct character purposes and open questions. Do not summarize, extract a "
            "cast list, resolve ambiguity, or prescribe a plot. Empty arrays are acceptable. "
            + (
                "Also return chapter_readings in source order, one for each supplied division. "
                "Each object has chapter_index, source_item_id, source_heading, "
                "source_section_sha256, literary_function, advancing_threads, character_pressure, "
                "setups, payoffs, reader_after, interpretation, uncertainty, proposed_developments, "
                "and evidence. Explain cumulative function and distinct character purposes, not a "
                "plot summary. Keep interpretation, uncertainty, and new proposals distinct; cite "
                "an exact quotation from that division in evidence. These are working outline "
                "readings, not accepted Structure or Scene boundaries."
                if chapter_sections
                else ""
            )
        ),
        user=json.dumps(
            {
                "author_intention": premise,
                "source_manifest_sha256": source.manifest_sha256,
                "selected_source_items": [
                    {"item_id": item.item_id, "title": item.canvas_item.title, "content": item.canvas_item.content}
                    for item in source.items
                ],
                "source_divisions": [
                    {
                        "chapter_index": alignment.chapter_index,
                        "source_item_id": alignment.source_item_id,
                        "source_heading": alignment.source_heading,
                        "source_section_sha256": alignment.source_section_sha256,
                        "content": section,
                    }
                    for alignment, section in chapter_sections
                ],
            },
            ensure_ascii=False,
        ),
        max_tokens=5500 if chapter_sections else 2500,
        temperature=0.2,
    )
    raw = client.complete(request).text.strip()
    if raw.startswith("```"):
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    reading = LiterarySourceReading.model_validate_json(raw)
    if reading.source_manifest_sha256 != source.manifest_sha256:
        raise ValueError("literary reading refers to a different source snapshot")
    reading.validate_against_sources(source_text, chapter_sections)
    return reading


class StoryDiscoveryRecommender:
    """Reuse Story Discovery search and judgment without writing files or canon."""

    def __init__(self, *, client: LLMClient, requested_candidates: int = 3) -> None:
        if requested_candidates < 2:
            raise ValueError("beginner Discovery requires at least two requested candidates")
        self.client = client
        self.requested_candidates = requested_candidates

    def recommend_from_literary_source(
        self,
        *,
        premise: str,
        analysis: NarrativeArchitectureAnalysis,
        source: LiterarySourceManifest,
        composition: WorkingComposition | None = None,
        guidance_genre: str | None = None,
    ) -> DiscoveryRecommendation:
        """Prepare one source-grounded Identity direction without auto-selecting it."""
        basis = discovery_basis_fingerprint(
            analysis, composition, guidance_genre, source.manifest_sha256
        )
        reading: LiterarySourceReading | None = None
        try:
            reading = _read_literary_source(
                self.client, premise=premise, source=source
            )
            context = _design_context(analysis, guidance_genre)
            context["literary_source_reading"] = {
                "authority": "WORKING INTERPRETATION / NOT ACCEPTED IDENTITY",
                "source_manifest_sha256": source.manifest_sha256,
                "explicit_meanings": [item.model_dump(mode="json") for item in reading.explicit_meanings],
                "supported_interpretations": [item.model_dump(mode="json") for item in reading.supported_interpretations],
                "uncertain_inferences": [item.model_dump(mode="json") for item in reading.uncertain_inferences],
                "proposed_developments": [item.model_dump(mode="json") for item in reading.proposed_developments],
                "current_working_composition": [
                    {
                        "category": dimension.category.value,
                        "label": dimension.label,
                        "status": dimension.status.value,
                        "author_rationale": dimension.author_rationale,
                    }
                    for dimension in (composition.dimensions if composition is not None else ())
                    if dimension.activation.value == "ACTIVE"
                ],
                "instruction": (
                    "Compose one faithful working StoryIdentity for the existing undertaking. "
                    "Preserve explicit meanings and distinguish interpretation from uncertainty. "
                    "Do not turn proposed developments into facts, enlarge the literary scope, or "
                    "invent a new ending. Leave unresolved meanings open in open_questions."
                ),
            }
            if source.studio_architecture is not None:
                context["studio_working_architecture"] = {
                    "authority_status": source.studio_architecture.authority_status,
                    "canvas_id": source.studio_architecture.canvas_id,
                    "canvas_revision": source.studio_architecture.canvas_revision,
                    "candidate_request_sha256": source.studio_architecture.candidate_request_sha256,
                    "candidate_sha256": source.studio_architecture.candidate_sha256,
                    "candidate": source.studio_architecture.candidate,
                    "instruction": (
                        "Use this prior Studio Architecture as optional working interpretation, not as source-established "
                        "meaning or accepted native Identity/Structure. Preserve its useful intentions, but allow the "
                        "source reading and current author intention to revise or reject it."
                    ),
                }
            result = handle_identity_recommend(
                client=self.client,
                premise_text=premise,
                recommend_mode="open_ended",
                candidates_count=1,
                discovery_lenses=["faithful_to_input"],
                strict_candidate_count=True,
                design_context=context,
            )
        except (RetriableError, ValueError):
            result = None

        if result is None or not result.is_success or not isinstance(result.data, RecommendOpenEndedData) or not result.data.candidates:
            return DiscoveryRecommendation(
                recommendation_id=f"discovery:unavailable:{basis[:16]}",
                source_analysis_id=analysis.analysis_id,
                source_basis_fingerprint=basis,
                status=DiscoveryRecommendationStatus.UNAVAILABLE,
                recommended_direction_id=None,
                rationale="Source-grounded Identity preparation is temporarily unavailable; the selected source remains preserved.",
                directions=(),
                literary_source_manifest_sha256=source.manifest_sha256,
                literary_source_reading=reading,
            )

        candidate = result.data.candidates[0]
        direction = DiscoveryDirection(
            direction_id=f"direction:{candidate.candidate_id}",
            title=candidate.identity.title,
            summary=candidate.identity.core_answer,
            identity_candidate=without_assumed_story_type(candidate.identity, guidance_genre),
            architecture_summary=_architecture_summary(analysis),
            tradeoffs=tuple(candidate.candidate.tradeoffs),
            risks=tuple(candidate.candidate.risks),
            source_analysis_id=analysis.analysis_id,
            source_component_ids=tuple(item.component_id for item in analysis.components),
        )
        return DiscoveryRecommendation(
            recommendation_id=_recommendation_id(basis, (direction,), None),
            source_analysis_id=analysis.analysis_id,
            source_basis_fingerprint=basis,
            status=DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE,
            recommended_direction_id=None,
            rationale=(
                "A source-grounded Story Identity proposal is ready for author review. "
                "The reading below separates what the manuscript states from interpretation, "
                "uncertainty, and newly proposed development. Nothing has been accepted."
            ),
            directions=(direction,),
            literary_source_manifest_sha256=source.manifest_sha256,
            literary_source_reading=reading,
        )

    def recommend(
        self,
        *,
        premise: str,
        analysis: NarrativeArchitectureAnalysis,
        guidance_genre: str | None = None,
    ) -> DiscoveryRecommendation:
        basis = discovery_basis_fingerprint(analysis, None, guidance_genre)
        try:
            result = handle_identity_recommend(
                client=self.client,
                premise_text=premise,
                recommend_mode="open_ended",
                candidates_count=self.requested_candidates,
                strict_candidate_count=False,
                design_context=_design_context(analysis, guidance_genre),
            )
        except RetriableError:
            result = None

        if result is None or not result.is_success or not isinstance(result.data, RecommendOpenEndedData):
            return DiscoveryRecommendation(
                recommendation_id=f"discovery:unavailable:{basis[:16]}",
                source_analysis_id=analysis.analysis_id,
                source_basis_fingerprint=basis,
                status=DiscoveryRecommendationStatus.UNAVAILABLE,
                recommended_direction_id=None,
                rationale="Rich story-direction search is temporarily unavailable.",
                directions=(),
            )

        candidate_outputs = result.data.candidates
        if not candidate_outputs:
            return DiscoveryRecommendation(
                recommendation_id=f"discovery:unavailable:{basis[:16]}",
                source_analysis_id=analysis.analysis_id,
                source_basis_fingerprint=basis,
                status=DiscoveryRecommendationStatus.UNAVAILABLE,
                recommended_direction_id=None,
                rationale="Rich story-direction search is temporarily unavailable.",
                directions=(),
            )

        try:
            judgment = recommend_candidate_outputs(
                client=self.client,
                premise_text=premise,
                candidate_outputs=candidate_outputs,
                requested_candidates=self.requested_candidates,
                genre=None,
                medium=None,
                mode=None,
            )
        except (RetriableError, ValueError):
            return DiscoveryRecommendation(
                recommendation_id=f"discovery:unavailable:{basis[:16]}",
                source_analysis_id=analysis.analysis_id,
                source_basis_fingerprint=basis,
                status=DiscoveryRecommendationStatus.UNAVAILABLE,
                recommended_direction_id=None,
                rationale="Rich story-direction search is temporarily unavailable.",
                directions=(),
            )

        candidate_to_direction = {
            candidate.candidate_id: f"direction:{candidate.candidate_id}"
            for candidate in candidate_outputs
        }
        architecture_summary = _architecture_summary(analysis)
        source_component_ids = tuple(component.component_id for component in analysis.components)
        directions = tuple(
            DiscoveryDirection(
                direction_id=candidate_to_direction[candidate.candidate_id],
                title=candidate.identity.title,
                summary=candidate.identity.core_answer,
                identity_candidate=candidate.identity,
                architecture_summary=architecture_summary,
                tradeoffs=tuple(candidate.candidate.tradeoffs),
                risks=tuple(candidate.candidate.risks),
                source_analysis_id=analysis.analysis_id,
                source_component_ids=source_component_ids,
            )
            for candidate in candidate_outputs
        )
        recommended_direction_id = (
            candidate_to_direction[judgment.recommended_candidate_id]
            if judgment.recommended_candidate_id is not None
            else None
        )
        status = (
            DiscoveryRecommendationStatus.READY
            if judgment.status == "recommended"
            else DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE
        )
        recommendation_id = _recommendation_id(
            basis,
            directions,
            recommended_direction_id,
        )
        return DiscoveryRecommendation(
            recommendation_id=recommendation_id,
            source_analysis_id=analysis.analysis_id,
            source_basis_fingerprint=basis,
            status=status,
            recommended_direction_id=recommended_direction_id,
            rationale=judgment.rationale,
            directions=directions,
        )


_GENRE_BY_LABEL: dict[str, Genre] = {
    "Mystery": Genre.MYSTERY,
    "Thriller": Genre.THRILLER,
    "Horror": Genre.HORROR,
    "Romance": Genre.ROMANCE,
    "Superhero fiction": Genre.OTHER,
    "Speculative fiction": Genre.OTHER,
}


@dataclass(frozen=True)
class _DirectionTemplate:
    title: str
    core_answer: str
    target_experience: str
    want: str
    resistance: str
    conflict: str
    stakes: str
    change: str
    genre: Genre
    tradeoff: str | None = None
    risk: str | None = None


_ENGINE_TEMPLATES: dict[str, _DirectionTemplate] = {
    "Interpreting an incomplete chart": _DirectionTemplate(
        title="What the chart leaves blank",
        core_answer=(
            "The {chart}'s gaps can carry a fair question about what the records support, without deciding why "
            "the chart changed or what its missing entries mean."
        ),
        target_experience="curiosity",
        want="Understand what the {chart}'s visible gaps can support.",
        resistance=(
            "The {chart} is incomplete, while its cause remains unestablished."
        ),
        conflict=(
            "The wish for a complete explanation against the limit of what the {chart} actually shows."
        ),
        stakes=(
            "Whether anyone can rely on the {chart} without claiming more than its entries establish."
        ),
        change=(
            "They decide what can be trusted about the incomplete {chart} while leaving its cause open."
        ),
        genre=Genre.OTHER,
        tradeoff=(
            "Chart-first: keeps visible evidence and curiosity central; the relationship matters through decisions "
            "about what that evidence means."
        ),
        risk=(
            "If the missing entries offer no observable pattern, this focus may leave the chart's mystery without a "
            "fair clue."
        ),
    ),
    "Investigation and revelation": _DirectionTemplate(
        title="The unraveling case",
        core_answer="The truth will surface, and knowing it will cost the protagonist something.",
        target_experience="curiosity",
        want="Uncover what actually happened.",
        resistance="The truth is buried under misdirection and self-protection.",
        conflict="The need for certainty against the cost of exposure.",
        stakes="The protagonist's judgment of someone they trusted.",
        change="The protagonist accepts an unwelcome truth and acts on it.",
        genre=Genre.MYSTERY,
    ),
    "Escalating danger and pursuit": _DirectionTemplate(
        title="The closing net",
        core_answer="Survival depends on staying ahead of a threat that keeps getting closer.",
        target_experience="suspense",
        want="Escape or stop the threat before it reaches them.",
        resistance="The pursuer anticipates every move.",
        conflict="Flight against the need to turn and fight.",
        stakes="The protagonist's life and the safety of those with them.",
        change="The protagonist stops running and confronts the threat.",
        genre=Genre.THRILLER,
    ),
    "Dread and confrontation with the monstrous": _DirectionTemplate(
        title="What waits in the dark",
        core_answer="The horror must be faced, and facing it will change who the protagonist is.",
        target_experience="dread",
        want="Survive and understand the horror.",
        resistance="The horror exploits the protagonist's fear and denial.",
        conflict="Denial against the necessity of confrontation.",
        stakes="The protagonist's sanity and the safety of the community.",
        change="The protagonist confronts the horror and is remade by it.",
        genre=Genre.HORROR,
    ),
    "Desire, courtship, and commitment": _DirectionTemplate(
        title="The choice of the heart",
        core_answer="Love becomes real only when it is chosen against something that matters.",
        target_experience="longing",
        want="Win or keep the love that matters.",
        resistance="Circumstance, pride, or a rival blocks the union.",
        conflict="Desire against the cost of commitment.",
        stakes="The protagonist's chance at lasting intimacy.",
        change="The protagonist chooses love with open eyes.",
        genre=Genre.ROMANCE,
    ),
    "Public/private identity pressure": _DirectionTemplate(
        title="The double life at the breaking point",
        core_answer="The public self and the private self can no longer both be protected.",
        target_experience="tension",
        want="Protect the people and the identity that depend on the protagonist.",
        resistance="Every choice exposes one self to save the other.",
        conflict="Public duty against private truth.",
        stakes="The protagonist's identity and the trust of those closest.",
        change="The protagonist accepts that the two selves must become one.",
        genre=Genre.OTHER,
    ),
    "Wonder, rules of the fantastic, and consequence": _DirectionTemplate(
        title="The price of the impossible",
        core_answer="The fantastic obeys rules, and every use of it demands a price.",
        target_experience="wonder",
        want="Master or survive the rules of the fantastic.",
        resistance="The rules exact costs the protagonist cannot foresee.",
        conflict="Ambition against the consequences of power.",
        stakes="The protagonist's world and the order that holds it together.",
        change="The protagonist accepts the price and chooses what to spend it on.",
        genre=Genre.OTHER,
    ),
}

_GENERIC_INNER_TEMPLATE = _DirectionTemplate(
    title="The inward cost",
    core_answer="The real battle is what the protagonist must become to see it through.",
    target_experience="dread",
    want="Resolve the pressure without losing themselves.",
    resistance="The protagonist's own fear and self-protection.",
    conflict="The need to act against the fear of what acting will cost.",
    stakes="The protagonist's sense of who they are.",
    change="The protagonist accepts a changed self to move forward.",
    genre=Genre.OTHER,
)

_GENERIC_OUTWARD_TEMPLATE = _DirectionTemplate(
    title="The outward reckoning",
    core_answer="The pressure must be answered in the world, not only inside the protagonist.",
    target_experience="tension",
    want="Change the situation that is closing in.",
    resistance="The world pushes back harder with every move.",
    conflict="The cost of acting against the cost of doing nothing.",
    stakes="The protagonist's place in the world they are trying to change.",
    change="The protagonist acts and accepts the consequences in the open.",
    genre=Genre.OTHER,
)

_RELATIONSHIP_TEMPLATE = _DirectionTemplate(
    title="Trust on trial",
    core_answer="The relationship cannot survive without the truth, and the truth may end it.",
    target_experience="jealous uncertainty",
    want="Know whether the person they love can be trusted.",
    resistance="Evidence and doubt keep reinterpreting every intimacy.",
    conflict="Love against the demand for certainty.",
    stakes="The relationship and the protagonist's ability to trust again.",
    change="The protagonist chooses what to believe and lives with the cost.",
    genre=Genre.OTHER,
)

_TRUST_SHARING_TEMPLATE = _DirectionTemplate(
    title="A choice about what to share",
    core_answer=(
        "Trust and sharing become a choice about {focus}, leaving its cause and any private needs unresolved."
    ),
    target_experience="curiosity",
    want="Decide what to trust and share about {focus}.",
    resistance="Some information about {focus} remains unestablished.",
    conflict=(
        "Make a shared choice without turning missing information about {focus} into a claim about its cause or "
        "either person's motive."
    ),
    stakes=(
        "Whether trust can support a hopeful choice while some information about {focus} remains unknown."
    ),
    change=(
        "They choose what to share and trust now, without claiming to know what remains outside the record."
    ),
    genre=Genre.OTHER,
    tradeoff=(
        "Relationship-first: gives trust and sharing immediate weight, with less emphasis on explaining {focus}."
    ),
    risk=(
        "Keep {focus} materially involved in their choice so trust and sharing do not become abstract."
    ),
)


def _chart_reference(premise: str) -> str:
    lowered = premise.casefold()
    return next(
        (reference for reference in ("wind chart", "tide chart", "weather chart", "route chart")
         if reference in lowered),
        "chart",
    )


def _focus_reference(premise: str) -> str:
    lowered = premise.casefold()
    if "chart" not in lowered:
        return "the shared situation"
    chart = _chart_reference(premise)
    if any(signal in lowered for signal in ("incomplete", "blank", "gap", "missing", "changed")):
        return f"the incomplete {chart}"
    return f"the {chart}"


def _materialize_template(template: _DirectionTemplate, premise: str) -> _DirectionTemplate:
    values = {
        name: value.format(chart=_chart_reference(premise), focus=_focus_reference(premise))
        if isinstance(value, str)
        else value
        for name, value in vars(template).items()
    }
    return replace(template, **values)


_IDENTITY_TEMPLATE = _DirectionTemplate(
    title="The exposed self",
    core_answer="The hidden self cannot stay hidden, and exposure rewrites every relationship.",
    target_experience="tension",
    want="Control when and how the truth about them comes out.",
    resistance="The world is already closing in on the secret.",
    conflict="Secrecy against the freedom of being known.",
    stakes="The protagonist's safety and the people tied to the secret.",
    change="The protagonist chooses to be known rather than protected.",
    genre=Genre.OTHER,
)


def _identity_from_template(
    template: _DirectionTemplate,
    genre: Genre,
    experience_override: str | None = None,
    source_premise: str = "",
) -> StoryIdentity:
    premise = source_premise.strip()
    # The deterministic template cannot paraphrase the source without inference.
    return StoryIdentity(
        title=template.title,
        core_answer=premise or template.core_answer,
        story_type=StoryType(genre=genre, mode=StoryMode.OTHER),
        target_experience=TargetExperience(
            primary=experience_override or template.target_experience,
            progression="rising",
            avoid=[],
        ),
        central_engine=HighLevelCentralEngine(
            want=template.want,
            resistance=template.resistance,
            conflict=template.conflict,
            stakes=template.stakes,
            change=template.change,
        ),
        recommendation_mode=RecommendationMode.OPEN_ENDED,
    )


def _explicit_experience_override(premise: str) -> str | None:
    lowered = premise.casefold()
    experiences = (
        "wonder",
        "curiosity",
        "suspense",
        "dread",
        "tension",
        "unease",
        "hope",
    )
    matches = [
        (position, experience)
        for experience in experiences
        for marker in (
            f"i want {experience}",
            f"i want to feel {experience}",
            f"i want readers to feel {experience}",
        )
        if (position := lowered.find(marker)) >= 0
    ]
    return min(matches)[1] if matches else None


class DeterministicDiscoveryRecommender:
    """Bounded curated story directions used when rich search is unavailable.

    Deterministic Curated Mode: directions are derived from the active working
    architecture and author-supplied genre guidance with curated templates,
    never from model inference. No recommendation is manufactured; the author
    chooses the direction.
    """

    def recommend(
        self,
        *,
        premise: str,
        analysis: NarrativeArchitectureAnalysis,
        guidance_genre: str | None = None,
    ) -> DiscoveryRecommendation:
        basis = discovery_basis_fingerprint(analysis, None, guidance_genre)
        active = tuple(
            component
            for component in analysis.components
            if component.activation is ArchitectureActivation.ACTIVE
        )
        engine_component = next(
            (
                component
                for component in active
                if component.facet is ArchitectureFacet.NARRATIVE_ENGINE
                and component.role is ArchitectureRole.PRIMARY
            ),
            None,
        )
        genre_component = next(
            (
                component
                for component in active
                if component.facet is ArchitectureFacet.GENRE_CONSTELLATION
                and component.role is ArchitectureRole.PRIMARY
            ),
            None,
        )
        relationship_component = next(
            (component for component in active if component.facet is ArchitectureFacet.RELATIONSHIP_DYNAMIC),
            None,
        )
        identity_component = next(
            (
                component
                for component in active
                if component.facet in (ArchitectureFacet.SETTING_WORLD, ArchitectureFacet.TROPE_FAMILY)
            ),
            None,
        )

        engine_template = _ENGINE_TEMPLATES.get(engine_component.label) if engine_component else None
        primary_genre = engine_template.genre if engine_template is not None else Genre.OTHER
        if primary_genre is Genre.OTHER and guidance_genre:
            try:
                primary_genre = Genre(guidance_genre.casefold())
            except ValueError:
                pass
        if genre_component is not None:
            primary_genre = _GENRE_BY_LABEL.get(genre_component.label, primary_genre)

        frames: list[tuple[object | None, _DirectionTemplate]] = []
        if engine_component is not None:
            frames.append((engine_component, engine_template or _GENERIC_OUTWARD_TEMPLATE))
        if relationship_component is not None:
            relationship_template = (
                _RELATIONSHIP_TEMPLATE
                if relationship_component.label == "Relationship betrayal"
                else _TRUST_SHARING_TEMPLATE
            )
            frames.append((relationship_component, relationship_template))
        if identity_component is not None:
            frames.append((identity_component, _IDENTITY_TEMPLATE))
        if len(frames) < 2:
            frames.append((None, _GENERIC_INNER_TEMPLATE))
        if len(frames) < 2:
            frames.append((None, _GENERIC_OUTWARD_TEMPLATE))

        architecture_summary = _architecture_summary(analysis)
        # Preserve a relationship direction's emotional promise. Otherwise,
        # keep deterministic Mystery candidates on the genre's curiosity-led
        # reader experience instead of inheriting a generic template's dread.
        experience_override = _explicit_experience_override(premise) or (
            "jealous uncertainty"
            if relationship_component is not None and relationship_component.label == "Relationship betrayal"
            else "curiosity" if primary_genre in {Genre.MYSTERY, Genre.COZY_MYSTERY}
            else None
        )
        directions: list[DiscoveryDirection] = []
        for component, template in frames:
            template = _materialize_template(template, premise)
            source_ids = (
                tuple(item.component_id for item in active)
                if component is None
                else (component.component_id,)
            )
            digest = hashlib.sha256(f"{basis}|{template.title}".encode("utf-8")).hexdigest()[:16]
            identity_candidate = _identity_from_template(
                template,
                primary_genre,
                experience_override,
                source_premise=premise,
            )
            summary = identity_candidate.core_answer
            if premise.strip():
                summary = f"{premise.strip()}\n\nPossible focus: {template.core_answer}"
            directions.append(
                DiscoveryDirection(
                    direction_id=f"direction:{digest}",
                    title=template.title,
                    summary=summary,
                    identity_candidate=identity_candidate,
                    architecture_summary=architecture_summary,
                    tradeoffs=(template.tradeoff or template.resistance,),
                    risks=(template.risk or template.conflict,),
                    source_analysis_id=analysis.analysis_id,
                    source_component_ids=source_ids,
                )
            )

        return DiscoveryRecommendation(
            recommendation_id=_recommendation_id(basis, tuple(directions), None),
            source_analysis_id=analysis.analysis_id,
            source_basis_fingerprint=basis,
            status=DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE,
            recommended_direction_id=None,
            rationale=(
                "Deterministic curated directions derived from the current working "
                "architecture and retaining the supplied premise; choose the "
                "direction this story should take."
            ),
            directions=tuple(directions),
        )
