from __future__ import annotations

from auteur.beginner.discovery import StoryDiscoveryRecommender, UnavailableDiscoveryRecommender
from auteur.beginner.discovery_models import DiscoveryRecommendationStatus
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
