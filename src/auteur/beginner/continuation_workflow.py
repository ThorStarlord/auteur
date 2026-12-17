"""Pure first-draft continuation transitions for the Beginner Workspace.

This module owns no persistence, receipts, projections, or canonical story
authority. It only derives the next durable ContinuationState from an already
loaded SessionEnvelope. BeginnerWorkspaceApplication remains the public
orchestration facade and owns optimistic concurrency and idempotent command
receipts.
"""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

from auteur.identity import StoryIdentity
from auteur.host_agent import HostAgentRequest, build_host_agent_request, model_output_contract

from .continuation import (
    ChapterPlan,
    ContinuationState,
    DraftHandoff,
    HostAgentOutlineOutput,
    OutlineChapter,
    OutlineProposal,
    ScenePlan,
    accepted_milestone_fingerprint,
    derive_outline_chapters,
)
from .contracts import SessionEnvelope
from .discovery_models import LiterarySourceReading
from .literary_formalization import LiterarySourceManifest, source_chapter_sections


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
    source_manifest: LiterarySourceManifest | None = None,
    source_reading: LiterarySourceReading | None = None,
) -> ContinuationState:
    if "whole_story_structure" not in {
        reference.milestone_id for reference in session.accepted_milestones
    }:
        raise ContinuationTransitionError(
            "accept whole-story Structure before proposing an outline"
        )
    current = session.continuation
    accepted_fingerprint = accepted_milestone_fingerprint(session.accepted_milestones)
    source_fingerprint = accepted_fingerprint
    source_chapters = ()
    recommendation = session.discovery_recommendation
    if (
        source_manifest is None
        and recommendation is not None
        and recommendation.literary_source_manifest_sha256 is not None
    ):
        raise ContinuationTransitionError(
            "the selected literary source snapshot could not be verified; no generic Outline was substituted"
        )
    if source_manifest is not None:
        if (
            recommendation is not None
            and recommendation.literary_source_manifest_sha256 != source_manifest.manifest_sha256
        ):
            raise ContinuationTransitionError("the selected literary source snapshot changed")
        source_chapters = source_chapter_sections(source_manifest)
        if not source_chapters:
            raise ContinuationTransitionError(
                "the selected manuscript has no supported source organization for a native Outline; the source is preserved"
            )
        if (
            source_reading is None
            or source_reading.source_manifest_sha256 != source_manifest.manifest_sha256
            or len(source_reading.chapter_readings) != len(source_chapters)
        ):
            raise ContinuationTransitionError(
                "a complete verified source reading is required before proposing this Outline"
            )
        try:
            source_reading.validate_against_sources(
                {item.item_id: item.canvas_item.content for item in source_manifest.items},
                source_chapters,
            )
        except ValueError as exc:
            raise ContinuationTransitionError(str(exc)) from exc
        source_fingerprint = accepted_milestone_fingerprint(
            [accepted_fingerprint, source_manifest.manifest_sha256]
        )
    proposal_number = len(current.outline_history) + 1 if current is not None else 1
    if current is not None and current.outline_proposal is not None:
        existing = current.outline_proposal
        if (
            existing.source_fingerprint == source_fingerprint
            and (existing.accepted_inputs_fingerprint or (
                existing.source_fingerprint if existing.source_manifest_sha256 is None else ""
            )) == accepted_fingerprint
        ):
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
        source_refs=(
            "story_identity",
            "whole_story_structure",
            *(
                f"studio-source:{alignment.source_item_id}#{alignment.source_heading}"
                for alignment, _section in source_chapters
            ),
        ),
        source_fingerprint=source_fingerprint,
        structure_constraints=_accepted_structure_constraints(session),
        chapters=(
            tuple(
                OutlineChapter(
                    chapter_index=reading.chapter_index,
                    role=reading.literary_function,
                    purpose=reading.interpretation,
                    advancing_threads=reading.advancing_threads,
                    character_pressure=reading.character_pressure,
                    setup=reading.setups,
                    payoff=reading.payoffs,
                    reader_after=reading.reader_after,
                    source_heading=reading.source_heading,
                    source_item_id=reading.source_item_id,
                    source_section_sha256=reading.source_section_sha256,
                    source_evidence=reading.evidence,
                    source_interpretation=reading.interpretation,
                    source_uncertainties=reading.uncertainty,
                    proposed_developments=reading.proposed_developments,
                )
                for reading in source_reading.chapter_readings
            )
            if source_manifest is not None and source_reading is not None
            else derive_outline_chapters(project_root, premise=session.premise)
        ),
        source_manifest_sha256=(source_manifest.manifest_sha256 if source_manifest else None),
        accepted_inputs_fingerprint=accepted_fingerprint,
    )
    history = current.outline_history if current is not None else ()
    if current is not None and current.outline_proposal is not None:
        history = (*history, current.outline_proposal)
    return ContinuationState(outline_proposal=proposal, outline_history=history)


