"""Capture exact CLI output and invocation metadata for the Chapter 21 journey."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone


def describe(path: Path, payload: bytes) -> dict[str, object]:
    return {
        "path": path.name,
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def main() -> int:
    if len(sys.argv) < 3:
        raise SystemExit("usage: capture_cli.py NAME AUTEUR_ARGUMENT...")
    name = sys.argv[1]
    argv = sys.argv[2:]
    evidence_dir = Path(os.environ["AUTEUR_EVIDENCE"]).resolve()
    project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
    source_root = Path(os.environ["AUTEUR_SRC"]).resolve()
    sys.path.insert(0, str(source_root))
    auteur = importlib.import_module("auteur")
    result = subprocess.run(
        [sys.executable, "-m", "auteur.cli", *argv],
        cwd=project,
        env={**os.environ, "PYTHONPATH": str(source_root)},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    stdout_path = evidence_dir / f"{name}.stdout.txt"
    stderr_path = evidence_dir / f"{name}.stderr.txt"
    stdout_path.write_bytes(result.stdout)
    stderr_path.write_bytes(result.stderr)
    metadata = {
        "name": name,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source_head": subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=source_root.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            text=True,
        ).stdout.strip(),
        "python": sys.version,
        "python_executable": sys.executable,
        "source_root": str(source_root),
        "source_module": auteur.__file__,
        "project": str(project),
        "argv": argv,
        "returncode": result.returncode,
        "stdout": describe(stdout_path, result.stdout),
        "stderr": describe(stderr_path, result.stderr),
    }
    (evidence_dir / f"{name}.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({"name": name, "returncode": result.returncode, "stdout_bytes": len(result.stdout), "stderr_bytes": len(result.stderr), "source_module": auteur.__file__}))
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
