"""One-shot research staging only; does not generate or evaluate fiction."""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
from pathlib import Path
import random
import re
import subprocess
import sys

BASE = "9a591c9817a7560dee3bfe3bf2c72398303931b7"
PILOTS = ("05", "07")
REL = Path("docs/research/pack-creative-leverage-20261203")
COMMON_SYSTEM = (
    "Act as an expert fiction development partner. Respect the author's brief "
    "and protected constraints. Construct strong, concrete narrative alternatives "
    "at comparable depth; do not prescribe a fixed candidate count. Preserve the "
    "intended artistic pleasures and treat proposals as noncanonical."
)


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True)


def pinned(root: Path, filename: str) -> str:
    return git(root, "show", f"{BASE}:{(REL / filename).as_posix()}")


def extract(briefs: str, protocol: str, selections: str) -> tuple[str, str, dict]:
    common = re.search(r"(?ms)^For every brief,.*?(?=\n\n## 01 )", briefs)
    treatment = re.findall(r"(?ms)^```text\n(.*?)\n```$", protocol)
    if common is None or len(treatment) != 1:
        raise ValueError("missing or ambiguous common instruction/intervention")
    cases = {}
    for case in PILOTS:
        brief = re.search(rf"(?ms)^## {case} .*?(?=\n\n## )", briefs)
        row = re.findall(rf"(?m)^\| {case} \| ([^|]+) \|$", selections)
        if brief is None or len(row) != 1:
            raise ValueError(f"missing or ambiguous brief/pack selection: {case}")
        cases[case] = (brief.group(0), [s.strip() for s in row[0].split(",")])
    return common.group(0), treatment[0], cases


def packets(common: str, intervention: str, cases: dict, builder) -> list[dict]:
    rows = []
    for case, (brief, ids) in cases.items():
        context = builder(ids)
        if not isinstance(context, dict):
            raise ValueError("actual builder did not return selected context")
        selected = context["selected_packs"]
        knowledge = context["selected_pack_knowledge"]
        if [(p["pack_id"], p["version"]) for p in selected] != [(p, "0.1.0") for p in ids]:
            raise ValueError("pack selection/version mismatch")
        if [p["source"] for p in knowledge] != selected or not context.get("usage"):
            raise ValueError("missing source-qualified knowledge or usage guidance")
        pack_block = "\n\nAdvisory creative reference context:\n" + json.dumps(
            context, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        extra = "\n\n" + intervention
        user = common + "\n\n" + brief
        for condition, suffix in (("A", ""), ("B", pack_block),
                                  ("C", pack_block + extra), ("D", extra)):
            rows.append({"case": case, "condition": condition, "sources": selected if condition in "BC" else [],
                         "request": {"messages": [
                             {"role": "system", "content": COMMON_SYSTEM + suffix},
                             {"role": "user", "content": user},
                         ]}})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory outside checkout")
    parser.add_argument("--max-output-tokens", type=int, default=6000)
    args = parser.parse_args()
    if args.max_output_tokens < 1:
        parser.error("output allowance must be positive")
    root = Path(__file__).resolve().parents[3]
    out = args.out.resolve()
    if out == root or root in out.parents or out.exists():
        parser.error("output directory must be new and outside checkout")
    if git(root, "status", "--porcelain", "--untracked-files=all", "--", "src/auteur").strip():
        raise SystemExit("dirty Auteur source; use an isolated clean checkout")
    git(root, "diff", "--exit-code", BASE, "--", "src/auteur")
    common, intervention, cases = extract(
        pinned(root, "COMMON-BRIEFS.md"),
        pinned(root, "FOUR-CONDITION-COMPARISON.md"),
        pinned(root, "CANDIDATE-C.md"),
    )
    sys.path.insert(0, str(root / "src"))
    from auteur.story_design_packs.integration import build_story_design_context
    if not Path(inspect.getfile(build_story_design_context)).resolve().is_relative_to(root / "src"):
        raise SystemExit("context builder imported from outside checkout")
    rows = packets(common, intervention, cases, build_story_design_context)
    random.Random(676).shuffle(rows)
    # Write only after all actual source contexts have been prepared successfully.
    requests = out / "requests"
    requests.mkdir(parents=True, exist_ok=False)
    manifest = {"source_baseline": BASE, "checkout_head": git(root, "rev-parse", "HEAD").strip(),
                "experiment": "agent-native open yield; not native Auteur response contract",
                "requested_settings": {"max_output_tokens": args.max_output_tokens,
                                       "calls_per_request": 1, "tools": "none"}, "requests": []}
    for index, row in enumerate(rows, 1):
        name = f"request-{index:02d}.json"
        raw = (json.dumps(row["request"], ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (requests / name).write_bytes(raw)
        manifest["requests"].append({"file": name, "case": row["case"], "condition": row["condition"],
                                      "sources": row["sources"], "bytes": len(raw),
                                      "sha256": hashlib.sha256(raw).hexdigest()})
    (out / "operator-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Staged {len(rows)} requests. No generation or review performed: {out}")


if __name__ == "__main__":
    main()
