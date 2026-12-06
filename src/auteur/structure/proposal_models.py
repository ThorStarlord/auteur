from __future__ import annotations

from copy import deepcopy
from enum import Enum
from typing import Any
from datetime import datetime, timezone
import re

from pydantic import BaseModel, Field, model_validator






def _proposal_slug(text: str) -> str:
    return re.sub(r'[^a-z0-9_]', '_', text.lower().replace(' ', '_'))


class ProposalType(str, Enum):
    GENERATION = "generation"
    REPAIR = "repair"


class ProposalOption(BaseModel):
    id: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    tradeoffs: str = Field(min_length=1)
    data: dict[str, Any] = Field(
        description="A partial dictionary matching the StoryBlueprint structure."
    )


class ProposalSelection(BaseModel):
    selected_option_id: str = ""
    custom_data: dict[str, Any] = Field(default_factory=dict)


class ProposalDecision(BaseModel):
    selected_option_id: str = Field(min_length=1)
    custom_data: dict[str, Any] = Field(default_factory=dict)
    status: str = Field(default="accepted")
    author: str | None = None
    references: list[str] = Field(default_factory=list)
    accepted_at: datetime | None = None


class StructureProposal(BaseModel):
    proposal_id: str = Field(min_length=1)
    type: ProposalType
    source_rule: str | None = None
    source_domain: str | None = None
    summary: str = Field(min_length=1)
    options: list[ProposalOption] = Field(min_length=1)
    selection: ProposalSelection = Field(default_factory=ProposalSelection)
    decision: ProposalDecision | None = None

    @model_validator(mode="after")
    def validate_selection(self) -> "StructureProposal":
        option_ids = [option.id for option in self.options]

        if len(option_ids) != len(set(option_ids)):
            raise ValueError("StructureProposal options must have unique IDs")

        selected_option_id = self.selection.selected_option_id
        if selected_option_id and selected_option_id not in option_ids:
            raise ValueError(
                f"selected_option_id {selected_option_id!r} does not match any option ID"
            )

        return self

    def accept(
        self,
        selected_option_id: str,
        custom_data: dict[str, Any] | None = None,
        *,
        status: str = "accepted",
        author: str | None = None,
        references: list[str] | None = None,
    ) -> None:
        """Record an author's decision on this proposal.

        This updates the in-memory proposal artifact: selection and a decision
        metadata record. This should not itself mutate any blueprints.
        """
        option_ids = [o.id for o in self.options]
        if selected_option_id and selected_option_id not in option_ids:
            raise ValueError(f"selected_option_id {selected_option_id!r} does not match any option ID")

        self.selection.selected_option_id = selected_option_id
        self.selection.custom_data = custom_data or {}
        self.decision = ProposalDecision(
            selected_option_id=selected_option_id,
            custom_data=self.selection.custom_data,
            status=status,
            author=author,
            references=references or [],
            accepted_at=datetime.now(timezone.utc),
        )

    def selected_option_data(self) -> dict[str, Any]:
        """Return the selected patch with author-authored overrides applied."""
        selected = next(
            (option for option in self.options if option.id == self.selection.selected_option_id),
            None,
        )
        if selected is None:
            return {}

        data = deepcopy(selected.data)
        _deep_merge(data, self.selection.custom_data)
        return data


def _deep_merge(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    """Merge nested author overrides into a selected proposal patch."""
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = deepcopy(value)
    return base


