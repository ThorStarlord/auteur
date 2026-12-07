"""Submit the current Chapter owner's focused Ren-observation revision."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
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
    prepared_path = evidence / "book7-chapter-ren-revision-prepare.stdout.txt"
    prepared = json.loads(prepared_path.read_text(encoding="utf-8"))
    request = load_host_agent_request(Path(prepared["request_path"]))
    prior = project / "chapters" / "01" / "draft_v2.md"
    prior_text = prior.read_text(encoding="utf-8")
    old = (
        "Ren came back outside when he saw them by the board. He stood beside the garden gate and read the card once. "
        "He did not take it down or ask them to show him the measurements."
    )
    new = (
        "Ren came back outside when he saw them by the board. He stood beside the garden gate and read the card once, "
        "following the line about the damp paper wick and the fracture beneath the overflow.\n\n"
        "\"So the test showed where the refill went,\" he said. \"It separates that from the dates. It doesn't tell us "
        "who crossed the courtyard.\"\n\n"
        "\"No,\" Inez said. \"The seam explains the water we watched. The interval stays open.\"\n\n"
        "He did not take the card down or ask them to repeat a measurement."
    )
    if prior_text.count(old) != 1:
        raise ValueError("expected one unique Ren-at-the-board passage in the current Working draft")
    revised = prior_text.replace(old, new, 1)
    prose_path = evidence / "book7-chapter-response-v3.md"
    prose_path.write_text(revised, encoding="utf-8", newline="\n")
    response = build_host_agent_response(request, revised)
    response_path = Path(prepared["request_path"]).with_name("book7-ch1-ren-reading-test.response.json")
    write_host_agent_response(response_path, response)
    result = {
        "source_module": auteur.__file__,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "candidate_id": request.candidate_id,
        "prior_draft_sha256": sha256(prior),
        "prior_draft_equals_boundary_revision": sha256(prior) == sha256(evidence / "book7-chapter-response-v2.md"),
        "response_path": str(response_path),
        "response_sha256": sha256(response_path),
        "prose_path": str(prose_path),
        "prose_sha256": sha256(prose_path),
        "word_count": len(re.findall(r"\b[\w’'-]+\b", revised)),
        "change": "Ren reads the recorded wick and fracture result; no date is checked again and no future duty is added",
        "backend": response.backend,
        "runtime": response.runtime,
        "model": response.model,
        "claim": "host-authored revision submitted through the existing Chapter owner; no model-provider call",
    }
    (evidence / "book7-chapter-ren-revision-response.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
