"""Bind this host-authored response to the actual Chapter owner request."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    evidence = Path(__file__).resolve().parent
    repository = evidence.parents[2]
    sys.path.insert(0, str(repository / "src"))

    import auteur
    from auteur.host_agent import build_host_agent_response, load_host_agent_request, write_host_agent_response

    project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
    prepared = json.loads((evidence / "book7-chapter-prepare.stdout.txt").read_text(encoding="utf-8"))
    request_path = Path(prepared["request_path"])
    request = load_host_agent_request(request_path)
    prose_path = evidence / "book7-chapter-response.md"
    prose = prose_path.read_text(encoding="utf-8")
    response = build_host_agent_response(request, prose)
    response_path = project / ".auteur" / "beginner" / "chapter_generation" / "chapter-01" / "book7-ch1.response.json"
    write_host_agent_response(response_path, response)
    result = {
        "source_module": auteur.__file__,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "candidate_id": request.candidate_id,
        "response_path": str(response_path),
        "response_sha256": sha256(response_path),
        "prose_path": str(prose_path),
        "prose_sha256": sha256(prose_path),
        "word_count": len(prose.split()),
        "backend": response.backend,
        "runtime": response.runtime,
        "model": response.model,
        "claim": "host-authored working response submitted through the existing Chapter owner; no model-provider call",
    }
    (evidence / "book7-chapter-response-envelope.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
