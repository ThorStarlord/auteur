"""Bounded Book-development context for the existing discovery owner.

Read existing Working Book projections, without introducing a record owner.
A focus selects a Book, not a question or the desired creative outcome.
"""
from __future__ import annotations

import hashlib
import json

from .studio_store import CanvasStore

TEXT_LIMIT = 1000
# Fixed coverage, not a ranking of artistic significance. Each bucket is bounded.
COLLECTION_LIMITS = {
    "function": 1,
    "choice": 1,
    "choice.options": 2,
    "choice.transformation": 1,
    "local_resolution": 6,
    "series_consequences": 6,
    "later_possibilities": 5,
    "unresolved": 4,
    "open_author_decisions": 3,
}


def _view_digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _excerpt(text: str | None) -> tuple[str, bool]:
    value = text or ""
    return value[:TEXT_LIMIT], len(value) > TEXT_LIMIT


def build_development_focus(store: CanvasStore, book_number: int) -> dict:
    """Read a selected working Book and compactly expose unassociated developments."""
    if type(book_number) is not int or not 1 <= book_number <= 60:
        raise ValueError("development Book number must be an integer from 1 to 60")
    from auteur.series.working_book_architecture import book_elements, book_project

    project = book_project(store, book_number)
    artifact = project.get("artifact")
    request_sha = project.get("request_sha256")
    if not artifact or not request_sha:
        raise ValueError(f"Book {book_number} has no working record to survey")
    rows = book_elements(store, book_number)
    # Keep the owner's collection order. The selected choice should not disappear
    # merely because its option occurs after the first two options.
    selected_option = (artifact.get("choice") or {}).get("chosen_option_id")
    elements = []
    omitted = {}
    for collection, limit in COLLECTION_LIMITS.items():
        bucket = [row for row in rows if row["collection"] == collection]
        if collection == "choice.options":
            bucket.sort(key=lambda row: row["id"] != selected_option)
        omitted[collection] = max(0, len(bucket) - limit)
        for row in bucket[:limit]:
            text, clipped = _excerpt(row.get("text"))
            elements.append({
                "id": row["id"], "collection": collection,
                "content_sha256": row["content_sha256"],
                "text": text, "text_clipped": clipped,
                "title": row.get("title"),
                "attribution": row.get("attribution"),
                "epistemic_status": row.get("epistemic_status"),
                "commitment_authority": row.get("commitment_authority"),
                "question_refs": row.get("question_refs", []),
                "series_refs": row.get("series_refs", []),
                "book_refs": row.get("book_refs", []),
                **({"selected_option": row["id"] == selected_option} if collection == "choice.options" else {}),
            })
    return {
        "book_number": book_number,
        "title": artifact["title"],
        "book_request_sha256": request_sha,
        # A digest of the complete artifact view, not a claim to reissue its owner content identity.
        "artifact_view_sha256": _view_digest(artifact),
        "status_at_read": project["status"],
        "authority": "working_noncanonical",
        "realization": "not_realized_prose",
        "elements": elements,
        "limits": {"text_characters": TEXT_LIMIT, "per_collection": dict(COLLECTION_LIMITS),
                   "omitted_by_collection": omitted, "other_elements_omitted":
                       sum(row["collection"] not in COLLECTION_LIMITS for row in rows)},
    }


def development_focus_current(store: CanvasStore, recorded: dict) -> bool:
    """Never rebind an earlier observation to a new Book revision."""
    try:
        return build_development_focus(store, recorded["book_number"]) == recorded
    except (OSError, KeyError, TypeError, ValueError):
        return False
