"""Fork the Series-scale study canvas and relabel its Book source placeholders honestly (2026-11-28 inheritance increment).

Usage:
  python fork_study.py list <project>
  python fork_study.py relabel <project> <book_number>...

`list` prints each Book-group source item and its declared authority. `relabel` declares the named Books' source items
as operator construction placeholders (`source_authority: operator_placeholder`). The owner then labels them honestly in every
Book packet. A relabelled Book's source fingerprint changes, so that Book becomes stale until it is revised; its record is kept.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from auteur.beginner.studio_store import CanvasStore

CANVAS = "wandering-islands"


def main(argv: list[str]) -> None:
    command, project, *rest = argv
    store = CanvasStore(Path(project), CANVAS)
    if command == "list":
        for item in store.load().items:
            if item.group.startswith("book-"):
                print(json.dumps({"id": item.id, "group": item.group, "intention": item.intention_status,
                                  "source_authority": item.source_authority, "chars": len(item.content)}))
        return
    if command == "relabel":
        for number in rest:
            canvas = store.load()
            matches = [item for item in canvas.items if item.group == f"book-{number}" and item.source_authority is None]
            if not matches:
                raise SystemExit(f"no unlabelled source item in group book-{number}")
            for item in matches:
                data = item.model_dump(mode="json")
                data["source_authority"] = "operator_placeholder"
                store.apply("update-item", expected_revision=canvas.revision,
                            command_id=f"relabel-{item.id}", payload={"item": data})
                print(json.dumps({"relabelled": item.id, "group": item.group}))
        return
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    main(sys.argv[1:])
