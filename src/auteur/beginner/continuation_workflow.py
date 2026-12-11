"""Pure first-draft continuation transitions for the Beginner Workspace.

This module owns no persistence, receipts, projections, or canonical story
authority. It only derives the next durable ContinuationState from an already
loaded SessionEnvelope. BeginnerWorkspaceApplication remains the public
orchestration facade and owns optimistic concurrency and idempotent command
receipts.
"""

from __future__ import annotations

import json
from pathlib import Path

from .continuation import (
    ChapterPlan,
    ContinuationState,
    DraftHandoff,
    OutlineProposal,
    ScenePlan,
    accepted_milestone_fingerprint,
    derive_outline_chapters,
)
from .contracts import SessionEnvelope


class ContinuationTransitionError(ValueError):
    """A requested continuation transition is not valid from the current state."""


def _accepted_structure_constraints(session: SessionEnvelope) -> tuple[str, ...]:
    references = [
        reference
        for reference in session.accepted_milestones
        if reference.milestone_id == "whole_story_structure"
    ]
    if not references:
        return ()
    content = references[-1].accepted_content
    if not content:
        return ()
    try:
        accepted = json.loads(content)
    except json.JSONDecodeError:
        return ()
    if not isinstance(accepted, dict):
        return ()
    return tuple(
        f"{card_id.partition('.')[2].replace('-', ' ').capitalize()}: {choice.strip()}"
        for card_id, choice in accepted.items()
        if isinstance(card_id, str)
        and card_id.startswith("structure.")
        and isinstance(choice, str)
        and choice.strip()
    )


def propose_outline(
    session: SessionEnvelope,
    *,
    workspace_id: str,
    identity_title: str,
    project_root: Path,
) -> ContinuationState:
    if "whole_story_structure" not in {
        reference.milestone_id for reference in session.accepted_milestones
    }:
        raise ContinuationTransitionError(
            "accept whole-story Structure before proposing an outline"
        )
    current = session.continuation
    source_fingerprint = accepted_milestone_fingerprint(session.accepted_milestones)
    proposal_number = 1
    if current is not None and current.outline_proposal is not None:
        existing = current.outline_proposal
        if existing.source_fingerprint == source_fingerprint:
            return current
        if current.outline_accepted:
            raise ContinuationTransitionError(
                "accepted outline is stale; resolve its current Chapter and Book owners before replanning"
            )
        try:
            proposal_number = int(existing.proposal_id.rsplit(":", 1)[1]) + 1
        except (IndexError, ValueError):
            proposal_number = 2
    proposal = OutlineProposal(
        proposal_id=f"outline:{workspace_id}:{proposal_number}",
        title=identity_title,
        source_refs=("story_identity", "whole_story_structure"),
        source_fingerprint=source_fingerprint,
        structure_constraints=_accepted_structure_constraints(session),
        chapters=derive_outline_chapters(project_root, premise=session.premise),
    )
    return ContinuationState(outline_proposal=proposal)


def accept_outline(current: ContinuationState | None) -> ContinuationState:
    if current is None or current.outline_proposal is None:
        raise ContinuationTransitionError("propose an outline before accepting it")
    if current.outline_accepted:
        return current
    return current.model_copy(update={"outline_accepted": True})


def propose_chapter_plan(current: ContinuationState | None) -> ContinuationState:
    if current is None or not current.outline_accepted:
        raise ContinuationTransitionError(
            "accept the whole-story outline before planning Chapter 1"
        )
    if current.chapter_plan is not None:
        return current
    assert current.outline_proposal is not None
    source = current.outline_proposal.chapters[0]
    plan = ChapterPlan(
        chapter_index=source.chapter_index,
        role=source.role,
        what_changes=source.purpose,
        advancing_threads=source.advancing_threads,
        character_pressure=source.character_pressure,
        setup=source.setup,
        payoff=source.payoff,
        reader_knows=source.reader_after,
        reader_feels="The story's central pressure is now active.",
        recommended_shape=(
            "Enter from the current state, apply pressure, and end with a changed choice."
        ),
    )
    return current.model_copy(update={"chapter_plan": plan})


