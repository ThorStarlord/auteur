from __future__ import annotations

from pathlib import Path
import runpy

import pytest
import yaml

from auteur.cli import main
from auteur.cli_parser import build_parser
from auteur.llm import LLMResponse
from auteur.host_agent import build_host_agent_response
from auteur.quick_draft import (
    DEFAULT_LENSES,
    STATUS,
    _provider_model_label,
    complete_quick_draft_host_agent_response,
    parse_quick_draft_args,
    prepare_quick_draft_host_agent_request,
    prepare_quick_draft_shape_handoff,
    project_quick_draft_discoveries,
    project_quick_draft_session,
    run_quick_draft,
    save_quick_draft_revision,
)


PREMISE = (
    "Detective Miller learns that every suspect remembers a murder differently, "
    "and one version implicates him."
)
FIRST_SCENE = (
    "Miller interviews Suspect Vance, who calmly describes Miller committing "
    "the murder that Miller is supposed to investigate."
)


class FakeDraftLLM:
    def __init__(self) -> None:
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        return LLMResponse(
            text=(
                "# Chapter 1\n\n"
                "Vance did not look frightened. That was the first thing Miller noticed.\n\n"
                '\"You were holding the knife,\" Vance said.'
            ),
            input_tokens=120,
            output_tokens=45,
        )


def test_quick_draft_parser_accepts_exactly_two_story_inputs() -> None:
    args = parse_quick_draft_args([PREMISE, FIRST_SCENE])
    assert args.premise == PREMISE
    assert args.first_scene == FIRST_SCENE

    with_experience = parse_quick_draft_args([
        PREMISE, FIRST_SCENE, "--reader-experience", "wonder and grief together",
    ])
    assert with_experience.reader_experience == "wonder and grief together"

    with pytest.raises(SystemExit):
        parse_quick_draft_args([PREMISE])
    with pytest.raises(SystemExit):
        parse_quick_draft_args([PREMISE, FIRST_SCENE, "extra decision"])


def test_quick_draft_creates_only_provisional_scaffolding_and_one_scene_draft(
    tmp_path: Path,
) -> None:
    llm = FakeDraftLLM()

    result = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
        llm=llm,
        provider_label="fake",
    )

    assert result.draft_path.is_file()
    assert result.scaffold_path.is_file()
    assert len(llm.requests) == 1
    assert result.elapsed_seconds < 30.0

    draft = result.draft_path.read_text(encoding="utf-8")
    assert "Vance did not look frightened" in draft

    scaffold = yaml.safe_load(result.scaffold_path.read_text(encoding="utf-8"))
    assert scaffold["status"] == STATUS
    assert scaffold["authority"] == {
        "story_setup": "not_accepted",
        "structure": "not_accepted",
        "scene_draft": "working_only",
        "canon_acceptance": "deferred_until_after_draft",
        "structural_reconciliation": "deferred_until_after_draft",
    }
    assert scaffold["inputs"]["premise"] == PREMISE
    assert scaffold["inputs"]["first_scene_intent"] == FIRST_SCENE
    assert scaffold["draft"]["status"] == "draft_ready"
    assert scaffold["draft"]["accepted"] is False
    assert scaffold["draft"]["review_status"] == "not_reviewed"
    assert scaffold["draft"]["thirty_second_target_met"] is True

    lenses = scaffold["inferred_scaffolding"]["lenses"]
    assert [entry["name"] for entry in lenses] == list(DEFAULT_LENSES)
    assert {entry["status"] for entry in lenses} == {STATUS}
    identity = scaffold["inferred_scaffolding"]["identity_container"]
    assert identity["status"] == STATUS
    assert identity["target_experience"]["status"] == STATUS
    assert identity["story_type"]["status"] == STATUS
    assert identity["central_engine"]["status"] == STATUS
    assert scaffold["inferred_scaffolding"]["scene_plan"]["status"] == STATUS

    # The spike must not impersonate normal accepted project state.
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()
    assert not (tmp_path / "bible.json").exists()
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()
    assert not list(tmp_path.glob("**/validation_v*.json"))

    request = llm.requests[0]
    assert PREMISE in request.user
    assert FIRST_SCENE in request.user
    assert request.max_tokens == 1800


