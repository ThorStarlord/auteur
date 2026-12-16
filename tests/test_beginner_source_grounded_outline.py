from __future__ import annotations

import pytest

from auteur.beginner.continuation import (
    ContinuationState,
    HostAgentOutlineOutput,
    OutlineChapter,
    OutlineProposal,
    accepted_milestone_fingerprint,
)
from auteur.beginner.continuation_workflow import (
    ContinuationTransitionError,
    accept_outline,
    propose_outline,
    propose_source_derived_outline,
    reopen_outline,
    reject_outline,
    revise_outline,
)
from auteur.beginner.contracts import AcceptedMilestoneReference, RevisionRef, SessionEnvelope
from auteur.beginner.discovery import _read_literary_source
from auteur.beginner.discovery_models import (
    DiscoveryRecommendation,
    DiscoveryRecommendationStatus,
    LiteraryChapterReading,
    LiterarySourceReading,
)
from auteur.beginner.literary_formalization import (
    build_literary_source_manifest,
    source_chapter_sections,
)
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas
from auteur.llm import LLMResponse
import json


def _source():
    content = "\n\n".join(
        f"## {roman}. {title}\n\n{evidence}\n"
        for roman, title, evidence in (
            ("I", "The invitation", "Sorrel receives the archive letter."),
            ("II", "The coast", "Jessa studies the station supports."),
            ("III", "The catalogue", "Ren identifies the separated key forms."),
            ("IV", "The room", "Sorrel recognizes the Gate of Blue Rain."),
            ("V", "The return", "Sorrel adds a question mark to her map."),
        )
    )
    canvas = WorkingCanvas(
        canvas_id="outline-source",
        revision=1,
        items=[CanvasItem(id="manuscript", kind="note", title="The Observatory", content=content)],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    source = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["manuscript"], scope="book"
    )
    chapters = source_chapter_sections(source)
    reading = LiterarySourceReading(
        source_manifest_sha256=source.manifest_sha256,
        chapter_readings=tuple(
            LiteraryChapterReading(
                chapter_index=alignment.chapter_index,
                source_item_id=alignment.source_item_id,
                source_heading=alignment.source_heading,
                source_section_sha256=alignment.source_section_sha256,
                literary_function=f"Function {alignment.chapter_index}",
                advancing_threads=("Sorrel's search", "Jessa's station", "Ren's scholarship"),
                character_pressure="Independent aims encounter shared evidence.",
                setups=("The first evidence limit",),
                payoffs=("A question remains open",),
                reader_after="Wonder grows alongside uncertainty.",
                interpretation=f"Interpretation {alignment.chapter_index}",
                uncertainty=("The route remains unknown.",),
                proposed_developments=(),
                evidence=section.splitlines()[2],
            )
            for alignment, section in chapters
        ),
    )
    return source, reading


def _session():
    session = SessionEnvelope.new("observatory", "progression fantasy", "Keep wonder and open futures.")
    return session.model_copy(update={
        "accepted_milestones": [
            AcceptedMilestoneReference(
                milestone_id="story_identity",
                revision=RevisionRef(artifact_id="identity", revision=1),
                accepted_content='{"title":"The Observatory"}',
            ),
            AcceptedMilestoneReference(
                milestone_id="whole_story_structure",
                revision=RevisionRef(artifact_id="structure", revision=1),
                accepted_content='{"structure.main":"A finite evidential expedition"}',
            ),
        ]
    })


def _exploratory_source():
    canvas = WorkingCanvas(
        canvas_id="book7-outline",
        revision=20,
        items=[
            CanvasItem(id="story-vision", kind="note", title="Vision", content="A fair mystery follows the screen's physical evidence."),
            CanvasItem(id="room-at-four", kind="scene", title="The Room at Four", content="Inez asks to inspect the hinge."),
            CanvasItem(id="mara", kind="scene", title="A Softer Light", content="Mara tests the repair in changing light."),
        ],
        positions={
            "story-vision": CanvasPosition(x=0, y=0),
            "room-at-four": CanvasPosition(x=1, y=0),
            "mara": CanvasPosition(x=2, y=0),
        },
    )
    source = build_literary_source_manifest(
        canvas,
        expected_revision=20,
        item_ids=["story-vision", "room-at-four", "mara"],
        scope="book",
    )
    return source


