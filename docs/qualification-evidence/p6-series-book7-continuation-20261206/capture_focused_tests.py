from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


workspace = Path.cwd().resolve()
evidence = workspace / "docs" / "qualification-evidence" / "p6-series-book7-continuation-20261206"
source_root = workspace / "src"
argv = [
    "-m",
    "pytest",
    "-o",
    "addopts=",
    "tests/test_structure_revision_plan_fail_closed.py",
    "-q",
]
result = subprocess.run(
    [sys.executable, *argv],
    cwd=workspace,
    env={**os.environ, "PYTHONPATH": str(source_root)},
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    check=False,
)
stdout_path = evidence / "focused-structure-revision-tests-captured.stdout.txt"
stderr_path = evidence / "focused-structure-revision-tests-captured.stderr.txt"
stdout_path.write_bytes(result.stdout)
stderr_path.write_bytes(result.stderr)


def describe(path: Path, content: bytes) -> dict:
    return {
        "path": path.name,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


metadata = {
    "name": "focused-structure-revision-tests-captured",
    "recorded_at": datetime.now(timezone.utc).isoformat(),
    "source_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace, text=True).strip(),
    "source_dirty_during_run": bool(subprocess.check_output(["git", "status", "--short"], cwd=workspace, text=True).strip()),
    "python": sys.version,
    "python_executable": sys.executable,
    "source_root": str(source_root),
    "argv": argv,
    "returncode": result.returncode,
    "stdout": describe(stdout_path, result.stdout),
    "stderr": describe(stderr_path, result.stderr),
}
(evidence / "focused-structure-revision-tests-captured.json").write_text(
    json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(metadata, ensure_ascii=False, indent=2))
raise SystemExit(result.returncode)
