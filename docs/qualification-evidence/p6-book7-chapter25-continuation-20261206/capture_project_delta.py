"""Capture the disposable Book 7 project delta through Chapter 25."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys


def file_map(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def main() -> None:
    evidence = Path(__file__).resolve().parent
    repo = evidence.parents[2]
    project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
    predecessor = file_map(repo / "docs/qualification-evidence/p6-book7-chapter3-continuation-20261206/book7-project")
    previous_deltas = [
        (4, "p6-book7-chapter4-continuation-20261206"),
        (5, "p6-book7-chapter5-continuation-20261206"),
        (6, "p6-book7-chapter6-continuation-20261206"),
        (7, "p6-book7-chapter7-continuation-20261206"),
        (8, "p6-book7-chapter8-continuation-20261206"),
        (9, "p6-book7-chapter9-continuation-20261206"),
        (10, "p6-book7-chapter10-continuation-20261206"),
        (11, "p6-book7-chapter11-continuation-20261206"),
        (12, "p6-book7-chapter12-continuation-20261206"),
        (13, "p6-book7-chapter13-continuation-20261206"),
        (14, "p6-book7-chapter14-continuation-20261206"),
        (15, "p6-book7-chapter15-continuation-20261206"),
        (16, "p6-book7-chapter16-continuation-20261206"),
        (17, "p6-book7-chapter17-continuation-20261206"),
        (18, "p6-book7-chapter18-continuation-20261206"),
        (19, "p6-book7-chapter19-continuation-20261206"),
        (20, "p6-book7-chapter20-continuation-20261206"),
        (21, "p6-book7-chapter21-continuation-20261206"),
        (22, "p6-book7-chapter22-continuation-20261206"),
        (23, "p6-book7-chapter23-continuation-20261206"),
        (24, "p6-book7-chapter24-continuation-20261206"),
    ]
    for _chapter, directory in previous_deltas:
        delta_root = repo / "docs/qualification-evidence" / directory
        delta = json.loads((delta_root / "project-delta.json").read_text(encoding="utf-8"))
        for path in delta["deleted_since_predecessor"]:
            predecessor.pop(path.removeprefix("book7-project/"), None)
        for item in delta["captured_files"]:
            relative = item["path"].removeprefix("book7-project/")
            payload = (delta_root / item["path"]).read_bytes()
            if len(payload) != item["bytes"] or hashlib.sha256(payload).hexdigest() != item["sha256"]:
                raise ValueError(f"predecessor file failed its hash: {item['path']}")
            predecessor[relative] = payload

    current = file_map(project)
    changed_or_added = sorted(path for path, payload in current.items() if predecessor.get(path) != payload)
    deleted = sorted(set(predecessor) - set(current))
    snapshot = evidence / "book7-project"
    if sys.argv[1:] == ["--verify"]:
        delta = json.loads((evidence / "project-delta.json").read_text(encoding="utf-8"))
        reconstructed = dict(predecessor)
        for path in delta["deleted_since_predecessor"]:
            reconstructed.pop(path.removeprefix("book7-project/"), None)
        for item in delta["captured_files"]:
            relative = item["path"].removeprefix("book7-project/")
            payload = (evidence / item["path"]).read_bytes()
            if len(payload) != item["bytes"] or hashlib.sha256(payload).hexdigest() != item["sha256"]:
                raise ValueError(f"captured file failed its hash: {item['path']}")
            reconstructed[relative] = payload
        if reconstructed != current:
            missing = sorted(set(current) - set(reconstructed))
            extra = sorted(set(reconstructed) - set(current))
            changed = sorted(path for path in set(current) & set(reconstructed) if current[path] != reconstructed[path])
            raise ValueError(f"reconstruction differs: missing={missing}, extra={extra}, changed={changed}")
        print(json.dumps({"verified": True, "source_file_count": len(current), "captured_file_count": len(delta["captured_files"]), "deleted_count": len(delta["deleted_since_predecessor"])}))
        return

    if snapshot.exists():
        raise FileExistsError(f"refusing to replace existing snapshot: {snapshot}")
    entries = []
    for relative in changed_or_added:
        target = snapshot / Path(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = current[relative]
        target.write_bytes(payload)
        entries.append({"path": f"book7-project/{relative}", "change": "changed" if relative in predecessor else "added", "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()})
    delta = {
        "artifact_id": "p6-book7-chapter25-project-delta",
        "algorithm": "sha256",
        "predecessor_snapshot": "Chapter 3 full project plus Chapter 4 through Chapter 24 project deltas",
        "chapter3_snapshot": "docs/qualification-evidence/p6-book7-chapter3-continuation-20261206/book7-project",
        "previous_deltas": [f"docs/qualification-evidence/{directory}/project-delta.json" for _chapter, directory in previous_deltas],
        "source_project": str(project).replace("\\", "/"),
        "source_file_count": len(current),
        "reconstructed_predecessor_file_count": len(predecessor),
        "changed_or_added_count": len(changed_or_added),
        "deleted_since_predecessor": deleted,
        "captured_files": entries,
    }
    (evidence / "project-delta.json").write_text(json.dumps(delta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"source_file_count": len(current), "reconstructed_predecessor_file_count": len(predecessor), "changed_or_added_count": len(changed_or_added), "deleted_count": len(deleted)}))


if __name__ == "__main__":
    main()
