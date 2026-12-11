from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import auteur
from auteur.beginner.chapter_generation import complete_chapter_generation
from auteur.host_agent import build_host_agent_response, load_host_agent_request


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
COMMAND_ID = "c4-simulated-author-chapter1"
REQUEST_PATH = (
    PROJECT
    / ".auteur"
    / "beginner"
    / "chapter_generation"
    / "chapter-01"
    / f"{COMMAND_ID}.request.json"
)
PROSE_PATH = EVIDENCE / "agent-output" / "chapter-01.md"
RESULT_PATH = EVIDENCE / "commands" / "13-installed-chapter-completed.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


installed_path = Path(auteur.__file__).resolve()
if "site-packages" not in str(installed_path).lower():
    raise RuntimeError(f"expected installed Auteur, got {installed_path}")

request = load_host_agent_request(REQUEST_PATH)
prose = PROSE_PATH.read_text(encoding="utf-8")
response = build_host_agent_response(request, prose)
completed = complete_chapter_generation(
    PROJECT,
    1,
    command_id=COMMAND_ID,
    response_payload=response.model_dump(),
)

draft_path = completed.draft_path.resolve()
payload = {
    "source": {
        "installed_import": str(installed_path),
        "request_sha256": request.request_sha256,
        "request_role": request.role,
        "response_envelope_sha256": digest(completed.response_path.read_bytes()),
    },
    "result": {
        "status": "working",
        "chapter_index": completed.chapter_index,
        "draft_version": completed.draft_version,
        "draft_path": draft_path.relative_to(PROJECT).as_posix(),
        "draft_sha256": digest(draft_path.read_bytes()),
        "word_count": len(prose.split()),
        "accepted": False,
        "final_md_created": (PROJECT / "chapters" / "01" / "final.md").exists(),
    },
}
RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
RESULT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(payload, indent=2, ensure_ascii=False))
