from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import auteur.beginner.chapter_generation as generation
import auteur.beginner.drafting as drafting
from auteur.cli_handlers import handle_accept
from auteur.beginner.post_draft import (
    accept_latest_chapter,
    chapter_review_upstream_fingerprint,
    project_draft_review,
)
from auteur.blueprint import StoryBlueprint
from auteur.beginner.book_orientation import project_book_orientation
from auteur.expression import ChapterExpressionStore, ExpressionStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response, load_host_agent_request
from auteur.project import Project
from auteur.provenance import ArtifactStore
from auteur.pipeline import PipelineRunner
from auteur.llm import LLMResponse
from auteur.roundtrip.handlers import handle_import_chapter, promote_imported_draft
from auteur.roundtrip.serializers import write_import_artifacts

ROOT = Path(__file__).resolve().parents[1]


def project(tmp_path: Path) -> Path:
    root = tmp_path / "book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    chapter = root / "chapters" / "06"
    chapter.mkdir(parents=True, exist_ok=True)
    (chapter / "outline.yaml").write_text(
        "chapter_index: 6\nchapter_summary: Resolve the archive\n"
        "scenes:\n  - scene_id: s6\n    summary: Mara decides what to disclose\n",
        encoding="utf-8",
    )
    return root


def test_chapter_generation_resolves_accepted_scene_ids_for_bard(tmp_path):
    root = project(tmp_path)
    chapter_dir = root / "chapters" / "06"
    outline = chapter_dir / "outline.yaml"
    outline.write_text(
        "chapter_index: 6\nchapter_summary: Resolve the archive\n"
        "scenes:\n  - s6\n",
        encoding="utf-8",
    )
    scene = chapter_dir / "scenes" / "s6.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(
        "id: s6\nchapter_id: chapter_06\n"
        "summary: Mara decides what to disclose\n"
        "outcome: The archive becomes public\n",
        encoding="utf-8",
    )
    store = ArtifactStore(root)
    store.accept(outline, "chapter_outline")
    store.accept(scene, "scene_realization")

    _, prompt, _, _ = generation._render(root, 6)

    assert "summary: Mara decides what to disclose" in prompt
    assert "outcome: The archive becomes public" in prompt


def test_chapter_generation_rejects_accepted_scene_owned_by_another_chapter(tmp_path):
    root = project(tmp_path)
    chapter_dir = root / "chapters" / "06"
    outline = chapter_dir / "outline.yaml"
    outline.write_text(yaml.safe_dump({
        "chapter_index": 6,
        "chapter_summary": "Resolve the archive",
        "scenes": ["s6"],
    }), encoding="utf-8")
    scene = chapter_dir / "scenes" / "s6.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(yaml.safe_dump({
        "id": "s6",
        "chapter_id": "chapter_07",
        "summary": "Mara decides what to disclose",
    }), encoding="utf-8")
    store = ArtifactStore(root)
    store.accept(outline, "chapter_outline")
    store.accept(scene, "scene_realization")

    with pytest.raises(ValueError, match="belongs to 'chapter_07'.*'chapter_06'"):
        generation._load_outline(root, 6)


def test_chapter_generation_rejects_unaccepted_scene_ids(tmp_path):
    root = project(tmp_path)
    chapter_dir = root / "chapters" / "06"
    outline = chapter_dir / "outline.yaml"
    outline.write_text(
        "chapter_index: 6\nchapter_summary: Resolve the archive\n"
        "scenes:\n  - s6\n",
        encoding="utf-8",
    )
    scene = chapter_dir / "scenes" / "s6.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(
        "id: s6\nchapter_id: chapter_06\nsummary: Unreviewed idea\n",
        encoding="utf-8",
    )
    ArtifactStore(root).accept(outline, "chapter_outline")

    with pytest.raises(ValueError, match="accepted Scene"):
        generation._load_outline(root, 6)


def install_context(monkeypatch, state: dict[str, str]) -> None:
    def contextual_plan(project_root: Path, chapter_index: int, **_options):
        return SimpleNamespace(
            draft_handoff_ready=True,
            context={"author_context": {
                "accepted_history": [{"chapter_index": chapter_index - 1}],
                "token": state["token"],
            }},
        )
    monkeypatch.setattr(generation, "build_contextual_chapter_plan", contextual_plan)


def setup(tmp_path, monkeypatch):
    root = project(tmp_path)
    state = {"token": "A"}
    install_context(monkeypatch, state)
    return root, state


def request_for(prepared):
    return load_host_agent_request(prepared.request_path)


def accept_expression_chapter(
    root: Path,
    chapter_index: int,
    prose: str,
    *,
    outline_overrides: dict | None = None,
) -> Path:
    chapter_id = f"chapter_{chapter_index:02d}"
    scene_id = f"scene_{chapter_index:02d}_01"
    chapter_dir = root / "chapters" / f"{chapter_index:02d}"
    outline = chapter_dir / "outline.yaml"
    outline.parent.mkdir(parents=True, exist_ok=True)
    outline_data = {
        "id": chapter_id,
        "chapter_id": chapter_id,
        "chapter_index": chapter_index,
        "chapter_summary": f"Carry the story through Chapter {chapter_index}.",
        "scenes": [scene_id],
    }
    if outline_overrides:
        outline_data.update(outline_overrides)
    outline.write_text(yaml.safe_dump(outline_data, sort_keys=False), encoding="utf-8")
    ArtifactStore(root).accept(outline, "chapter_outline")

    scene = chapter_dir / "scenes" / f"{scene_id}.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(yaml.safe_dump({
        "id": scene_id,
        "chapter_id": chapter_id,
        "participants": ["protagonist"],
        "pov_character_id": "protagonist",
        "outcome": f"Accepted outcome for {scene_id}.",
    }, sort_keys=False), encoding="utf-8")
    ArtifactStore(root).accept(scene, "scene_realization")

    expressions = ExpressionStore(root)
    candidate = expressions.generate(scene, prose)
    expressions.accept(candidate.candidate_id)
    chapters = ChapterExpressionStore(root)
    assembly = chapters.compose(chapter_id)
    chapters.accept(assembly.artifact_id, accepted_by="author")
    return chapters.chapter_dir(chapter_id) / f"chapter_v{assembly.revision:03d}.md"


