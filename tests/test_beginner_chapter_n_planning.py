from __future__ import annotations

import hashlib
import json
from pathlib import Path
import pytest
import yaml

from auteur.beginner.chapter_generation import (
    complete_chapter_generation,
    main as chapter_generation_main,
    prepare_chapter_generation,
)
from auteur.beginner.chapter_planning import (
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
    project_chapter_planning,
)
from auteur.expression import ChapterExpressionStore, ExpressionStore
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.pipeline.runner import _accepted_prior_chapters
from auteur.project import Project
from auteur.provenance import ArtifactStore, Lifecycle

ROOT = Path(__file__).resolve().parents[1]

def _accept_chapter(root: Path, chapter_index: int, prose: str) -> None:
    chapter_id = f"chapter_{chapter_index:02d}"
    scene_id = f"scene_{chapter_index:02d}_01"
    chapter_dir = root / "chapters" / f"{chapter_index:02d}"
    outline = chapter_dir / "outline.yaml"
    outline.parent.mkdir(parents=True, exist_ok=True)
    outline.write_text(
        yaml.safe_dump(
            {
                "id": chapter_id,
                "chapter_id": chapter_id,
                "chapter_index": chapter_index,
                "chapter_summary": f"Carry the story through Chapter {chapter_index}.",
                "scenes": [scene_id],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    ArtifactStore(root).accept(outline, "chapter_outline")

    scene = chapter_dir / "scenes" / f"{scene_id}.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(
        yaml.safe_dump(
            {
                "id": scene_id,
                "chapter_id": chapter_id,
                "participants": ["protagonist"],
                "pov_character_id": "protagonist",
                "outcome": f"Accepted outcome for {scene_id}.",
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    ArtifactStore(root).accept(scene, "scene_realization")
    expressions = ExpressionStore(root)
    candidate = expressions.generate(scene, prose)
    expressions.accept(candidate.candidate_id, accepted_by="simulated-author")
    chapters = ChapterExpressionStore(root)
    assembly = chapters.compose(chapter_id)
    chapters.accept(assembly.artifact_id, accepted_by="simulated-author")


def _project(root: Path) -> None:
    from auteur.blueprint import StoryBlueprint

    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    Project.init(root, blueprint)
    _accept_chapter(root, 1, "Mara copied the ledger entry before the ferry left.")


def _chapter_two_plan() -> str:
    return yaml.safe_dump(
        {
            "scope": "chapter",
            "chapter_index": 2,
            "chapter_summary": "Mara tests what the ledger can prove before naming a cause.",
            "scenes": [
                {
                    "scene_id": "scene-02-01",
                    "pov_character": "Mara",
                    "summary": "Mara compares the copied mark with the fixed datum.",
                    "key_events": ["The references do not align."],
                    "emotional_tone": "concern",
                },
                {
                    "scene_id": "scene-02-02",
                    "pov_character": "Mara",
                    "summary": "Mara records what remains uncertain and asks for a controlled test.",
                    "key_events": ["The next step is a test, not an accusation."],
                    "emotional_tone": "resolve",
                },
            ],
            "arc_pushes": ["Evidence is useful only when its reference is known."],
            "contract_compliance": [],
            "expected_elements_touched": [],
            "forbidden_tropes_avoided": [],
            "estimated_chapter_tension": 4,
            "thematic_reinforcement": "A record should name what it proves and what it leaves open.",
            "conflict_report": None,
        },
        sort_keys=False,
    )

def test_chapter_n_plan_rejects_response_after_accepted_context_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="stale-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())

    blueprint_path = root / "blueprint.yaml"
    blueprint_path.write_text(
        yaml.safe_dump(
            {
                **yaml.safe_load(blueprint_path.read_text(encoding="utf-8")),
                "theme": {
                    **yaml.safe_load(blueprint_path.read_text(encoding="utf-8"))["theme"],
                    "central_question": "A changed whole-story question after planning.",
                },
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="stale"):
        complete_chapter_plan(
            root,
            2,
            command_id="stale-chapter-2-plan",
            response_payload=response.model_dump(),
        )
    assert not (root / "chapters" / "02" / "outline.yaml").exists()

def test_chapter_plan_conflict_response_is_idempotent_and_cannot_be_replaced(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="conflicting-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    conflict_payload = build_host_agent_response(
        request,
        yaml.safe_dump({
            "scope": "chapter",
            "chapter_index": 2,
            "conflict_report": "The accepted context does not establish the next point of view.",
        }),
    )

    first = complete_chapter_plan(
        root,
        2,
        command_id="conflicting-chapter-2-plan",
        response_payload=conflict_payload.model_dump(),
    )
    repeated = complete_chapter_plan(
        root,
        2,
        command_id="conflicting-chapter-2-plan",
        response_payload=conflict_payload.model_dump(),
    )
    assert first.status == repeated.status == "conflict"
    assert first.conflict_report == repeated.conflict_report
    assert not (root / "chapters" / "02" / "outline.yaml").exists()

    replacement = build_host_agent_response(request, _chapter_two_plan())
    with pytest.raises(ValueError, match="different response"):
        complete_chapter_plan(
            root,
            2,
            command_id="conflicting-chapter-2-plan",
            response_payload=replacement.model_dump(),
        )


def test_chapter_n_plan_is_proposed_then_explicitly_accepted_before_drafting(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    accepted_prior = _accepted_prior_chapters(root, 2)
    assert [chapter.chapter_index for chapter in accepted_prior] == [1]

    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    assert request.role == "chapter_planning"
    assert "Carry the story through Chapter 1." in request.user
    assert not (root / "chapters" / "02" / "outline.yaml").exists()

    response = build_host_agent_response(request, _chapter_two_plan())
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="chapter-2-plan",
        response_payload=response.model_dump(),
    )
    assert proposed.status == "proposed"
    assert proposed.candidate_id == "chapter-2-plan"
    assert not (root / "chapters" / "02" / "outline.yaml").exists()
    assert ArtifactStore(root).status(proposed.candidate_path, "chapter_outline").lifecycle is not Lifecycle.ACCEPTED

    accepted = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-chapter-2-plan",
    )
    repeated_acceptance = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="retry-accept-chapter-2-plan",
    )
    outline_path = root / "chapters" / "02" / "outline.yaml"
    status = ArtifactStore(root).status(outline_path, "chapter_outline")
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    assert accepted.status == "accepted"
    assert accepted.accepted_snapshot_path == repeated_acceptance.accepted_snapshot_path
    assert hashlib.sha256(accepted.accepted_snapshot_path.read_bytes()).hexdigest() == accepted.content_hash
    assert accepted.canonical_outline_path == outline_path
    assert repeated_acceptance.command_id == accepted.command_id
    assert status.lifecycle is Lifecycle.ACCEPTED
    assert outline["chapter_summary"].startswith("Mara tests what the ledger")
    assert outline["source_provenance"]["accepted_chapter_refs"] == [
        "chapters/01/expression/chapter_v001.md"
    ]

    prepared_draft = prepare_chapter_generation(root, 2, command_id="chapter-2-draft")
    draft_request = load_host_agent_request(prepared_draft.request_path)
    assert draft_request.role == "chapter_generation"
    assert "Mara tests what the ledger" in draft_request.user
    assert "Mara copied the ledger entry" in draft_request.user
    assert not (root / "chapters" / "02" / "final.md").exists()

    draft_response = build_host_agent_response(
        draft_request,
        "Mara laid the copy beside the datum and found the marks did not share a reference.",
    )
    completed = complete_chapter_generation(
        root,
        2,
        command_id="chapter-2-draft",
        response_payload=draft_response.model_dump(),
    )
    assert completed.draft_version == 1
    assert (root / "chapters" / "02" / "draft_v1.md").is_file()
    assert not (root / "chapters" / "02" / "final.md").exists()


def test_chapter_plan_proposal_receipt_cannot_redirect_to_an_external_file(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="contained-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())
    complete_chapter_plan(
        root,
        2,
        command_id="contained-chapter-2-plan",
        response_payload=response.model_dump(),
    )

    receipt_path = prepared.request_path.with_name("contained-chapter-2-plan.receipt.json")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["candidate_path"] = "../../outside.yaml"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="inside the project"):
        complete_chapter_plan(
            root,
            2,
            command_id="contained-chapter-2-plan",
            response_payload=response.model_dump(),
        )


def test_changed_accepted_chapter_context_blocks_drafting_from_old_plan(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="context-bound-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="context-bound-chapter-2-plan",
        response_payload=response.model_dump(),
    )
    accepted = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-context-bound-chapter-2-plan",
    )

    prior_scene = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    expressions = ExpressionStore(root)
    revised_prior = expressions.generate(
        prior_scene,
        "Mara copied the ledger entry, then added the fixed datum and its date beside it.",
    )
    expressions.accept(revised_prior.candidate_id, accepted_by="simulated-author")
    chapter_expressions = ChapterExpressionStore(root)
    revised_chapter = chapter_expressions.compose("chapter_01")
    chapter_expressions.accept(revised_chapter.artifact_id, accepted_by="simulated-author")

    projection = project_chapter_planning(root, 2)
    assert projection["outline_status"] == "accepted"
    assert projection["outline_source_current"] is False
    assert projection["outline_freshness"] == "stale"
    assert projection["outline_ready"] is False

    repeated_acceptance = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="retry-accept-after-context-change",
    )
    assert repeated_acceptance.status == "accepted"
    assert repeated_acceptance.command_id == accepted.command_id
    assert repeated_acceptance.content_hash == accepted.content_hash

    cli_result = chapter_generation_main(
        ["--project", str(root), "--chapter", "2", "prepare", "--command-id", "stale-cli-draft"]
    )
    assert cli_result == 2
    assert "stale" in capsys.readouterr().err.casefold()
    assert not (root / ".auteur" / "beginner" / "chapter_generation" / "chapter-02" / "stale-cli-draft.request.json").exists()

    replacement_request = prepare_chapter_plan(root, 2, command_id="replacement-chapter-2-plan")
    replacement_host_request = load_host_agent_request(replacement_request.request_path)
    replacement_response = build_host_agent_response(replacement_host_request, _chapter_two_plan())
    replacement = complete_chapter_plan(
        root,
        2,
        command_id="replacement-chapter-2-plan",
        response_payload=replacement_response.model_dump(),
    )
    assert replacement.status == "proposed"
    assert project_chapter_planning(root, 2)["outline_ready"] is False
    replaced = accept_chapter_plan(
        root,
        2,
        candidate_id=replacement.candidate_id,
        command_id="accept-replacement-chapter-2-plan",
    )
    assert replaced.status == "accepted"
    replacement_projection = project_chapter_planning(root, 2)
    assert replacement_projection["outline_ready"] is True
    assert ArtifactStore(root).status(replaced.canonical_outline_path, "chapter_outline").revision == 2
    replayed_original = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="retry-original-plan-after-replacement",
    )
    assert replayed_original.accepted_snapshot_path == accepted.accepted_snapshot_path
    assert replayed_original.content_hash == accepted.content_hash
    assert hashlib.sha256(replayed_original.accepted_snapshot_path.read_bytes()).hexdigest() == accepted.content_hash
    assert replayed_original.canonical_outline_path == replaced.canonical_outline_path
    assert hashlib.sha256(replayed_original.canonical_outline_path.read_bytes()).hexdigest() != accepted.content_hash


def test_chapter_plan_projection_rejects_outline_symlink_before_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "project"
    _project(root)
    outside = tmp_path / "outside.yaml"
    outside.write_text(_chapter_two_plan(), encoding="utf-8")
    outline_path = root / "chapters" / "02" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        outline_path.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"creating a file symlink is unavailable: {exc}")

    original_read_text = Path.read_text

    def reject_outside_read(path: Path, *args: object, **kwargs: object) -> str:
        if path.resolve() == outside.resolve():
            raise AssertionError("the Chapter planning projection read an external outline")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject_outside_read)
    with pytest.raises(ValueError, match="inside the project"):
        project_chapter_planning(root, 2)
