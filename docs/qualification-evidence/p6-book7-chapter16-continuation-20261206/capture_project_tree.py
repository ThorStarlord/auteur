"""Capture a disposable project file inventory for before/after comparison."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    output = Path(sys.argv[2]).resolve()
    files = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        payload = path.read_bytes()
        files.append(
            {
                "path": path.relative_to(root).as_posix(),
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        )
    output.write_text(json.dumps(files, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"project": str(root), "file_count": len(files), "inventory": str(output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
