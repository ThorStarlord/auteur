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
CANDIDATE_ID = "c4-chapter2-after-accepted-chapter1"
COMMAND_ID = "simulated-author-accept-c4-chapter2-plan"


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

candidate_path = (
    PROJECT
    / ".auteur"
    / "beginner"
    / "chapter_planning"
    / "chapter-02"
    / f"{CANDIDATE_ID}.candidate.yaml"
)
candidate_hash = digest(candidate_path.read_bytes())
canonical_path = PROJECT / "chapters" / "02" / "outline.yaml"
if canonical_path.exists():
    raise RuntimeError("Chapter 2 already has canonical outline before simulated acceptance")

server = BeginnerWorkspaceServer(PROJECT, port=0)
thread = server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    accept_status, accepted = request(
        base,
        "POST",
        "/api/beginner/chapters/2/plan/accept",
        {"candidate_id": CANDIDATE_ID, "command_id": COMMAND_ID},
    )
    projection_status, projection = request(
        base, "GET", "/api/beginner/chapters/2/plan"
    )
finally:
    server.stop()
    thread.join(timeout=3)
    if thread.is_alive():
        raise RuntimeError("installed Beginner server did not stop")

if accept_status != 200 or projection_status != 200:
    raise RuntimeError(f"Chapter plan acceptance failed: {accepted!r}; {projection!r}")
planning = projection.get("planning") or {}
if not planning.get("outline_ready") or not planning.get("outline_source_current"):
    raise RuntimeError(f"accepted Chapter 2 outline is not current: {planning!r}")
if not canonical_path.is_file() or digest(canonical_path.read_bytes()) != candidate_hash:
    raise RuntimeError("accepted Chapter 2 outline does not match the reviewed proposal")

result = {
    "installed_import": str(installed_path),
    "acceptance": {"http_status": accept_status, "result": accepted},
    "projection": {
        "http_status": projection_status,
        "outline_ready": planning.get("outline_ready"),
        "outline_source_current": planning.get("outline_source_current"),
        "outline_status": planning.get("outline_status"),
        "outline_freshness": planning.get("outline_freshness"),
        "accepted_prior_chapter_refs": planning.get("outline", {}).get("source_provenance", {}).get("accepted_chapter_refs"),
    },
    "outline": {
        "candidate_sha256": candidate_hash,
        "canonical_path": canonical_path.relative_to(PROJECT).as_posix(),
        "canonical_sha256": digest(canonical_path.read_bytes()),
        "accepted": True,
    },
}
output_path = EVIDENCE / "commands" / "18-installed-chapter2-plan-accepted.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
