"""Persist the manually authored Book 7 Chapter outline through Project."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys

import yaml


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    evidence = Path(__file__).resolve().parent
    repository = evidence.parents[2]
    sys.path.insert(0, str(repository / "src"))

    import auteur
    from auteur.cartographer_outline import CartographerOutline
    from auteur.project import Project

    project_path = Path(os.environ["AUTEUR_PROJECT"]).resolve()
    source_path = evidence / "book7-chapter-outline.yaml"
    source = yaml.safe_load(source_path.read_text(encoding="utf-8"))
    outline = CartographerOutline.model_validate(source)

    blueprint_path = project_path / "blueprint.yaml"
    blueprint_before = sha256(blueprint_path)
    output_path = Project.load(project_path).write_outline(
        outline.chapter_index or 1,
        outline.model_dump(mode="json"),
    )
    blueprint_after = sha256(blueprint_path)
    result = {
        "source_module": auteur.__file__,
        "project": str(project_path),
        "outline_source": str(source_path),
        "outline_source_sha256": sha256(source_path),
        "outline_path": str(output_path),
        "outline_sha256": sha256(output_path),
        "blueprint_sha256_before": blueprint_before,
        "blueprint_sha256_after": blueprint_after,
        "blueprint_unchanged": blueprint_before == blueprint_after,
        "chapter_index": outline.chapter_index,
        "scene_count": len(outline.scenes),
        "authority": "agent-authored derived Chapter outline; not canonical acceptance",
    }
    (evidence / "book7-outline-persistence.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