def propose_source_derived_outline(
    session: SessionEnvelope,
    *,
    workspace_id: str,
    identity_title: str,
    source_manifest: LiterarySourceManifest,
    output: HostAgentOutlineOutput,
    source_reading: LiterarySourceReading | None = None,
) -> ContinuationState:
    """Build a working Outline from exploratory sources with no existing divisions."""
    accepted_ids = {item.milestone_id for item in session.accepted_milestones}
    if not {"story_identity", "whole_story_structure"}.issubset(accepted_ids):
        raise ContinuationTransitionError(
            "accept Story Identity and whole-story Structure before developing a source-derived Outline"
        )
    if source_manifest.scope != "book":
        raise ContinuationTransitionError("source-derived Chapter organization requires a selected Book")
    if source_chapter_sections(source_manifest):
        raise ContinuationTransitionError(
            "use the existing source-division path when the manuscript already has Chapter divisions"
        )
    sources = {item.item_id: item.canvas_item.content for item in source_manifest.items}
    if source_reading is not None:
        if source_reading.source_manifest_sha256 != source_manifest.manifest_sha256:
            raise ContinuationTransitionError("source reading belongs to a different manuscript snapshot")
        try:
            source_reading.validate_against_sources(sources)
        except ValueError as exc:
            raise ContinuationTransitionError(str(exc)) from exc
    if not output.chapters:
        raise ContinuationTransitionError("a source-derived Outline needs at least one working Chapter")
    for index, chapter in enumerate(output.chapters, start=1):
        if chapter.chapter_index != index:
            raise ContinuationTransitionError("working Outline Chapters must be ordered consecutively from 1")
        if chapter.source_heading is not None or chapter.source_section_sha256 is not None:
            raise ContinuationTransitionError(
                "new Chapter proposals cannot be presented as pre-existing source divisions"
            )
        if chapter.source_item_id not in sources:
            raise ContinuationTransitionError("each proposed Chapter must cite a selected source item")
        if not chapter.source_evidence or chapter.source_evidence not in sources[chapter.source_item_id]:
            raise ContinuationTransitionError("each proposed Chapter needs verbatim source evidence")
        if not chapter.source_interpretation:
            raise ContinuationTransitionError("each proposed Chapter needs a source interpretation")

    current = session.continuation or ContinuationState()
    if current.outline_accepted:
        raise ContinuationTransitionError("reopen the accepted Outline before proposing a new one")
    accepted_fingerprint = accepted_milestone_fingerprint(session.accepted_milestones)
    source_fingerprint = accepted_milestone_fingerprint(
        [accepted_fingerprint, source_manifest.manifest_sha256]
    )
    proposal_number = len(current.outline_history) + 1
    history = current.outline_history
    if current.outline_proposal is not None:
        history = (*history, current.outline_proposal)
        try:
            proposal_number = int(current.outline_proposal.proposal_id.rsplit(":", 1)[1]) + 1
        except (IndexError, ValueError):
            proposal_number += 1
    proposal = OutlineProposal(
        proposal_id=f"outline:{workspace_id}:{proposal_number}",
        title=identity_title,
        source_refs=(
            "story_identity",
            "whole_story_structure",
            *(f"studio-source:{item.item_id}" for item in source_manifest.items),
        ),
        source_fingerprint=source_fingerprint,
        structure_constraints=_accepted_structure_constraints(session),
        chapters=output.chapters,
        source_manifest_sha256=source_manifest.manifest_sha256,
        accepted_inputs_fingerprint=accepted_fingerprint,
        proposal_rationale=output.proposal_rationale,
        alternative_readings=output.alternative_readings,
        tradeoffs=output.tradeoffs,
        risks=output.risks,
    )
    return current.model_copy(
        update={
            "outline_proposal": proposal,
            "outline_history": history,
            "outline_rejected": False,
            "chapter_plan": None,
            "chapter_plan_accepted": False,
            "scene_plans": (),
            "scene_plans_accepted": False,
            "draft_handoff": None,
            "draft_status": "not_started",
            "stale": False,
            "stale_reason": None,
        }
    )


