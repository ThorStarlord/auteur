from __future__ import annotations

import pytest

from auteur.beginner.discovery import StoryDiscoveryRecommender, UnavailableDiscoveryRecommender
from auteur.beginner.discovery_models import DiscoveryRecommendationStatus
from auteur.beginner.literary_formalization import build_literary_source_manifest
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas
from auteur.llm import LLMRequest, RetriableError
from tests.fixtures.beginner_hybrid_mystery import (
    HYBRID_ANALYSIS,
    HYBRID_MYSTERY_PREMISE,
    HybridStoryDiscoveryClient,
)


def test_beginner_discovery_returns_one_recommended_direction_and_real_alternatives() -> None:
    scripted_client = HybridStoryDiscoveryClient()
    service = StoryDiscoveryRecommender(client=scripted_client)
    result = service.recommend(premise=HYBRID_MYSTERY_PREMISE, analysis=HYBRID_ANALYSIS)
    assert result.status is DiscoveryRecommendationStatus.READY
    assert result.recommended_direction_id is not None
    assert len(result.directions) >= 2
    recommended = result.direction(result.recommended_direction_id)
    assert recommended.identity_candidate.story_type.genre.value == "mystery"
    assert "superhero" in recommended.architecture_summary.casefold()
    assert result.authority_status == "DERIVED / NOT CANON"


def test_discovery_unavailable_does_not_invent_story_directions() -> None:
    result = UnavailableDiscoveryRecommender(
        reason="No reasoning provider configured."
    ).recommend(premise=HYBRID_MYSTERY_PREMISE, analysis=HYBRID_ANALYSIS)
    assert result.status is DiscoveryRecommendationStatus.UNAVAILABLE
    assert result.directions == ()
    assert result.recommended_direction_id is None


class AlwaysRetriableErrorClient:
    def complete(self, request: LLMRequest):
        del request
        raise RetriableError("provider unavailable")


def test_story_discovery_provider_failure_returns_unavailable() -> None:
    service = StoryDiscoveryRecommender(client=AlwaysRetriableErrorClient())
    result = service.recommend(
        premise=HYBRID_MYSTERY_PREMISE,
        analysis=HYBRID_ANALYSIS,
    )
    assert result.status is DiscoveryRecommendationStatus.UNAVAILABLE
    assert result.recommended_direction_id is None
    assert result.directions == ()
    assert "temporarily unavailable" in result.rationale.casefold()


def test_design_context_marks_analysis_as_derived_not_canon() -> None:
    client = HybridStoryDiscoveryClient()
    StoryDiscoveryRecommender(client=client).recommend(
        premise=HYBRID_MYSTERY_PREMISE,
        analysis=HYBRID_ANALYSIS,
    )
    generation_request = client.calls[0]
    assert "derived working guidance, not canon" in generation_request.system.casefold()
    assert "erotic betrayal melodrama" in generation_request.system.casefold()


def test_design_context_carries_author_genre_guidance_without_accepting_it() -> None:
    client = HybridStoryDiscoveryClient()
    StoryDiscoveryRecommender(client=client).recommend(
        premise=HYBRID_MYSTERY_PREMISE,
        analysis=HYBRID_ANALYSIS,
        guidance_genre="mystery",
    )
    generation_request = client.calls[0]
    assert '"genre": "mystery"' in generation_request.system.casefold()
    assert "author-supplied guidance / not accepted identity" in generation_request.system.casefold()


