from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
from auteur.beginner.server import BeginnerWorkspaceServer


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
CHAPTER_INDEX = int(sys.argv[3]) if len(sys.argv) > 3 else 1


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
    review_status, review = request(base, "GET", f"/api/beginner/chapters/{CHAPTER_INDEX}/review")
    outcome_status, outcome = request(base, "GET", f"/api/beginner/chapters/{CHAPTER_INDEX}/outcome")
finally:
    server.stop()
    thread.join(timeout=3)
    if thread.is_alive():
        raise RuntimeError("installed Beginner server did not stop")

result = {
    "installed_import": str(installed_path),
    "review": {
        "http_status": review_status,
        "chapter_index": review.get("chapter_index"),
        "source_draft": review.get("source_draft"),
        "production_status": review.get("production_status"),
        "accepted": review.get("accepted"),
        "review_available": review.get("review_available"),
        "review_error": review.get("review_error"),
        "blocking_findings": review.get("blocking_findings"),
        "warnings": review.get("warnings"),
        "plan_alignment": review.get("plan_alignment"),
        "creative_discoveries": review.get("creative_discoveries"),
        "revision_options": review.get("revision_options"),
        "reconciliation_available": review.get("reconciliation_available"),
    },
    "outcome": {"http_status": outcome_status, "projection": outcome},
}
output_path = EVIDENCE / "commands" / f"14-installed-chapter-{CHAPTER_INDEX}-review-before-acceptance.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
