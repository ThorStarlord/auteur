"""Source-bound working material carried from Studio into a Beginner Project."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .persistence import _FilesystemLock, _atomic_create
from .studio_store import CanvasItem, WorkingCanvas

LiteraryScope = Literal["universe", "series", "book", "chapter", "scene"]


class FormalizationSourceItem(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    item_id: str
    canvas_item: CanvasItem
    content_sha256: str


class StudioArchitectureContext(BaseModel):
    """Exact applied Studio candidate retained as noncanonical Project context."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    authority_status: Literal["WORKING / NOT ACCEPTED"] = "WORKING / NOT ACCEPTED"
    canvas_id: str = Field(min_length=1)
    canvas_revision: int = Field(ge=0)
    canvas_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    candidate_request_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    candidate_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    candidate: dict[str, Any] = Field(min_length=1)

    @model_validator(mode="after")
    def verify_candidate_digest(self) -> "StudioArchitectureContext":
        digest = hashlib.sha256(
            json.dumps(
                self.candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        if digest != self.candidate_sha256:
            raise ValueError("Studio Architecture candidate digest does not match its preserved candidate")
        return self


class LiterarySourceManifest(BaseModel):
    """Immutable v1 snapshot; it records working sources and never accepts canon."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    canvas_id: str
    canvas_revision: int = Field(ge=0)
    canvas_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    scope: LiteraryScope
    items: tuple[FormalizationSourceItem, ...] = Field(min_length=1, max_length=25)
    studio_architecture: StudioArchitectureContext | None = None
    manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def verify_manifest_hashes(self) -> "LiterarySourceManifest":
        if any(
            item.content_sha256 != hashlib.sha256(item.canvas_item.content.encode("utf-8")).hexdigest()
            for item in self.items
        ):
            raise ValueError("Studio source content hash does not match its preserved item")
        if self.studio_architecture is not None and (
            self.studio_architecture.canvas_id != self.canvas_id
            or self.studio_architecture.canvas_revision != self.canvas_revision
            or self.studio_architecture.canvas_sha256 != self.canvas_sha256
        ):
            raise ValueError("Studio Architecture context does not match its source Canvas snapshot")
        body = {
            "canvas_id": self.canvas_id,
            "canvas_revision": self.canvas_revision,
            "canvas_sha256": self.canvas_sha256,
            "scope": self.scope,
            "items": [item.model_dump(mode="json") for item in self.items],
        }
        if self.studio_architecture is not None:
            body["studio_architecture"] = self.studio_architecture.model_dump(mode="json")
        digest = hashlib.sha256(
            json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if digest != self.manifest_sha256:
            raise ValueError("Studio source manifest hash does not match its preserved snapshot")
        return self


class SourceChapterAlignment(BaseModel):
    """A working one-to-one alignment of a source division to a Chapter slot."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    chapter_index: int = Field(ge=1)
    source_item_id: str = Field(min_length=1)
    source_heading: str = Field(min_length=1)
    source_section_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class SourceOrganizationProposal(BaseModel):
    """Review-only organization derived from explicit manuscript divisions."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    authority_status: Literal["WORKING / NOT ACCEPTED"] = "WORKING / NOT ACCEPTED"
    title: str = Field(min_length=1)
    source_item_id: str = Field(min_length=1)
    source_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    scope: LiteraryScope
    chapters: tuple[SourceChapterAlignment, ...] = Field(min_length=2)
    scene_boundaries_proposed: bool = False


def source_chapter_sections(
    manifest: LiterarySourceManifest,
) -> tuple[tuple[SourceChapterAlignment, str], ...]:
    """Return exact source divisions for a single selected Book manuscript."""
    if manifest.scope != "book":
        return ()
    roman_headings = re.compile(r"^##\s+([IVX]+)\.\s+(.+?)\s*$", re.MULTILINE)
    candidates: list[tuple[FormalizationSourceItem, list[re.Match[str]]]] = []
    for item in manifest.items:
        headings = list(roman_headings.finditer(item.canvas_item.content))
        if [match.group(1) for match in headings] == ["I", "II", "III", "IV", "V"]:
            candidates.append((item, headings))
    if len(candidates) != 1:
        return ()

    item, headings = candidates[0]
    chapters: list[tuple[SourceChapterAlignment, str]] = []
    all_section_headings = list(re.finditer(r"^##\s+.+$", item.canvas_item.content, re.MULTILINE))
    for index, heading in enumerate(headings):
        next_heading = next(
            (candidate.start() for candidate in all_section_headings if candidate.start() > heading.start()),
            len(item.canvas_item.content),
        )
        section = item.canvas_item.content[heading.start():next_heading].rstrip()
        chapters.append(
            (
                SourceChapterAlignment(
                chapter_index=index + 1,
                source_item_id=item.item_id,
                source_heading=f"{heading.group(1)}. {heading.group(2)}",
                source_section_sha256=hashlib.sha256(section.encode("utf-8")).hexdigest(),
                ),
                section,
            )
        )
    return tuple(chapters)


def propose_source_organization(
    manifest: LiterarySourceManifest,
) -> SourceOrganizationProposal | None:
    """Map an explicit I–V source division to working Chapter slots.

    This is a review-only alignment, not chapter-plan interpretation, Scene
    structure, or accepted native Structure.
    """
    chapters = source_chapter_sections(manifest)
    if not chapters:
        return None
    item = next(item for item in manifest.items if item.item_id == chapters[0][0].source_item_id)
    return SourceOrganizationProposal(
        title=item.canvas_item.title,
        source_item_id=item.item_id,
        source_manifest_sha256=manifest.manifest_sha256,
        scope=manifest.scope,
        chapters=tuple(chapter for chapter, _section in chapters),
    )


def canvas_fingerprint(canvas: WorkingCanvas) -> str:
    body = canvas.model_dump_json(exclude={"command_hashes"})
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def build_literary_source_manifest(
    canvas: WorkingCanvas,
    *,
    expected_revision: int,
    item_ids: list[str],
    scope: str,
    studio_architecture: StudioArchitectureContext | dict[str, Any] | None = None,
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
    if studio_architecture is not None:
        context = (
            studio_architecture
            if isinstance(studio_architecture, StudioArchitectureContext)
            else StudioArchitectureContext.model_validate(studio_architecture)
        )
        body["studio_architecture"] = context.model_dump(mode="json")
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
