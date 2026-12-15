"""Source-bound working material carried from Studio into a Beginner Project."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .persistence import _FilesystemLock, _atomic_create
from .studio_store import CanvasItem, WorkingCanvas

LiteraryScope = Literal["universe", "series", "book", "chapter", "scene"]


class FormalizationSourceItem(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    item_id: str
    canvas_item: CanvasItem
    content_sha256: str


class LiterarySourceManifest(BaseModel):
    """Immutable v1 snapshot; it records working sources and never accepts canon."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    canvas_id: str
    canvas_revision: int = Field(ge=0)
    canvas_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    scope: LiteraryScope
    items: tuple[FormalizationSourceItem, ...] = Field(min_length=1, max_length=25)
    manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def verify_manifest_hashes(self) -> "LiterarySourceManifest":
        if any(
            item.content_sha256 != hashlib.sha256(item.canvas_item.content.encode("utf-8")).hexdigest()
            for item in self.items
        ):
            raise ValueError("Studio source content hash does not match its preserved item")
        body = {
            "canvas_id": self.canvas_id,
            "canvas_revision": self.canvas_revision,
            "canvas_sha256": self.canvas_sha256,
            "scope": self.scope,
            "items": [item.model_dump(mode="json") for item in self.items],
        }
        digest = hashlib.sha256(
            json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if digest != self.manifest_sha256:
            raise ValueError("Studio source manifest hash does not match its preserved snapshot")
        return self


def canvas_fingerprint(canvas: WorkingCanvas) -> str:
    body = canvas.model_dump_json(exclude={"command_hashes"})
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def build_literary_source_manifest(
    canvas: WorkingCanvas,
    *,
    expected_revision: int,
    item_ids: list[str],
    scope: str,
) -> LiterarySourceManifest:
    if canvas.revision != expected_revision:
        raise ValueError(
            f"Studio source changed after inspection (expected revision {expected_revision}, found {canvas.revision}); refresh and review it again"
        )
    if scope not in {"universe", "series", "book", "chapter", "scene"}:
        raise ValueError("scope must be universe, series, book, chapter, or scene")
    if not item_ids or len(item_ids) > 25 or len(set(item_ids)) != len(item_ids):
        raise ValueError("select between 1 and 25 distinct Studio sources")
    selected = {item.id: item for item in canvas.items}
    if any(item_id not in selected for item_id in item_ids):
        raise ValueError("a selected Studio source is no longer present; refresh the source list")
    items = tuple(
        FormalizationSourceItem(
            item_id=item.id,
            canvas_item=item,
            content_sha256=hashlib.sha256(item.content.encode("utf-8")).hexdigest(),
        )
        for item in (selected[item_id] for item_id in item_ids)
    )
    if sum(len(item.canvas_item.content) for item in items) > 20_000:
        raise ValueError("selected Studio sources exceed the 20,000 character working limit")
    fingerprint = canvas_fingerprint(canvas)
    body = {
        "canvas_id": canvas.canvas_id,
        "canvas_revision": canvas.revision,
        "canvas_sha256": fingerprint,
        "scope": scope,
        "items": [item.model_dump(mode="json") for item in items],
    }
    digest = hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return LiterarySourceManifest(
        **body,
        manifest_sha256=digest,
    )


def persist_literary_source(project_root: Path, workspace_id: str, manifest: LiterarySourceManifest) -> Path:
    """Create the immutable source sidecar; an existing copy must match exactly."""
    path = Path(project_root) / ".auteur" / "beginner" / "workspaces" / workspace_id / "literary-source.json"
    lock_path = path.with_name(".literary-source.lock")
    payload = manifest.model_dump_json(indent=2)
    with _FilesystemLock(lock_path):
        if path.exists():
            existing = LiterarySourceManifest.model_validate_json(path.read_text(encoding="utf-8"))
            if existing != manifest:
                raise ValueError("this Project already carries a different Studio source snapshot")
        elif not _atomic_create(path, payload):
            raise ValueError("could not create the Studio source snapshot")
    return path


def load_literary_source(project_root: Path, workspace_id: str) -> LiterarySourceManifest | None:
    path = Path(project_root) / ".auteur" / "beginner" / "workspaces" / workspace_id / "literary-source.json"
    if not path.exists():
        return None
    return LiterarySourceManifest.model_validate_json(path.read_text(encoding="utf-8"))
