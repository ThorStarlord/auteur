from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
EVIDENCE = ROOT / "docs/qualification-evidence/p6-book11-series-continuation-20261209"
COMMANDS = EVIDENCE / "commands"
PROJECT = EVIDENCE / "series-project"
INTENT = (
    "Develop Book 11 as a fair, bounded mystery in the shared building, with an external engine distinct from the past water, washer, theatre-cue, count/rota, and entry-sensor cases. "
    "I want Inez and Nessa to pursue independent choices, while Book 9's one dinner and Book 10's one bounded interview conversation make an optional later meeting feel different, without turning it into a standing plan, assignment, or pressure on Nessa's still-open career choice. "
    "Keep resident private reasons out of public evidence. Do not decide the new mystery's cause, suspect, or ending in this planning intent."
)
RELEVANCE_TOKENS = ["B10-04~EE97EE", "B10-02~C93EDE"]
intent_record = {
    "book_number": 11,
    "intent": INTENT,
    "relevance_selection_tokens": RELEVANCE_TOKENS,
    "authority": "delegated simulated-author planning intent in a disposable Series project",
    "scope": "planning only; no Book Direction, Identity, Structure, or prose accepted by this action",
}
(COMMANDS / "book11-planning-intent.json").write_text(json.dumps(intent_record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

env = dict(os.environ)
env["PYTHONPATH"] = str(ROOT / "src")

def run(name: str, args: list[str]) -> str:
    result = subprocess.run([sys.executable, "-m", "auteur.cli", *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (COMMANDS / f"{name}.stdout.txt").write_text(result.stdout, encoding="utf-8")
    (COMMANDS / f"{name}.stderr.txt").write_text(result.stderr, encoding="utf-8")
    if result.returncode:
        raise SystemExit(f"{name} exited {result.returncode}: {result.stderr}\n{result.stdout}")
    return result.stdout

intent_args = ["series", "journey", "plan-next-book", str(PROJECT), "--book", "11", "--intent", INTENT]
for token in RELEVANCE_TOKENS:
    intent_args.extend(["--relevance", token])
intent_output = run("book11-planning-intent-enter", intent_args)
map_output = run("book11-map-after-intent", ["series", "journey", "map", str(PROJECT), "--book", "11", "--repeated", "--detail"])
facts_output = run("book11-accepted-facts-current", ["series", "journey", "accepted-facts", str(PROJECT), "--book", "11", "--detail"])
summary = {
    "intent": intent_record,
    "intent_owner_output": intent_output.strip(),
    "map_bytes": len(map_output.encode("utf-8")),
    "map_excerpt": map_output.splitlines()[:80],
    "current_facts_bytes": len(facts_output.encode("utf-8")),
    "relevant_fact_lines": [line for line in facts_output.splitlines() if line.startswith("[B10-")],
}
(COMMANDS / "book11-map-and-intent-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: value for key, value in summary.items() if key != "map_excerpt"}, ensure_ascii=False, indent=2))
print("--- BOOK 11 MAP ---")
print("\n".join(summary["map_excerpt"]))