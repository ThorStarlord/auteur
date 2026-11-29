"""Compact, complete digest of one Working Book artifact (an answer or a record), for evaluators.

Usage: digest_answer.py <answer-or-record.json> <out.txt> [max_chars_per_text]
Accepts either a raw answer (top-level WorkingBookArchitecture JSON) or a Book record (with 'artifact').
Includes nested choice options, costs and transformation, which an earlier digest omitted.
"""
import json
import sys

SECTIONS = ["function", "inherited", "engines", "agents", "local_resolution", "series_consequences",
            "later_possibilities", "assumptions", "alternatives", "unresolved", "open_author_decisions"]


def walk_ids(obj, out):
    if isinstance(obj, dict):
        if isinstance(obj.get("id"), str) and "text" in obj:
            out.append(obj)
        for value in obj.values():
            walk_ids(value, out)
    elif isinstance(obj, list):
        for value in obj:
            walk_ids(value, out)


def main(path, out_path, limit):
    data = json.load(open(path, encoding="utf-8"))
    art = data.get("artifact", data)
    lines = [f"TITLE: {art.get('title')}", f"ELEMENTS: see sections below"]
    def fmt(e, section):
        refs = "; ".join(f"{r.get('kind')}:{r.get('id')}" for r in (e.get("refs") or []) if isinstance(r, dict))
        meta = " ".join(f"{k}={e[k]}" for k in ("attribution", "epistemic_status", "closure") if isinstance(e.get(k), (str, bool)))
        txt = (e.get("text") or "")[:limit]
        return f"  [{section}] {e.get('id')}: {txt} [{meta}]" + (f" REFS: {refs}" if refs else "")
    for section in SECTIONS:
        items = art.get(section) or []
        if not items:
            continue
        lines.append(f"## {section} ({len(items)})")
        for e in items:
            if isinstance(e, dict) and e.get("id"):
                lines.append(fmt(e, section))
    choice = art.get("choice")
    if isinstance(choice, dict):
        lines.append("## choice")
        lines.append(f"  choice {choice.get('id')}: {(choice.get('text') or '')[:limit]}")
        for opt in choice.get("options") or []:
            lines.append(f"  [option] {opt.get('id')}: {(opt.get('text') or '')[:limit]}")
        for cost in choice.get("costs_kept_visible") or []:
            lines.append(f"  [cost] {cost.get('id')}: {(cost.get('text') or '')[:limit]}")
        tr = choice.get("transformation")
        if isinstance(tr, dict):
            lines.append(f"  [transformation] {tr.get('id')}: {(tr.get('text') or '')[:limit]}")
    edges = art.get("typed_edges") or []
    if edges:
        lines.append(f"## typed_edges ({len(edges)})")
        for edge in edges:
            tgt = edge.get("target")
            tid = tgt.get("id") if isinstance(tgt, dict) else tgt
            lines.append(f"  {edge.get('source')} -[{edge.get('dependency')}]-> {tid}")
    open(out_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"wrote {out_path}: {len(lines)} lines")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 600)
