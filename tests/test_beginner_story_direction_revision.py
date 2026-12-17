from __future__ import annotations

import json

import pytest

from auteur.beginner.application import BeginnerConcurrencyError, BeginnerWorkspaceError
from auteur.beginner.contracts import DecisionStage
from auteur.beginner.discovery_models import LiterarySourceClaim, LiterarySourceReading
from auteur.beginner.literary_formalization import build_literary_source_manifest
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from tests.test_host_agent_source_outline import _canvas, _identity, _ready_app


def _revision_response(request, manifest):
    reading = LiterarySourceReading(
        source_manifest_sha256=manifest.manifest_sha256,
        explicit_meanings=(
            LiterarySourceClaim(
                statement="Inez asks to inspect the hinge.",
                evidence="May I look at the hinge?",
                source_item_ids=("room-at-four",),
            ),
        ),
    )
    return build_host_agent_response(
        request,
        json.dumps(
            {
                "source_manifest_sha256": manifest.manifest_sha256,
                "literary_source_reading": reading.model_dump(mode="json"),
                "identity_candidate": _identity().model_dump(mode="json"),
                "tradeoffs": ["The route stays open while the local evidence remains precise."],
                "risks": ["Do not let an image of passage imply a safe crossing."],
            },
            ensure_ascii=False,
        ),
        runtime="test-host-agent",
        model="fixture",
    ).model_dump()