def prepare_source_derived_outline_request(
    *,
    workspace_id: str,
    command_id: str,
    expected_session_version: int,
    author_intention: str,
    identity: StoryIdentity,
    structure_constraints: tuple[str, ...],
    accepted_inputs_fingerprint: str,
    source_manifest: LiterarySourceManifest,
    source_reading: LiterarySourceReading | None,
) -> HostAgentRequest:
    """Stage an exact host-agent request for newly proposed Chapter organization."""
    from .literary_formalization import source_chapter_sections

    if source_chapter_sections(source_manifest):
        raise ContinuationTransitionError(
            "use the existing source-division Outline path for a manuscript with established Chapters"
        )
    user = {
        "operation": "source_derived_whole_book_outline",
        "workspace_id": workspace_id,
        "expected_session_version": expected_session_version,
        "author_intention": author_intention,
        "accepted_story_identity": identity.model_dump(mode="json"),
        "accepted_structure_constraints": structure_constraints,
        "accepted_inputs_fingerprint": accepted_inputs_fingerprint,
        "source_manifest_sha256": source_manifest.manifest_sha256,
        "source_reading": (
            source_reading.model_dump(mode="json") if source_reading is not None else None
        ),
        "selected_source_items": [
            {
                "item_id": item.item_id,
                "title": item.canvas_item.title,
                "content_sha256": item.content_sha256,
                "content": item.canvas_item.content,
            }
            for item in source_manifest.items
        ],
        "scope": source_manifest.scope,
    }
    system = (
        "You are Auteur's literary Outline collaborator. Construct a reviewable working Chapter organization "
        "from the exact selected source, author intention, accepted Story Identity and accepted whole-story Structure. "
        "Do not recast exploratory source items as pre-existing Chapters. Every proposed Chapter must cite a selected "
        "source item with an exact contiguous evidence quote and a distinct source interpretation; describe new events "
        "as proposed development. Preserve established meanings, uncertainty, independent character purposes and open "
        "futures. Return a materially different alternative reading and consequential tradeoffs when useful. The author "
        "will review, revise, reject or accept this working Outline explicitly; do not accept Structure, any Chapter, or canon."
    )
    user_text = json.dumps(user, ensure_ascii=False, sort_keys=True)
    settings = {
        "operation": "source_derived_whole_book_outline",
        "workspace_id": workspace_id,
        "command_id": command_id,
        "expected_session_version": expected_session_version,
        "source_manifest_sha256": source_manifest.manifest_sha256,
        "accepted_inputs_fingerprint": accepted_inputs_fingerprint,
    }
    candidate_id = "beginner-source-outline-" + hashlib.sha256(
        json.dumps(settings, sort_keys=True).encode("utf-8") + user_text.encode("utf-8")
    ).hexdigest()[:24]
    return build_host_agent_request(
        candidate_id=candidate_id,
        role="beginner_source_derived_outline",
        system=system,
        user=user_text,
        settings=settings,
        output_contract=model_output_contract(HostAgentOutlineOutput),
    )


def accept_outline(
    current: ContinuationState | None,
    *,
    accepted_inputs_fingerprint: str | None = None,
    source_manifest: LiterarySourceManifest | None = None,
) -> ContinuationState:
    if current is None or current.outline_proposal is None:
        raise ContinuationTransitionError("propose an outline before accepting it")
    if current.outline_accepted:
        return current
    proposal = current.outline_proposal
    proposal_inputs = proposal.accepted_inputs_fingerprint or (
        proposal.source_fingerprint if proposal.source_manifest_sha256 is None else ""
    )
    if accepted_inputs_fingerprint is not None and proposal_inputs != accepted_inputs_fingerprint:
        raise ContinuationTransitionError("accepted Identity or Structure changed; prepare a fresh Outline")
    if proposal.source_manifest_sha256 is not None and (
        source_manifest is None or proposal.source_manifest_sha256 != source_manifest.manifest_sha256
    ):
        raise ContinuationTransitionError("the source snapshot changed; prepare a fresh Outline")
    return current.model_copy(update={"outline_accepted": True})