def test_existing_source_reader_produces_section_bound_readings_for_supported_book():
    source, _ = _source()
    source_sections = source_chapter_sections(source)
    payload = {
        "source_manifest_sha256": source.manifest_sha256,
        "explicit_meanings": [],
        "supported_interpretations": [],
        "uncertain_inferences": [],
        "proposed_developments": [],
        "chapter_readings": [
            {
                "chapter_index": alignment.chapter_index,
                "source_item_id": alignment.source_item_id,
                "source_heading": alignment.source_heading,
                "source_section_sha256": alignment.source_section_sha256,
                "literary_function": f"Function {alignment.chapter_index}",
                "advancing_threads": ["Sorrel's search", "Jessa's independent ambition"],
                "character_pressure": "Distinct aims meet the limits of the evidence.",
                "setups": [],
                "payoffs": [],
                "reader_after": "Wonder remains joined to uncertainty.",
                "interpretation": f"Interpretation {alignment.chapter_index}",
                "uncertainty": ["The route is not established."],
                "proposed_developments": [],
                "evidence": section.splitlines()[2],
            }
            for alignment, section in source_sections
        ],
    }

    class Reader:
        request = None

        def complete(self, request):
            self.request = request
            return LLMResponse(text=json.dumps(payload), input_tokens=10, output_tokens=10)

    reader = Reader()
    result = _read_literary_source(
        reader, premise="Preserve the open blue-capital search.", source=source
    )

    assert len(result.chapter_readings) == 5
    assert [item.source_heading for item in result.chapter_readings] == [
        alignment.source_heading for alignment, _ in source_sections
    ]
    assert result.chapter_readings[2].evidence in source_sections[2][1]
    assert "source_divisions" in reader.request.user
    assert reader.request.max_tokens > 2500

    payload["chapter_readings"][2]["evidence"] = "A fabricated Chapter 3 quotation."
    reader.complete = lambda request: LLMResponse(
        text=json.dumps(payload), input_tokens=10, output_tokens=10
    )
    with pytest.raises(ValueError, match="exact source division"):
        _read_literary_source(
            reader, premise="Preserve the open blue-capital search.", source=source
        )


def test_outline_uses_all_source_divisions_and_keeps_acceptance_author_controlled(tmp_path):
    source, reading = _source()
    session = _session()
    proposal_state = propose_outline(
        session,
        workspace_id="observatory",
        identity_title="The Observatory",
        project_root=tmp_path,
        source_manifest=source,
        source_reading=reading,
    )
    proposal = proposal_state.outline_proposal
    assert proposal is not None
    assert len(proposal.chapters) == 5
    assert [chapter.source_heading for chapter in proposal.chapters] == [
        alignment.source_heading for alignment, _section in source_chapter_sections(source)
    ]
    assert proposal.source_manifest_sha256 == source.manifest_sha256
    assert proposal.chapters[2].purpose == "Interpretation 3"
    assert proposal.chapters[2].source_evidence == "Ren identifies the separated key forms."
    assert proposal.chapters[2].source_uncertainties == ("The route remains unknown.",)
    assert not proposal_state.outline_accepted

    revised_chapter = proposal.chapters[2].model_copy(
        update={"purpose": "Ren's scholarship changes what Sorrel can recognize."}
    )
    revised = revise_outline(
        proposal_state,
        chapters=(proposal.chapters[0], proposal.chapters[1], revised_chapter, *proposal.chapters[3:]),
        source_manifest=source,
        accepted_inputs_fingerprint=accepted_milestone_fingerprint(session.accepted_milestones),
    )
    assert revised.outline_proposal.chapters[2].purpose.startswith("Ren's scholarship")
    assert revised.outline_history == (proposal,)
    accepted = accept_outline(
        revised,
        accepted_inputs_fingerprint=accepted_milestone_fingerprint(session.accepted_milestones),
        source_manifest=source,
    )
    assert accepted.outline_accepted
    reopened = reopen_outline(accepted)
    assert not reopened.outline_accepted
    assert reopened.outline_proposal == accepted.outline_proposal


def test_source_selected_outline_fails_closed_without_complete_reading(tmp_path):
    source, _reading = _source()
    with pytest.raises(ContinuationTransitionError, match="complete verified source reading"):
        propose_outline(
            _session(), workspace_id="observatory", identity_title="The Observatory",
            project_root=tmp_path, source_manifest=source,
        )


