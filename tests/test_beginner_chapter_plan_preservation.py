from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from auteur.beginner.chapter_planning import (
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
)
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.provenance import ArtifactStore, Lifecycle
from tests.test_beginner_chapter_n_planning import _chapter_two_plan, _project


def test_acceptance_preserves_matching_cartographer_split(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    source = {
        "scope": "chapter",
        "chapter_index": 2,
        "chapter_summary": "The source Cartographer split for Chapter 2.",
        "scenes": [
            {
                "scene_id": "festival-board",
                "pov_character": "Mara",
                "location": "crossing festival",
                "summary": "Neighbors ask what the chart gaps mean.",
                "key_events": ["The mapmaker separates absent marks from causes."],
                "emotional_tone": "wonder under uncertainty",
            }
        ],
        "arc_pushes": [],
        "contract_compliance": [],
        "expected_elements_touched": [],
        "forbidden_tropes_avoided": [],
        "estimated_chapter_tension": 4,
        "thematic_reinforcement": "An absent mark does not explain itself.",
        "conflict_report": None,
    }
    cartographer_path = root / "cartographer_outline.yaml"
    cartographer_path.write_text(
        yaml.safe_dump({"title": "Mapmaker", "total_chapters": 2, "chapters": [source]}, sort_keys=False),
        encoding="utf-8",
    )
    chapter_dir = root / "chapters" / "02"
    chapter_dir.mkdir(parents=True, exist_ok=True)
    source_split_path = chapter_dir / "outline.yaml"
    source_split_path.write_text(yaml.safe_dump(source, sort_keys=False), encoding="utf-8")
    source_split_bytes = source_split_path.read_bytes()

    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-cartographer-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="chapter-2-cartographer-plan",
        response_payload=response.model_dump(),
    )
    accepted = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-chapter-2-cartographer-plan",
    )

    assert (chapter_dir / "cartographer_outline.yaml").read_bytes() == source_split_bytes
    assert yaml.safe_load(source_split_path.read_text(encoding="utf-8"))["chapter_summary"].startswith(
        "Mara tests what the ledger"
    )
    assert ArtifactStore(root).status(source_split_path, "chapter_outline").lifecycle is Lifecycle.ACCEPTED
    assert accepted.canonical_outline_path == source_split_path


def test_acceptance_preserves_unrelated_existing_outline_bytes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    source_split = {
        "scope": "chapter",
        "chapter_index": 2,
        "chapter_summary": "Different Cartographer source.",
        "scenes": [],
    }
    (root / "cartographer_outline.yaml").write_text(
        yaml.safe_dump({"chapters": [source_split]}, sort_keys=False),
        encoding="utf-8",
    )
    outline_path = root / "chapters" / "02" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    outline_path.write_text("chapter_index: 2\nchapter_summary: Human working outline\n", encoding="utf-8")
    original_bytes = outline_path.read_bytes()

    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-preserve-outline")
    request = load_host_agent_request(prepared.request_path)
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="chapter-2-preserve-outline",
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )

    with pytest.raises(FileExistsError, match="outline already exists"):
        accept_chapter_plan(
            root,
            2,
            candidate_id=proposed.candidate_id,
            command_id="accept-chapter-2-preserve-outline",
        )

    assert outline_path.read_bytes() == original_bytes
    assert not (outline_path.parent / "cartographer_outline.yaml").exists()