@pytest.mark.parametrize("interrupt_at", ["before-session-write", "after-session-write"])
@pytest.mark.parametrize("discovery_interrupt_at", ["before-overlay-write", "after-overlay-write"])
def test_source_grounded_story_direction_revision_stays_working_until_acceptance(
    tmp_path, monkeypatch, interrupt_at, discovery_interrupt_at
):
    app, manifest = _ready_app(tmp_path)
    parent = app.session_store.load()
    original_direction = next(
        reference for reference in parent.accepted_milestones
        if reference.milestone_id == "story_direction"
    )
    revised_intention = (
        "Keep Inez's inquiry fair, while letting the harbor's shifting lights make the crossing "
        "feel spacious without proving that a passage is safe. Tomas's apprenticeship remains his own."
    )

    app.open_revision(
        revision_id="sky-signal-direction-revision",
        stage=DecisionStage.STORY_IDENTITY,
        expected_session_version=parent.session_version,
        command_id="open-sky-signal-direction-revision",
    )
    projection = app.reanalyze_premise(
        premise=revised_intention,
        expected_session_version=app.projection().session_version,
        command_id="reanalyze-sky-signal-direction-revision",
    )
    handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=projection.session_version,
        command_id="prepare-sky-signal-direction-revision-discovery",
    )
    request = load_host_agent_request(app.session_store.workspace_root / handoff["request_path"])
    assert request.settings["expected_session_version"] == projection.session_version
    assert json.loads(request.user)["author_intention"] == revised_intention
    assert request.settings["source_manifest_sha256"] == manifest.manifest_sha256

    reading = LiterarySourceReading(
        source_manifest_sha256=manifest.manifest_sha256,
        explicit_meanings=(
            LiterarySourceClaim(
                statement="Inez observes the harbor lights from shore.",
                evidence="Mara tests the repair in changing light.",
                source_item_ids=("mara",),
            ),
        ),
        supported_interpretations=(
            LiterarySourceClaim(
                statement="The crossing can offer a changed perception without establishing safety.",
                evidence="A fair, tactile mystery follows the screen's physical evidence.",
                source_item_ids=("story-vision",),
            ),
        ),
    )
    revised_identity = _identity().model_copy(
        update={
            "core_answer": (
                "Inez follows the screen's physical evidence while the harbor's moving lights "
                "make familiar water feel newly spacious; the crossing's safety remains unknown."
            ),
            "central_engine": _identity().central_engine.model_copy(
                update={
                    "change": "Inez distinguishes a newly felt possibility from what the evidence proves."
                }
            ),
        }
    )
    response = build_host_agent_response(
        request,
        json.dumps(
            {
                "source_manifest_sha256": manifest.manifest_sha256,
                "literary_source_reading": reading.model_dump(mode="json"),
                "identity_candidate": revised_identity.model_dump(mode="json"),
                "tradeoffs": ["The crossing gains sensory attraction while its practical outcome stays open."],
                "risks": ["Do not turn an altered view into proof of safe passage."],
            },
            ensure_ascii=False,
        ),
        runtime="test-host-agent",
        model="fixture",
    ).model_dump()
    if discovery_interrupt_at == "before-overlay-write":
        original_save_journey = app._save_journey

        def interrupt_before_discovery_overlay(*_args, **_kwargs):
            raise OSError("simulated interruption before revised Discovery overlay persistence")

        monkeypatch.setattr(app, "_save_journey", interrupt_before_discovery_overlay)
        with pytest.raises(OSError, match="simulated interruption"):
            app.complete_host_agent_source_discovery(
                expected_session_version=handoff["expected_session_version"],
                command_id="complete-sky-signal-direction-revision-discovery",
                response_payload=response,
            )
        monkeypatch.setattr(app, "_save_journey", original_save_journey)
        app = type(app)(tmp_path, "book7-outline")
        alternate_body = json.loads(response["text"])
        alternate_body["tradeoffs"] = ["A different valid response must not reuse the interrupted command."]
        alternate_response = build_host_agent_response(
            request,
            json.dumps(alternate_body, ensure_ascii=False),
            runtime="test-host-agent",
            model="fixture",
        ).model_dump()
        with pytest.raises(BeginnerWorkspaceError, match="operation intent conflict"):
            app.complete_host_agent_source_discovery(
                expected_session_version=handoff["expected_session_version"],
                command_id="complete-sky-signal-direction-revision-discovery",
                response_payload=alternate_response,
            )
        assert app._active_discovery_recommendation(app.session_store.load()) is None
    else:
        original_complete = app.receipt_store.complete

        def interrupt_after_discovery_persistence(*_args, **_kwargs):
            raise OSError("simulated interruption after revised Discovery persistence")

        monkeypatch.setattr(app.receipt_store, "complete", interrupt_after_discovery_persistence)
        with pytest.raises(OSError, match="simulated interruption"):
            app.complete_host_agent_source_discovery(
                expected_session_version=handoff["expected_session_version"],
                command_id="complete-sky-signal-direction-revision-discovery",
                response_payload=response,
            )
        monkeypatch.setattr(app.receipt_store, "complete", original_complete)
    app = type(app)(tmp_path, "book7-outline")
    projection = app.complete_host_agent_source_discovery(
        expected_session_version=handoff["expected_session_version"],
        command_id="complete-sky-signal-direction-revision-discovery",
        response_payload=response,
    )
    assert projection.discovery.selected_direction_id is None
    revised_direction = projection.discovery.directions[0]
    assert revised_direction.summary == revised_identity.core_answer
    with pytest.raises(BeginnerWorkspaceError, match="select a Story Discovery direction"):
        app.accept_revised_story_direction(
            revision_id="sky-signal-direction-revision",
            expected_session_version=projection.session_version,
            command_id="reject-unselected-sky-signal-revision",
        )

    selected_version = projection.session_version
    original_save_journey = app._save_journey

    def interrupt_selection_overlay(*_args, **_kwargs):
        raise OSError("simulated interruption before revised selection persistence")

    monkeypatch.setattr(app, "_save_journey", interrupt_selection_overlay)
    with pytest.raises(OSError, match="simulated interruption"):
        app.select_story_direction(
            direction_id=revised_direction.direction_id,
            expected_session_version=selected_version,
            command_id="select-sky-signal-revised-direction",
        )
    monkeypatch.setattr(app, "_save_journey", original_save_journey)
    app = type(app)(tmp_path, "book7-outline")
    projection = app.select_story_direction(
        direction_id=revised_direction.direction_id,
        expected_session_version=selected_version,
        command_id="select-sky-signal-revised-direction",
    )
    assert projection.identity_candidate.core_answer == revised_identity.core_answer
    still_parent = app.session_store.load()
    assert still_parent.premise == parent.premise
    assert still_parent.discovery_recommendation == parent.discovery_recommendation
    assert still_parent.accepted_milestones == parent.accepted_milestones
    app.open_milestone_review(
        stage=DecisionStage.DISCOVER,
        expected_session_version=projection.session_version,
        command_id="review-sky-signal-revised-direction",
    )
    projection = app.projection()

    if interrupt_at == "before-session-write":
        original_update = app.session_store.update

        def interrupt_before_acceptance(*_args, **_kwargs):
            raise OSError("simulated interruption before Story Direction persistence")

        monkeypatch.setattr(app.session_store, "update", interrupt_before_acceptance)
        with pytest.raises(OSError, match="simulated interruption"):
            app.accept_revised_story_direction(
                revision_id="sky-signal-direction-revision",
                expected_session_version=projection.session_version,
                command_id="accept-sky-signal-revised-direction",
            )
        monkeypatch.setattr(app.session_store, "update", original_update)
    else:
        original_complete = app.receipt_store.complete

        def interrupt_after_acceptance(*_args, **_kwargs):
            raise OSError("simulated interruption after Story Direction persistence")

        monkeypatch.setattr(app.receipt_store, "complete", interrupt_after_acceptance)
        with pytest.raises(OSError, match="simulated interruption"):
            app.accept_revised_story_direction(
                revision_id="sky-signal-direction-revision",
                expected_session_version=projection.session_version,
                command_id="accept-sky-signal-revised-direction",
            )
        monkeypatch.setattr(app.receipt_store, "complete", original_complete)

    resumed_app = type(app)(tmp_path, "book7-outline")
    accepted = resumed_app.accept_revised_story_direction(
        revision_id="sky-signal-direction-revision",
        expected_session_version=projection.session_version,
        command_id="accept-sky-signal-revised-direction",
    )
    assert accepted.accepted is True
    assert accepted.revision == 2
    final = resumed_app.session_store.load()
    direction_revisions = [
        reference for reference in final.accepted_milestones
        if reference.milestone_id == "story_direction"
    ]
    assert len(direction_revisions) == 2
    assert direction_revisions[0] == original_direction
    assert direction_revisions[-1].fingerprint != original_direction.fingerprint
    accepted_content = json.loads(direction_revisions[-1].accepted_content)
    assert accepted_content["direction_id"] == revised_direction.direction_id
    assert accepted_content["identity_candidate"]["core_answer"] == revised_identity.core_answer
    assert final.premise == revised_intention
    assert final.discovery_recommendation.selected_direction_id == revised_direction.direction_id
    assert final.stages[DecisionStage.STORY_IDENTITY].lifecycle.value == "working"
    assert final.stages[DecisionStage.STORY_STRUCTURE].lifecycle.value == "working"
    assert final.accepted_milestones[-1].selected_option == revised_direction.direction_id

    resumed = type(app)(tmp_path, "book7-outline").projection()
    assert resumed.revision.active_revision_id is None
    assert resumed.discovery.selected_direction_id == revised_direction.direction_id


