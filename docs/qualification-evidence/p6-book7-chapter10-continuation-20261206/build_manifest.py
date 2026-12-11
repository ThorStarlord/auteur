"""Hash Chapter 10 journey evidence and verify the captured files."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


EVIDENCE = Path(__file__).resolve().parent
REPO = EVIDENCE.parents[2]


def describe(path: Path) -> dict[str, object]:
    payload = path.read_bytes()
    return {
        "path": path.relative_to(REPO).as_posix(),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def main() -> None:
    journey = json.loads((EVIDENCE / "journey.json").read_text(encoding="utf-8"))
    manifest_path = EVIDENCE / "evidence-manifest.json"
    files = sorted(
        (path for path in EVIDENCE.rglob("*") if path.is_file() and path != manifest_path),
        key=lambda path: path.relative_to(REPO).as_posix(),
    )
    manifest = {
        "artifact_id": "p6-book7-chapter10-continuation-manifest",
        "algorithm": "sha256",
        "source_head": journey["source"]["captured_branch_head"],
        "files": [describe(path) for path in files],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for entry in manifest["files"]:
        path = REPO / entry["path"]
        payload = path.read_bytes()
        if len(payload) != entry["bytes"] or hashlib.sha256(payload).hexdigest() != entry["sha256"]:
            raise ValueError(f"evidence hash mismatch: {entry['path']}")
    print(json.dumps({"verified": True, "source_head": manifest["source_head"], "files": len(manifest["files"])}))


if __name__ == "__main__":
    main()
