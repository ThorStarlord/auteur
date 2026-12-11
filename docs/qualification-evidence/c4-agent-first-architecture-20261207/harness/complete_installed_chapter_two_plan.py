from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import auteur
from auteur.beginner.chapter_planning import complete_chapter_plan
from auteur.host_agent import build_host_agent_response, load_host_agent_request


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
COMMAND_ID = "c4-chapter2-after-accepted-chapter1"
PLAN_PATH = EVIDENCE / "agent-output" / "chapter-02-plan.yaml"
REQUEST_PATH = (
    PROJECT
    / ".auteur"
    / "beginner"
    / "chapter_planning"
    / "chapter-02"
    / f"{COMMAND_ID}.request.json"
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


installed_path = Path(auteur.__file__).resolve()
if "site-packages" not in str(installed_path).lower():
    raise RuntimeError(f"expected installed Auteur, got {installed_path}")

request = load_host_agent_request(REQUEST_PATH)
response = build_host_agent_response(request, PLAN_PATH.read_text(encoding="utf-8"))
completed = complete_chapter_plan(
    PROJECT,
    2,
    command_id=COMMAND_ID,
    response_payload=response.model_dump(),
)
if completed.status != "proposed" or completed.candidate_path is None:
    raise RuntimeError(f"expected a reviewable proposal, got {completed!r}")

receipt_path = REQUEST_PATH.with_name(f"{COMMAND_ID}.receipt.json")
receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
candidate_path = completed.candidate_path.resolve()
result = {
    "installed_import": str(installed_path),
    "request": {
        "role": request.role,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "source_fingerprint": receipt["source_fingerprint"],
    },
    "response": {
        "response_sha256": receipt["response_sha256"],
        "agent_envelope_sha256": digest(
            REQUEST_PATH.with_name(f"{COMMAND_ID}.response.json").read_bytes()
        ),
    },
    "proposal": {
        "status": completed.status,
        "candidate_id": completed.candidate_id,
        "candidate_path": candidate_path.relative_to(PROJECT).as_posix(),
        "candidate_sha256": receipt["candidate_sha256"],
        "chapter_summary": completed.chapter_summary,
        "canonical_outline_created": (PROJECT / "chapters" / "02" / "outline.yaml").exists(),
        "accepted": False,
    },
}
output_path = EVIDENCE / "commands" / "17-installed-chapter2-plan-proposed.json"
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