def test_quick_draft_cli_defaults_to_host_agent_without_provider(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    def provider_must_not_run():
        raise AssertionError("default Quick Draft must not construct a direct provider")

    monkeypatch.setattr(
        "auteur.quick_draft._build_quick_draft_client",
        provider_must_not_run,
    )

    rc = main(["quick-draft", PREMISE, FIRST_SCENE])
    out = capsys.readouterr().out

    assert rc == 0
    assert "awaiting active host agent" in out
    sessions = list((tmp_path / ".auteur" / "quick_draft").iterdir())
    assert len(sessions) == 1
    assert (sessions[0] / "host_agent_request.json").is_file()
    assert not (sessions[0] / "scene_draft.md").exists()


def test_quick_draft_cli_prints_draft_before_any_acceptance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    llm = FakeDraftLLM()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "auteur.quick_draft._build_quick_draft_client",
        lambda: (llm, "fake"),
    )

    rc = main(["quick-draft", PREMISE, FIRST_SCENE, "--backend", "direct-provider"])
    out = capsys.readouterr().out

    assert rc == 0
    assert "Quick Draft — working scene" in out
    assert "Nothing below is accepted story material yet." in out
    assert "Vance did not look frightened" in out
    assert "Story setup decisions and story updates are deferred" in out
    assert len(llm.requests) == 1

    sessions = list((tmp_path / ".auteur" / "quick_draft").iterdir())
    assert len(sessions) == 1
    assert (sessions[0] / "scene_draft.md").is_file()
    assert (sessions[0] / "scaffold.yaml").is_file()


def test_quick_draft_scaffold_is_explicitly_inferred_provisional(
    tmp_path: Path,
) -> None:
    llm = FakeDraftLLM()
    result = run_quick_draft(
        "A courier discovers the package she is delivering contains tomorrow's newspaper.",
        "She opens the paper and sees a photograph of herself being arrested tonight.",
        project_root=tmp_path,
        llm=llm,
        provider_label="fake",
    )
    text = result.scaffold_path.read_text(encoding="utf-8")

    assert "status: inferred_provisional" in text
    assert "story_setup: not_accepted" in text
    assert "structure: not_accepted" in text
    assert "canon_acceptance: deferred_until_after_draft" in text


def test_quick_draft_preserves_explicit_reader_experience_and_leaves_trajectory_open(
    tmp_path: Path,
) -> None:
    experience = "Exhilaration at a changing living world with an ache of selective continuity."
    llm = FakeDraftLLM()
    result = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        reader_experience=experience,
        project_root=tmp_path,
        llm=llm,
        provider_label="fake",
    )

    scaffold = yaml.safe_load(result.scaffold_path.read_text(encoding="utf-8"))
    inputs = scaffold["inputs"]
    target = scaffold["inferred_scaffolding"]["identity_container"]["target_experience"]
    identity = target["value"]
    scene = scaffold["inferred_scaffolding"]["scene_plan"]

    assert inputs["reader_experience"] == experience
    assert identity["primary"] == experience
    assert identity["primary_emotional_promise"] == experience
    assert target["author_input_status"] == "author_stated"
    assert target["author_input"] == experience
    assert target["progression_status"] == "not_author_specified"
    assert "not an author-selected emotional trajectory" in target["note"]
    assert scene["emotional_tone"] == experience
    assert "Desired reader experience: " + experience in llm.requests[0].user
    assert "leave it open unless the author states one" in llm.requests[0].user


def test_quick_draft_without_reader_experience_does_not_invent_a_generic_target(
    tmp_path: Path,
) -> None:
    result = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
        llm=FakeDraftLLM(),
        provider_label="fake",
    )

    scaffold = yaml.safe_load(result.scaffold_path.read_text(encoding="utf-8"))
    target = scaffold["inferred_scaffolding"]["identity_container"]["target_experience"]
    identity = target["value"]

    assert scaffold["inputs"]["reader_experience"] == ""
    assert identity["primary"] == "Not specified by the author."
    assert target["author_input_status"] == "not_specified"
    assert target["progression_status"] == "not_author_specified"
    assert identity["primary"] != "curiosity and forward momentum"

