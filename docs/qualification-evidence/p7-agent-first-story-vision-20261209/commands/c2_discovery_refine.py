from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from auteur.beginner.server import BeginnerWorkspaceServer

EVIDENCE = Path(__file__).parent
project = json.loads((EVIDENCE / "c2-project.json").read_text(encoding="utf-8"))
PROJECT = Path(project["project_root"])
WORKSPACE_ID = project["workspace_id"]
REFINEMENT = (
    "After seeing the options, I want the wind chart and old ferry partnership to matter together. "
    "Keep the story focused on how they decide what to trust and share, not on identifying a culprit. "
    "Let the ending be hopeful without settling why the chart is incomplete or what each partner privately needs."
)


def save_json(name: str, value: object) -> None:
    (EVIDENCE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def call(base: str, name: str, method: str, path: str, payload: dict | None = None) -> dict:
    request_bytes = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {} if payload is None else {"Content-Type": "application/json"}
    req = urllib.request.Request(base + path, data=request_bytes, headers=headers, method=method)
    save_json(name + "-request.json", {"method": method, "path": path, "payload": payload})
    with urllib.request.urlopen(req, timeout=20) as response:
        body = json.loads(response.read().decode("utf-8"))
        save_json(name + "-response.json", {"http_status": response.status, "body": body})
        return body


server = BeginnerWorkspaceServer(PROJECT, port=0)
server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    recovered = call(base, "c2-before-refinement-reopen", "GET", f"/api/beginner/workspaces/{WORKSPACE_ID}")
    version = recovered["session_version"]
    refined = call(
        base,
        "c2-author-refinement",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/reanalyze-premise",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": version,
            "command_id": "c2-author-refinement",
            "payload": {"premise": REFINEMENT},
        },
    )
    superseded = refined.get("journey", {}).get("pending_discovery_supersedes")
    regenerated = call(
        base,
        "c2-discovery-regenerated",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/continue-architecture",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": refined["session_version"],
            "command_id": "c2-regenerated-directions",
            "payload": {},
        },
    )
    save_json(
        "c2-refinement-summary.json",
        {
            "refinement": REFINEMENT,
            "superseded_recommendation_id": superseded,
            "session_version": regenerated["session_version"],
            "discovery": regenerated.get("discovery"),
            "identity_candidate": regenerated.get("identity_candidate"),
            "accepted_milestones": regenerated.get("accepted_milestones"),
        },
    )
    print(json.dumps({
        "superseded_recommendation_id": superseded,
        "session_version": regenerated["session_version"],
        "discovery": regenerated.get("discovery"),
        "identity_candidate": regenerated.get("identity_candidate"),
        "accepted_milestones": regenerated.get("accepted_milestones"),
    }, ensure_ascii=False, indent=2))
finally:
    server.stop()