def test_revision_discovery_response_is_stale_after_active_interpretation_changes(tmp_path):
    app, manifest = _ready_app(tmp_path)
    parent = app.session_store.load()
    app.open_revision(
        revision_id="stale-direction-revision",
        stage=DecisionStage.STORY_IDENTITY,
        expected_session_version=parent.session_version,
        command_id="open-stale-direction-revision",
    )
    first = app.reanalyze_premise(
        premise=parent.premise + " The image of movement must not certify safe passage.",
        expected_session_version=app.projection().session_version,
        command_id="reanalyze-first-stale-direction",
    )
    handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=first.session_version,
        command_id="prepare-stale-direction-discovery",
    )
    request = load_host_agent_request(app.session_store.workspace_root / handoff["request_path"])
    response = _revision_response(request, manifest)

    app.reanalyze_premise(
        premise=parent.premise + " The ferry's route and its safety remain unresolved.",
        expected_session_version=app.projection().session_version,
        command_id="reanalyze-second-stale-direction",
    )
    with pytest.raises(BeginnerConcurrencyError, match="analysis changed|basis changed|Project changed"):
        app.complete_host_agent_source_discovery(
            expected_session_version=handoff["expected_session_version"],
            command_id="complete-stale-direction-discovery",
            response_payload=response,
        )
    assert app.session_store.load().discovery_recommendation == parent.discovery_recommendation


