import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication, BeginnerWorkspaceError
from auteur.beginner.contracts import AcceptedMilestoneReference, RevisionRef, SessionEnvelope
from auteur.beginner.drafting import outline_from_accepted_continuation
from auteur.beginner.drafting import accept_beginner_chapter
from auteur.beginner.continuation import (
    ChapterPlan,
    ContinuationState,
    OutlineChapter,
    OutlineProposal,
    ScenePlan,
)
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.llm import LLMResponse
from auteur.llm.fake import FakeClient
import yaml


def _foundation_app(tmp_path, *, drafting_client=None):
    app = BeginnerWorkspaceApplication(tmp_path, "continuation-1", drafting_client=drafting_client)
    session = SessionEnvelope.new("project", "mystery", "A locked room")
    session = session.model_copy(
        update={
            "accepted_milestones": [
                AcceptedMilestoneReference(
                    milestone_id="whole_story_structure",
                    revision=RevisionRef(artifact_id="blueprint", revision=1),
                )
            ]
        }
    )
    app.session_store.create(session)
    return app


def test_continuation_requires_explicit_acceptance_at_each_boundary(tmp_path) -> None:
    app = _foundation_app(tmp_path)

    projection = app.propose_outline(
        expected_session_version=app.projection().session_version,
        command_id="outline-proposal",
    )
    assert projection.continuation.outline_proposal is not None
    assert "accept-outline" in projection.available_actions

    projection = app.accept_outline(
        expected_session_version=projection.session_version,
        command_id="outline-acceptance",
    )
    projection = app.propose_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="chapter-plan-proposal",
    )
    assert projection.continuation.chapter_plan is not None
    assert not projection.continuation.chapter_plan_accepted


def test_draft_handoff_records_accepted_inputs_without_writing_canon(tmp_path) -> None:
    app = _foundation_app(tmp_path)
    version = app.projection().session_version
    app.propose_outline(expected_session_version=version, command_id="outline")
    app.accept_outline(expected_session_version=app.projection().session_version, command_id="accept-outline")
    app.propose_chapter_plan(expected_session_version=app.projection().session_version, command_id="chapter")
    app.accept_chapter_plan(expected_session_version=app.projection().session_version, command_id="accept-chapter")
    app.propose_scene_plans(expected_session_version=app.projection().session_version, command_id="scenes")
    app.accept_scene_plans(expected_session_version=app.projection().session_version, command_id="accept-scenes")
    projection = app.prepare_draft_handoff(
        expected_session_version=app.projection().session_version,
        command_id="draft-handoff",
    )

    assert projection.continuation.draft_handoff.accepted_inputs == (
        "story_identity",
        "whole_story_structure",
        "outline",
        "chapter_plan",
        "scene_plan",
    )
    assert projection.continuation.draft_handoff.command == "auteur draft <project> 1"
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()