def test_literary_source_reading_separates_claim_types_and_requires_verbatim_sources() -> None:
    import json

    from auteur.beginner.discovery import _read_literary_source
    from auteur.llm import LLMResponse

    canvas = WorkingCanvas(
        canvas_id="source-reading",
        revision=2,
        items=[
            CanvasItem(
                id="manuscript", kind="scene", title="Full manuscript",
                content="Sorrel checks the old plate. The city remains unknown.",
            )
        ],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    source = build_literary_source_manifest(
        canvas, expected_revision=2, item_ids=["manuscript"], scope="book"
    )

    class Reader:
        request = None

        def complete(self, request):
            self.request = request
            return LLMResponse(
                text=json.dumps({
                    "source_manifest_sha256": source.manifest_sha256,
                    "explicit_meanings": [{
                        "statement": "Sorrel examines an old plate.",
                        "evidence": "Sorrel checks the old plate.",
                        "source_item_ids": ["manuscript"],
                    }],
                    "supported_interpretations": [],
                    "uncertain_inferences": [{
                        "statement": "The city is not yet identified.",
                        "evidence": "The city remains unknown.",
                        "source_item_ids": ["manuscript"],
                    }],
                    "proposed_developments": [],
                }), input_tokens=1, output_tokens=1,
            )

    reader = Reader()
    result = _read_literary_source(
        reader, premise="Keep the city unknown for now.", source=source
    )

    assert len(result.explicit_meanings) == 1
    assert len(result.uncertain_inferences) == 1
    assert result.supported_interpretations == ()
    assert "Keep the city unknown for now." in reader.request.user
    assert "The city remains unknown." in reader.request.user

    from auteur.beginner.discovery_models import LiterarySourceClaim, LiterarySourceReading

    malformed = LiterarySourceReading(
        source_manifest_sha256=source.manifest_sha256,
        explicit_meanings=(LiterarySourceClaim(
            statement="Unsupported claim.", evidence="not in source",
            source_item_ids=("manuscript",),
        ),),
    )
    with pytest.raises(ValueError, match="quote a selected source verbatim"):
        malformed.validate_against_sources({"manuscript": canvas.items[0].content})
    with pytest.raises(ValueError, match="at most 1 item"):
        LiterarySourceClaim(
            statement="The same quote is attributed to two sections.",
            evidence="The city remains unknown.",
            source_item_ids=("manuscript", "another-section"),
        )


def test_source_grounded_discovery_keeps_snapshot_identity_when_provider_is_unavailable() -> None:
    from auteur.beginner.discovery import StoryDiscoveryRecommender
    from auteur.beginner.literary_formalization import build_literary_source_manifest
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas

    canvas = WorkingCanvas(
        canvas_id="source-unavailable",
        revision=1,
        items=[CanvasItem(id="story", kind="scene", title="Story", content="A sourced literary work.")],
        positions={"story": CanvasPosition(x=0, y=0)},
    )
    source = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["story"], scope="book"
    )

    result = StoryDiscoveryRecommender(client=AlwaysRetriableErrorClient()).recommend_from_literary_source(
        premise="Preserve the work's open ending.",
        analysis=HYBRID_ANALYSIS,
        source=source,
    )

    assert result.status is DiscoveryRecommendationStatus.UNAVAILABLE
    assert result.directions == ()
    assert result.literary_source_manifest_sha256 == source.manifest_sha256