def test_missing_selected_source_snapshot_never_uses_generic_outline(tmp_path):
    source, _reading = _source()
    session = _session().model_copy(update={
        "discovery_recommendation": DiscoveryRecommendation(
            recommendation_id="source-selected",
            source_analysis_id="analysis",
            source_basis_fingerprint="basis",
            status=DiscoveryRecommendationStatus.UNAVAILABLE,
            recommended_direction_id=None,
            rationale="The source reading is unavailable.",
            directions=(),
            literary_source_manifest_sha256=source.manifest_sha256,
        )
    })
    with pytest.raises(ContinuationTransitionError, match="no generic Outline was substituted"):
        propose_outline(
            session, workspace_id="observatory", identity_title="The Observatory",
            project_root=tmp_path, source_manifest=None,
        )


def test_outline_rejects_stale_prerequisites_and_source_identity_edits(tmp_path):
    source, reading = _source()
    session = _session()
    state = propose_outline(
        session, workspace_id="observatory", identity_title="The Observatory",
        project_root=tmp_path, source_manifest=source, source_reading=reading,
    )
    with pytest.raises(ContinuationTransitionError, match="accepted Identity or Structure changed"):
        accept_outline(state, accepted_inputs_fingerprint="changed", source_manifest=source)
    original_item = source.items[0].canvas_item
    revised_canvas = WorkingCanvas(
        canvas_id="outline-source",
        revision=2,
        items=[original_item.model_copy(update={"content": original_item.content + "\nA new source line."})],
        positions={"manuscript": CanvasPosition(x=0, y=0)},
    )
    changed_source = build_literary_source_manifest(
        revised_canvas, expected_revision=2, item_ids=["manuscript"], scope="book"
    )
    with pytest.raises(ContinuationTransitionError, match="source snapshot changed"):
        accept_outline(
            state,
            accepted_inputs_fingerprint=accepted_milestone_fingerprint(session.accepted_milestones),
            source_manifest=changed_source,
        )

    chapters = list(state.outline_proposal.chapters)
    chapters[0] = chapters[0].model_copy(update={"source_heading": "I. Replaced"})
    with pytest.raises(ContinuationTransitionError, match="source division identity"):
        revise_outline(
            state, chapters=tuple(chapters), source_manifest=source,
            accepted_inputs_fingerprint=accepted_milestone_fingerprint(session.accepted_milestones),
        )

    rejected = reject_outline(state)
    assert rejected.outline_proposal is None
    assert rejected.outline_rejected
    assert rejected.outline_history == (state.outline_proposal,)


def test_refreshing_stale_working_outline_preserves_its_prior_reading(tmp_path):
    source, reading = _source()
    session = _session()
    state = propose_outline(
        session, workspace_id="observatory", identity_title="The Observatory",
        project_root=tmp_path, source_manifest=source, source_reading=reading,
    )
    changed_session = session.model_copy(update={
        "accepted_milestones": [
            *session.accepted_milestones,
            AcceptedMilestoneReference(
                milestone_id="whole_story_structure",
                revision=RevisionRef(artifact_id="structure", revision=2),
                accepted_content='{"structure.main":"A revised finite evidential expedition"}',
            ),
        ],
        "continuation": state,
    })
    refreshed = propose_outline(
        changed_session, workspace_id="observatory", identity_title="The Observatory",
        project_root=tmp_path, source_manifest=source, source_reading=reading,
    )
    assert refreshed.outline_proposal.proposal_id.endswith(":2")
    assert refreshed.outline_history == (state.outline_proposal,)


def test_source_free_outline_keeps_existing_generic_path(tmp_path):
    session = _session()
    state = propose_outline(
        session, workspace_id="generic", identity_title="Generic", project_root=tmp_path
    )
    assert state.outline_proposal is not None
    assert len(state.outline_proposal.chapters) == 1
    assert state.outline_proposal.source_manifest_sha256 is None


