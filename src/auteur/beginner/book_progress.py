"""Read-only whole-book orientation for the Beginner Workspace.

This module adapts existing project status and publishing owners into a small
beginner-facing projection. It never composes, accepts, reconciles, or
publishes a Book.
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import ConfigDict
import yaml

from auteur.expression.book import BookExpressionStore
from auteur.publish import PublishError, PublishingSnapshot
from auteur.status import gather_status

from auteur.beginner.book_orientation import BookOrientation, project_book_orientation


class BookProgressProjection(BookOrientation):
    model_config = ConfigDict(extra="forbid", frozen=True)

    planned_chapters: int
    discovered_chapters: int
    accepted_chapters: int
    book_expression: str
    reconciliation_status: str
    publication_ready: bool
    publication_blocker: str | None = None
    next_command: str | None = None
    publish_commands: tuple[str, ...] = ()
    authority_status: str = "DERIVED / NOT CANON"


def project_book_progress(project_root: Path) -> BookProgressProjection:
    """Project whole-book progress without crossing any story authority boundary."""
    root = Path(project_root)
    status = gather_status(root)
    chapters = status.get("chapters") or []
    blueprint = status.get("blueprint") or {}
    book = status.get("book") or {}
    reconciliation = status.get("reconciliation") or {}

    # An accepted manuscript folder proves that a Chapter exists, not that it
    # is the final Chapter in the author's plan. Completion needs an explicit
    # planned count from the blueprint; discovered count remains separate.
    planned_chapters = int(blueprint.get("planned_chapters") or blueprint.get("chapters") or 0)
    orientation = project_book_orientation(root, planned_chapters=planned_chapters)
    accepted_chapters = len(orientation.accepted_chapter_refs)

    publication_ready = False
    publication_blocker: str | None = None
    try:
        PublishingSnapshot(root)
        publication_ready = True
    except (PublishError, FileNotFoundError, KeyError, OSError, TypeError, ValueError) as exc:
        publication_blocker = str(exc)

    publish_commands = (
        (
            "auteur publish --project . --format html",
            "auteur publish --project . --format epub",
        )
        if publication_ready
        else ()
    )

    return BookProgressProjection(
        **orientation.model_dump(),
        planned_chapters=planned_chapters,
        discovered_chapters=len(chapters),
        accepted_chapters=accepted_chapters,
        book_expression=str(book.get("expression", "missing")),
        reconciliation_status=str(reconciliation.get("status", "not_started")),
        publication_ready=publication_ready,
        publication_blocker=publication_blocker,
        next_command=status.get("suggested_command"),
        publish_commands=publish_commands,
    )


def accepted_book_review_copy(project_root: Path) -> dict[str, str]:
    """Render the current fresh accepted Book for local reading without project writes."""
    root = Path(project_root)
    accepted_path = root / "book" / "expression" / "accepted.yaml"
    if not accepted_path.is_file():
        raise FileNotFoundError("No accepted Book is available to review.")
    pointer = yaml.safe_load(accepted_path.read_text(encoding="utf-8"))
    if not isinstance(pointer, dict):
        raise ValueError("The accepted Book pointer is invalid.")
    expression_id = pointer.get("book_expression_id")
    book_id = pointer.get("book_id")
    if not isinstance(expression_id, str) or not expression_id:
        raise ValueError("The accepted Book pointer has no expression identity.")
    store = BookExpressionStore(root, book_id=book_id if isinstance(book_id, str) else "book_01")
    inspected = store.inspect(expression_id)
    metadata = inspected["metadata"]
    if metadata.get("lifecycle") != "accepted":
        raise ValueError("The current Book expression is not accepted.")
    if inspected.get("freshness") != "fresh":
        raise ValueError("The accepted Book is stale; review its Chapter sources first.")
    revision = metadata.get("revision")
    if type(revision) is not int or revision < 1:
        raise ValueError("The accepted Book revision is invalid.")

    filename = f"accepted-book-v{revision:03d}-review.md"
    with TemporaryDirectory(prefix="auteur-book-review-copy-") as temporary:
        output = store.export(expression_id, Path(temporary) / filename)
        content = output.read_text(encoding="utf-8")
    return {
        "book_expression_id": expression_id,
        "filename": filename,
        "freshness": "fresh",
        "content": content,
    }