def revise_outline(
    current: ContinuationState | None,
    *,
    chapters: tuple[OutlineChapter, ...],
    source_manifest: LiterarySourceManifest | None = None,
    accepted_inputs_fingerprint: str | None = None,
) -> ContinuationState:
    """Replace working Outline content while preserving the superseded reading."""
    if current is None or current.outline_proposal is None:
        raise ContinuationTransitionError("propose an outline before revising it")
    proposal = current.outline_proposal
    if current.outline_accepted:
        raise ContinuationTransitionError("reopen the Outline proposal before revising it")
    proposal_inputs = proposal.accepted_inputs_fingerprint or (
        proposal.source_fingerprint if proposal.source_manifest_sha256 is None else ""
    )
    if accepted_inputs_fingerprint is not None and proposal_inputs != accepted_inputs_fingerprint:
        raise ContinuationTransitionError("accepted Identity or Structure changed; prepare a fresh Outline")
    if proposal.source_manifest_sha256 is not None:
        if source_manifest is None or source_manifest.manifest_sha256 != proposal.source_manifest_sha256:
            raise ContinuationTransitionError("the Outline source changed; prepare a fresh proposal")
        expected = tuple(source_chapter_sections(source_manifest))
        if expected:
            if len(chapters) != len(expected):
                raise ContinuationTransitionError("preserve every source division when revising this Outline")
            for chapter, (alignment, section) in zip(chapters, expected, strict=True):
                if (
                    chapter.chapter_index != alignment.chapter_index
                    or chapter.source_item_id != alignment.source_item_id
                    or chapter.source_heading != alignment.source_heading
                    or chapter.source_section_sha256 != alignment.source_section_sha256
                ):
                    raise ContinuationTransitionError("source division identity cannot be changed by Outline revision")
                if not chapter.source_evidence or chapter.source_evidence not in section:
                    raise ContinuationTransitionError("preserve exact literary evidence when revising this Outline")
        else:
            sources = {item.item_id: item.canvas_item.content for item in source_manifest.items}
            for index, chapter in enumerate(chapters, start=1):
                if chapter.chapter_index != index:
                    raise ContinuationTransitionError("proposed Chapter order must remain consecutive")
                if chapter.source_heading is not None or chapter.source_section_sha256 is not None:
                    raise ContinuationTransitionError("new proposed Chapters cannot claim existing source divisions")
                if chapter.source_item_id not in sources or not chapter.source_evidence:
                    raise ContinuationTransitionError("preserve a source citation for every proposed Chapter")
                if chapter.source_evidence not in sources[chapter.source_item_id]:
                    raise ContinuationTransitionError("preserve exact literary evidence when revising this Outline")
    revised = proposal.model_copy(update={"chapters": chapters})
    return current.model_copy(update={
        "outline_proposal": revised,
        "outline_history": (*current.outline_history, proposal),
    })


def reject_outline(current: ContinuationState | None) -> ContinuationState:
    if current is None or current.outline_proposal is None:
        raise ContinuationTransitionError("propose an outline before rejecting it")
    if current.outline_accepted:
        raise ContinuationTransitionError("an accepted Outline cannot be rejected as a working proposal")
    return current.model_copy(update={
        "outline_proposal": None,
        "outline_history": (*current.outline_history, current.outline_proposal),
        "outline_rejected": True,
        "chapter_plan": None,
        "chapter_plan_accepted": False,
        "scene_plans": (),
        "scene_plans_accepted": False,
    })


def reopen_outline(current: ContinuationState | None) -> ContinuationState:
    if current is None:
        raise ContinuationTransitionError("there is no Outline to reopen")
    if current.outline_rejected:
        return current.model_copy(update={"outline_rejected": False})
    if current.outline_proposal is None or not current.outline_accepted:
        raise ContinuationTransitionError("there is no accepted Outline to reopen")
    if current.draft_status in {"drafted", "accepted"}:
        raise ContinuationTransitionError(
            "resolve the current Chapter draft before reopening the accepted Outline"
        )
    return current.model_copy(update={
        "outline_accepted": False,
        "chapter_plan": None,
        "chapter_plan_accepted": False,
        "scene_plans": (),
        "scene_plans_accepted": False,
        "draft_handoff": None,
        "draft_status": "not_started",
    })


