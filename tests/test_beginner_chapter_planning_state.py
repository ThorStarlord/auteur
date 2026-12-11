from __future__ import annotations

import json
from pathlib import Path

import pytest

from auteur.beginner.chapter_planning import (
    _candidate_path,
    _chapter_outline_path,
    _planning_dir,
    _read_json,
    _safe_id,
    _write_json,
)


def test_safe_command_id_and_planning_path_stay_project_local(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()

    assert _safe_id("chapter-2-plan") == "chapter-2-plan"
    assert _planning_dir(root, 2).is_relative_to(root)
    assert _chapter_outline_path(root, 2).is_relative_to(root)


@pytest.mark.parametrize("command_id", ["", "../outside", "a/b", "white space"])
def test_unsafe_chapter_plan_command_ids_are_rejected(command_id: str) -> None:
    with pytest.raises(ValueError, match="path-safe"):
        _safe_id(command_id)


def test_proposal_receipt_cannot_resolve_outside_project(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()

    with pytest.raises(ValueError, match="inside the project"):
        _candidate_path(root, {"candidate_path": "../outside.yaml"})


def test_receipt_json_round_trips_mappings_and_rejects_other_shapes(tmp_path: Path) -> None:
    receipt = tmp_path / "chapter-02.receipt.json"
    value = {"command_id": "chapter-2-plan", "status": "awaiting_host_agent"}
    _write_json(receipt, value)

    assert _read_json(receipt) == value
    assert not receipt.with_name(f".{receipt.name}.tmp").exists()

    receipt.write_text(json.dumps(["not", "a", "mapping"]), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid Chapter planning receipt"):
        _read_json(receipt)
