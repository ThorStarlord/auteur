from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import auteur
from auteur.host_agent import load_host_agent_request
from auteur.status import gather_status
from auteur.workflow.engine import WorkflowEngine, _normalize_windows_paths


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
WHEEL = Path(sys.argv[3]).resolve()
SOURCE_HEAD = sys.argv[4]
OUTPUT = EVIDENCE / "commands" / "12-installed-workflow-projection.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(payload: object) -> None:
    OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


installed_path = Path(auteur.__file__).resolve()
if "site-packages" not in str(installed_path).lower():
    raise RuntimeError(f"expected installed package import, got {installed_path}")

identity_path = PROJECT / "story_identity.yaml"
blueprint_path = PROJECT / "blueprint.yaml"
status = gather_status(PROJECT)
workspace = status.get("beginner_workspace")
if not isinstance(workspace, dict) or workspace.get("status") != "chapter_draft_ready":
    raise RuntimeError(f"installed status did not expose a ready workspace: {workspace!r}")

workflow = WorkflowEngine(PROJECT).analyze().to_dict()
action = next(
    (
        item
        for item in workflow["actions"]
        if item["label"] == "Prepare Chapter 1 from accepted Beginner plans"
    ),
    None,
)
command = workspace.get("suggested_command")
if not isinstance(command, str) or status.get("suggested_command") != command:
    raise RuntimeError("status did not select its source-bound Beginner handoff")
if not isinstance(action, dict) or action.get("command") != command:
    raise RuntimeError("workflow did not expose the same source-bound handoff")

command_parts = shlex.split(_normalize_windows_paths(command))
if command_parts[:3] != ["python", "-m", "auteur.beginner.chapter_generation"]:
    raise RuntimeError(f"unexpected Chapter owner command: {command_parts!r}")

session_path = (
    PROJECT
    / ".auteur"
    / "beginner"
    / "workspaces"
    / workspace["workspace_id"]
    / "session.json"
)
before = {
    "identity_sha256": sha256(identity_path),
    "blueprint_sha256": sha256(blueprint_path),
    "session_sha256": sha256(session_path),
}

env = os.environ.copy()
env["PYTHONIOENCODING"] = "utf-8"
execution = subprocess.run(
    [sys.executable, *command_parts[1:]],
    cwd=PROJECT,
    env=env,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    check=False,
    timeout=90,
)
if execution.returncode != 0:
    raise RuntimeError(f"recommended Chapter owner command failed: {execution.stderr or execution.stdout}")
prepared = json.loads(execution.stdout)
request_path = Path(prepared["request_path"])
if not request_path.is_absolute():
    request_path = PROJECT / request_path
request = load_host_agent_request(request_path)
after = {
    "identity_sha256": sha256(identity_path),
    "blueprint_sha256": sha256(blueprint_path),
    "session_sha256": sha256(session_path),
}
if before != after:
    raise RuntimeError(f"Chapter request preparation changed accepted source state: {before!r} -> {after!r}")

payload = {
    "source_head": SOURCE_HEAD,
    "wheel": str(WHEEL),
    "wheel_sha256": sha256(WHEEL),
    "python": sys.version,
    "auteur_import_path": str(installed_path),
    "project": str(PROJECT),
    "workspace_id": workspace["workspace_id"],
    "session_version": workspace["session_version"],
    "status": {
        "beginner_workspace": workspace,
        "suggested_command": status["suggested_command"],
    },
    "workflow": {
        "current_stage": workflow["current_stage"],
        "action": action,
    },
    "executed_argv": [sys.executable, *command_parts[1:]],
    "execution_returncode": execution.returncode,
    "execution_stdout": execution.stdout,
    "request_path": str(request_path),
    "request_sha256": sha256(request_path),
    "request_role": request.role,
    "canonical_state_before": before,
    "canonical_state_after": after,
    "final_chapter_expression_exists": (PROJECT / "chapters" / "01" / "final.md").exists(),
}
save(payload)
print(json.dumps(payload, indent=2, ensure_ascii=False))
