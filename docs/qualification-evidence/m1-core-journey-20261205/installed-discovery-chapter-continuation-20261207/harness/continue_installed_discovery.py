from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

import auteur
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import load_host_agent_request


ROOT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
COMMANDS = EVIDENCE / "commands"
COMMANDS.mkdir(parents=True, exist_ok=True)
WORKSPACE_ID = "workspace-installed-structure"


def save(name: str, payload: object) -> None:
    (COMMANDS / f"{name}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def request(base: str, method: str, path: str, payload: object | None = None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(base + path, data=body, headers=headers, method=method)
    with urlopen(req, timeout=30) as response:
        raw = response.read()
        content_type = response.headers.get("Content-Type", "")
        text = raw.decode("utf-8")
        try:
            result = json.loads(text) if "json" in content_type else text
        except json.JSONDecodeError:
            result = text
        return response.status, content_type, result, raw


def cli(name: str, *args: str) -> dict[str, object]:
    result = subprocess.run(
        [sys.executable, "-m", "auteur.cli", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=90,
    )
    payload = {
        "argv": [sys.executable, "-m", "auteur.cli", *args],
        "cwd": str(ROOT),
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
    save(name, payload)
    if result.returncode != 0:
        raise RuntimeError(f"installed CLI {name} failed: {result.stderr or result.stdout}")
    return payload


def prepare() -> None:
    installed_path = Path(auteur.__file__).resolve()
    if "site-packages" not in str(installed_path).lower():
        raise RuntimeError(f"expected an installed package import, got {installed_path}")

    server = BeginnerWorkspaceServer(ROOT, port=0)
    thread = server.start_in_thread()
    base = f"http://127.0.0.1:{server.port}"
    try:
        status, _, health, _ = request(base, "GET", "/api/beginner/health")
        save("00-health", {"status": status, "body": health})
        assert status == 200 and health["status"] == "ok"

        browser_assets = {}
        for route in ("/", "/beginner.html", "/app.js"):
            status, content_type, body, raw = request(base, "GET", route)
            browser_assets[route] = {
                "status": status,
                "content_type": content_type,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "title_marker": "<title>Auteur</title>" in body if isinstance(body, str) else False,
            }
            assert status == 200
        save("01-browser-assets", browser_assets)

        status, _, projection, _ = request(
            base, "GET", f"/api/beginner/workspaces/{WORKSPACE_ID}"
        )
        save("02-workspace-recovery", {"status": status, "projection": projection})
        assert status == 200
        assert projection["session_version"] >= 20
        assert {"story_direction", "story_identity", "whole_story_structure"}.issubset(
            {item["milestone_id"] for item in projection["canonical_refs"]}
        )
        assert projection["continuation"]["draft_handoff"]["status"] == "ready"

        cli("03-status-before-blueprint", "status", "--project", ".", "--json")
        cli("04-workflow-before-blueprint", "workflow", "next", ".", "--json")
        identity_before = hashlib.sha256((ROOT / "story_identity.yaml").read_bytes()).hexdigest()
        cli(
            "05-blueprint-seed",
            "blueprint",
            "seed",
            "story_identity.yaml",
            "--output",
            "blueprint.yaml",
        )
        cli("06-structure-diagnosis", "structure", "diagnose", "blueprint.yaml")
        identity_after = hashlib.sha256((ROOT / "story_identity.yaml").read_bytes()).hexdigest()
        assert identity_before == identity_after

        prepare_payload = {
            "expected_session_version": projection["session_version"],
            "command_id": "installed-discovery-chapter-01",
        }
        status, _, prepared, _ = request(
            base,
            "POST",
            f"/api/beginner/workspaces/{WORKSPACE_ID}/chapter-generation/prepare",
            prepare_payload,
        )
        save("07-chapter-generation-prepare", {
            "request": prepare_payload,
            "status": status,
            "response": prepared,
        })
        assert status == 202
        request_path = ROOT / prepared["request_path"]
        host_request = load_host_agent_request(request_path)
        save("08-host-agent-request-summary", {
            "request_path": prepared["request_path"],
            "request_sha256": host_request.request_sha256,
            "request_id": host_request.request_id,
            "candidate_id": host_request.candidate_id,
            "role": host_request.role,
            "user_prompt": host_request.user,
            "output_contract": host_request.output_contract,
        })
        state = {
            "python": sys.version,
            "auteur_import_path": str(installed_path),
            "workspace_id": WORKSPACE_ID,
            "session_version": projection["session_version"],
            "accepted_milestones": [item["milestone_id"] for item in projection["canonical_refs"]],
            "identity_sha256": identity_after,
            "blueprint_sha256": hashlib.sha256((ROOT / "blueprint.yaml").read_bytes()).hexdigest(),
            "prepared_request_path": prepared["request_path"],
            "prepared_request_sha256": host_request.request_sha256,
            "next": "review the exact request and complete the existing Chapter owner with a source-bound response",
        }
        (EVIDENCE / "prepared-state.json").write_text(
            json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    finally:
        server.stop()
        thread.join(timeout=3)
        assert not thread.is_alive()


if __name__ == "__main__":
    prepare()