def expression_project(tmp_path: Path) -> tuple[Path, Path, str]:
    root = tmp_path / "expression-book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    prose = "The old ledger showed who had once entrusted her with the brass key."
    accepted = accept_expression_chapter(root, 1, prose)
    chapter_two = root / "chapters" / "02"
    chapter_two.mkdir(parents=True, exist_ok=True)
    (chapter_two / "outline.yaml").write_text(
        "chapter_index: 2\nchapter_summary: Resolve the question of who returned the key.\n"
        "scenes:\n  - scene_id: scene_02_01\n    summary: Inez chooses how to ask without making an accusation.\n",
        encoding="utf-8",
    )
    Project.load(root).write_draft(2, 1, "Inez began a Working revision of Chapter 2.")
    return root, accepted, prose


def test_book_orientation_recovers_accepted_chapter_expressions(tmp_path):
    root = tmp_path / "expression-book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    accepted = accept_expression_chapter(
        root, 1, "The old ledger showed who had once entrusted her with the brass key."
    )

    orientation = project_book_orientation(root, planned_chapters=2)

    assert orientation.current_chapter == 2
    assert orientation.next_story_action == "Write Chapter 2"
    assert orientation.accepted_chapter_refs == (accepted.relative_to(root).as_posix(),)


def test_book_orientation_rejects_mismatched_chapter_expression_pointer(tmp_path):
    root = tmp_path / "expression-book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    accepted = accept_expression_chapter(root, 1, "Accepted Chapter prose.")
    pointer = accepted.parent / "accepted.yaml"
    metadata = yaml.safe_load(pointer.read_text(encoding="utf-8"))
    metadata["lifecycle"] = "draft"
    pointer.write_text(yaml.safe_dump(metadata, sort_keys=False), encoding="utf-8")

    orientation = project_book_orientation(root, planned_chapters=2)

    assert orientation.accepted_chapter_refs == ()
    assert orientation.current_chapter == 1
    assert orientation.needs_attention
    assert "could not be verified" in orientation.needs_attention[0].summary


def test_chapter_generation_can_select_accepted_book_expression_for_artistic_revision(tmp_path):
    root, accepted, prose = expression_project(tmp_path)
    ref = accepted.relative_to(root).as_posix()
    goal = "Carry the earlier trust in Inez's restraint into her Chapter 2 question; preserve curiosity and avoid an easy accusation."
    assert not (root / "chapters" / "01" / "final.md").exists()

    prepared = generation.prepare_chapter_generation(
        root, 2, command_id="expression-continuation",
        selected_expression_refs=[ref], artistic_goal=goal,
        revision_draft_version=1,
    )
    request = request_for(prepared)
    orientation = project_book_orientation(root, planned_chapters=2)

    assert orientation.current_chapter == 2
    assert orientation.next_story_action == "Continue Chapter 2"
    assert ref in request.user
    assert prose in request.user
    assert goal in request.user
    assert "Inez began a Working revision of Chapter 2." in request.user
    receipt = json.loads(prepared.receipt_path.read_text(encoding="utf-8"))
    assert receipt["selected_expression_refs"] == [ref]
    assert receipt["revision_draft_version"] == 1