def test_working_scene_proposal_can_be_revised_before_explicit_acceptance(tmp_path) -> None:
    app = _foundation_app(tmp_path)
    app.propose_outline(expected_session_version=app.projection().session_version, command_id="outline")
    app.accept_outline(expected_session_version=app.projection().session_version, command_id="accept-outline")
    app.propose_chapter_plan(expected_session_version=app.projection().session_version, command_id="chapter")
    app.accept_chapter_plan(expected_session_version=app.projection().session_version, command_id="accept-chapter")
    proposed = app.propose_scene_plans(
        expected_session_version=app.projection().session_version,
        command_id="scenes",
    )
    original = proposed.continuation.scene_plans
    assert len(original) == 1
    assert not proposed.continuation.scene_plans_accepted

    revised = app.revise_scene_plans(
        expected_session_version=proposed.session_version,
        command_id="revise-scenes",
        scene_plans=[
            ScenePlan(
                scene_id="market-letter",
                purpose="Sorrel receives Ren's discovery and invites Kio, whose independent commitment keeps him at the market.",
                pov="Sorrel",
                location="Noon Market",
                key_events=("Ren brings the archive letter", "Kio chooses the exchange ribbon"),
                entry_state="Sorrel is drawing a city she has never seen.",
                immediate_goal="Learn whether the observatory index can help her search.",
                conflict="The evidence offers a real lead without confirming the blue capital.",
                important_change="The expedition becomes a shared, bounded undertaking.",
                ending_state="Sorrel has an invitation and knows Kio has chosen his own event.",
                continuity_constraints=("Keep the capital and route unknown.",),
            ),
            ScenePlan(
                scene_id="evening-preparations",
                purpose="Jessa prepares for the expedition from her practical station-building ambition while the companions gather.",
                pov="Sorrel",
                location="Academy rooms",
                key_events=("Jessa checks the return allocations", "Ren and Sorrel carry the atlas together"),
                entry_state="The expedition has been agreed but not yet begun.",
                immediate_goal="Prepare for a week away.",
                conflict="Sorrel wants the lost city while Jessa attends to durable, ordinary travel needs.",
                important_change="The journey acquires practical companionship without resolving its mystery.",
                ending_state="The three friends go downstairs for supper.",
                continuity_constraints=("Do not turn Jessa's practical interest into a promise to find the city.",),
            ),
        ],
    )

    assert [scene.scene_id for scene in revised.continuation.scene_plans] == [
        "market-letter",
        "evening-preparations",
    ]
    assert revised.continuation.scene_plan_history == (original,)
    assert not revised.continuation.scene_plans_accepted

    accepted = app.accept_scene_plans(
        expected_session_version=revised.session_version,
        command_id="accept-revised-scenes",
    )
    assert accepted.continuation.scene_plans_accepted
    with pytest.raises(BeginnerWorkspaceError, match="accepted Scene plans cannot be revised"):
        app.revise_scene_plans(
            expected_session_version=accepted.session_version,
            command_id="revise-after-acceptance",
            scene_plans=[scene.model_dump(mode="json") for scene in revised.continuation.scene_plans],
        )


def test_explicitly_empty_scene_events_stay_empty_without_breaking_legacy_cartographer_fallback() -> None:
    source_scene = {"scene_id": "source-scene", "key_events": ["Cartographer event"]}
    outline = OutlineProposal(
        proposal_id="outline:scene-test:1",
        title="Scene test",
        source_refs=("story_identity",),
        chapters=(OutlineChapter(
            chapter_index=1,
            role="Begin the work",
            purpose="Open the story through one bounded event.",
            character_pressure="The protagonist wants to understand a clue.",
            reader_after="The clue has a possible meaning.",
        ),),
    )
    chapter = ChapterPlan(
        chapter_index=1,
        role="Begin the work",
        what_changes="The clue becomes a question.",
        character_pressure="The protagonist wants to understand a clue.",
        reader_knows="The clue exists.",
        reader_feels="Curiosity.",
        recommended_shape="Encounter and consider the clue.",
    )

    def drafted_events(overridden: bool) -> list[str]:
        continuation = ContinuationState(
            outline_proposal=outline,
            outline_accepted=True,
            chapter_plan=chapter,
            chapter_plan_accepted=True,
            scene_plans=(ScenePlan(
                scene_id="source-scene",
                purpose="A scene with a deliberate event list.",
                pov="protagonist",
                key_events=(),
                key_events_overridden=overridden,
                entry_state="Before the scene.",
                immediate_goal="Notice the clue.",
                conflict="Its meaning is unknown.",
                important_change="The clue raises a question.",
                ending_state="The question remains open.",
                source_cartographer_scene=source_scene,
            ),),
            scene_plans_accepted=True,
        )
        return outline_from_accepted_continuation(continuation)["scenes"][0]["key_events"]

    assert drafted_events(overridden=True) == []
    assert drafted_events(overridden=False) == ["Cartographer event"]


