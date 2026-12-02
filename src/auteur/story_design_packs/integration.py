"""Adapters for using pack priors in existing Story Discovery artifacts."""
from __future__ import annotations

from typing import Any

from .composition import compose_packs
from .loader import content_hash
from .registry import get_design_pack_registry
from .tutor import tutor_recommend
from .tutor import tutorize_diagnostic


def build_story_design_context(pack_ids: list[str] | None) -> dict[str, Any] | None:
    """Return serializable derived context, or None for legacy discovery."""
    if not pack_ids:
        return None
    composition = compose_packs(pack_ids)
    context = composition.model_dump(mode="json")
    registry = get_design_pack_registry()
    selected_pack_knowledge = []
    for source in composition.selected_packs:
        pack, digest = registry.get(source.pack_id, source.version)
        if ((pack.pack_id, pack.version, digest)
                != (source.pack_id, source.version, source.content_hash)
                or content_hash(pack) != digest):
            raise ValueError("Story Design Pack changed while preparing its context")
        selected_pack_knowledge.append({
            "source": source.model_dump(mode="json"),
            "knowledge": pack.model_dump(mode="json"),
        })
    # Keep the summary for existing consumers, but give the active reasoning
    # agent the source-qualified rule strengths, options and teaching context.
    # A compatibility summary alone cannot establish a hard story constraint.
    context["selected_pack_knowledge"] = selected_pack_knowledge
    context["usage"] = (
        "These explicitly selected packs are derived creative knowledge, not accepted story facts. "
        "Read the original rule strengths and source context, not just flattened compatibility statements. "
        "Distinguish a conditional hard constraint within an adopted design from an author commitment, "
        "a default, optional technique, boundary warning or productive tension. "
        "Do not silently resolve competing pack rules or elevate a convention over explicit author intent. "
        "Compare feasible creative constructions and artistic tradeoffs; a pack may be declined or subverted."
        " For the current creative decision and its scale, use the specific options, warnings and interactions "
        "that materially change a construction, comparison or teaching point; do not force coverage of every "
        "selected pack. If an unexpected interaction suggests a genuinely different construction, compare "
        "what it enables or forecloses later against a direct alternative. Reconsider relevance when "
        "the task, constraints or scale change. Leaving guidance unused for this decision does not deselect "
        "its source or remove an established story fact or author commitment."
    )
    return context


def build_discovery_tutor_guidance(pack_ids: list[str] | None, *, premise: str, decision: str = "next creative decision") -> dict[str, Any] | None:
    if not pack_ids:
        return None
    return tutor_recommend(pack_ids, premise=premise, decision=decision).model_dump(mode="json")


def build_diagnostic_tutor_guidance(diagnostic: object, *, story_context: str = "this story") -> dict[str, Any]:
    return tutorize_diagnostic(diagnostic, story_context=story_context).model_dump(mode="json")