def test_source_derived_outline_proposal_is_bound_and_keeps_alternatives(tmp_path):
    source = _exploratory_source()
    output = HostAgentOutlineOutput(
        proposal_rationale="Each resident keeps an independent purpose while Inez tests what the screen's marks can establish.",
        alternative_readings=(
            "Treat the changed view as a mystery of physical arrangement.",
            "Treat the changed view as a story of several valuable uses that never need a single cause.",
        ),
        tradeoffs=("A measured inquiry preserves room for craft but needs cumulative evidence.",),
        risks=("Do not turn Mara or Tomas into Inez's assistants.",),
        chapters=(
            OutlineChapter(
                chapter_index=1,
                role="A changed view becomes a question",
                purpose="Inez notices the mismatch and asks to examine the hinge.",
                advancing_threads=("Inez's evidence-led inquiry", "Tomas's shadow craft"),
                character_pressure="Inez must ask without accusing; Tomas protects the private pleasure of his experiment.",
                reader_after="The screen is changed, but no hand is identified.",
                source_item_id="room-at-four",
                source_evidence="Inez asks to inspect the hinge.",
                source_interpretation="The request opens inquiry while keeping cause unresolved.",
            ),
            OutlineChapter(
                chapter_index=2,
                role="A repair is tested in use",
                purpose="Mara checks whether the repair holds as the light changes.",
                advancing_threads=("Mara's repair practice",),
                character_pressure="Mara accepts an honest seam without requiring the room to hold one perfect light.",
                reader_after="The screen's changing angle serves work beyond the mystery.",
                source_item_id="mara",
                source_evidence="Mara tests the repair in changing light.",
                source_interpretation="Mara's test is an accomplishment in its own right.",
                proposed_developments=("Inez may test the hinge later, if the author chooses.",),
            ),
        ),
    )
    proposal_state = propose_source_derived_outline(
        _session(),
        workspace_id="book7-outline",
        identity_title="The Light Behind the Fold",
        source_manifest=source,
        output=output,
    )
    proposal = proposal_state.outline_proposal
    assert proposal is not None
    assert proposal.source_manifest_sha256 == source.manifest_sha256
    assert proposal.chapters[0].source_section_sha256 is None
    assert proposal.chapters[0].source_evidence == "Inez asks to inspect the hinge."
    assert proposal.proposal_rationale == output.proposal_rationale
    assert proposal.alternative_readings == output.alternative_readings
    assert not proposal_state.outline_accepted
    edited = proposal.chapters[1].model_copy(update={"purpose": "Mara tests the seam and keeps her repair practice her own."})
    revised = revise_outline(
        proposal_state,
        chapters=(proposal.chapters[0], edited),
        source_manifest=source,
        accepted_inputs_fingerprint=accepted_milestone_fingerprint(_session().accepted_milestones),
    )
    assert revised.outline_proposal.chapters[1].purpose.startswith("Mara tests the seam")
    assert revised.outline_history == (proposal,)
    accepted = accept_outline(
        revised,
        accepted_inputs_fingerprint=accepted_milestone_fingerprint(_session().accepted_milestones),
        source_manifest=source,
    )
    assert accepted.outline_accepted


def test_source_derived_outline_refuses_unverified_evidence_or_existing_divisions(tmp_path):
    source = _exploratory_source()
    output = HostAgentOutlineOutput(
        proposal_rationale="A grounded proposal.",
        chapters=(OutlineChapter(
            chapter_index=1,
            role="Function",
            purpose="Purpose",
            character_pressure="Pressure",
            reader_after="Effect",
            source_item_id="room-at-four",
            source_evidence="An invented clue.",
            source_interpretation="Interpretation",
        ),),
    )
    with pytest.raises(ContinuationTransitionError, match="verbatim source evidence"):
        propose_source_derived_outline(
            _session(), workspace_id="book7-outline", identity_title="Book 7",
            source_manifest=source, output=output,
        )
    supported_source, reading = _source()
    with pytest.raises(ContinuationTransitionError, match="existing source-division path"):
        propose_source_derived_outline(
            _session(), workspace_id="observatory", identity_title="The Observatory",
            source_manifest=supported_source, source_reading=reading,
            output=output.model_copy(update={"chapters": (
                output.chapters[0].model_copy(update={"source_item_id":"manuscript", "source_evidence":"Sorrel receives the archive letter."}),
            )}),
        )


def test_legacy_source_free_outline_keeps_its_original_freshness_contract():
    session = _session()
    fingerprint = accepted_milestone_fingerprint(session.accepted_milestones)
    legacy = ContinuationState(
        outline_proposal=OutlineProposal(
            proposal_id="outline:legacy:1",
            title="Legacy",
            source_refs=("story_identity", "whole_story_structure"),
            source_fingerprint=fingerprint,
            chapters=(),
        )
    )
    accepted = accept_outline(
        legacy,
        accepted_inputs_fingerprint=fingerprint,
    )
    assert accepted.outline_accepted
