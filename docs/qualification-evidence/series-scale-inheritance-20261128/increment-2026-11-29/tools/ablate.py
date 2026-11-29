"""Experimental fixtures for the Series-scale removal and substitution study. Operates ONLY on disposable forks.

Usage (from the worktree, with PYTHONPATH=src and the venv python):
  ablate.py record <fork> <book> <ops.json>       edit a Working Book's accepted record in the fork
  ablate.py placeholder <fork> <book> <text-file>  replace a Book source placeholder's content in the fork (owner update-item)

ops.json: {"remove": [element ids], "replace": {"element id": "new text"}, "log": "<label>"}
Removing an element cascades: typed edges that name it, and book_element references to it, are dropped.
Every edit is logged to <fork>/../ablation-log.jsonl. The record's content_sha256 is recomputed with the owner's digest,
so the fork's predecessor packet is internally consistent. This is an experimental fixture, never an accepted owner write.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from auteur.beginner.studio_store import CanvasStore
from auteur.series.working_book_architecture import WorkingBookArchitecture, _digest

CANVAS = "wandering-islands"
COLLECTIONS = ["inherited", "engines", "agents", "local_resolution", "series_consequences", "later_possibilities",
               "assumptions", "alternatives", "unresolved", "open_author_decisions"]


def _record_path(fork: Path, book: int) -> Path:
    return fork / ".auteur" / "beginner" / "studio" / "canvases" / CANVAS / "architecture" / "books" / str(book) / "current.json"


def _log(fork: Path, entry: dict) -> None:
    with (fork.parent / f"{fork.name}-ablation-log.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _elements_in(artifact: dict):
    yield artifact["function"]
    for name in COLLECTIONS:
        for element in artifact.get(name) or []:
            yield element
    choice = artifact.get("choice")
    if isinstance(choice, dict):
        yield choice
        for key in ("parts", "options"):
            for item in choice.get(key) or []:
                if isinstance(item, dict):
                    yield item


def ablate_record(fork: Path, book: int, ops: dict) -> dict:
    path = _record_path(fork, book)
    record = json.loads(path.read_text(encoding="utf-8"))
    artifact = record["artifact"]
    remove = set(ops.get("remove", []))
    replace = dict(ops.get("replace", {}))
    present = set()
    for element in _elements_in(artifact):
        if isinstance(element, dict) and element.get("id"):
            present.add(element["id"])
    missing = sorted((remove | set(replace)) - present)
    if missing:
        raise SystemExit(f"ids not present in Book {book}: {missing}")
    for name in COLLECTIONS:
        artifact[name] = [item for item in (artifact.get(name) or []) if item.get("id") not in remove]
    for element in _elements_in(artifact):
        if isinstance(element, dict) and element.get("id") in replace:
            element["text"] = replace[element["id"]]
        if isinstance(element, dict) and element.get("refs"):
            element["refs"] = [ref for ref in element["refs"]
                               if not (ref.get("kind") == "book_element" and ref.get("id") in remove)]
    edges = artifact.get("typed_edges") or []
    kept = []
    dropped = []
    for edge in edges:
        target = edge.get("target")
        target_id = target.get("id") if isinstance(target, dict) else target
        if edge.get("source") in remove or target_id in remove:
            dropped.append(edge.get("id"))
        else:
            kept.append(edge)
    artifact["typed_edges"] = kept
    validated = WorkingBookArchitecture.model_validate_json(json.dumps(artifact, ensure_ascii=False))
    new_artifact = validated.model_dump(mode="json")
    record["artifact"] = new_artifact
    record["content_sha256"] = _digest(new_artifact)
    record["ablation"] = {"removed": sorted(remove), "replaced": sorted(replace), "dropped_typed_edges": dropped,
                          "label": ops.get("log", "")}
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    entry = {"fork": fork.name, "book": book, "label": ops.get("log", ""), "removed": sorted(remove),
             "replaced": sorted(replace), "dropped_typed_edges": dropped, "content_sha256": record["content_sha256"]}
    _log(fork, entry)
    return entry


def placeholder(fork: Path, book: int, text_path: Path) -> dict:
    """Replace one Book source placeholder's content through the owner's update-item command."""
    store = CanvasStore(fork, CANVAS)
    canvas = store.load()
    item_id = f"book-{book}-source"
    found = None
    for entry in canvas.items:
        data = entry.model_dump(mode="json")
        if data.get("id") == item_id:
            found = data
            break
    if found is None:
        raise SystemExit(f"placeholder item {item_id} not found in the fork")
    if found.get("source_authority") != "operator_placeholder":
        raise SystemExit(f"{item_id} is not an operator placeholder; refusing to edit it as one")
    before = _digest(found.get("content"))
    found["content"] = text_path.read_text(encoding="utf-8").strip()
    store.apply("update-item", expected_revision=canvas.revision,
                command_id=re.sub(r"[^a-z0-9-]", "-", f"exp-book-{book}-placeholder-{text_path.stem}".lower())[:80], payload={"item": found})
    entry = {"fork": fork.name, "book": book, "label": f"placeholder:{text_path.name}", "item": item_id,
             "content_sha256_before": before, "content_sha256_after": _digest(found["content"])}
    _log(fork, entry)
    return entry


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "record":
        fork, book, ops_path = Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
        print(json.dumps(ablate_record(fork, book, json.loads(ops_path.read_text(encoding="utf-8"))), indent=2))
    elif cmd == "placeholder":
        fork, book, text_path = Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
        print(json.dumps(placeholder(fork, book, text_path), indent=2))
    else:
        raise SystemExit(f"unknown command {cmd}")
