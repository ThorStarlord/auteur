from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from auteur.beginner.chapter_planning import complete_chapter_plan, prepare_chapter_plan
from auteur.expression import ChapterExpressionStore, ExpressionStore
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.project import Project
from auteur.provenance import ArtifactStore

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