def test_cartographer_scenes_survive_the_accepted_chapter_handoff(tmp_path) -> None:
    source_outline = {
        "scope": "chapter",
        "chapter_index": 1,
        "chapter_summary": "The mapmaker marks what the dated chart supports.",
        "scenes": [
            {
                "scene_id": "opening-record",
                "pov_character": "mapmaker",
                "location": "chart room",
                "summary": "The mapmaker compares dated marks and leaves unexplained gaps open.",
                "key_events": ["Compare the dated marks", "Mark the unsupported gaps"],
                "character_state_changes": [
                    {"character": "mapmaker", "field": "record_status", "before": "unreviewed", "after": "partial"}
                ],
                "arc_advancements": [],
                "estimated_tension": 3,
                "emotional_tone": "quiet unease",
            },
            {
                "scene_id": "festival-request",
                "pov_character": "mapmaker",
                "location": "festival table",
                "summary": "The sibling requests a bounded copy of the old route.",
                "key_events": ["Receive the sibling's request", "Offer the marked partial copy"],
                "character_state_changes": [],
                "arc_advancements": [],
                "estimated_tension": 4,
                "emotional_tone": "cautious trust",
            },
        ],
        "arc_pushes": ["Move from private checking toward a shared choice."],
        "contract_compliance": [],
        "expected_elements_touched": [],
        "forbidden_tropes_avoided": [],
        "estimated_chapter_tension": 3,
        "thematic_reinforcement": "Share evidence without claiming what remains unknown.",
        "conflict_report": None,
    }
    (tmp_path / "cartographer_outline.yaml").write_text(
        yaml.safe_dump({"title": "A choice about what to share", "total_chapters": 1, "chapters": [source_outline]}),
        encoding="utf-8",
    )
    app = _foundation_app(tmp_path)
    projection = app.propose_outline(
        expected_session_version=app.projection().session_version,
        command_id="cartographer-outline",
    )
    projection = app.accept_outline(
        expected_session_version=projection.session_version,
        command_id="cartographer-outline-accept",
    )
    projection = app.propose_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="cartographer-chapter",
    )
    projection = app.accept_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="cartographer-chapter-accept",
    )
    projection = app.propose_scene_plans(
        expected_session_version=projection.session_version,
        command_id="cartographer-scenes",
    )

    assert [scene.scene_id for scene in projection.continuation.scene_plans] == [
        "opening-record",
        "festival-request",
    ]
    assert projection.continuation.scene_plans[0].source_cartographer_scene == source_outline["scenes"][0]

    projection = app.accept_scene_plans(
        expected_session_version=projection.session_version,
        command_id="cartographer-scenes-accept",
    )
    chapter_outline = outline_from_accepted_continuation(projection.continuation)

    assert chapter_outline["arc_pushes"] == source_outline["arc_pushes"]
    assert chapter_outline["thematic_reinforcement"] == source_outline["thematic_reinforcement"]
    assert chapter_outline["scenes"] == [
        {
            **source_outline["scenes"][0],
            "entry_state": projection.continuation.scene_plans[0].entry_state,
            "immediate_goal": projection.continuation.scene_plans[0].immediate_goal,
            "conflict": projection.continuation.scene_plans[0].conflict,
            "continuity_constraints": list(projection.continuation.scene_plans[0].continuity_constraints),
        },
        {
            **source_outline["scenes"][1],
            "entry_state": projection.continuation.scene_plans[1].entry_state,
            "immediate_goal": projection.continuation.scene_plans[1].immediate_goal,
            "conflict": projection.continuation.scene_plans[1].conflict,
            "continuity_constraints": list(projection.continuation.scene_plans[1].continuity_constraints),
        },
    ]


