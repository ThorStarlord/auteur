"""Durable, noncanonical Story Discovery contracts for the beginner flow."""

from __future__ import annotations

from enum import Enum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from auteur.identity import StoryIdentity


class LiterarySourceClaim(BaseModel):
    """A working reading tied to exact selected manuscript passages."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    statement: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    source_item_ids: tuple[str, ...] = Field(min_length=1, max_length=1)


class LiteraryChapterReading(BaseModel):
    """A source-grounded, noncanonical interpretation of one literary division."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    chapter_index: int = Field(ge=1)
    source_item_id: str = Field(min_length=1)
    source_heading: str = Field(min_length=1)
    source_section_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    literary_function: str = Field(min_length=1)
    advancing_threads: tuple[str, ...] = Field(min_length=1)
    character_pressure: str = Field(min_length=1)
    setups: tuple[str, ...] = ()
    payoffs: tuple[str, ...] = ()
    reader_after: str = Field(min_length=1)
    interpretation: str = Field(min_length=1)
    uncertainty: tuple[str, ...] = ()
    proposed_developments: tuple[str, ...] = ()
    evidence: str = Field(min_length=1)


class LiterarySourceReading(BaseModel):
    """Interpretation categories remain visible and never imply accepted canon."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    source_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    explicit_meanings: tuple[LiterarySourceClaim, ...] = ()
    supported_interpretations: tuple[LiterarySourceClaim, ...] = ()
    uncertain_inferences: tuple[LiterarySourceClaim, ...] = ()
    proposed_developments: tuple[LiterarySourceClaim, ...] = ()
    chapter_readings: tuple[LiteraryChapterReading, ...] = ()

    def validate_against_sources(
        self,
        sources: dict[str, str],
        chapter_sections: tuple[tuple[object, str], ...] = (),
    ) -> None:
        """Refuse claims with invented source IDs or nonverbatim evidence."""
        for claims in (
            self.explicit_meanings,
            self.supported_interpretations,
            self.uncertain_inferences,
            self.proposed_developments,
        ):
            for claim in claims:
                if any(source_id not in sources for source_id in claim.source_item_ids):
                    raise ValueError("literary reading cites a source item outside the selected snapshot")
                if not any(claim.evidence in sources[source_id] for source_id in claim.source_item_ids):
                    raise ValueError("literary reading evidence must quote a selected source verbatim")
        if not chapter_sections:
            if self.chapter_readings:
                raise ValueError("chapter readings require a recognized source organization")
            return
        if len(self.chapter_readings) != len(chapter_sections):
            raise ValueError("source-grounded chapter reading must cover every source division")
        for reading, (alignment, section) in zip(
            self.chapter_readings, chapter_sections, strict=True
        ):
            if (
                reading.chapter_index != alignment.chapter_index
                or reading.source_item_id != alignment.source_item_id
                or reading.source_heading != alignment.source_heading
                or reading.source_section_sha256 != alignment.source_section_sha256
            ):
                raise ValueError("chapter reading does not match its exact source division")
            if reading.evidence not in section:
                raise ValueError("chapter reading evidence must quote its exact source division")


class HostAgentSourceDiscoveryOutput(BaseModel):
    """Host-agent content for a derived, author-selectable source Discovery proposal."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    source_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    literary_source_reading: LiterarySourceReading
    identity_candidate: StoryIdentity
    tradeoffs: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()


class DiscoveryRecommendationStatus(str, Enum):
    READY = "ready"
    NEEDS_AUTHOR_CHOICE = "needs_author_choice"
    UNAVAILABLE = "unavailable"


class DiscoveryDirection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    direction_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    identity_candidate: StoryIdentity
    architecture_summary: str = Field(min_length=1)
    tradeoffs: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()
    source_analysis_id: str = Field(min_length=1)
    source_component_ids: tuple[str, ...]
    authority_status: Literal["DERIVED / NOT CANON"] = "DERIVED / NOT CANON"


class DiscoveryRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    recommendation_id: str = Field(min_length=1)
    source_analysis_id: str = Field(min_length=1)
    source_basis_fingerprint: str = Field(min_length=1)
    status: DiscoveryRecommendationStatus
    recommended_direction_id: str | None
    rationale: str = Field(min_length=1)
    directions: tuple[DiscoveryDirection, ...]
    selected_direction_id: str | None = None
    supersedes_recommendation_id: str | None = None
    literary_source_manifest_sha256: str | None = Field(
        default=None, pattern=r"^[a-f0-9]{64}$"
    )
    literary_source_reading: LiterarySourceReading | None = None
    authority_status: Literal["DERIVED / NOT CANON"] = "DERIVED / NOT CANON"

    @model_validator(mode="after")
    def validate_references(self) -> Self:
        ids = [direction.direction_id for direction in self.directions]
        if len(ids) != len(set(ids)):
            raise ValueError("discovery direction IDs must be unique")
        known = set(ids)
        if self.status is DiscoveryRecommendationStatus.UNAVAILABLE:
            if self.directions or self.recommended_direction_id is not None or self.selected_direction_id is not None:
                raise ValueError("unavailable discovery cannot expose directions or selections")
        if self.status is DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE and self.recommended_direction_id is not None:
            raise ValueError("needs_author_choice cannot manufacture a recommended direction")
        if self.recommended_direction_id is not None and self.recommended_direction_id not in known:
            raise ValueError("recommended_direction_id must name a direction")
        if self.selected_direction_id is not None and self.selected_direction_id not in known:
            raise ValueError("selected_direction_id must name a direction")
        if any(direction.source_analysis_id != self.source_analysis_id for direction in self.directions):
            raise ValueError("every discovery direction must reference the recommendation analysis")
        if self.literary_source_reading is not None and (
            self.literary_source_manifest_sha256
            != self.literary_source_reading.source_manifest_sha256
        ):
            raise ValueError("literary reading must match the recommendation source snapshot")
        return self

    def direction(self, direction_id: str) -> DiscoveryDirection:
        for direction in self.directions:
            if direction.direction_id == direction_id:
                return direction
        raise KeyError(direction_id)
