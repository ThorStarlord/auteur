"""Submit the Chapter owner's requested scene-boundary revision."""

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
    prepared_path = evidence / "book7-chapter-revision-prepare.stdout.txt"
    prepared = json.loads(prepared_path.read_text(encoding="utf-8"))
    request = load_host_agent_request(Path(prepared["request_path"]))
    prior = project / "chapters" / "01" / "draft_v1.md"
    prior_text = prior.read_text(encoding="utf-8")
    marker = "Time moved in the slow, uneven way of a day spent waiting."
    if prior_text.count(marker) != 1:
        raise ValueError("expected one unique boundary before the timed paper-wick scene")
    revised = prior_text.replace(marker, "* * *\n\n" + marker, 1)
    response_prose = evidence / "book7-chapter-response-v2.md"
    response_prose.write_text(revised, encoding="utf-8", newline="\n")
    response = build_host_agent_response(request, revised)
    response_path = Path(prepared["request_path"]).with_name("book7-ch1-scene-boundaries.response.json")
    write_host_agent_response(response_path, response)
    result = {
        "source_module": auteur.__file__,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "candidate_id": request.candidate_id,
        "prior_draft_sha256": sha256(prior),
        "prior_draft_equals_first_host_response": sha256(prior) == sha256(evidence / "book7-chapter-response.md"),
        "response_path": str(response_path),
        "response_sha256": sha256(response_path),
        "prose_path": str(response_prose),
        "prose_sha256": sha256(response_prose),
        "word_count": len(revised.split()),
        "change": "inserted one scene separator before the timed paper-wick test; all other draft bytes preserved",
        "backend": response.backend,
        "runtime": response.runtime,
        "model": response.model,
        "claim": "host-authored revision submitted through the existing Chapter owner; no model-provider call",
    }
    (evidence / "book7-chapter-revision-response.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
