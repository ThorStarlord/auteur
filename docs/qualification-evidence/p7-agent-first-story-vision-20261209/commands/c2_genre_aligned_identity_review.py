from __future__ import annotations
import json
import urllib.request
from pathlib import Path
from auteur.beginner.server import BeginnerWorkspaceServer

HERE = Path(__file__).parent
project = Path(json.loads((HERE / "c2-genre-aligned-project.json").read_text(encoding="utf-8"))["project_root"])
workspace_id = "workspace-c2-genre-aligned-discovery"

def save(name: str, value: object) -> None:
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def call(base: str, name: str, method: str, path: str, payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(base + path, data=body, headers={} if payload is None else {"Content-Type": "application/json"}, method=method)
    save(name + "-request.json", {"method": method, "path": path, "payload": payload})
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read().decode("utf-8"))
        save(name + "-response.json", {"http_status": response.status, "body": result})
        return result

server = BeginnerWorkspaceServer(project, port=0)
server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    reopened = call(base, "c2-identity-review-fresh-reentry", "GET", f"/api/beginner/workspaces/{workspace_id}")
    reviewed = call(
        base,
        "c2-identity-review-open",
        "POST",
        f"/api/beginner/workspaces/{workspace_id}/commands/open-review",
        {
            "workspace_id": workspace_id,
            "expected_session_version": reopened["session_version"],
            "command_id": "c2-identity-review-open",
            "payload": {"stage": "story_identity"},
        },
    )
    result = {
        "primary_surface_before_review": reopened["primary_surface"],
        "identity_candidate": reopened["identity_candidate"],
        "review": reviewed["reviews"]["story_identity"],
        "mapping_preview_ready": reviewed["mapping_preview"]["ready_to_accept"],
        "available_actions_after_review": reviewed["available_actions"],
        "canonical_refs_after_review": [item["milestone_id"] for item in reviewed["canonical_refs"]],
        "accepted_identity": any(item["milestone_id"] == "story_identity" for item in reviewed["canonical_refs"]),
    }
    save("c2-identity-review-summary.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
finally:
    server.stop()