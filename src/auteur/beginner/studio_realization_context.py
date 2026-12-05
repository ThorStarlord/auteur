"""Selected noncanonical creative sources for Studio Story Realization.

The respective Series and inquiry owners resolve and qualify their own records. This module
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


def context_packet(
    store: CanvasStore, creative_refs: list[str], book_element_refs: list[str],
    inquiry_refs: list[str] | None = None,
) -> dict:
    """Resolve explicitly selected sources. The stable packet is also the freshness input."""
    creative = _selection(creative_refs, "creative_refs")
    books = _selection(book_element_refs, "book_element_refs")
    inquiries = _selection([] if inquiry_refs is None else inquiry_refs, "inquiry_refs")
    if len(inquiries) > 3:
        raise ValueError("select at most three completed inquiry alternatives")
    if len(inquiries) > 1 and len({ref.split("#", 1)[0] for ref in inquiries}) != 1:
        raise ValueError("comparison alternatives must come from the same completed inquiry")
    if len(creative) + len(books) + len(inquiries) > _MAX_CONTEXT_REFS:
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
    if inquiries:
        from .studio_architecture_inquiry import realization_inquiry_alternative

        alternatives = [realization_inquiry_alternative(store, ref) for ref in inquiries]
        if len(alternatives) > 1 and any(
            row["intent_as_read"].get("scope") != "whole_architecture"
            or row["intent_as_read"].get("target") != "current"
            or row["intent_as_read"].get("anchors") != []
            or any(key in row for key in ("book_evidence_as_read", "from_discovery_as_read",
                                          "from_consequence_as_read", "deliberation_as_read"))
            for row in alternatives
        ):
            raise ValueError("select at most one focused inquiry alternative; comparison requires whole-architecture siblings")
        sources.extend(alternatives)
    # Keep the exact earlier packet shape when no inquiry is selected.
    return {"format": 1, "creative_refs": creative, "book_element_refs": books, "sources": sources,
            **({"inquiry_refs": inquiries} if inquiries else {})}


def select_context(
    store: CanvasStore, previous: dict | None,
    creative_refs: list[str] | None, book_element_refs: list[str] | None,
    inquiry_refs: list[str] | None = None,
) -> dict | None:
    """A revision keeps its selected source groups unless the caller explicitly replaces them.

    A retained group must still resolve to the same pinned records. Explicit
    re-selection (including an empty list) is required to change its basis.
    """
    old = previous or {"creative_refs": [], "book_element_refs": [], "sources": []}
    creative = old["creative_refs"] if creative_refs is None else creative_refs
    books = old["book_element_refs"] if book_element_refs is None else book_element_refs
    inquiries = old.get("inquiry_refs", []) if inquiry_refs is None else inquiry_refs
    packet = context_packet(store, creative, books, inquiries)
    if previous is not None:
        for supplied, kind in ((creative_refs, "creative_proposal"), (book_element_refs, "book_element"),
                               (inquiry_refs, "inquiry_alternative")):
            if supplied is not None:
                continue
            before = [row for row in old["sources"] if row["kind"] == kind]
            after = [row for row in packet["sources"] if row["kind"] == kind]
            if before != after:
                raise ValueError(f"retained {kind} context changed; explicitly reselect it before revision")
    # Preserve the original no-context request exactly. A v2 revision may clear
    # all groups but still needs its explicit v2 response contract.
    return packet if previous is not None or packet["sources"] else None
