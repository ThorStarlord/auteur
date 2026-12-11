from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
import yaml
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import load_host_agent_request


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
COMMAND_ID = "c4-chapter2-after-accepted-chapter1"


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
    chapter_one_next_status, chapter_one_next = request(
        base, "GET", "/api/beginner/chapters/2/next"
    )
    chapter_two_status, chapter_two = request(
        base, "GET", "/api/beginner/chapters/2/plan"
    )
    prepare_status, prepared = request(
        base,
        "POST",
        "/api/beginner/chapters/2/plan/prepare",
        {"command_id": COMMAND_ID},
    )
finally:
    server.stop()
    thread.join(timeout=3)
    if thread.is_alive():
        raise RuntimeError("installed Beginner server did not stop")

if chapter_one_next_status != 200 or chapter_two_status != 200 or prepare_status != 202:
    raise RuntimeError(
        f"Chapter 2 planning did not prepare: next={chapter_one_next!r}, "
        f"plan={chapter_two!r}, prepared={prepared!r}"
    )

request_path = PROJECT / prepared["request_path"]
host_request = load_host_agent_request(request_path)
receipt_path = request_path.with_name(f"{COMMAND_ID}.receipt.json")
receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
author_context = chapter_two["plan"]["context"]["author_context"]
accepted_expressions = author_context.get("accepted_expression", [])
accepted_chapter_text = (PROJECT / "chapters" / "01" / "final.md").read_text(encoding="utf-8")
context_marker = "# CURRENT ACCEPTED AUTHOR CONTEXT\n"
if context_marker not in host_request.user:
    raise RuntimeError("Chapter 2 request did not include its accepted-author-context section")
yaml_start = host_request.user.index("schema: beginner_author_context_v1", host_request.user.index(context_marker))
request_context = yaml.safe_load(host_request.user[yaml_start:])
request_expressions = request_context.get("accepted_expression", [])
full_expression_reached = any(
    isinstance(item, dict) and item.get("text") == accepted_chapter_text
    for item in request_expressions
)
result = {
    "installed_import": str(installed_path),
    "previous_chapter": {
        "next_context_http_status": chapter_one_next_status,
        "accepted_chapters": chapter_one_next.get("prior_accepted_chapters"),
        "accepted_chapter_refs": chapter_one_next.get("prior_chapter_refs"),
    },
    "chapter_two_context": {
        "http_status": chapter_two_status,
        "draft_handoff_ready": chapter_two["plan"].get("draft_handoff_ready"),
        "accepted_expression_count": len(accepted_expressions),
        "accepted_expression_refs": [item.get("source_ref") for item in accepted_expressions],
        "full_accepted_expression_matches_source": any(
            isinstance(item.get("text"), str) and item["text"] == accepted_chapter_text
            for item in accepted_expressions
        ),
        "pending_updates": author_context.get("pending_updates", []),
    },
    "prepared_request": {
        "http_status": prepare_status,
        "role": host_request.role,
        "request_id": host_request.request_id,
        "request_sha256": host_request.request_sha256,
        "source_fingerprint": receipt["source_fingerprint"],
        "request_path": prepared["request_path"],
        "response_path": prepared["response_path"],
        "contains_full_accepted_chapter_text": full_expression_reached,
    },
}
output_path = EVIDENCE / "commands" / "16-installed-chapter2-request-prepared.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
