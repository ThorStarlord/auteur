"""Read Book 11 through the Working Book owner in a fresh Python process."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    repo = Path.cwd().resolve()
    source = repo / "src"
    sys.path.insert(0, str(source))

    import auteur
    from auteur.beginner.studio_store import CanvasStore
    from auteur.series.working_book_architecture import book_resume

    imported = Path(auteur.__file__).resolve()
    if not imported.is_relative_to(source.resolve()):
        raise SystemExit(f"source identity mismatch: imported {imported}, expected under {source}")

    project = args.project.resolve()
    result = book_resume(CanvasStore(project, "rooms-in-common-series"), 11)
    record = {
        "source_identity": str(imported),
        "repository_head": __import__("subprocess").check_output(
            ["git", "rev-parse", "HEAD"], cwd=repo, text=True
        ).strip(),
        "process": "fresh Python invocation",
        "owner": "auteur.series.working_book_architecture.book_resume",
        "book_number": 11,
        "result": result,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "source_identity": str(imported),
        "status": result.get("status"),
        "authority": result.get("authority"),
        "freshness": result.get("freshness_details"),
        "request_sha256": result.get("request_sha256"),
        "content_sha256": (result.get("book") or {}).get("content_sha256"),
        "result_record": str(args.output),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