def test_quick_draft_is_visible_in_top_level_help() -> None:
    help_text = build_parser().format_help()
    assert "quick-draft" in help_text
    assert "Experimental two-input path" in help_text


def test_identical_quick_drafts_do_not_collide_on_session_directory(
    tmp_path: Path,
) -> None:
    first = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
        llm=FakeDraftLLM(),
        provider_label="fake",
    )
    second = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
        llm=FakeDraftLLM(),
        provider_label="fake",
    )

    assert first.session_id != second.session_id
    assert first.session_dir.is_dir()
    assert second.session_dir.is_dir()

def test_quick_draft_cli_reports_provider_failure_without_traceback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    def fail_provider():
        raise RuntimeError("no drafting provider configured")

    monkeypatch.setattr(
        "auteur.quick_draft._build_quick_draft_client",
        fail_provider,
    )

    rc = main(["quick-draft", PREMISE, FIRST_SCENE, "--backend", "direct-provider"])
    captured = capsys.readouterr()

    assert rc == 1
    assert "Quick Draft could not start: no drafting provider configured" in captured.out
    assert "Traceback" not in captured.out
    assert "Traceback" not in captured.err

def test_quick_draft_keeps_ambiguous_pov_and_location_uncommitted(
    tmp_path: Path,
) -> None:
    llm = FakeDraftLLM()
    result = run_quick_draft(
        "Someone wakes with a key that should not exist.",
        "They try the key on the only locked door in the apartment.",
        project_root=tmp_path,
        llm=llm,
        provider_label="fake",
    )
    scaffold = yaml.safe_load(result.scaffold_path.read_text(encoding="utf-8"))
    scene = scaffold["inferred_scaffolding"]["scene_plan"]

    assert scene["status"] == STATUS
    assert scene["pov_character"] == ""
    assert scene["location"] == ""
    request = llm.requests[0]
    assert "Unspecified viewpoint" not in request.user
    assert "Infer naturally from the premise" not in request.user


def test_quick_draft_edits_preserve_history_and_surface_new_elements(
    tmp_path: Path,
) -> None:
    llm = FakeDraftLLM()
    result = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
        llm=llm,
        provider_label="fake",
    )
    edited_text = (
        "At the abandoned seaside convent, Sister Beatrice tells Detective Miller "
        "that Suspect Vance slept there."
    )
    projection = save_quick_draft_revision(
        tmp_path,
        result.session_id,
        edited_text,
    )

    assert projection["draft"]["edit_count"] == 1
    assert projection["draft_text"].strip() == edited_text
    revisions = list((result.session_dir / "revisions").glob("scene_draft_v*.md"))
    assert len(revisions) == 1
    assert "Vance did not look frightened" in revisions[0].read_text(encoding="utf-8")

    discoveries = project_quick_draft_discoveries(tmp_path, result.session_id)
    values = {item["value"] for item in discoveries["discoveries"]}
    assert "Sister Beatrice" in values
    assert any("abandoned seaside convent" in value.lower() for value in values)

    loaded = project_quick_draft_session(tmp_path, result.session_id)
    assert loaded["draft_text"].strip() == edited_text

def test_quick_draft_shape_handoff_carries_only_explicitly_selected_discoveries(
    tmp_path: Path,
) -> None:
    experience = "Wonder at change with a lingering ache of loss."
    result = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        reader_experience=experience,
        project_root=tmp_path,
        llm=FakeDraftLLM(),
        provider_label="fake",
    )
    save_quick_draft_revision(
        tmp_path,
        result.session_id,
        (
            "At the abandoned seaside convent, Sister Beatrice tells Detective Miller "
            "that Suspect Vance slept there."
        ),
    )
    discoveries = project_quick_draft_discoveries(tmp_path, result.session_id)["discoveries"]
    sister = next(item for item in discoveries if item["value"] == "Sister Beatrice")

    path = prepare_quick_draft_shape_handoff(
        tmp_path,
        result.session_id,
        "workspace-quick",
        [sister],
    )
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))

    assert payload["canonical"] is False
    assert payload["status"] == "working_context"
    assert payload["workspace_id"] == "workspace-quick"
    assert payload["reader_experience"] == experience
    assert payload["selected_discoveries"] == [sister]
    assert "abandoned seaside convent" not in {
        item["value"] for item in payload["selected_discoveries"]
    }
    assert (result.session_dir / "shape_handoff.yaml").is_file()