def accept_chapter_plan(current: ContinuationState | None) -> ContinuationState:
    if current is None or current.chapter_plan is None:
        raise ContinuationTransitionError(
            "propose a Chapter 1 plan before accepting it"
        )
    if current.chapter_plan_accepted:
        return current
    return current.model_copy(update={"chapter_plan_accepted": True})


def propose_scene_plans(current: ContinuationState | None) -> ContinuationState:
    if current is None or not current.chapter_plan_accepted:
        raise ContinuationTransitionError(
            "accept the Chapter 1 plan before planning scenes"
        )
    if current.scene_plans:
        return current
    assert current.chapter_plan is not None
    plan = current.chapter_plan
    assert current.outline_proposal is not None
    outline_chapter = current.outline_proposal.chapters[0]
    source_outline = outline_chapter.source_cartographer_outline
    raw_scenes = source_outline.get("scenes") if isinstance(source_outline, dict) else None
    if isinstance(raw_scenes, list):
        scene_plans = []
        for raw_scene in raw_scenes:
            if not isinstance(raw_scene, dict):
                continue
            scene_id = raw_scene.get("scene_id")
            purpose = raw_scene.get("summary")
            if not isinstance(scene_id, str) or not scene_id.strip():
                continue
            if not isinstance(purpose, str) or not purpose.strip():
                continue
            raw_events = raw_scene.get("key_events", [])
            key_events = tuple(
                event.strip()
                for event in raw_events
                if isinstance(event, str) and event.strip()
            ) if isinstance(raw_events, list) else ()
            raw_location = raw_scene.get("location")
            raw_pov = raw_scene.get("pov_character")
            raw_tone = raw_scene.get("emotional_tone")
            scene_plans.append(
                ScenePlan(
                    scene_id=scene_id,
                    purpose=purpose,
                    pov=raw_pov.strip() if isinstance(raw_pov, str) and raw_pov.strip() else "protagonist",
                    location=raw_location.strip() if isinstance(raw_location, str) and raw_location.strip() else None,
                    key_events=key_events,
                    entry_state="Continue from the accepted Chapter context without adding unrecorded state.",
                    immediate_goal=key_events[0] if key_events else purpose,
                    conflict=purpose,
                    important_change=key_events[-1] if key_events else purpose,
                    ending_state=raw_tone.strip() if isinstance(raw_tone, str) and raw_tone.strip() else purpose,
                    continuity_constraints=(
                        "Preserve accepted Story Identity and Structure commitments.",
                        *current.outline_proposal.structure_constraints,
                    ),
                    source_cartographer_scene=dict(raw_scene),
                )
            )
        if scene_plans:
            return current.model_copy(update={"scene_plans": tuple(scene_plans)})
    scene = ScenePlan(
        scene_id="scene-01-01",
        purpose=plan.what_changes,
        pov="protagonist",
        entry_state=(
            "The protagonist is still operating under the prior story assumption."
        ),
        immediate_goal="Respond to the chapter's immediate pressure.",
        conflict=plan.character_pressure,
        important_change=plan.what_changes,
        ending_state=(
            "The protagonist leaves the scene with a changed immediate situation."
        ),
        continuity_constraints=(
            "Preserve accepted StoryIdentity and Structure commitments.",
            *current.outline_proposal.structure_constraints,
        ),
    )
    return current.model_copy(update={"scene_plans": (scene,)})


def accept_scene_plans(current: ContinuationState | None) -> ContinuationState:
    if current is None or not current.scene_plans:
        raise ContinuationTransitionError("propose scene plans before accepting them")
    if current.scene_plans_accepted:
        return current
    return current.model_copy(update={"scene_plans_accepted": True})


def prepare_draft_handoff(current: ContinuationState | None) -> ContinuationState:
    if current is None or not current.scene_plans_accepted:
        raise ContinuationTransitionError(
            "accept the Chapter 1 scene plans before drafting"
        )
    if current.draft_handoff is not None and current.draft_status == "ready":
        return current
    assert current.outline_proposal is not None
    handoff = DraftHandoff(
        chapter_index=1,
        accepted_inputs=(
            "story_identity",
            "whole_story_structure",
            "outline",
            "chapter_plan",
            "scene_plan",
        ),
        command="auteur draft <project> 1",
        source_fingerprint=current.outline_proposal.source_fingerprint,
    )
    return current.model_copy(
        update={"draft_handoff": handoff, "draft_status": "ready"}
    )