def test_projection_reorients_to_review_after_chapter_draft_exists(tmp_path) -> None:
    app = _foundation_app(tmp_path)
    version = app.projection().session_version
    app.propose_outline(expected_session_version=version, command_id="outline")
    app.accept_outline(expected_session_version=app.projection().session_version, command_id="accept-outline")
    app.propose_chapter_plan(expected_session_version=app.projection().session_version, command_id="chapter")
    app.accept_chapter_plan(expected_session_version=app.projection().session_version, command_id="accept-chapter")
    app.propose_scene_plans(expected_session_version=app.projection().session_version, command_id="scenes")
    app.accept_scene_plans(expected_session_version=app.projection().session_version, command_id="accept-scenes")
    app.prepare_draft_handoff(expected_session_version=app.projection().session_version, command_id="draft")
    draft_path = tmp_path / "chapters" / "01" / "draft_v1.md"
    draft_path.parent.mkdir(parents=True)
    draft_path.write_text("Chapter 1", encoding="utf-8")

    projection = app.projection()

    assert projection.continuation.draft_status == "drafted"
    assert "review-chapter-1" in projection.available_actions



def test_in_app_draft_remains_candidate_until_explicit_acceptance(tmp_path) -> None:
    client = FakeClient([
        LLMResponse(text="Chapter 1 candidate prose.", input_tokens=8, output_tokens=6),
        *[LLMResponse(text="findings: []", input_tokens=2, output_tokens=2) for _ in range(5)],
    ])
    app = _foundation_app(tmp_path, drafting_client=client)
    app._default_identity().to_yaml(tmp_path / "story_identity.yaml")
    projection = app.projection()
    for method, command_id in (
        (app.propose_outline, "candidate-outline"),
        (app.accept_outline, "candidate-accept-outline"),
        (app.propose_chapter_plan, "candidate-chapter"),
        (app.accept_chapter_plan, "candidate-accept-chapter"),
        (app.propose_scene_plans, "candidate-scenes"),
        (app.accept_scene_plans, "candidate-accept-scenes"),
        (app.prepare_draft_handoff, "candidate-handoff"),
    ):
        projection = method(expected_session_version=projection.session_version, command_id=command_id)

    projection = app.draft_chapter_one(
        expected_session_version=projection.session_version,
        command_id="candidate-draft",
    )

    assert projection.continuation.draft_status == "drafted"
    assert (tmp_path / "chapters" / "01" / "draft_v1.md").is_file()
    assert (tmp_path / "chapters" / "01" / "validation_v1.json").is_file()
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()
    assert not (tmp_path / "bible.json").exists()

    accept_latest_chapter(tmp_path, 1, command_id="explicit-accept", owner=accept_beginner_chapter)
    accepted = app.projection()
    assert accepted.continuation.draft_status == "accepted"
    assert "review-chapter-1" not in accepted.available_actions
    assert "draft-chapter-1" not in accepted.available_actions
    assert (tmp_path / "chapters" / "01" / "final.md").is_file()
    assert (tmp_path / "bible.json").is_file()


def test_upstream_change_marks_downstream_continuation_stale(tmp_path) -> None:
    app = _foundation_app(tmp_path)
    projection = app.projection()
    for method, command_id in (
        (app.propose_outline, "stale-outline"),
        (app.accept_outline, "stale-accept-outline"),
        (app.propose_chapter_plan, "stale-chapter"),
        (app.accept_chapter_plan, "stale-accept-chapter"),
        (app.propose_scene_plans, "stale-scenes"),
        (app.accept_scene_plans, "stale-accept-scenes"),
        (app.prepare_draft_handoff, "stale-handoff"),
    ):
        projection = method(expected_session_version=projection.session_version, command_id=command_id)
    session = app.session_store.load()
    changed = session.accepted_milestones[0].model_copy(
        update={"fingerprint": "changed-upstream-fingerprint"}
    )
    app.session_store.update(
        session.session_version,
        lambda current: current.model_copy(update={"accepted_milestones": [changed, *current.accepted_milestones[1:]]}),
    )
    stale = app.projection()
    assert stale.continuation.stale is True
    assert stale.continuation.draft_handoff.status == "stale"
    assert "review-stale-continuation" in stale.available_actions
    assert "prepare-host-agent-chapter" not in stale.available_actions
    assert "draft-chapter-1" not in stale.available_actions