def test_quick_draft_shape_handoff_rejects_stale_or_invented_discovery(
    tmp_path: Path,
) -> None:
    result = run_quick_draft(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
        llm=FakeDraftLLM(),
        provider_label="fake",
    )

    with pytest.raises(ValueError, match="not current"):
        prepare_quick_draft_shape_handoff(
            tmp_path,
            result.session_id,
            "workspace-quick",
            [{"kind": "place", "value": "Invented Castle"}],
        )

def test_product_probe_preserves_exact_live_output_without_inventing_human_judgment() -> None:
    probe_path = Path(__file__).resolve().parents[1] / "scripts" / "quick_draft_product_probe.py"
    namespace = runpy.run_path(str(probe_path))
    scenario = namespace["Scenario"](
        "probe-test",
        PREMISE,
        FIRST_SCENE,
    )
    draft = "Exact generated prose must remain inspectable.\n"
    scaffold = {
        "status": STATUS,
        "authority": {
            "story_setup": "not_accepted",
            "structure": "not_accepted",
            "scene_draft": "working_only",
        },
        "inferred_scaffolding": {
            "lenses": [{"name": "story_engine", "status": STATUS}],
            "identity_container": {
                "status": STATUS,
                "title": "Working title",
            },
            "scene_plan": {
                "status": STATUS,
                "purpose": FIRST_SCENE,
            },
        },
    }

    record = namespace["_live_run_record"](
        scenario,
        session_id="quick-probe-test",
        elapsed_seconds=3.25,
        provider="fake/provider",
        scaffold=scaffold,
        draft=draft,
    )

    assert record["inputs"]["premise"] == PREMISE
    assert record["inputs"]["first_scene"] == FIRST_SCENE
    assert record["draft_text"] == draft
    assert record["draft_characters"] == len(draft)
    assert record["authority"] == scaffold["authority"]
    assert record["inferred_provisional"]["identity_container"]["status"] == STATUS
    assert record["inferred_provisional"]["scene_plan"]["purpose"] == FIRST_SCENE
    assert record["manual_review"] == {
        "honors_first_scene_intent": None,
        "generic_defaults_leak_into_prose": None,
        "scene_sized": None,
        "unwanted_commitments": [],
        "useful_to_react_to": None,
        "notes": "",
    }


def test_product_probe_messy_writer_follow_up_starts_as_unclaimed_evidence() -> None:
    probe_path = Path(__file__).resolve().parents[1] / "scripts" / "quick_draft_product_probe.py"
    namespace = runpy.run_path(str(probe_path))

    follow_up = namespace["_messy_writer_follow_up_template"]()

    assert follow_up["reference_unplanned_character"] == "Sister Beatrice"
    assert follow_up["reference_unplanned_place"] == "abandoned seaside convent"
    assert follow_up["prose_preserved"] is None
    assert follow_up["stale_review_detected"] is None
    assert follow_up["only_selected_discoveries_carried_forward"] is None

def test_quick_draft_provider_label_includes_effective_model() -> None:
    assert _provider_model_label("openai", None) == "openai/gpt-4o"
    assert _provider_model_label("anthropic", None) == "anthropic/claude-sonnet-4-6"
    assert _provider_model_label("openai", "custom-model") == "openai/custom-model"




