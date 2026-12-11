from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import load_host_agent_request


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
COMMAND_ID = "c4-chapter2-draft-after-accepted-plan"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def request(base: str, method: str, path: str, payload: object | None = None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(base + path, data=body, headers=headers, method=method), timeout=45) as response:
            raw = response.read()
            return response.status, json.loads(raw.decode("utf-8"))
    except HTTPError as error:
        raw = error.read()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            payload = raw.decode("utf-8", errors="replace")
        return error.code, payload


installed_path = Path(auteur.__file__).resolve()
if "site-packages" not in str(installed_path).lower():
    raise RuntimeError(f"expected installed Auteur, got {installed_path}")

server = BeginnerWorkspaceServer(PROJECT, port=0)
thread = server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    plan_status, planning = request(base, "GET", "/api/beginner/chapters/2/plan")
    prepare_status, prepared = request(
        base,
        "POST",
        "/api/beginner/chapters/2/generation/prepare",
        {"command_id": COMMAND_ID},
    )
finally:
    server.stop()
    thread.join(timeout=3)
    if thread.is_alive():
        raise RuntimeError("installed Beginner server did not stop")

if plan_status != 200 or not planning.get("planning", {}).get("outline_ready"):
    raise RuntimeError(f"no current accepted Chapter 2 plan: {planning!r}")
if prepare_status != 202:
    raise RuntimeError(f"Chapter 2 draft request did not prepare: {prepared!r}")

request_path = PROJECT / prepared["request_path"]
host_request = load_host_agent_request(request_path)
generation_receipt = json.loads(
    request_path.with_name(f"{COMMAND_ID}.receipt.json").read_text(encoding="utf-8")
)
source_expression = (PROJECT / "chapters" / "01" / "final.md").read_text(encoding="utf-8")
user_text = host_request.user
if "## OUTLINE" not in user_text or "Lysa receives an independent reading" not in user_text:
    raise RuntimeError("Chapter 2 request does not carry its accepted outline")
if source_expression[:120] not in user_text:
    raise RuntimeError("Chapter 2 request does not include accepted Chapter 1 Expression")

result = {
    "installed_import": str(installed_path),
    "accepted_plan": {
        "outline_path": "chapters/02/outline.yaml",
        "outline_sha256": digest((PROJECT / "chapters" / "02" / "outline.yaml").read_bytes()),
        "source_fingerprint": planning["planning"]["outline"].get("source_provenance", {}).get("source_fingerprint"),
    },
    "request": {
        "http_status": prepare_status,
        "request_role": host_request.role,
        "request_id": host_request.request_id,
        "request_sha256": host_request.request_sha256,
        "source_fingerprint": generation_receipt["source_fingerprint"],
        "request_path": prepared["request_path"],
        "contains_accepted_chapter2_outline": True,
        "contains_accepted_chapter1_expression": True,
        "accepted_chapter1_expression_sha256": digest(source_expression.encode("utf-8")),
    },
}
output_path = EVIDENCE / "commands" / "19-installed-chapter2-draft-request-prepared.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