def propose_chapter_plan(current: ContinuationState | None) -> ContinuationState:
    if current is None or not current.outline_accepted:
        raise ContinuationTransitionError(
            "accept the whole-story outline before planning Chapter 1"
        )
    if current.chapter_plan is not None:
        return current
    assert current.outline_proposal is not None
    source = current.outline_proposal.chapters[0]
    source_grounded = bool(
        source.source_item_id and source.source_evidence and source.source_interpretation
    )
    if source_grounded:
        shape_open = source.setup[0] if source.setup else source.role
        shape_close = source.payoff[-1] if source.payoff else source.reader_after
        recommended_shape = (
            f"Begin with the Outline setup: {shape_open} "
            f"Develop the Chapter's stated purpose, then close with the Outline payoff: {shape_close}"
        )
        reader_knows = source.source_interpretation
        reader_feels = source.reader_after
    else:
        recommended_shape = (
            "Enter from the current state, apply pressure, and end with a changed choice."
        )
        reader_knows = source.reader_after
        reader_feels = "The story's central pressure is now active."
    plan = ChapterPlan(
        chapter_index=source.chapter_index,
        role=source.role,
        what_changes=source.purpose,
        advancing_threads=source.advancing_threads,
        character_pressure=source.character_pressure,
        setup=source.setup,
        payoff=source.payoff,
        reader_knows=reader_knows,
        reader_feels=reader_feels,
        recommended_shape=recommended_shape,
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
                    source_manifest_sha256=current.outline_proposal.source_manifest_sha256,
                    source_item_id=outline_chapter.source_item_id,
                    source_section_sha256=outline_chapter.source_section_sha256,
                    source_heading=outline_chapter.source_heading,
                    source_evidence=outline_chapter.source_evidence,
                    source_interpretation=outline_chapter.source_interpretation,
                    source_uncertainties=outline_chapter.source_uncertainties,
                    proposed_developments=outline_chapter.proposed_developments,
                )
            )
        if scene_plans:
            return current.model_copy(update={"scene_plans": tuple(scene_plans)})
    if (
        outline_chapter.source_item_id
        and outline_chapter.source_evidence
        and outline_chapter.source_interpretation
        and current.outline_proposal.source_manifest_sha256
    ):
        source_context = (
            f"Selected source {outline_chapter.source_item_id}: "
            f"{outline_chapter.source_interpretation}"
        )
        scene = ScenePlan(
            scene_id="scene-01-01",
            purpose=outline_chapter.purpose,
            pov="protagonist",
            key_events=tuple(dict.fromkeys((*outline_chapter.setup, *outline_chapter.payoff))),
            entry_state=source_context,
            immediate_goal=(outline_chapter.payoff[0] if outline_chapter.payoff else outline_chapter.purpose),
            conflict=outline_chapter.character_pressure,
            important_change=outline_chapter.purpose,
            ending_state=(outline_chapter.payoff[-1] if outline_chapter.payoff else outline_chapter.reader_after),
            continuity_constraints=(
                "Preserve accepted Story Identity and Structure commitments.",
                *current.outline_proposal.structure_constraints,
                *outline_chapter.source_uncertainties,
            ),
            source_manifest_sha256=current.outline_proposal.source_manifest_sha256,
            source_item_id=outline_chapter.source_item_id,
            source_section_sha256=outline_chapter.source_section_sha256,
            source_heading=outline_chapter.source_heading,
            source_evidence=outline_chapter.source_evidence,
            source_interpretation=outline_chapter.source_interpretation,
            source_uncertainties=outline_chapter.source_uncertainties,
            proposed_developments=outline_chapter.proposed_developments,
        )
        return current.model_copy(update={"scene_plans": (scene,)})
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


def revise_scene_plans(
    current: ContinuationState | None,
    *,
    scene_plans: tuple[ScenePlan, ...],
) -> ContinuationState:
    """Revise the working Scene proposal without crossing its acceptance boundary."""
    if current is None or not current.chapter_plan_accepted or not current.scene_plans:
        raise ContinuationTransitionError("propose Scene plans after accepting the Chapter plan")
    if current.scene_plans_accepted:
        raise ContinuationTransitionError("accepted Scene plans cannot be revised as a working proposal")
    if not scene_plans:
        raise ContinuationTransitionError("a Scene proposal must contain at least one Scene")
    scene_ids = [scene.scene_id for scene in scene_plans]
    if len(set(scene_ids)) != len(scene_ids):
        raise ContinuationTransitionError("Scene IDs must be unique")
    return current.model_copy(update={
        "scene_plans": scene_plans,
        "scene_plan_history": (*current.scene_plan_history, current.scene_plans),
    })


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
        accepted_inputs_fingerprint=(
            current.outline_proposal.accepted_inputs_fingerprint
            or current.outline_proposal.source_fingerprint
        ),
        source_manifest_sha256=current.outline_proposal.source_manifest_sha256,
    )
    return current.model_copy(
        update={"draft_handoff": handoff, "draft_status": "ready"}
    )