def test_revision_discovery_response_is_stale_after_selected_source_changes(tmp_path):
    app, manifest = _ready_app(tmp_path)
    parent = app.session_store.load()
    app.open_revision(
        revision_id="source-stale-direction-revision",
        stage=DecisionStage.STORY_IDENTITY,
        expected_session_version=parent.session_version,
        command_id="open-source-stale-direction-revision",
    )
    projection = app.reanalyze_premise(
        premise=parent.premise + " Preserve the screen's unresolved cause.",
        expected_session_version=app.projection().session_version,
        command_id="reanalyze-source-stale-direction",
    )
    handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=projection.session_version,
        command_id="prepare-source-stale-direction-discovery",
    )
    request = load_host_agent_request(app.session_store.workspace_root / handoff["request_path"])
    response = _revision_response(request, manifest)
    changed = build_literary_source_manifest(
        _canvas(revision=2),
        expected_revision=2,
        item_ids=["story-vision", "room-at-four", "mara"],
        scope="book",
    )
    source_path = app.session_store.session_path.parent / "literary-source.json"
    source_path.write_text(changed.model_dump_json(indent=2), encoding="utf-8")

    with pytest.raises(BeginnerConcurrencyError, match="source|Discovery basis"):
        app.complete_host_agent_source_discovery(
            expected_session_version=handoff["expected_session_version"],
            command_id="complete-source-stale-direction-discovery",
            response_payload=response,
        )
    assert app.session_store.load().discovery_recommendation == parent.discovery_recommendation


def test_revision_discovery_does_not_persist_after_session_version_changes(tmp_path):
    app, manifest = _ready_app(tmp_path)
    parent = app.session_store.load()
    app.open_revision(
        revision_id="concurrent-direction-revision",
        stage=DecisionStage.STORY_IDENTITY,
        expected_session_version=parent.session_version,
        command_id="open-concurrent-direction-revision",
    )
    projection = app.reanalyze_premise(
        premise=parent.premise + " Preserve the screen's unresolved cause.",
        expected_session_version=app.projection().session_version,
        command_id="reanalyze-concurrent-direction",
    )
    handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=projection.session_version,
        command_id="prepare-concurrent-direction-discovery",
    )
    request = load_host_agent_request(app.session_store.workspace_root / handoff["request_path"])
    response = _revision_response(request, manifest)
    app.session_store.update(handoff["expected_session_version"], lambda current: current)

    with pytest.raises(BeginnerConcurrencyError, match="Project changed"):
        app.complete_host_agent_source_discovery(
            expected_session_version=handoff["expected_session_version"],
            command_id="complete-concurrent-direction-discovery",
            response_payload=response,
        )
    assert app.session_store.load().discovery_recommendation == parent.discovery_recommendation
    assert app._active_discovery_recommendation(app.session_store.load()) is None
    with pytest.raises(BeginnerConcurrencyError, match="already refused as stale"):
        app.complete_host_agent_source_discovery(
            expected_session_version=handoff["expected_session_version"],
            command_id="retry-concurrent-direction-discovery",
            response_payload=response,
        )


def test_revision_selection_does_not_persist_after_concurrent_session_change(tmp_path, monkeypatch):
    app, manifest = _ready_app(tmp_path)
    parent = app.session_store.load()
    app.open_revision(
        revision_id="concurrent-selection-revision",
        stage=DecisionStage.STORY_IDENTITY,
        expected_session_version=parent.session_version,
        command_id="open-concurrent-selection-revision",
    )
    projection = app.reanalyze_premise(
        premise=parent.premise + " The screen remains incomplete evidence.",
        expected_session_version=app.projection().session_version,
        command_id="reanalyze-concurrent-selection-revision",
    )
    handoff = app.prepare_host_agent_source_discovery(
        expected_session_version=projection.session_version,
        command_id="prepare-concurrent-selection-discovery",
    )
    request = load_host_agent_request(app.session_store.workspace_root / handoff["request_path"])
    app.complete_host_agent_source_discovery(
        expected_session_version=handoff["expected_session_version"],
        command_id="complete-concurrent-selection-discovery",
        response_payload=_revision_response(request, manifest),
    )
    direction = app.projection().discovery.directions[0]
    expected = app.projection().session_version
    original_update = app.session_store.update

    def concurrent_update(expected_session_version, mutate):
        original_update(
            expected_session_version,
            lambda current: current.model_copy(update={"premise": current.premise + " Concurrent edit."}),
        )
        return original_update(expected_session_version, mutate)

    monkeypatch.setattr(app.session_store, "update", concurrent_update)
    with pytest.raises(BeginnerConcurrencyError, match="session version mismatch"):
        app.select_story_direction(
            direction_id=direction.direction_id,
            expected_session_version=expected,
            command_id="select-after-concurrent-edit",
        )
    resumed = type(app)(tmp_path, "book7-outline")
    assert resumed.projection().discovery.selected_direction_id is None