def test_stale_unaccepted_outline_can_be_reproposed_from_current_accepted_sources(tmp_path) -> None:
    from auteur.beginner.continuation import accepted_milestone_fingerprint
    from auteur.beginner.continuation_workflow import propose_outline

    app = _foundation_app(tmp_path)
    initial = app.propose_outline(
        expected_session_version=app.projection().session_version,
        command_id="stale-reproposal-initial",
    )
    session = app.session_store.load()
    changed = session.accepted_milestones[0].model_copy(
        update={"fingerprint": "updated-structure-fingerprint"}
    )
    app.session_store.update(
        session.session_version,
        lambda current: current.model_copy(update={"accepted_milestones": [changed]}),
    )
    stale = app.projection()

    assert stale.continuation.stale is True
    assert "propose-outline" in stale.available_actions
    refreshed = propose_outline(
        app.session_store.load(),
        workspace_id=app.workspace_id,
        identity_title="A locked room",
        project_root=tmp_path,
    )

    assert refreshed.stale is False
    assert refreshed.outline_accepted is False
    assert refreshed.outline_proposal.proposal_id == (
        initial.continuation.outline_proposal.proposal_id.rsplit(":", 1)[0] + ":2"
    )
    assert refreshed.outline_proposal.source_fingerprint == accepted_milestone_fingerprint(
        app.session_store.load().accepted_milestones
    )


def test_stale_accepted_outline_is_not_silently_replaced(tmp_path) -> None:
    import pytest

    from auteur.beginner.continuation_workflow import ContinuationTransitionError, propose_outline

    app = _foundation_app(tmp_path)
    proposed = app.propose_outline(
        expected_session_version=app.projection().session_version,
        command_id="accepted-stale-outline-initial",
    )
    app.accept_outline(
        expected_session_version=proposed.session_version,
        command_id="accepted-stale-outline-accept",
    )
    session = app.session_store.load()
    changed = session.accepted_milestones[0].model_copy(
        update={"fingerprint": "updated-structure-fingerprint"}
    )
    app.session_store.update(
        session.session_version,
        lambda current: current.model_copy(update={"accepted_milestones": [changed]}),
    )

    with pytest.raises(ContinuationTransitionError, match="accepted outline is stale"):
        propose_outline(
            app.session_store.load(),
            workspace_id=app.workspace_id,
            identity_title="A locked room",
            project_root=tmp_path,
        )


def test_restart_reload_preserves_continuation_and_replays_receipt(tmp_path) -> None:
    app = _foundation_app(tmp_path)
    projection = app.propose_outline(expected_session_version=1, command_id="reload-outline")
    restarted = BeginnerWorkspaceApplication(tmp_path, "continuation-1")
    replay = restarted.propose_outline(expected_session_version=999, command_id="reload-outline")
    assert replay.continuation.outline_proposal.proposal_id == projection.continuation.outline_proposal.proposal_id
    assert len(replay.continuation.outline_proposal.chapters) == 1
    assert restarted.session_store.load().session_version == projection.session_version


def test_repeated_scene_plan_command_completes_receipt(tmp_path) -> None:
    app = _foundation_app(tmp_path)
    projection = app.propose_outline(
        expected_session_version=app.projection().session_version,
        command_id="repeat-outline",
    )
    projection = app.accept_outline(
        expected_session_version=projection.session_version,
        command_id="repeat-accept-outline",
    )
    projection = app.propose_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="repeat-chapter",
    )
    projection = app.accept_chapter_plan(
        expected_session_version=projection.session_version,
        command_id="repeat-accept-chapter",
    )
    projection = app.propose_scene_plans(
        expected_session_version=projection.session_version,
        command_id="repeat-scenes-first",
    )

    replayed_shape = app.propose_scene_plans(
        expected_session_version=projection.session_version,
        command_id="repeat-scenes-second",
    )

    assert replayed_shape.continuation.scene_plans == projection.continuation.scene_plans
    assert app.receipt_store.load("repeat-scenes-second").status == "complete"
