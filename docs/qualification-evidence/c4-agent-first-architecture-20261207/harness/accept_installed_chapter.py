from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
from auteur.beginner.server import BeginnerWorkspaceServer


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
COMMAND_ID = "simulated-author-keep-reconcile-chapter1"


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

draft_path = PROJECT / "chapters" / "01" / "draft_v1.md"
if not draft_path.is_file():
    raise FileNotFoundError("the reviewed Working Chapter candidate is missing")
draft_hash = digest(draft_path.read_bytes())
identity_hash_before = digest((PROJECT / "story_identity.yaml").read_bytes())
blueprint_hash_before = digest((PROJECT / "blueprint.yaml").read_bytes())
session_path = PROJECT / ".auteur" / "beginner" / "workspaces" / "workspace-installed-structure" / "session.json"
session_hash_before = digest(session_path.read_bytes())

server = BeginnerWorkspaceServer(PROJECT, port=0)
thread = server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    review_status, review = request(base, "GET", "/api/beginner/chapters/1/review")
    if review_status != 200 or review.get("accepted") is not False:
        raise RuntimeError(f"Chapter review projection was not a current Working candidate: {review!r}")
    if review.get("source_draft") != "draft_v1.md":
        raise RuntimeError("the author-facing review did not point to the latest draft")
    accept_status, acceptance = request(
        base,
        "POST",
        "/api/beginner/chapters/1/reconcile-new-elements",
        {"command_id": COMMAND_ID, "decision": "keep_and_reconcile"},
    )
    if accept_status != 200 or acceptance.get("accepted") is not True:
        raise RuntimeError(f"the Chapter owner did not accept the author decision: {acceptance!r}")
    outcome_status, outcome = request(base, "GET", "/api/beginner/chapters/1/outcome")
    review_after_status, review_after = request(base, "GET", "/api/beginner/chapters/1/review")
finally:
    server.stop()
    thread.join(timeout=3)
    if thread.is_alive():
        raise RuntimeError("installed Beginner server did not stop")

final_path = PROJECT / "chapters" / "01" / "final.md"
identity_hash_after = digest((PROJECT / "story_identity.yaml").read_bytes())
blueprint_hash_after = digest((PROJECT / "blueprint.yaml").read_bytes())
session_hash_after = digest(session_path.read_bytes())
if not final_path.is_file() or digest(final_path.read_bytes()) != draft_hash:
    raise RuntimeError("accepted final.md does not match the reviewed Chapter candidate")
if (identity_hash_before, blueprint_hash_before, session_hash_before) != (
    identity_hash_after,
    blueprint_hash_after,
    session_hash_after,
):
    raise RuntimeError("Chapter acceptance changed upstream Identity, Blueprint, or session state")

result = {
    "installed_import": str(installed_path),
    "decision": "keep_and_reconcile",
    "review_before_acceptance": {
        "http_status": review_status,
        "accepted": review.get("accepted"),
        "review_available": review.get("review_available"),
        "review_error": review.get("review_error"),
        "plan_alignment": review.get("plan_alignment"),
        "creative_discoveries": review.get("creative_discoveries"),
    },
    "acceptance": {"http_status": accept_status, "result": acceptance},
    "accepted_outcome": {"http_status": outcome_status, "result": outcome},
    "review_after_acceptance": {
        "http_status": review_after_status,
        "accepted": review_after.get("accepted"),
        "production_status": review_after.get("production_status"),
    },
    "chapter": {
        "draft_path": draft_path.relative_to(PROJECT).as_posix(),
        "final_path": final_path.relative_to(PROJECT).as_posix(),
        "draft_and_final_sha256": draft_hash,
        "word_count": len(draft_path.read_text(encoding="utf-8").split()),
    },
    "unchanged_upstream": {
        "story_identity_sha256": identity_hash_after,
        "blueprint_sha256": blueprint_hash_after,
        "workspace_session_sha256": session_hash_after,
    },
}
output_path = EVIDENCE / "commands" / "15-installed-chapter-accepted-and-reconciled.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