def test_prepare_binds_context_without_writing_draft(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd-a")
    request = request_for(prepared)
    receipt = json.loads(prepared.receipt_path.read_text())
    assert not (root / "chapters" / "06" / "draft_v1.md").exists()
    assert '"token": "A"' in request.user
    assert receipt["status"] == "awaiting_host_agent"
    assert receipt["source_fingerprint"] == prepared.source_fingerprint


def test_completion_writes_working_only_and_preserves_unknown_latency(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    response = build_host_agent_response(
        request_for(prepared), "# Chapter 6\n\nMara opens the ledger.",
        runtime="ChatGPT", model="GPT-5.6 Sol",
    )
    result = generation.complete_chapter_generation(
        root, 6, command_id="cmd", response_payload=response,
    )
    assert hashlib.sha256(result.draft_path.read_bytes()).hexdigest() == result.candidate_sha256
    metadata = json.loads(result.metadata_path.read_text())
    assert result.draft_path.name == "draft_v1.md"
    assert result.elapsed_seconds is None
    assert metadata["status"] == "working"
    assert metadata["upstream_fingerprint"] == chapter_review_upstream_fingerprint(root, 6)
    assert project_draft_review(root, 6).review_action_ready is True
    assert "generation_elapsed_seconds" not in metadata
    assert not (root / "chapters" / "06" / "final.md").exists()


def test_changed_context_rejects_old_response_before_writing(tmp_path, monkeypatch):
    root, state = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    response = build_host_agent_response(request_for(prepared), "Old response")
    state["token"] = "B"
    with pytest.raises(ValueError, match="stale"):
        generation.complete_chapter_generation(
            root, 6, command_id="cmd", response_payload=response,
        )
    assert not (root / "chapters" / "06" / "draft_v1.md").exists()


def test_cross_request_response_rejected(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    generation.prepare_chapter_generation(root, 6, command_id="one")
    second = generation.prepare_chapter_generation(root, 6, command_id="two")
    wrong = build_host_agent_response(request_for(second), "Wrong candidate")
    with pytest.raises(ValueError, match="different request|different candidate|fingerprint"):
        generation.complete_chapter_generation(
            root, 6, command_id="one", response_payload=wrong,
        )
    assert not (root / "chapters" / "06" / "draft_v1.md").exists()


def test_exact_replay_idempotent_but_different_second_response_rejected(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    request = request_for(prepared)
    response = build_host_agent_response(request, "Stable response")
    first = generation.complete_chapter_generation(root, 6, command_id="cmd", response_payload=response)
    second = generation.complete_chapter_generation(root, 6, command_id="cmd", response_payload=response)
    assert first.candidate_sha256 == second.candidate_sha256
    with pytest.raises(ValueError, match="different response"):
        generation.complete_chapter_generation(
            root, 6, command_id="cmd",
            response_payload=build_host_agent_response(request, "Different response"),
        )


def test_same_prose_from_different_host_response_cannot_replace_evidence(
    tmp_path, monkeypatch
):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    request = request_for(prepared)
    first_response = build_host_agent_response(
        request,
        "Stable response",
        runtime="runtime-a",
        model="model-a",
    )
    generation.complete_chapter_generation(
        root, 6, command_id="cmd", response_payload=first_response,
    )

    conflicting = build_host_agent_response(
        request,
        "Stable response",
        runtime="runtime-b",
        model="model-b",
    )
    with pytest.raises(ValueError, match="different response"):
        generation.complete_chapter_generation(
            root, 6, command_id="cmd", response_payload=conflicting,
        )


def test_completed_generation_rejects_tampered_response_evidence(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    response = build_host_agent_response(request_for(prepared), "Stable response")
    result = generation.complete_chapter_generation(
        root, 6, command_id="cmd", response_payload=response,
    )
    payload = json.loads(result.response_path.read_text())
    payload["model"] = "tampered-model"
    result.response_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(RuntimeError, match="response evidence does not match receipt"):
        generation.complete_chapter_generation(
            root, 6, command_id="cmd", response_payload=response,
        )


def test_corrupt_or_tampered_receipt_fails_closed(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    prepared.receipt_path.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid Chapter generation artifact"):
        generation.prepare_chapter_generation(root, 6, command_id="cmd")
    prepared.receipt_path.unlink()
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    receipt = json.loads(prepared.receipt_path.read_text())
    receipt["request_sha256"] = "0" * 64
    prepared.receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="receipt does not match request"):
        generation.prepare_chapter_generation(root, 6, command_id="cmd")


def test_outline_identity_must_match_requested_chapter(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    (root / "chapters" / "06" / "outline.yaml").write_text(
        "chapter_index: 5\nchapter_summary: Wrong\nscenes: []\n", encoding="utf-8",
    )
    with pytest.raises(ValueError, match="different Chapter"):
        generation.prepare_chapter_generation(root, 6, command_id="cmd")


def test_prepare_requires_existing_accepted_bible_without_creating_one(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    (root / "bible.json").unlink()
    with pytest.raises(FileNotFoundError, match="accepted story state"):
        generation.prepare_chapter_generation(root, 6, command_id="cmd")
    assert not (root / "bible.json").exists()


def test_interrupted_before_draft_reuses_reserved_version(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    response = build_host_agent_response(request_for(prepared), "Stable interrupted response")
    original = Project.write_draft
    calls = {"count": 0}

    def fail_once(self, chapter_index, version, prose):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("simulated interruption")
        return original(self, chapter_index, version, prose)

    monkeypatch.setattr(Project, "write_draft", fail_once)
    with pytest.raises(OSError, match="simulated interruption"):
        generation.complete_chapter_generation(
            root, 6, command_id="cmd", response_payload=response,
        )
    receipt = json.loads(prepared.receipt_path.read_text())
    assert receipt["status"] == "committing"
    assert receipt["draft_version"] == 1

    result = generation.complete_chapter_generation(
        root, 6, command_id="cmd", response_payload=response,
    )
    assert result.draft_path.name == "draft_v1.md"
    assert not (root / "chapters" / "06" / "draft_v2.md").exists()


def test_interrupted_after_draft_reuses_same_working_draft(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    response = build_host_agent_response(request_for(prepared), "Stable interrupted response")
    original = generation.write_host_agent_response
    calls = {"count": 0}

    def fail_once(path, payload):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("simulated response-write interruption")
        return original(path, payload)

    monkeypatch.setattr(generation, "write_host_agent_response", fail_once)
    with pytest.raises(OSError, match="simulated response-write interruption"):
        generation.complete_chapter_generation(
            root, 6, command_id="cmd", response_payload=response,
        )
    draft = root / "chapters" / "06" / "draft_v1.md"
    before = draft.read_bytes()

    result = generation.complete_chapter_generation(
        root, 6, command_id="cmd", response_payload=response,
    )
    assert result.draft_path == draft
    assert draft.read_bytes() == before
    assert not (root / "chapters" / "06" / "draft_v2.md").exists()


def test_completion_does_not_mutate_existing_accepted_artifacts(tmp_path, monkeypatch):
    root, _ = setup(tmp_path, monkeypatch)
    for index in range(1, 6):
        directory = root / "chapters" / f"{index:02d}"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "final.md").write_text(f"Accepted Chapter {index}\n", encoding="utf-8")
    tracked = [
        root / "blueprint.yaml", root / "bible.json",
        *(root / "chapters" / f"{index:02d}" / "final.md" for index in range(1, 6)),
    ]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked}
    prepared = generation.prepare_chapter_generation(root, 6, command_id="cmd")
    generation.complete_chapter_generation(
        root, 6, command_id="cmd",
        response_payload=build_host_agent_response(request_for(prepared), "Working Chapter 6"),
    )
    after = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked}
    assert before == after

def _longitudinal_project(tmp_path: Path) -> Path:
    root = project(tmp_path)
    passages = {
        1: "Two taps came from the pantry, then a pause, then one.",
        4: "The street was empty.",
        5: "Mara waits for the morning.",
    }
    for index, prose in passages.items():
        chapter = root / "chapters" / f"{index:02d}"
        chapter.mkdir(parents=True, exist_ok=True)
        (chapter / "final.md").write_text(prose, encoding="utf-8")
    return root


def test_real_owner_prepares_selected_expression_and_artistic_aim(tmp_path):
    root = _longitudinal_project(tmp_path)
    ref = "chapters/01/final.md"
    early = (root / ref).read_text(encoding="utf-8")
    baseline = generation.prepare_chapter_generation(root, 6, command_id="baseline")
    assert early not in request_for(baseline).user
    baseline_receipt = json.loads(baseline.receipt_path.read_text())
    assert "selected_expression_refs" not in baseline_receipt
    assert "artistic_goal" not in baseline_receipt

    goal = "Let recognition of the sound carry tenderness and dread without changing established events."
    options = {"selected_expression_refs": [ref], "artistic_goal": goal}
    prepared = generation.prepare_chapter_generation(root, 6, command_id="payoff", **options)
    request = request_for(prepared)
    receipt = json.loads(prepared.receipt_path.read_text())
    assert early in request.user
    assert goal in request.user
    assert "explicit_expression_selection" in request.user
    assert "not an accepted story fact" in request.user
    assert receipt["selected_expression_refs"] == [ref]
    assert receipt["artistic_goal"] == goal
    assert prepared.source_fingerprint != baseline.source_fingerprint
    assert generation.prepare_chapter_generation(root, 6, command_id="payoff", **options) == prepared
    with pytest.raises(ValueError, match="stale"):
        generation.prepare_chapter_generation(root, 6, command_id="payoff", selected_expression_refs=[ref])
    tracked = [root / ref, root / "blueprint.yaml", root / "bible.json"]
    before = {p: p.read_bytes() for p in tracked}
    # Deterministic response fixture exercises lifecycle only, not creative quality.
    response = build_host_agent_response(request, "A Working recognition scene.")
    result = generation.complete_chapter_generation(
        root, 6, command_id="payoff", response_payload=response,
    )
    assert result.draft_path.read_text(encoding="utf-8") == "A Working recognition scene.\n"
    assert all(p.read_bytes() == content for p, content in before.items())
    assert not (root / "chapters/06/final.md").exists()


@pytest.mark.parametrize("mutation", ["edit", "remove", "tamper_goal", "tamper_selection"])
def test_real_owner_rejects_stale_or_unavailable_selected_source(tmp_path, mutation):
    root = _longitudinal_project(tmp_path)
    ref = "chapters/01/final.md"
    prepared = generation.prepare_chapter_generation(
        root, 6, command_id="payoff", selected_expression_refs=[ref],
        artistic_goal="Use the earlier sound in a moment of recognition.",
    )
    response = build_host_agent_response(request_for(prepared), "A now stale response.")
    if mutation == "edit":
        (root / ref).write_text("A different established sound.", encoding="utf-8")
    elif mutation == "remove":
        (root / ref).unlink()
    else:
        receipt = json.loads(prepared.receipt_path.read_text())
        if mutation == "tamper_goal":
            receipt["artistic_goal"] = "A different aim."
        else:
            receipt["selected_expression_refs"] = ["chapters/04/final.md"]
        prepared.receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="stale|unavailable or ambiguous"):
        generation.complete_chapter_generation(
            root, 6, command_id="payoff", response_payload=response,
        )
    assert not (root / "chapters/06/draft_v1.md").exists()


def test_real_owner_refuses_nonaccepted_path_before_preparing_request(tmp_path):
    root = _longitudinal_project(tmp_path)
    (root / "chapters/01/draft_v1.md").write_text("Unaccepted proposal.", encoding="utf-8")
    with pytest.raises(ValueError, match="unavailable or ambiguous"):
        generation.prepare_chapter_generation(
            root, 6, command_id="bad", selected_expression_refs=["chapters/01/draft_v1.md"],
        )
    assert not list(root.glob(".auteur/beginner/chapter_generation/chapter-06/bad.*"))


def test_chapter_generation_cli_inspect_prepare_complete(tmp_path, capsys):
    root = _longitudinal_project(tmp_path)
    ref = "chapters/01/final.md"
    goal = "Let recognition of the earlier sound carry tenderness."
    common = ["--project", str(root), "--chapter", "6"]
    tracked = [root / ref, root / "blueprint.yaml", root / "bible.json"]
    before = {path: path.read_bytes() for path in tracked}

    assert generation.main(common + ["inspect"]) == 0
    inspection = json.loads(capsys.readouterr().out)
    assert ref in inspection["evidence_index"]["accepted_expression_refs"]
    assert not list(root.glob(".auteur/beginner/chapter_generation/chapter-06/*"))

    args = common + [
        "prepare", "--command-id", "cli-payoff", "--expression-ref", ref,
        "--artistic-goal", goal,
    ]
    assert generation.main(args) == 0
    prepared = json.loads(capsys.readouterr().out)
    request = load_host_agent_request(Path(prepared["request_path"]))
    assert (root / ref).read_text(encoding="utf-8") in request.user
    assert goal in request.user
    assert generation.main(args) == 0
    assert json.loads(capsys.readouterr().out) == prepared

    response_file = tmp_path / "response.json"
    response_file.write_text(
        json.dumps(build_host_agent_response(request, "A Working scene.").model_dump()),
        encoding="utf-8",
    )
    assert generation.main(common + [
        "complete", "--command-id", "cli-payoff", "--response-file", str(response_file),
    ]) == 0
    completed = json.loads(capsys.readouterr().out)
    assert Path(completed["draft_path"]).read_text(encoding="utf-8") == "A Working scene.\n"
    assert all(path.read_bytes() == content for path, content in before.items())
    assert not (root / "chapters/06/final.md").exists()


def test_chapter_generation_cli_refuses_invalid_selection(tmp_path, capsys):
    root = _longitudinal_project(tmp_path)
    args = [
        "--project", str(root), "--chapter", "6", "prepare",
        "--command-id", "bad-cli", "--expression-ref", "chapters/01/draft_v1.md",
    ]
    assert generation.main(args) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "unavailable or ambiguous" in captured.err
    assert not list(root.glob(".auteur/beginner/chapter_generation/chapter-06/bad-cli.*"))


def test_chapter_generation_cli_rejects_stale_response(tmp_path, capsys):
    root = _longitudinal_project(tmp_path)
    ref = "chapters/01/final.md"
    common = ["--project", str(root), "--chapter", "6"]
    assert generation.main(common + [
        "prepare", "--command-id", "stale-cli", "--expression-ref", ref,
    ]) == 0
    request = load_host_agent_request(Path(json.loads(capsys.readouterr().out)["request_path"]))
    response_file = tmp_path / "response.json"
    response_file.write_text(
        json.dumps(build_host_agent_response(request, "Old response.").model_dump()),
        encoding="utf-8",
    )
    (root / ref).write_text("Changed accepted source.", encoding="utf-8")
    assert generation.main(common + [
        "complete", "--command-id", "stale-cli", "--response-file", str(response_file),
    ]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "stale" in captured.err
    assert not (root / "chapters/06/draft_v1.md").exists()


def test_artistic_revision_creates_new_working_version_and_binds_sources(tmp_path, capsys):
    root = _longitudinal_project(tmp_path)
    chapter = root / "chapters/06"
    original = chapter / "draft_v1.md"
    original.write_text("Mara heard the sound and opened the door.\n", encoding="utf-8")
    ref = "chapters/01/final.md"
    goal = "Make the sound a tender recognition without changing the event."
    tracked = [original, root / ref, root / "blueprint.yaml", root / "bible.json"]
    before = {path: path.read_bytes() for path in tracked}
    common = ["--project", str(root), "--chapter", "6"]
    args = common + [
        "prepare", "--command-id", "artistic-revision", "--revision-draft-version", "1",
        "--expression-ref", ref, "--artistic-goal", goal,
    ]
    assert generation.main(args) == 0
    prepared = json.loads(capsys.readouterr().out)
    receipt = json.loads(Path(prepared["receipt_path"]).read_text(encoding="utf-8"))
    request = load_host_agent_request(Path(prepared["request_path"]))
    assert receipt["revision_draft_version"] == 1
    # Preserve the source's stored line endings; Path.read_text() normalizes on Windows.
    assert original.read_bytes().decode("utf-8") in request.user
    assert (root / ref).read_text(encoding="utf-8") in request.user
    assert hashlib.sha256(original.read_bytes()).hexdigest() in request.user
    assert "working_noncanonical" in request.user
    assert "ARTISTIC REVISION" in request.user
    assert "previous draft was rejected" not in request.user
    assert not (chapter / "draft_v2.md").exists()

    response = build_host_agent_response(request, "Mara knew the sound before she opened the door.")
    completed = generation.complete_chapter_generation(
        root, 6, command_id="artistic-revision", response_payload=response,
    )
    assert completed.draft_version == 2
    assert completed.draft_path.name == "draft_v2.md"
    assert json.loads(completed.metadata_path.read_text())["generation_revision_draft_version"] == 1
    assert all(path.read_bytes() == data for path, data in before.items())
    assert not (chapter / "final.md").exists()
    assert generation.complete_chapter_generation(
        root, 6, command_id="artistic-revision", response_payload=response,
    ) == completed


def test_artistic_revision_rejects_accepted_current_and_historical_drafts(tmp_path):
    root = _longitudinal_project(tmp_path)
    chapter = root / "chapters" / "06"
    chapter.mkdir(parents=True, exist_ok=True)
    first = "First accepted Chapter 6 version."
    Project.load(root).write_draft(6, 1, first)
    accept_latest_chapter(root, 6, command_id="accept-first-version")

    second = "Second accepted Chapter 6 version."
    Project.load(root).write_draft(6, 2, second)
    accept_latest_chapter(root, 6, command_id="accept-second-version")

    working = "A distinct current Working draft for artistic revision."
    Project.load(root).write_draft(6, 3, working)
    final_before = (chapter / "final.md").read_bytes()
    for version in (1, 2):
        with pytest.raises(ValueError, match="accepted prose cannot be used as a Working revision source"):
            generation.prepare_chapter_generation(
                root,
                6,
                command_id=f"accepted-source-{version}",
                revision_draft_version=version,
                artistic_goal="Carry the earlier trust forward without changing the event.",
            )

    prepared = generation.prepare_chapter_generation(
        root,
        6,
        command_id="current-working-source",
        revision_draft_version=3,
        artistic_goal="Carry the earlier trust forward without changing the event.",
    )
    assert working in request_for(prepared).user
    assert (chapter / "final.md").read_bytes() == final_before


def test_imported_accepted_chapter_edit_enters_existing_review_owner(tmp_path):
    root = project(tmp_path)
    original = "An accepted passage with its original punctuation?\n"
    Project.load(root).write_draft(6, 1, original)
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    final = root / "chapters" / "06" / "final.md"
    final_before = final.read_bytes()
    edited = tmp_path / "edited.md"
    edited.write_text("An accepted passage, corrected for punctuation.\n", encoding="utf-8")

    imported = handle_import_chapter(root, 6, edited, draft="final.md")
    assert imported.is_success
    write_import_artifacts(imported.data)
    promoted = promote_imported_draft(root, 6, imported.data.run_id)

    assert promoted.is_success
    draft_path = promoted.data["output"]
    metadata = json.loads(draft_path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    candidate_sha = hashlib.sha256(draft_path.read_bytes()).hexdigest()
    assert draft_path.read_text(encoding="utf-8") == edited.read_text(encoding="utf-8")
    assert metadata["candidate_sha256"] == candidate_sha
    assert metadata["import_source"]["source_ref"] == "chapters/06/final.md"
    assert metadata["import_source"]["source_sha256"] == hashlib.sha256(final_before).hexdigest()
    assert final.read_bytes() == final_before

    prepared = drafting.prepare_candidate_chapter_review_host_agent(
        root, 6, draft_version=2, candidate_sha256=candidate_sha,
    )
    payload = json.loads(prepared["request"]["user"])
    assert payload["candidate_sha256"] == candidate_sha
    assert payload["import_source_sha256"] == hashlib.sha256(final_before).hexdigest()
    assert final.read_bytes() == final_before


def test_imported_candidate_refuses_changed_source_and_reuses_exact_promotion(tmp_path):
    root = project(tmp_path)
    Project.load(root).write_draft(6, 1, "Accepted source.\n")
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    final = root / "chapters" / "06" / "final.md"
    edited = tmp_path / "edited.md"
    edited.write_text("Edited candidate.\n", encoding="utf-8")
    imported = handle_import_chapter(root, 6, edited, draft="final.md")
    assert imported.is_success
    write_import_artifacts(imported.data)

    first = promote_imported_draft(root, 6, imported.data.run_id)
    second = promote_imported_draft(root, 6, imported.data.run_id)
    assert first.is_success and second.is_success
    assert first.data["output"] == second.data["output"]
    assert len(list((root / "chapters" / "06").glob("draft_v*.md"))) == 2

    final.write_text("A newer accepted source.\n", encoding="utf-8")
    candidate_sha = hashlib.sha256(first.data["output"].read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="import source changed"):
        drafting.review_candidate_chapter(
            root, 6, draft_version=2, candidate_sha256=candidate_sha, llm=None,
        )
    with pytest.raises(ValueError, match="import source changed"):
        drafting.prepare_candidate_chapter_review_host_agent(
            root, 6, draft_version=2,
            candidate_sha256=candidate_sha,
        )


def test_imported_candidate_refuses_source_changed_before_promotion(tmp_path):
    root = project(tmp_path)
    Project.load(root).write_draft(6, 1, "Original source.\n")
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    final = root / "chapters" / "06" / "final.md"
    edited = tmp_path / "edited.md"
    edited.write_text("Edited candidate.\n", encoding="utf-8")
    imported = handle_import_chapter(root, 6, edited, draft="final.md")
    assert imported.is_success
    write_import_artifacts(imported.data)

    final.write_text("Changed source before promotion.\n", encoding="utf-8")
    promoted = promote_imported_draft(root, 6, imported.data.run_id)
    assert not promoted.is_success
    assert "import source changed" in promoted.error
    assert not (root / "chapters" / "06" / "draft_v2.md").exists()


def test_imported_candidate_refuses_tampered_import_artifact(tmp_path):
    root = project(tmp_path)
    Project.load(root).write_draft(6, 1, "Original source.\n")
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    edited = tmp_path / "edited.md"
    edited.write_text("Edited candidate.\n", encoding="utf-8")
    imported = handle_import_chapter(root, 6, edited, draft="final.md")
    write_import_artifacts(imported.data)
    (imported.data.artifact_dir / "imported_draft.md").write_text("Tampered candidate.\n", encoding="utf-8")

    promoted = promote_imported_draft(root, 6, imported.data.run_id)
    assert not promoted.is_success
    assert "imported candidate changed" in promoted.error


def test_imported_promotion_retry_reports_superseded_candidate(tmp_path):
    root = project(tmp_path)
    Project.load(root).write_draft(6, 1, "Original source.\n")
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    edited = tmp_path / "edited.md"
    edited.write_text("Edited candidate.\n", encoding="utf-8")
    imported = handle_import_chapter(root, 6, edited, draft="final.md")
    write_import_artifacts(imported.data)
    first = promote_imported_draft(root, 6, imported.data.run_id)
    assert first.is_success

    Project.load(root).write_draft(6, 3, "A newer draft supersedes the import.\n")
    retry = promote_imported_draft(root, 6, imported.data.run_id)
    assert not retry.is_success
    assert "superseded" in retry.error


def test_imported_review_rechecks_source_after_critic_response_before_persistence(tmp_path, monkeypatch):
    root = project(tmp_path)
    Project.load(root).write_draft(6, 1, "Original source.\n")
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    final = root / "chapters" / "06" / "final.md"
    edited = tmp_path / "edited.md"
    edited.write_text("Edited candidate.\n", encoding="utf-8")
    imported = handle_import_chapter(root, 6, edited, draft="final.md")
    write_import_artifacts(imported.data)
    promoted = promote_imported_draft(root, 6, imported.data.run_id)
    candidate = promoted.data["output"]
    candidate_sha = hashlib.sha256(candidate.read_bytes()).hexdigest()
    prepared = drafting.prepare_candidate_chapter_review_host_agent(
        root, 6, draft_version=2, candidate_sha256=candidate_sha,
    )
    request = HostAgentRequest(**prepared["request"])
    response = build_host_agent_response(
        request,
        json.dumps({"responses": [
            {"critic": name, "text": "findings: []\n"}
            for name in ("contract", "arc", "tension", "slop", "theme")
        ]}),
        backend="host-agent",
    )

    def mutate_source(_text, *, critic_name):
        final.write_text("Source changed during critic parsing.\n", encoding="utf-8")
        return []

    monkeypatch.setattr(drafting, "parse_findings_yaml", mutate_source)
    with pytest.raises(ValueError, match="import source changed"):
        drafting.complete_candidate_chapter_review_host_agent(root, response.model_dump())
    assert not (candidate.parent / "validation_v2.json").exists()


def test_imported_local_critic_rechecks_source_before_persisting_validation(tmp_path, monkeypatch):
    root = project(tmp_path)
    Project.load(root).write_draft(6, 1, "Original source.\n")
    accept_latest_chapter(root, 6, command_id="accept-import-source")
    external_source = tmp_path / "source.md"
    external_source.write_text("External source.\n", encoding="utf-8")
    edited = tmp_path / "edited.md"
    edited.write_text("Edited candidate.\n", encoding="utf-8")
    imported = handle_import_chapter(root, 6, edited, draft=str(external_source))
    write_import_artifacts(imported.data)
    promoted = promote_imported_draft(root, 6, imported.data.run_id)
    candidate = promoted.data["output"]
    candidate_sha = hashlib.sha256(candidate.read_bytes()).hexdigest()

    def mutate_source_during_critics(**_kwargs):
        external_source.write_text("Source changed during local critic execution.\n", encoding="utf-8")
        return drafting.ValidationReport(chapter_index=6, iteration=2, findings=[], passed=True)

    monkeypatch.setattr(drafting, "_run_critics_via_runtime", mutate_source_during_critics)
    with pytest.raises(ValueError, match="import source changed"):
        drafting.review_candidate_chapter(
            root, 6, draft_version=2, candidate_sha256=candidate_sha, llm=None,
        )
    assert not (candidate.parent / "validation_v2.json").exists()


def test_artistic_revision_rejects_historical_cli_accepted_crlf_draft(tmp_path):
    root = _longitudinal_project(tmp_path)
    chapter = root / "chapters" / "06"
    chapter.mkdir(parents=True, exist_ok=True)
    original = b"A historically accepted passage.\r\nIt keeps its line break.\r\n"
    (chapter / "draft_v1.md").write_bytes(original)

    assert handle_accept(Project.load(root), 6).is_success
    normalized_final = (chapter / "final.md").read_bytes()
    assert normalized_final == original.replace(b"\r\n", b"\n")

    Project.load(root).write_draft(6, 2, "A later accepted passage.")
    assert handle_accept(Project.load(root), 6).is_success
    with pytest.raises(ValueError, match="accepted prose cannot be used as a Working revision source"):
        generation.prepare_chapter_generation(
            root,
            6,
            command_id="legacy-cli-accepted-source",
            revision_draft_version=1,
            artistic_goal="Carry forward the original uncertainty without restoring its conclusion.",
        )


@pytest.mark.parametrize("mutation", ["edit", "remove", "tamper_version"])
def test_artistic_revision_refuses_stale_or_missing_working_source(tmp_path, mutation):
    root = _longitudinal_project(tmp_path)
    chapter = root / "chapters/06"
    source = chapter / "draft_v1.md"
    source.write_bytes(b"Original Working text.\n")
    prepared = generation.prepare_chapter_generation(
        root, 6, command_id="revision", revision_draft_version=1,
        artistic_goal="Improve the welcome.",
    )
    response = build_host_agent_response(request_for(prepared), "A proposed revision.")
    if mutation == "edit":
        source.write_bytes(b"Original Working text.\r\n")
    elif mutation == "remove":
        source.unlink()
    else:
        (chapter / "draft_v2.md").write_bytes(source.read_bytes())
        receipt = json.loads(prepared.receipt_path.read_text())
        receipt["revision_draft_version"] = 2
        prepared.receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises((ValueError, FileNotFoundError), match="stale|missing"):
        generation.complete_chapter_generation(
            root, 6, command_id="revision", response_payload=response,
        )
    assert not (chapter / "draft_v3.md").exists()
    if mutation != "tamper_version":
        assert not (chapter / "draft_v2.md").exists()


@pytest.mark.parametrize("version,goal,error", [
    (1, None, "explicit artistic_goal"),
    (0, "Make the welcome tender.", "positive integer"),
    (99, "Make the welcome tender.", "missing"),
])
def test_artistic_revision_refuses_incomplete_selection(tmp_path, version, goal, error):
    root = _longitudinal_project(tmp_path)
    (root / "chapters/06/draft_v1.md").write_text("Working prose.", encoding="utf-8")
    with pytest.raises((ValueError, FileNotFoundError), match=error):
        generation.prepare_chapter_generation(
            root, 6, command_id="invalid-revision", revision_draft_version=version,
            artistic_goal=goal,
        )
    assert not list(root.glob(".auteur/beginner/chapter_generation/chapter-06/invalid-revision.*"))

@pytest.mark.parametrize("revision", [False, True])
def test_generation_completion_reuses_legacy_current_chapter_directory(tmp_path, revision):
    root = _longitudinal_project(tmp_path)
    padded = root / "chapters/06"
    legacy = root / "chapters/6"
    padded.rename(legacy)
    source = legacy / "draft_v3.md"
    source.write_bytes(b"Original Working prose.\n")
    kept = root / "chapters/01/final.md"
    tracked = [source, kept, root / "blueprint.yaml", root / "bible.json"]
    before = {path: path.read_bytes() for path in tracked}
    options = ({
        "revision_draft_version": 3,
        "artistic_goal": "Make the recognition tender without changing established events.",
        "selected_expression_refs": ["chapters/01/final.md"],
    } if revision else {})

    prepared = generation.prepare_chapter_generation(
        root, 6, command_id="legacy", **options,
    )
    request = request_for(prepared)
    if revision:
        assert "chapters/6/draft_v3.md" in request.user
    assert not padded.exists()
    response = build_host_agent_response(request, "New Working prose.")
    completed = generation.complete_chapter_generation(
        root, 6, command_id="legacy", response_payload=response,
    )
    assert completed.draft_version == 4
    assert completed.draft_path == legacy / "draft_v4.md"
    assert completed.draft_path.read_bytes() == b"New Working prose.\n"
    assert completed.metadata_path.parent == legacy
    assert not padded.exists()
    assert not (legacy / "final.md").exists()
    assert all(path.read_bytes() == data for path, data in before.items())
    assert generation.complete_chapter_generation(
        root, 6, command_id="legacy", response_payload=response,
    ) == completed


def test_cartographer_planning_uses_only_accepted_prior_chapter_context(tmp_path):
    root = tmp_path / "planning-book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    first_milestone = blueprint.characters[0].next_milestone().description
    accept_expression_chapter(
        root,
        1,
        "Accepted prose for Chapter 1.",
        outline_overrides={
            "chapter_summary": "Mara preserves the disputed measurement for a bounded comparison.",
            "arc_pushes": ["Mara chooses evidence over an immediate repair."],
            "arc_advancements": [{
                "character": blueprint.characters[0].name,
                "milestone_touched": first_milestone,
                "delta_pct": 25,
            }],
            "estimated_chapter_tension": 4,
        },
    )

    draft_outline = root / "chapters" / "02" / "outline.yaml"
    draft_outline.parent.mkdir(parents=True, exist_ok=True)
    draft_outline.write_text(
        "chapter_index: 2\nchapter_summary: An unaccepted draft beat.\nscenes: []\n",
        encoding="utf-8",
    )
    runner = PipelineRunner(blueprint)
    before = blueprint.model_dump(mode="json")

    plan = runner.plan_chapter(3, project=root)

    assert "ACCEPTED PRIOR CHAPTERS" in plan.user_message
    assert "Mara preserves the disputed measurement" in plan.user_message
    assert "Mara chooses evidence over an immediate repair." in plan.user_message
    assert "Accepted estimate: 4/10 (not a realized measurement)" in plan.user_message
    assert "accepted outline history records this milestone as touched in Chapter 1" in plan.user_message
    assert "Preserve the authored percentage." in plan.user_message
    assert "An unaccepted draft beat." not in plan.user_message
    assert blueprint.model_dump(mode="json") == before


def test_cartographer_planning_omits_stale_or_pointer_mismatched_chapters(tmp_path):
    root = tmp_path / "planning-book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    accept_expression_chapter(root, 1, "Accepted prose for Chapter 1.")
    accept_expression_chapter(root, 2, "Accepted prose for Chapter 2.")

    stale_outline = root / "chapters" / "01" / "outline.yaml"
    stale_data = yaml.safe_load(stale_outline.read_text(encoding="utf-8"))
    stale_data["chapter_summary"] = "A post-acceptance edit that requires review."
    stale_outline.write_text(yaml.safe_dump(stale_data), encoding="utf-8")

    pointer = root / "chapters" / "02" / "expression" / "accepted.yaml"
    pointer_data = yaml.safe_load(pointer.read_text(encoding="utf-8"))
    pointer_data["artifact_id"] = "chapter_02:expression_v999"
    pointer.write_text(yaml.safe_dump(pointer_data), encoding="utf-8")

    plan = PipelineRunner(blueprint).plan_chapter(3, project=root)

    assert "ACCEPTED PRIOR CHAPTERS" not in plan.user_message
    assert "Carry the story through Chapter 1." not in plan.user_message
    assert "Carry the story through Chapter 2." not in plan.user_message


def test_pipeline_batch_planning_matches_individual_chapter_plans(tmp_path):
    root = tmp_path / "batch-planning-book"
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    accept_expression_chapter(root, 1, "Mara preserves the disputed measurement.")
    accept_expression_chapter(root, 2, "Mara compares the copy with a fixed datum.")
    runner = PipelineRunner(blueprint)

    batch = runner.plan_chapters((2, 3), project=root)

    assert tuple(batch) == (2, 3)
    for chapter_index in (2, 3):
        individual = runner.plan_chapter(chapter_index, project=root)
        assert batch[chapter_index].call == individual.call
        assert batch[chapter_index].system_prompt == individual.system_prompt
        assert batch[chapter_index].user_message == individual.user_message


def test_draft_pipeline_passes_project_continuity_to_cartographer(tmp_path):
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    project = Project.init(tmp_path / "planning-book", blueprint)
    accept_expression_chapter(
        project.path,
        1,
        "Accepted prose for Chapter 1.",
        outline_overrides={
            "chapter_summary": "The first Chapter establishes the disputed measurement.",
        },
    )

    class CaptureClient:
        request = None

        def complete(self, request):
            self.request = request
            return LLMResponse(
                text="conflict_report: Planning test stops before drafting.",
                input_tokens=0,
                output_tokens=1,
            )

    client = CaptureClient()
    result = PipelineRunner(blueprint, bible=project.bible).draft_chapter(
        2, llm=client, project=project,
    )

    assert result.conflict_report == "Planning test stops before drafting."
    assert client.request is not None
    assert "The first Chapter establishes the disputed measurement." in client.request.user


def test_cartographer_planning_without_project_keeps_legacy_blueprint_only_mode():
    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")

    plan = PipelineRunner(blueprint).plan_chapter(2)

    assert "ACCEPTED PRIOR CHAPTERS" not in plan.user_message
    assert "Recent planned target scores" in plan.user_message


def test_plan_render_requires_project_to_own_the_supplied_blueprint(tmp_path, capsys):
    from auteur.cli import main

    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    root = tmp_path / "planning-book"
    other = tmp_path / "other-book"
    Project.init(root, blueprint)
    Project.init(other, blueprint)
    accept_expression_chapter(root, 1, "Accepted prose for Chapter 1.")

    assert main([
        "plan", "render", str(root / "blueprint.yaml"), "2", "--project", str(root),
    ]) == 0
    assert "Carry the story through Chapter 1." in capsys.readouterr().out

    assert main([
        "plan", "render", str(other / "blueprint.yaml"), "2", "--project", str(root),
    ]) == 1
    assert "project that owns the supplied blueprint" in capsys.readouterr().err
