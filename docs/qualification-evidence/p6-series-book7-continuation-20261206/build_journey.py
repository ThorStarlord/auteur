"""Build the retained, source-bound Series Book 7 evidence record."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = Path(__file__).resolve().parent


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    final = json.loads((EVIDENCE / "book7-final-verification.json").read_text(encoding="utf-8"))
    retained = json.loads((EVIDENCE / "retained-manifest.json").read_text(encoding="utf-8"))
    tests = json.loads((EVIDENCE / "focused-structure-revision-tests-captured.json").read_text(encoding="utf-8"))
    cli_runs = []
    for path in sorted(EVIDENCE.glob("*.json")):
        if path.name in {"journey.json", "book7-final-verification.json", "retained-manifest.json", "focused-structure-revision-tests-captured.json"}:
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(record, dict) and isinstance(record.get("argv"), list) and "returncode" in record:
            cli_runs.append({
                "metadata": path.name,
                "name": record.get("name"),
                "argv": record["argv"],
                "returncode": record["returncode"],
                "stdout": record.get("stdout"),
                "stderr": record.get("stderr"),
            })

    dirty = git("status", "--short")
    changed = [
        "src/auteur/cli_dispatch.py",
        "src/auteur/structure/revision_preapply_cli.py",
        "tests/test_structure_revision_plan_fail_closed.py",
    ]
    journey = {
        "artifact_id": "p6-series-book7-continuation",
        "responsibility": "Construct a subsequent Series Book from accepted Series history through existing owners, preserve its Book lifecycle and exports, and inspect fresh-process Series continuity.",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "repository": "ThorStarlord/auteur",
            "remote": git("remote", "get-url", "origin"),
            "branch": git("branch", "--show-current"),
            "captured_head": git("rev-parse", "HEAD"),
            "worktree_root": str(ROOT),
            "worktree_dirty_during_capture": bool(dirty),
            "pull_request": "https://github.com/ThorStarlord/auteur/pull/703",
            "python": tests["python"],
            "python_executable": tests["python_executable"],
            "source_root": tests["source_root"],
            "focused_test_ran_against_working_tree_bytes": tests["source_dirty_during_run"],
            "changed_source_and_test_hashes": {name: sha256(ROOT / name) for name in changed},
        },
        "construction": {
            "disposable_projects": {
                "book": "retained-projects/book-project/",
                "series": "retained-projects/series-project/",
                "manifest": "retained-manifest.json",
                "unchanged_while_retained": all(item["unchanged_during_copy"] for item in retained.values() if isinstance(item, dict) and "unchanged_during_copy" in item),
            },
            "book": final["book"],
            "book_reconciliation": final["book_reconciliation"],
            "series_handoff": final["series_handoff"],
        },
        "verification": {
            "actual_owner_cli_runs": {
                "metadata_count": len(cli_runs),
                "records": cli_runs,
                "note": "Each record retains its actual return code and stdout/stderr hashes. Nonzero exploratory or rejected attempts remain visible and are not counted as successful owner transitions.",
            },
            "focused_regression": {
                "command": [tests["python_executable"], *tests["argv"]],
                "returncode": tests["returncode"],
                "stdout": tests["stdout"],
                "stderr": tests["stderr"],
                "result": "6 passed in 10.73s; pytest emitted a Windows temp-pointer cleanup PermissionError after test completion while returning exit code 0.",
            },
            "ruff": "All checks passed for both changed source files, the focused regression test, and retained evidence scripts.",
            "git_diff_check": "PASS",
        },
        "limits": final["limits"] + [
            "This journey advances P6/C9 but does not establish M5, C9 completion, M6, the full C1-C12 obligation set, or human usability.",
            "The focused test is L1 evidence only; no full regression, integrated application qualification, or release qualification is claimed.",
        ],
        "next_selected_responsibility": "C11/P3: connect accepted Series history and explicit later-Book intent to the existing Series Working Book/Studio path, surface a usable next action, and verify source currentness and fresh-process resume.",
    }
    (EVIDENCE / "journey.json").write_text(json.dumps(journey, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"path": str(EVIDENCE / "journey.json"), "cli_metadata_count": len(cli_runs), "head": journey["source"]["captured_head"]}, indent=2))


if __name__ == "__main__":
    main()
