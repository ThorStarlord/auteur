from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import yaml

ROOT = Path.cwd()
EVIDENCE = ROOT / "docs/qualification-evidence/p6-book11-series-continuation-20261209"
COMMANDS = EVIDENCE / "commands"
TARGET = EVIDENCE / "series-project"
BASE_SERIES = ROOT / "docs/qualification-evidence/p6-book9-review-20261208/book9-series-integration-20261208/series-project"
BOOK10_EVIDENCE = ROOT / "docs/qualification-evidence/p6-book10-continuation-20261209"
BOOK10_PROJECT = BOOK10_EVIDENCE / "project-book10"
BOOK10_SERIES = BOOK10_EVIDENCE / "series-project"

if not TARGET.exists():
    shutil.copytree(BASE_SERIES, TARGET)
base_manifest = COMMANDS / "book11-series-base-copy-manifest.json"
if not base_manifest.exists():
    entries = []
    for path in sorted(item for item in TARGET.rglob("*") if item.is_file()):
        payload = path.read_bytes()
        entries.append({"path": path.relative_to(TARGET).as_posix(), "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()})
    base_manifest.write_text(
        json.dumps({"source": str(BASE_SERIES), "destination": str(TARGET), "files": len(entries), "bytes": sum(int(item["bytes"]) for item in entries), "entries": entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

env = dict(os.environ)
env["PYTHONPATH"] = str(ROOT / "src")

def run_cli(name: str, args: list[str]) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "auteur.cli", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    (COMMANDS / f"{name}.stdout.txt").write_text(result.stdout, encoding="utf-8")
    (COMMANDS / f"{name}.stderr.txt").write_text(result.stderr, encoding="utf-8")
    if result.returncode != 0:
        raise SystemExit(f"{name} failed with exit {result.returncode}: {result.stderr}\n{result.stdout}")
    return result.stdout

accepted_direction_path = BOOK10_SERIES / ".auteur/series/vertical-slice/accepted/book-10-direction.yaml"
accepted_direction = yaml.safe_load(accepted_direction_path.read_text(encoding="utf-8"))
proposal_id = accepted_direction["proposal_id"]
proposal_source = BOOK10_SERIES / ".auteur/series/vertical-slice/proposals/book-direction/book-10" / f"{proposal_id}.yaml"
proposal_target = TARGET / ".auteur/series/vertical-slice/proposals/book-direction/book-10" / f"{proposal_id}.yaml"
proposal_target.parent.mkdir(parents=True, exist_ok=True)
if not proposal_target.exists():
    shutil.copy2(proposal_source, proposal_target)
(COMMANDS / "book10-direction-source.json").write_text(
    json.dumps({"accepted_direction_source": str(accepted_direction_path), "proposal_source": str(proposal_source), "proposal_id": proposal_id, "accepted_direction_sha256": hashlib.sha256(accepted_direction_path.read_bytes()).hexdigest(), "proposal_sha256": hashlib.sha256(proposal_source.read_bytes()).hexdigest()}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
accepted_book_direction_path = TARGET / ".auteur/series/vertical-slice/accepted/book-10-direction.yaml"
if not accepted_book_direction_path.exists():
    accept_direction_output = run_cli(
        "book10-direction-accept",
        ["series", "journey", "accept-book", str(TARGET), proposal_id],
    )
else:
    accept_direction_output = "Existing accepted Book 10 direction retained in this disposable reconstruction."

identity_candidate = BOOK10_SERIES / "book10-identity-candidate.yaml"
import_output = run_cli(
    "book10-source-import",
    [
        "series", "import-book-expression-source", "--book", "10",
        "--book-project", str(BOOK10_PROJECT),
        "--identity-candidate", str(identity_candidate),
        str(TARGET),
    ],
)
receipt_match = re.search(r"Receipt ID: ([A-Za-z0-9._-]+)", import_output)
if receipt_match is None:
    raise SystemExit("Book 10 source import did not return its owner receipt ID")
receipt_id = receipt_match.group(1)

outcome_path = BOOK10_EVIDENCE / "commands/book10-series-outcome-final.json"
outcome_record = json.loads(outcome_path.read_text(encoding="utf-8"))
candidate = json.loads(json.dumps(outcome_record["corrected_candidate"]))
source_ref = candidate["source_book_expression"]
original_receipt_id = source_ref.get("source_receipt_id")
source_ref["source_receipt_id"] = receipt_id
candidate_input = COMMANDS / "book10-outcome-candidate-replay.json"
candidate_input.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(COMMANDS / "book10-outcome-replay-provenance.json").write_text(
    json.dumps({"source_record": str(outcome_path), "candidate_id": candidate["candidate_id"], "source_receipt_id_before": original_receipt_id, "source_receipt_id_used": receipt_id, "source_receipt_id_changed": original_receipt_id != receipt_id, "transition_count": len(candidate["transitions"])}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
propose_outcome_output = run_cli(
    "book10-outcome-propose",
    ["series", "journey", "propose-outcome", str(TARGET), "--input", str(candidate_input)],
)
if candidate["candidate_id"] not in propose_outcome_output:
    raise SystemExit("Book 10 outcome owner did not persist the supplied candidate ID")
accept_outcome_output = run_cli(
    "book10-outcome-accept",
    ["series", "journey", "accept-outcome", str(TARGET), candidate["candidate_id"]],
)
facts_output = run_cli(
    "book11-accepted-facts-before-intent",
    ["series", "journey", "accepted-facts", str(TARGET), "--book", "11", "--detail"],
)
(COMMANDS / "book11-accepted-facts-before-intent.txt").write_text(facts_output, encoding="utf-8")

summary = {
    "base_series_source": str(BASE_SERIES),
    "series_project": str(TARGET),
    "source_copy": json.loads(base_manifest.read_text(encoding="utf-8")),
    "book10_direction_proposal_id": proposal_id,
    "book10_direction_acceptance_output": accept_direction_output.strip(),
    "book10_source_import_receipt_id": receipt_id,
    "book10_outcome_candidate_id": candidate["candidate_id"],
    "book10_outcome_transition_count": len(candidate["transitions"]),
    "book10_outcome_acceptance_output": accept_outcome_output.strip(),
    "book11_accepted_facts_ready": bool(facts_output.strip()),
}
(COMMANDS / "book11-series-rebuild-summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps({key: value for key, value in summary.items() if key != "source_copy"}, ensure_ascii=False, indent=2))