def test_quick_draft_host_agent_waiting_session_is_projectable_without_prose(
    tmp_path: Path,
) -> None:
    prepared = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )

    projection = project_quick_draft_session(tmp_path, prepared.session_id)

    assert projection["draft_text"] is None
    assert projection["draft"]["status"] == "awaiting_host_agent"
    assert projection["discoveries"] == []
    assert projection["draft"]["backend_request"]["request_sha256"] == prepared.request_sha256


def test_quick_draft_generation_failure_remains_projectable(
    tmp_path: Path,
) -> None:
    class FailingDraftLLM:
        def complete(self, request):
            raise RuntimeError("provider exploded")

    with pytest.raises(RuntimeError, match="provider exploded"):
        run_quick_draft(
            PREMISE,
            FIRST_SCENE,
            project_root=tmp_path,
            llm=FailingDraftLLM(),
            provider_label="failing-provider",
        )

    sessions = list((tmp_path / ".auteur" / "quick_draft").iterdir())
    assert len(sessions) == 1
    projection = project_quick_draft_session(tmp_path, sessions[0].name)

    assert projection["draft_text"] is None
    assert projection["draft"]["status"] == "generation_failed"
    assert projection["draft"]["error"] == "provider exploded"
    assert projection["discoveries"] == []


def test_complete_story_scope_survives_drafting_and_handoff(tmp_path: Path) -> None:
    from auteur.host_agent import load_host_agent_request

    prepared = prepare_quick_draft_host_agent_request(
        PREMISE, "Bring the choice to a close. Leave the cause unexplained.",
        complete_story=True, project_root=tmp_path, literary_context={"selected": "the lost key"},
    )
    request = load_host_agent_request(prepared.request_path)
    assert "complete short story" in request.system
    assert "Story intent:" in request.user
    assert '"selected": "the lost key"' in request.user
    for text in (request.user, prepared.scaffold_path.read_text(encoding="utf-8")):
        assert "Do not invent a whole-story ending" not in text
        assert "What larger story" not in text
    response = build_host_agent_response(request, "She kept the key.", runtime="test", model="test")
    complete_quick_draft_host_agent_response(tmp_path, prepared.session_id, response)
    projection = save_quick_draft_revision(tmp_path, prepared.session_id, "She left the key.")
    assert projection["scaffold"]["inputs"]["complete_story"] is True
    assert projection["draft"]["accepted"] is False
    handoff = prepare_quick_draft_shape_handoff(tmp_path, prepared.session_id, "story")
    assert yaml.safe_load(handoff.read_text(encoding="utf-8"))["complete_story"] is True


def test_quick_draft_host_agent_path_requires_no_provider_and_writes_exact_request(
    tmp_path: Path,
) -> None:
    prepared = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )

    assert prepared.request_path.is_file()
    assert not (prepared.session_dir / "scene_draft.md").exists()
    request = __import__("auteur.host_agent", fromlist=["load_host_agent_request"]).load_host_agent_request(
        prepared.request_path
    )
    assert request.candidate_id == prepared.session_id
    assert request.request_sha256 == prepared.request_sha256
    assert PREMISE in request.user
    assert FIRST_SCENE in request.user
    assert "Do not invent a whole-story ending" in request.user
    assert request.settings == {"temperature": 0.85, "max_tokens": 1800}

    scaffold = yaml.safe_load(prepared.scaffold_path.read_text(encoding="utf-8"))
    assert scaffold["draft"]["status"] == "awaiting_host_agent"
    assert scaffold["draft"]["provider"] == "host-agent/awaiting-response"
    assert scaffold["draft"]["backend_request"]["request_sha256"] == prepared.request_sha256


def test_quick_draft_host_agent_response_is_bound_to_exact_request(
    tmp_path: Path,
) -> None:
    prepared = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )
    host_agent = __import__("auteur.host_agent", fromlist=["load_host_agent_request"])
    request = host_agent.load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(
        request,
        "# Chapter 1\n\nVance watches Miller carefully.\n",
        runtime="coding-agent-test",
        model="test-model",
        elapsed_seconds=2.5,
    )

    result = complete_quick_draft_host_agent_response(
        tmp_path,
        prepared.session_id,
        response,
    )

    assert result.provider == "host-agent/coding-agent-test/test-model"
    assert "Vance watches Miller" in result.draft_path.read_text(encoding="utf-8")
    scaffold = yaml.safe_load(result.scaffold_path.read_text(encoding="utf-8"))
    assert scaffold["draft"]["status"] == "draft_ready"
    assert scaffold["draft"]["accepted"] is False
    assert scaffold["draft"]["backend_response"]["model"] == "test-model"
    assert (prepared.session_dir / "host_agent_response.json").is_file()


