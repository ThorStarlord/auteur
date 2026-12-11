from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path


workspace = Path.cwd().resolve()
evidence = Path(os.environ["AUTEUR_EVIDENCE"]).resolve()
book_source = Path(os.environ["AUTEUR_PROJECT"]).resolve()
series_source = Path(os.environ["AUTEUR_SERIES_PROJECT"]).resolve()
target_root = evidence / "retained-projects"
if target_root.exists():
    raise RuntimeError(f"Refusing to overwrite existing retained project snapshot: {target_root}")
if workspace not in target_root.parents:
    raise RuntimeError("Retained project target is outside the verified workspace")


def inventory(root: Path) -> dict:
    files = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        files.append({
            "path": relative,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    tree = hashlib.sha256()
    for item in files:
        tree.update(item["path"].encode("utf-8"))
        tree.update(b"\0")
        tree.update(item["sha256"].encode("ascii"))
        tree.update(b"\n")
    return {
        "file_count": len(files),
        "total_bytes": sum(item["bytes"] for item in files),
        "tree_sha256": tree.hexdigest(),
        "files": files,
    }


book_before = inventory(book_source)
series_before = inventory(series_source)
target_root.mkdir(parents=True)
book_target = target_root / "book-project"
series_target = target_root / "series-project"
shutil.copytree(book_source, book_target)
shutil.copytree(series_source, series_target)
book_retained = inventory(book_target)
series_retained = inventory(series_target)
book_after = inventory(book_source)
series_after = inventory(series_source)

for name, before, copied, after in (
    ("book", book_before, book_retained, book_after),
    ("series", series_before, series_retained, series_after),
):
    if before["tree_sha256"] != copied["tree_sha256"]:
        raise RuntimeError(f"Retained {name} project differs from its source copy")
    if before["tree_sha256"] != after["tree_sha256"]:
        raise RuntimeError(f"Source {name} project changed during snapshot creation")

manifest = {
    "evidence_type": "retained_disposable_series_book7_projects",
    "recorded_at": datetime.now(timezone.utc).isoformat(),
    "book_project": {
        "source_path": str(book_source),
        "retained_path": "retained-projects/book-project/",
        "unchanged_during_copy": True,
        **book_retained,
    },
    "series_project": {
        "source_path": str(series_source),
        "retained_path": "retained-projects/series-project/",
        "unchanged_during_copy": True,
        **series_retained,
    },
}
(evidence / "retained-manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps({
    "book_file_count": book_retained["file_count"],
    "book_total_bytes": book_retained["total_bytes"],
    "book_tree_sha256": book_retained["tree_sha256"],
    "series_file_count": series_retained["file_count"],
    "series_total_bytes": series_retained["total_bytes"],
    "series_tree_sha256": series_retained["tree_sha256"],
    "sources_unchanged": True,
}, indent=2))
