from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


EVIDENCE = Path(__file__).resolve().parents[1]
CANDIDATES = EVIDENCE / "book11-candidates"
SOURCE = CANDIDATES / "book11-story-identity-revision2.yaml"
AUTHOR_IDENTITY = CANDIDATES / "book11-story-identity-novella-author-input.yaml"
DIRECTION = EVIDENCE / "commands" / "book11-direction-novella-input.yaml"
DECISION = EVIDENCE / "commands" / "book11-novella-scope-decision.json"


def write_yaml(path: Path, value: object) -> None:
    path.write_text(
        yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
        newline="\n",
    )


identity = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
identity["story_type"]["medium"] = "novella"
identity["story_type"]["length_class"] = "novella"
commitments = ["fair_local_mystery", "permission_current_only", "resident_controlled_practice"]
write_yaml(AUTHOR_IDENTITY, identity)
write_yaml(
    DIRECTION,
    {"book_number": 11, "identity": identity, "series_commitment_ids": commitments},
)
DECISION.write_text(
    json.dumps(
        {
            "authority": "delegated simulated-author decision in a disposable Series project",
            "source_candidate": str(SOURCE.relative_to(EVIDENCE)),
            "source_candidate_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "revised_identity_input": str(AUTHOR_IDENTITY.relative_to(EVIDENCE)),
            "book_direction_input": str(DIRECTION.relative_to(EVIDENCE)),
            "selected_scope": "novella",
            "evidence": {
                "source": "book11-project/structure/diagnostics/structure_report.json",
                "observations": [
                    "The one-Chapter short story compresses both declared character arcs to 100% per Chapter.",
                    "The Mystery genre contract requires a medium emotional runway; diagnostics flag short-story setup as insufficient for that contract.",
                ],
            },
            "rationale": "A novella provides runway for the fair physical clue chain and one completed relationship change while keeping Book 11 compact.",
            "acceptance_boundary": "The revised Identity remains noncanonical until the existing Series Book Direction and Identity owners accept it.",
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)

print(json.dumps({"direction_input": str(DIRECTION), "selected_scope": "novella"}, indent=2))
