from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


EVIDENCE = Path(__file__).resolve().parents[1]
CANDIDATES = EVIDENCE / "book11-candidates"
SOURCE = CANDIDATES / "book11-story-identity.yaml"
AUTHOR_IDENTITY = CANDIDATES / "book11-story-identity-author-revision.yaml"
BOOK_DIRECTION = EVIDENCE / "commands" / "book11-direction-author-revision.yaml"
DECISION = EVIDENCE / "commands" / "book11-identity-author-review.json"


def write_yaml(path: Path, value: object) -> None:
    path.write_text(
        yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
        newline="\n",
    )


identity = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
source_sha256 = hashlib.sha256(SOURCE.read_bytes()).hexdigest()

identity["core_answer"] = (
    "The rooftop weather vane is undisturbed. A neighboring parapet redirects the prevailing breeze "
    "into a local eddy, so the vane and the sheltered courtyard ribbon report different air flows. "
    "Inez compares the vane as seen from the shared courtyard and adjoining public walkway; she never "
    "enters the roof, and no resident's identity, movement, or private reason is evidence."
)
identity["central_engine"] = {
    "want": (
        "Inez wants to understand why the shared building's rooftop weather vane and sheltered "
        "courtyard ribbon point differently, without treating the discrepancy as evidence about a resident."
    ),
    "resistance": (
        "The observations appear to disagree, while the parapet changes local airflow and the available "
        "comparison must stay within the courtyard and adjoining public walkway."
    ),
    "conflict": (
        "Inez compares the fixed courtyard ribbon with a temporary hand-held ribbon on the public walkway, "
        "using the visible vane as a reference without entering the roof. Nessa independently chooses to "
        "share one public observation. After the mystery, Inez invites Nessa once to compare hand-drawn "
        "weather maps over tea; Nessa accepts. Their exchange moves their earlier dinner and career interview "
        "toward a peer connection organized around shared curiosity, with no future meeting or career disclosure expected."
    ),
    "stakes": (
        "Calling the vane faulty or moved before comparing air flows risks needless work and an unsupported "
        "accusation. Treating Nessa's contribution as a duty, a career signal, or a continuing invitation would "
        "erase the independent choices their earlier conversations established."
    ),
    "change": (
        "Inez learns that one discrepancy can reflect different observation points rather than a person "
        "responsible. Nessa chooses what to share and remains undecided about her career. A single accepted "
        "tea invitation lets them meet as peers around a shared curiosity, without scheduling another meeting."
    ),
}
identity["hard_constraints"] = [
    "Resolve the vane discrepancy through fair, visible comparison from the shared courtyard and adjoining public walkway; do not reveal the answer through coincidence or confession.",
    "The explanation is a local airflow eddy caused by the neighboring parapet, not a resident moving or tampering with the vane.",
    "No one enters the roof or maintenance area. Observe the vane only from existing shared or public ground-level places.",
    "For this non-accusatory mystery, use a compact pool of physical explanations rather than adding a resident suspect; keep clue logic fair and proportionate.",
    "Do not use resident identities, schedules, private reasons, or private spaces as evidence; do not add recording equipment or a continuing observation duty.",
    "Nessa's career decision remains hers and is not the mystery, a clue, or a reason she must stay.",
    "Nessa freely chooses whether to share one observation; the single later tea invitation creates no standing arrangement, assignment, or pressure to disclose.",
    "Keep the Series commitments to fair local mysteries, current-only permission, and resident-controlled choices.",
    "Use an airflow and spatial-observation engine distinct from the prior water, washer, theatre-cue, count/rota, and entry-sensor mysteries.",
]
identity["not_this"] = [
    "A resident secretly moving the vane or manipulating weather records.",
    "A human culprit or resident-suspect pool; competing physical explanations carry the mystery instead.",
    "A repeat of the rain, washer, cue-version, rota/count, or entry-light mechanisms.",
    "Inferring Nessa's career choice or any other private intention from observation.",
    "A permanent weather-monitoring role or a recurring neighbor coordination duty.",
    "Roof entry, maintenance access, resident schedules, or private spaces as investigative evidence.",
]
identity["open_questions"] = [
    "What early, visible clue lets the reader notice that the courtyard ribbon and the public walkway measure different air flows?",
    "In what order does Inez fairly distinguish a vane fault, courtyard sheltering, and the parapet's local eddy?",
    "What observable pattern lets the reader infer the parapet's effect before Inez names it?",
    "How does Nessa's chosen contribution reflect a separate priority without explaining her private career decision?",
    "Which ending beat shows their peer connection without scheduling future contact?",
]

commitments = ["fair_local_mystery", "permission_current_only", "resident_controlled_practice"]
write_yaml(AUTHOR_IDENTITY, identity)
write_yaml(
    BOOK_DIRECTION,
    {
        "book_number": 11,
        "identity": identity,
        "series_commitment_ids": commitments,
    },
)
DECISION.write_text(
    json.dumps(
        {
            "authority": "delegated simulated-author decision in a disposable Series project",
            "source_candidate": str(SOURCE.relative_to(EVIDENCE)),
            "source_candidate_sha256": source_sha256,
            "author_revision_candidate": str(AUTHOR_IDENTITY.relative_to(EVIDENCE)),
            "book_direction_input": str(BOOK_DIRECTION.relative_to(EVIDENCE)),
            "choices": [
                {
                    "decision": "mystery suspect-pool fit",
                    "selection": "a compact pool of physical explanations; no resident suspect",
                    "rationale": "Preserves the accepted non-accusatory physical answer and the Series privacy commitment while retaining fair clue logic.",
                },
                {
                    "decision": "rooftop access",
                    "selection": "no roof or maintenance-area entry; compare observations from the shared courtyard and adjoining public walkway",
                    "rationale": "Uses the accepted two public observations without inventing a permission grant or relying on resident access records.",
                },
                {
                    "decision": "Nessa's participation and relationship change",
                    "selection": "Nessa chooses to share one observation; she accepts one tea invitation to compare hand-drawn maps as peers; no future meeting or career disclosure is planned",
                    "rationale": "Changes the significance of the earlier dinner and career interview through mutual curiosity while preserving her independent choices.",
                },
            ],
            "acceptance_boundary": "This file remains a noncanonical input until the existing Series Book Direction owner accepts it.",
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)

print(json.dumps({"book_direction_input": str(BOOK_DIRECTION), "choices": 3}, indent=2))
