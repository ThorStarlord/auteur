"""Bridge JSON must be ASCII-safe on a cp1252 host and preserve story text."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from auteur.beginner.studio_architecture import (
    complete_architecture, prepare_architecture,
)
from auteur.beginner.studio_realization import prepare_realization
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.working_book_architecture import (
    _author_source, _books_root, _digest,
)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
NON_ASCII = "café → ressource"


def _store(project: Path) -> CanvasStore:
    project.mkdir(parents=True, exist_ok=True)
    store = CanvasStore(project, "ascii-canvas")
    store.create()
    store.apply(
        "create-item", expected_revision=0, command_id="vision",
        payload={"item": {"id": "story-vision", "kind": "note",
                          "title": "Vision", "content": f"Heroic paladin {NON_ASCII}."},
                 "position": {"x": 20, "y": 30}},
    )
    pending = prepare_architecture(store)
    architecture = {
        "schema_version": 2, "summary": f"Progression {NON_ASCII}.",
        "nodes": [
            {"id": "growth", "title": "Progression", "category": "engine",
             "summary": f"Capability creates pressure {NON_ASCII}."},
            {"id": "generosity", "title": "Generosity", "category": "theme",
             "summary": "Costly care."},
        ],
        "links": [],
    }
    request = HostAgentRequest(**pending["request"])
    response = build_host_agent_response(request, json.dumps(architecture))
    complete_architecture(store, response.model_dump())
    return store


def _write_book_record(store: CanvasStore) -> None:
    book_root = _books_root(store) / "2"
    book_root.mkdir(parents=True, exist_ok=True)
    record = {
        "request_sha256": "a" * 64,
        "series_request_sha256": None,
        "source_sha256": _digest(_author_source(store, 2)),
        "series_nodes": {},
        "artifact": {"schema_version": 1, "title": NON_ASCII},
    }
    (book_root / "current.json").write_text(json.dumps(record), encoding="utf-8")


def _run(module: str, args: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONPATH=str(SRC), PYTHONIOENCODING="cp1252")
    env.pop("PYTHONUTF8", None)
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        capture_output=True, env=env, timeout=120,
    )


def _ascii_json(completed: subprocess.CompletedProcess) -> tuple[str, dict]:
    assert completed.returncode == 0, completed.stderr.decode("ascii", "backslashreplace")
    assert all(byte < 128 for byte in completed.stdout), completed.stdout
    text = completed.stdout.decode("ascii")
    return text, json.loads(text)


def test_realization_show_serializes_non_ascii_without_utf8_mode(tmp_path):
    project = tmp_path / "café-project"
    store = _store(project)
    prepare_realization(store, ["growth"])
    text, payload = _ascii_json(_run(
        "auteur.beginner.studio_realization",
        ["--project", str(project), "--canvas", "ascii-canvas", "show"],
    ))
    assert NON_ASCII not in text
    assert NON_ASCII in payload["request"]["user"]


def test_architecture_show_serializes_non_ascii_without_utf8_mode(tmp_path):
    project = tmp_path / "café-project"
    _store(project)
    text, payload = _ascii_json(_run(
        "auteur.beginner.studio_architecture",
        ["--project", str(project), "--canvas", "ascii-canvas", "show"],
    ))
    assert NON_ASCII not in text
    assert payload["candidate"]["summary"] == f"Progression {NON_ASCII}."


def test_inquiry_show_serializes_non_ascii_without_utf8_mode(tmp_path):
    project = tmp_path / "café-project"
    _store(project)
    text_file = tmp_path / "question.md"
    text_file.write_text(f"What does {NON_ASCII} mean here?", encoding="utf-8")
    prepared = _run(
        "auteur.beginner.studio_architecture_inquiry",
        ["--project", str(project), "--canvas", "ascii-canvas", "prepare",
         "--op", "explore", "--whole-architecture", "--text-file", str(text_file)],
    )
    assert prepared.returncode == 0, prepared.stderr.decode("ascii", "backslashreplace")
    text, payload = _ascii_json(_run(
        "auteur.beginner.studio_architecture_inquiry",
        ["--project", str(project), "--canvas", "ascii-canvas", "show"],
    ))
    assert NON_ASCII not in text
    assert NON_ASCII in payload["request"]["user"]


def test_working_book_show_serializes_non_ascii_without_utf8_mode(tmp_path):
    project = tmp_path / "café-project"
    store = _store(project)
    _write_book_record(store)
    text, payload = _ascii_json(_run(
        "auteur.series.working_book_architecture",
        ["--project", str(project), "--canvas", "ascii-canvas", "book-show", "--book", "2"],
    ))
    assert NON_ASCII not in text
    assert payload["artifact"]["title"] == NON_ASCII


def test_check_file_cli_is_ascii_and_does_not_write(tmp_path):
    project = tmp_path / "café-project"
    store = _store(project)
    prepare_realization(store, ["growth"])
    candidate = {
        "schema_version": 1,
        "summary": f"Working scene {NON_ASCII}.",
        "elements": [{
            "id": "scene", "kind": "event", "title": "Scene",
            "description": "A concrete event.", "architecture_refs": ["growth"],
        }],
        "links": [],
        "architecture_feedback": [],
        "open_questions": [],
    }
    valid = tmp_path / "valid.json"
    valid.write_text(json.dumps(candidate), encoding="utf-8")
    invalid = tmp_path / "invalid.json"
    invalid.write_text(json.dumps({
        **candidate,
        "elements": [{**candidate["elements"][0], "architecture_refs": ["missing"]}],
    }), encoding="utf-8")
    before = {
        path.relative_to(project).as_posix(): path.read_bytes()
        for path in project.rglob("*") if path.is_file()
    }

    text, payload = _ascii_json(_run(
        "auteur.beginner.studio_realization",
        ["--project", str(project), "--canvas", "ascii-canvas",
         "check-file", "--candidate", str(valid)],
    ))
    assert NON_ASCII not in text and payload["ok"] is True

    rejected = _run(
        "auteur.beginner.studio_realization",
        ["--project", str(project), "--canvas", "ascii-canvas",
         "check-file", "--candidate", str(invalid)],
    )
    assert rejected.returncode == 1
    assert all(byte < 128 for byte in rejected.stdout)
    rejected_payload = json.loads(rejected.stdout.decode("ascii"))
    assert rejected_payload["ok"] is False
    assert "ARCHITECTURE_REF_UNKNOWN" in [e["code"] for e in rejected_payload["errors"]]

    after = {
        path.relative_to(project).as_posix(): path.read_bytes()
        for path in project.rglob("*") if path.is_file()
    }
    assert after == before


def test_bridge_cli_prints_are_ascii_safe_and_helper_is_gone():
    sources = {
        "studio_realization": ROOT / "src/auteur/beginner/studio_realization.py",
        "studio_architecture": ROOT / "src/auteur/beginner/studio_architecture.py",
        "studio_architecture_inquiry": ROOT / "src/auteur/beginner/studio_architecture_inquiry.py",
        "working_book_architecture": ROOT / "src/auteur/series/working_book_architecture.py",
    }
    for name, path in sources.items():
        text = path.read_text(encoding="utf-8")
        assert "write_json_stdout" not in text, name
        assert "ensure_ascii=True" in text, name
        assert "PYTHONUTF8" not in text, name
    assert "def write_json_stdout" not in (
        ROOT / "src/auteur/host_agent.py"
    ).read_text(encoding="utf-8")
