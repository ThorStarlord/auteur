from __future__ import annotations

import json
import tempfile
import urllib.request
from pathlib import Path

from auteur.beginner.server import BeginnerWorkspaceServer

EVIDENCE = Path(__file__).parent
PROJECT = Path(tempfile.mkdtemp(prefix="auteur-c2-live-discovery-20261209-"))
WORKSPACE_ID = "workspace-c2-live-discovery"
PREMISE = (
    "I want a mystery about two former ferry partners and a wind chart that is no longer complete. "
    "I want curiosity and a hopeful turn, but I have not decided why the chart changed or what either "
    "person needs from it."
)


def save_json(name: str, value: object) -> None:
    (EVIDENCE / name).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def call(base: str, name: str, method: str, path: str, payload: dict | None = None) -> dict:
    request_bytes = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {} if payload is None else {"Content-Type": "application/json"}
    req = urllib.request.Request(base + path, data=request_bytes, headers=headers, method=method)
    save_json(name + "-request.json", {"method": method, "path": path, "payload": payload})
    with urllib.request.urlopen(req, timeout=20) as response:
        body = json.loads(response.read().decode("utf-8"))
        save_json(name + "-response.json", {"http_status": response.status, "body": body})
        return body


save_json("c2-project.json", {"project_root": str(PROJECT), "workspace_id": WORKSPACE_ID})
server = BeginnerWorkspaceServer(PROJECT, port=0)
server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    health = call(base, "c2-health", "GET", "/api/beginner/health")
    created = call(
        base,
        "c2-workspace-create",
        "POST",
        "/api/beginner/workspaces",
        {
            "command_id": "c2-create",
            "workspace_id": WORKSPACE_ID,
            "project_id": "project-c2-live-discovery",
            "premise": PREMISE,
            "guidance_genre": "mystery",
        },
    )
    version = created["session_version"]
    discovery = call(
        base,
        "c2-discovery-initial",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/continue-architecture",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": version,
            "command_id": "c2-initial-directions",
            "payload": {},
        },
    )
    save_json(
        "c2-initial-summary.json",
        {
            "health": health,
            "project_root": str(PROJECT),
            "premise": PREMISE,
            "guidance_genre": "mystery (author-supplied guidance; not accepted Identity)",
            "session_version": discovery["session_version"],
            "discovery": discovery.get("discovery"),
            "identity_candidate": discovery.get("identity_candidate"),
            "accepted_milestones": discovery.get("accepted_milestones"),
        },
    )
    print(json.dumps({
        "project_root": str(PROJECT),
        "session_version": discovery["session_version"],
        "discovery": discovery.get("discovery"),
        "identity_candidate": discovery.get("identity_candidate"),
        "accepted_milestones": discovery.get("accepted_milestones"),
    }, ensure_ascii=False, indent=2))
finally:
    server.stop()