def test_source_grounded_discovery_proposes_identity_from_reading_without_selecting_it(monkeypatch) -> None:
    import json

    import auteur.beginner.discovery as discovery
    from auteur.beginner.discovery import StoryDiscoveryRecommender
    from auteur.beginner.discovery_models import DiscoveryRecommendationStatus
    from auteur.beginner.literary_formalization import build_literary_source_manifest
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas
    from auteur.cli_handlers import CandidateOutput, HandlerResult, RecommendOpenEndedData
    from auteur.identity import BestBasis, StoryIdentity, StoryIdentityCandidate
    from auteur.llm import LLMResponse

    canvas = WorkingCanvas(
        canvas_id="source-grounded",
        revision=3,
        items=[CanvasItem(
            id="manuscript", kind="scene", title="V. The returning door",
            content="The Gate remains a question; the station is not a restored route.",
        )],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    source = build_literary_source_manifest(
        canvas, expected_revision=3, item_ids=["manuscript"], scope="book"
    )
    reading_payload = {
        "source_manifest_sha256": source.manifest_sha256,
        "explicit_meanings": [{
            "statement": "The Gate remains unresolved.",
            "evidence": "The Gate remains a question",
            "source_item_ids": ["manuscript"],
        }],
        "supported_interpretations": [],
        "uncertain_inferences": [],
        "proposed_developments": [],
    }

    class Reader:
        def complete(self, request):
            assert "The Gate remains a question" in request.user
            return LLMResponse(text=json.dumps(reading_payload), input_tokens=1, output_tokens=1)

    candidate_metadata = StoryIdentityCandidate(
        candidate_id="candidate_1", path="", label="Faithful to source",
        best_basis=BestBasis.FAITHFUL_TO_INPUT, lens="emotional_payoff",
        lens_rationale="Preserve the source", recommendation_summary="The Gate remains a question.",
        validation_status="valid", content_hash="sha256:" + "a" * 64,
    )
    identity = StoryIdentity.model_validate({
        "title": "The Gate Remains a Question",
        "core_answer": "Sorrel follows an archival lead that makes the lost capital more imaginable without proving its location or route.",
        "story_type": {
            "medium": "short_story", "mode": "adventure", "genre": "other",
            "subgenres": [], "length_class": "short_story",
        },
        "target_experience": {
            "primary": "wonder", "progression": "expectation to uncertainty to wonder", "avoid": [],
        },
        "central_engine": {
            "want": "Understand what the new Gate name contributes to the search.",
            "resistance": "The surviving records cannot verify a location or usable route.",
            "conflict": "The desire for a destination meets careful but incomplete evidence.",
            "stakes": "Whether the search expands into a credible possibility or a false certainty.",
            "change": "Sorrel carries forward a richer question while leaving the capital unresolved.",
        },
        "recommendation_mode": "open_ended",
        "best_basis": "faithful_to_input",
        "open_questions": ["Where was the Gate of Blue Rain?", "Does a usable route remain?"],
    })
    output = CandidateOutput(
        candidate_id="candidate_1", yaml_content="title: source-grounded",
        identity=identity, candidate=candidate_metadata,
    )
    payload = RecommendOpenEndedData(
        candidates=[output], rec_set=None, comparison_lines=[]
    )
    generation_context = {}

    def generate(**kwargs):
        generation_context.update(kwargs)
        return HandlerResult.success(payload)

    monkeypatch.setattr(discovery, "handle_identity_recommend", generate)

    result = StoryDiscoveryRecommender(client=Reader()).recommend_from_literary_source(
        premise="Preserve the unresolved Gate and the finite undertaking.",
        analysis=HYBRID_ANALYSIS,
        source=source,
    )

    assert result.status is DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE
    assert result.recommended_direction_id is None
    assert result.selected_direction_id is None
    assert result.literary_source_manifest_sha256 == source.manifest_sha256
    assert result.literary_source_reading.explicit_meanings[0].evidence == "The Gate remains a question"
    assert result.directions[0].identity_candidate is identity
    context = generation_context["design_context"]["literary_source_reading"]
    assert context["source_manifest_sha256"] == source.manifest_sha256
    assert "The Gate remains a question" in json.dumps(context)
    assert generation_context["premise_text"] == "Preserve the unresolved Gate and the finite undertaking."
    assert generation_context["discovery_lenses"] == ["faithful_to_input"]


def test_deterministic_discovery_offers_distinct_directions_without_a_recommendation() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = (
        "A disgraced superhero learns her old partner may have caused the disaster "
        "she was blamed for."
    )
    analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
    result = DeterministicDiscoveryRecommender().recommend(premise=premise, analysis=analysis)
    assert result.status is DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE
    assert result.recommended_direction_id is None
    assert len(result.directions) >= 2
    conflicts = [direction.identity_candidate.central_engine.conflict for direction in result.directions]
    assert len(set(conflicts)) == len(conflicts)
    assert result.authority_status == "DERIVED / NOT CANON"


def test_deterministic_discovery_preserves_the_supplied_premise_in_each_direction() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = (
        "Before the winter ferry launches, Lysa must discover who altered the harbor "
        "wind chart; keep the culprit, chart mechanism, and ending open."
    )
    analysis = DeterministicArchitectureAnalyzer().analyze(
        premise=premise,
        source_provenance=(),
    )

    result = DeterministicDiscoveryRecommender().recommend(
        premise=premise,
        analysis=analysis,
    )

    assert len(result.directions) >= 2
    assert all(direction.summary.startswith(premise) for direction in result.directions)
    assert all("\n\nPossible focus: " in direction.summary for direction in result.directions)
    assert len({direction.summary for direction in result.directions}) == len(result.directions)
    assert all(direction.identity_candidate.core_answer == premise for direction in result.directions)
    proposed_actions = {
        direction.identity_candidate.central_engine.want
        for direction in result.directions
    }
    assert len(proposed_actions) >= 2


def test_deterministic_discovery_uses_guidance_genre_for_generic_identity_candidates() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = "Before the winter ferry launches, Lysa must discover who altered the harbor wind chart."
    analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
    result = DeterministicDiscoveryRecommender().recommend(
        premise=premise,
        analysis=analysis,
        guidance_genre="mystery",
    )

    assert all(
        direction.identity_candidate.story_type.genre.value == "mystery"
        for direction in result.directions
    )


def test_deterministic_discovery_candidate_identity_is_valid() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    for premise in (
        "A detective investigates a locked room murder.",
        "Two rival pastry chefs fall in love while saving a bakery.",
        "A quiet afternoon.",
    ):
        analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
        result = DeterministicDiscoveryRecommender().recommend(premise=premise, analysis=analysis)
        assert len(result.directions) >= 2
        for direction in result.directions:
            errors = [
                diagnostic
                for diagnostic in direction.identity_candidate.validate_identity()
                if diagnostic.severity.value == "error"
            ]
            assert errors == [], f"{premise}: {[d.message for d in errors]}"


def test_deterministic_mystery_direction_uses_curiosity_target_experience() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = (
        "I want a mystery about two former ferry partners and a wind chart that is no longer complete. "
        "I want curiosity and a hopeful turn, but I have not decided why the chart changed."
    )
    analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
    result = DeterministicDiscoveryRecommender().recommend(
        premise=premise,
        analysis=analysis,
        guidance_genre="mystery",
    )

    chart_component = next(
        component
        for component in analysis.components
        if component.facet.value == "narrative_engine"
    )
    mystery_direction = next(
        direction
        for direction in result.directions
        if chart_component.component_id in direction.source_component_ids
    )
    assert mystery_direction.identity_candidate.target_experience.primary == "curiosity"


def test_deterministic_generic_mystery_alternatives_use_curiosity_target_experience() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = (
        "I want a mystery about two former ferry partners and a wind chart that is no longer complete. "
        "I want curiosity and a hopeful turn, but I have not decided why the chart changed."
    )
    analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
    result = DeterministicDiscoveryRecommender().recommend(
        premise=premise,
        analysis=analysis,
        guidance_genre="mystery",
    )

    assert all(
        direction.identity_candidate.target_experience.primary == "curiosity"
        for direction in result.directions
    )

def test_deterministic_discovery_grounds_chart_and_trust_refinement_in_distinct_directions() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = (
        "After seeing the options, I want the wind chart and old ferry partnership to matter together. "
        "Keep the story focused on how they decide what to trust and share, not on identifying a culprit. "
        "Let the ending be hopeful without settling why the chart is incomplete or what each partner privately needs."
    )
    analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
    labels = {component.label for component in analysis.components}

    assert "Interpreting an incomplete chart" in labels
    assert "Relationship trust and sharing" in labels

    result = DeterministicDiscoveryRecommender().recommend(
        premise=premise,
        analysis=analysis,
        guidance_genre="mystery",
    )

    assert result.status is DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE
    assert result.recommended_direction_id is None
    assert len(result.directions) == 2
    assert all(direction.source_component_ids for direction in result.directions)
    assert len({direction.identity_candidate.central_engine.want for direction in result.directions}) == 2

    chart_direction, sharing_direction = result.directions
    assert chart_direction.identity_candidate.target_experience.primary == "curiosity"
    assert sharing_direction.identity_candidate.target_experience.primary == "curiosity"
    assert all(direction.identity_candidate.story_type.genre.value == "mystery" for direction in result.directions)
    assert all(direction.identity_candidate.core_answer == premise for direction in result.directions)
    assert "wind chart" in " ".join(chart_direction.identity_candidate.central_engine.model_dump().values()).casefold()
    assert "trust and share" in " ".join(sharing_direction.identity_candidate.central_engine.model_dump().values()).casefold()
    sharing_focus = sharing_direction.summary.split("Possible focus:", 1)[1].casefold()
    assert "wind chart" in sharing_focus
    assert "former ferry partners" not in sharing_focus
    engine_text = " ".join(
        str(value)
        for direction in result.directions
        for value in direction.identity_candidate.central_engine.model_dump().values()
    ).casefold()
    assert "fear" not in engine_text
    assert "self-protection" not in engine_text
    assert any("chart" in tradeoff.casefold() for tradeoff in chart_direction.tradeoffs)
    assert any("relationship" in tradeoff.casefold() for tradeoff in sharing_direction.tradeoffs)
    assert all("cause" in " ".join(direction.identity_candidate.central_engine.model_dump().values()).casefold()
               for direction in result.directions)
    assert sharing_direction.identity_candidate.core_answer == premise
    assert "private need" not in " ".join(
        sharing_direction.identity_candidate.central_engine.model_dump().values()
    ).casefold()


def test_deterministic_discovery_grounds_sibling_direction_without_inventing_fear() -> None:
    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery import DeterministicDiscoveryRecommender

    premise = (
        "A quiet coastal mystery about a mapmaker whose tide charts leave more places blank every season. "
        "They hide the pattern so neighbors can finish their annual crossing festival. Before the next tide, "
        "a sibling asks for the old route to be charted. The mapmaker will compare the marks they can support, "
        "but the chart's cause and the sibling's private need remain open. I want wonder, unease around trust, "
        "and earned hope in a finite story."
    )
    analysis = DeterministicArchitectureAnalyzer().analyze(premise=premise, source_provenance=())
    result = DeterministicDiscoveryRecommender().recommend(
        premise=premise,
        analysis=analysis,
        guidance_genre="mystery",
    )

    assert result.status is DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE
    assert [direction.title for direction in result.directions] == [
        "What the chart leaves blank",
        "A choice about what to share",
    ]
    assert all(
        direction.identity_candidate.target_experience.primary == "wonder"
        for direction in result.directions
    )
    chart_direction, sharing_direction = result.directions
    chart_engine = " ".join(chart_direction.identity_candidate.central_engine.model_dump().values()).casefold()
    assert "tide chart" in chart_engine
    chart_focus = chart_direction.summary.split("Possible focus:", 1)[1].casefold()
    assert "tide chart" in chart_focus
    assert "wind chart" not in chart_focus
    sharing_engine = " ".join(sharing_direction.identity_candidate.central_engine.model_dump().values()).casefold()
    assert "trust and share" in sharing_engine
    assert "fear" not in sharing_engine
    assert "self-protection" not in sharing_engine
    sharing_focus = sharing_direction.summary.split("Possible focus:", 1)[1].casefold()
    assert "tide chart" in sharing_focus
    assert "ferry partner" not in sharing_focus
    assert len({direction.source_component_ids for direction in result.directions}) == 2