def test_quick_draft_host_agent_rejects_response_for_other_candidate_without_draft(
    tmp_path: Path,
) -> None:
    first = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )
    second = prepare_quick_draft_host_agent_request(
        "A different premise.",
        "A different opening scene.",
        project_root=tmp_path,
    )
    host_agent = __import__("auteur.host_agent", fromlist=["load_host_agent_request"])
    second_request = host_agent.load_host_agent_request(second.request_path)
    wrong = build_host_agent_response(
        second_request,
        "This belongs to the other candidate.",
    )

    with pytest.raises(ValueError, match="different request|different candidate|fingerprint"):
        complete_quick_draft_host_agent_response(
            tmp_path,
            first.session_id,
            wrong,
        )

    assert not (first.session_dir / "scene_draft.md").exists()



def test_quick_draft_host_agent_exact_replay_is_idempotent_and_conflict_fails(
    tmp_path: Path,
) -> None:
    prepared = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )
    host_agent = __import__("auteur.host_agent", fromlist=["load_host_agent_request"])
    request = host_agent.load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(
        request,
        "A stable Working scene.",
        runtime="coding-agent-test",
        model="test-model",
    )

    first = complete_quick_draft_host_agent_response(
        tmp_path, prepared.session_id, response
    )
    before = first.draft_path.read_bytes()
    second = complete_quick_draft_host_agent_response(
        tmp_path, prepared.session_id, response
    )

    assert second.draft_path == first.draft_path
    assert second.draft_path.read_bytes() == before

    different = build_host_agent_response(
        request,
        "A different Working scene.",
        runtime="coding-agent-test",
        model="test-model",
    )
    with pytest.raises(ValueError, match="different response"):
        complete_quick_draft_host_agent_response(
            tmp_path, prepared.session_id, different
        )
    assert first.draft_path.read_bytes() == before


def test_quick_draft_host_agent_does_not_overwrite_manual_pending_scene(
    tmp_path: Path,
) -> None:
    prepared = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )
    save_quick_draft_revision(
        tmp_path,
        prepared.session_id,
        "The author wrote this scene manually while generation was pending.",
    )
    before = (prepared.session_dir / "scene_draft.md").read_bytes()
    host_agent = __import__("auteur.host_agent", fromlist=["load_host_agent_request"])
    request = host_agent.load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(
        request,
        "The host agent returned different prose.",
        runtime="coding-agent-test",
        model="test-model",
    )

    with pytest.raises(ValueError, match="already has a Working scene"):
        complete_quick_draft_host_agent_response(
            tmp_path, prepared.session_id, response
        )

    assert (prepared.session_dir / "scene_draft.md").read_bytes() == before


def test_quick_draft_host_agent_unknown_latency_stays_unknown(
    tmp_path: Path,
) -> None:
    prepared = prepare_quick_draft_host_agent_request(
        PREMISE,
        FIRST_SCENE,
        project_root=tmp_path,
    )
    host_agent = __import__("auteur.host_agent", fromlist=["load_host_agent_request"])
    request = host_agent.load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(
        request,
        "A scene with intentionally unreported runtime latency.",
        runtime="coding-agent-test",
        model="test-model",
    )

    result = complete_quick_draft_host_agent_response(
        tmp_path,
        prepared.session_id,
        response,
    )

    assert result.elapsed_seconds is None
    scaffold = yaml.safe_load(result.scaffold_path.read_text(encoding="utf-8"))
    assert "elapsed_seconds" not in scaffold["draft"]
    assert "thirty_second_target_met" not in scaffold["draft"]
