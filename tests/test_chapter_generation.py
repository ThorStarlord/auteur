from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import auteur.beginner.chapter_generation as generation
from auteur.blueprint import StoryBlueprint
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.project import Project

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
