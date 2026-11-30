"""Selected noncanonical creative sources for Studio Story Realization.

The respective Series owners resolve and qualify their own records. This module
only selects and qualifies the context of a realization request; it owns no
narrative record or acceptance path.
"""
from __future__ import annotations

from .studio_store import CanvasStore

_MAX_CONTEXT_REFS = 12


def _selection(value: list[str], name: str) -> list[str]:
    if (not isinstance(value, list) or len(value) > _MAX_CONTEXT_REFS
            or any(not isinstance(ref, str) or not ref for ref in value)):
        raise ValueError(f"{name} must be a list of at most twelve references")
    if len(value) != len(set(value)):
        raise ValueError(f"{name} must contain distinct references")
    return sorted(value)


def context_packet(store: CanvasStore, creative_refs: list[str], book_element_refs: list[str]) -> dict:
    """Resolve explicitly selected sources. The stable packet is also the freshness input."""
    creative = _selection(creative_refs, "creative_refs")
    books = _selection(book_element_refs, "book_element_refs")
    if len(creative) + len(books) > _MAX_CONTEXT_REFS:
        raise ValueError("select at most twelve supplementary realization references")
    sources: list[dict] = []
    # Lazy imports keep the existing architecture/Series/Studio import direction.
    if creative:
        from auteur.series.creative_proposals import creative_packet

        packet = creative_packet(store, tuple(creative))
        sources.extend({
            **row, "kind": "creative_proposal", "source_ref": row["ref"],
            "ref": f"creative_proposal:{row['ref']}", "authority": packet["authority"],
        } for row in packet["proposals"])
    if books:
        from auteur.series.working_book_architecture import realization_book_elements

        sources.extend(realization_book_elements(store, tuple(books)))
    return {"format": 1, "creative_refs": creative, "book_element_refs": books, "sources": sources}


def select_context(
    store: CanvasStore, previous: dict | None,
    creative_refs: list[str] | None, book_element_refs: list[str] | None,
) -> dict | None:
    """A revision keeps its selected source groups unless the caller explicitly replaces them.

    A retained group must still resolve to the same pinned records. Explicit
    re-selection (including an empty list) is required to change its basis.
    """
    old = previous or {"creative_refs": [], "book_element_refs": [], "sources": []}
    creative = old["creative_refs"] if creative_refs is None else creative_refs
    books = old["book_element_refs"] if book_element_refs is None else book_element_refs
    packet = context_packet(store, creative, books)
    if previous is not None:
        for supplied, kind in ((creative_refs, "creative_proposal"), (book_element_refs, "book_element")):
            if supplied is not None:
                continue
            before = [row for row in old["sources"] if row["kind"] == kind]
            after = [row for row in packet["sources"] if row["kind"] == kind]
            if before != after:
                raise ValueError(f"retained {kind} context changed; explicitly reselect it before revision")
    # Preserve the original no-context request exactly. A v2 revision may clear
    # both groups but still needs its explicit v2 response contract.
    return packet if previous is not None or packet["sources"] else None
