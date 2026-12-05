"""Project — directory-backed wrapper around a StoryBlueprint and StoryBible.

A project is a directory:
    project/
      .auteur/project.yaml       (project metadata, schema version)
      blueprint.yaml
      bible.json
      chapters/01/{outline.yaml,draft_v1.md,validation_v1.json,...,final.md}
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any

import yaml

from auteur.bible import StoryBible
from auteur.blueprint import StoryBlueprint

SCHEMA_VERSION = 1


def _project_metadata_path(path: Path) -> Path:
    return path / ".auteur" / "project.yaml"


def _read_project_metadata(path: Path) -> dict[str, Any]:
    p = _project_metadata_path(path)
    if not p.exists():
        return {}
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}


def _write_project_metadata(path: Path, data: dict[str, Any]) -> None:
    p = _project_metadata_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def resolve_chapter_directory(root: Path, n: int) -> Path:
    """Resolve an existing legacy Chapter directory without creating another."""
    padded = root / "chapters" / f"{n:02d}"
    unpadded = root / "chapters" / str(n)
    return unpadded if unpadded.is_dir() and not padded.is_dir() else padded


class Project:
    def __init__(self, path: Path, blueprint: StoryBlueprint, bible: StoryBible):
        self.path = path
        self.blueprint = blueprint
        self.bible = bible

    @classmethod
    def init(cls, path: Path, blueprint: StoryBlueprint) -> "Project":
        if path.exists():
            raise FileExistsError(f"Project path already exists: {path}")
        path.mkdir(parents=True)
        (path / "chapters").mkdir()
        (path / "blueprint.yaml").write_text(
            yaml.safe_dump(blueprint.model_dump(mode="json"), sort_keys=False),
            encoding="utf-8",
        )
        _write_project_metadata(path, {"schema_version": SCHEMA_VERSION, "created_at": None})
        bible = StoryBible(path / "bible.json")
        return cls(path, blueprint, bible)

    @classmethod
    def load(cls, path: Path) -> "Project":
        if not path.is_dir():
            raise FileNotFoundError(f"Project path is not a directory: {path}")
        metadata = _read_project_metadata(path)
        stored_version = metadata.get("schema_version", 0)
        if stored_version > SCHEMA_VERSION:
            raise ValueError(
                f"Project schema version {stored_version} is newer than "
                f"this version of Auteur (supports up to v{SCHEMA_VERSION}). "
                "Please upgrade Auteur."
            )
        if stored_version < SCHEMA_VERSION:
            warnings.warn(
                f"Project schema version {stored_version} is older than "
                f"the current schema v{SCHEMA_VERSION}. "
                "Run migration or expect limited compatibility.",
                stacklevel=2,
            )
        blueprint = StoryBlueprint.from_yaml(path / "blueprint.yaml")
        bible = StoryBible(path / "bible.json")
        return cls(path, blueprint, bible)

    def chapter_dir(self, n: int) -> Path:
        d = resolve_chapter_directory(self.path, n)
        d.mkdir(parents=True, exist_ok=True)
        return d

    def structure_dir(self) -> Path:
        d = self.path / "structure"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def structure_diagnostics_dir(self) -> Path:
        d = self.structure_dir() / "diagnostics"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def structure_proposals_dir(self) -> Path:
        d = self.structure_dir() / "proposals"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def next_draft_version(self, n: int) -> int:
        existing = list(self.chapter_dir(n).glob("draft_v*.md"))
        if not existing:
            return 1
        versions = [int(p.stem.removeprefix("draft_v")) for p in existing]
        return max(versions) + 1

    def write_outline(self, n: int, outline: dict[str, Any]) -> Path:
        path = self.chapter_dir(n) / "outline.yaml"
        path.write_text(yaml.safe_dump(outline, sort_keys=False), encoding="utf-8")
        return path

    def write_draft(self, n: int, version: int, prose: str) -> Path:
        path = self.chapter_dir(n) / f"draft_v{version}.md"
        try:
            with path.open("x", encoding="utf-8", newline="\n") as draft_file:
                draft_file.write(prose)
        except FileExistsError as exc:
            raise FileExistsError(f"Draft version already exists: {path}") from exc
        return path

    def write_validation(self, n: int, version: int, report: Any) -> Path:
        path = self.chapter_dir(n) / f"validation_v{version}.json"
        if hasattr(report, "model_dump"):
            payload = report.model_dump(mode="json")
        else:
            payload = report
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def write_final(self, n: int, prose: str) -> Path:
        path = self.chapter_dir(n) / "final.md"
        path.write_text(prose, encoding="utf-8", newline="\n")
        return path

    def has_final(self, n: int) -> bool:
        return (self.chapter_dir(n) / "final.md").exists()
