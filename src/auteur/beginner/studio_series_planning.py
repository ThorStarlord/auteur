"""Studio bridge to the existing Series owner for later-Book planning."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from auteur.provenance.store import canonical_content_hash
from auteur.series.repeated_map_focus import selection_token_display
from auteur.series.vertical_slice_service import SeriesVerticalSliceService


def _fact_options(service: SeriesVerticalSliceService, book_number: int) -> list[dict[str, Any]]:
    history = service.load_repeated_history_for_book(book_number)
    transitions = {
        (bundle.artifact_id, ref.revision, transition.transition_id): transition
        for bundle, ref in zip(history.realizations, history.realization_refs, strict=True)
        for transition in bundle.transitions
    }
    options: list[dict[str, Any]] = []
    for source_book, position, ref in service.list_accepted_fact_rows(book_number):
        transition = transitions[(ref.artifact_id, ref.revision, ref.fact_id)]
        summary = f"Book {source_book}: {transition.subject} — {transition.attribute}: {transition.after}"
        options.append({
            "token": selection_token_display(source_book, position, ref),
            "summary": summary,
            "explanation": transition.explanation,
            "source": ref.model_dump(mode="json"),
        })
    return options


def project_repeated_book_planning(
    project_root: Path,
    book_number: int,
    *,
    include_facts: bool = True,
) -> dict[str, Any]:
    """Read one Book's planning intent and owner-derived Map/Focus currentness."""
    if book_number <= 1:
        raise ValueError("Planning requires a Book number greater than 1")
    root = Path(project_root).resolve()
    service = SeriesVerticalSliceService(root)
    intent = service.store.load_book_planning_intent(book_number)
    snapshot = service.load_global_map(book_number)
    focus = service.store.load_repeated_book_context(book_number)

    map_state = "absent" if snapshot is None else "current" if snapshot.freshness == "fresh" else "stale"
    focus_matches = bool(
        snapshot
        and focus
        and focus.generated_from == snapshot.source_revisions
        and all(ref in snapshot.historical_fact_refs for ref in focus.trigger_refs)
    )
    focus_state = "absent" if focus is None else "current" if map_state == "current" and focus_matches else "stale"
    state = "not_planned" if intent is None else (
        "current" if map_state == "current" and focus_state == "current" else
        "stale" if "stale" in {map_state, focus_state} else "incomplete"
    )

    intent_path = service.store.book_planning_intent_path(book_number)
    sources: dict[str, Any] = {
        "planning_intent": None if intent is None else {
            "owner": "series_vertical_slice",
            "path": intent_path.relative_to(root).as_posix(),
            "content_hash": canonical_content_hash(intent_path),
        },
        "accepted_history": [] if snapshot is None else [
            ref.model_dump(mode="json") for ref in snapshot.source_revisions
        ],
        "accepted_facts": [] if intent is None else [
            ref.model_dump(mode="json") for ref in intent.relevance_refs
        ],
    }
    result: dict[str, Any] = {
        "book_number": book_number,
        "state": state,
        "planning_intent": None if intent is None else intent.model_dump(mode="json"),
        "global_map": {
            "state": map_state,
            "freshness": None if snapshot is None else snapshot.freshness,
            "snapshot": None if snapshot is None else snapshot.model_dump(mode="json"),
        },
        "focus": {
            "state": focus_state,
            "context": None if focus is None else focus.model_dump(mode="json"),
        },
        "sources": sources,
    }
    if include_facts:
        result["accepted_facts"] = _fact_options(service, book_number)
    return result


def project_saved_repeated_planning(project_root: Path) -> dict[str, Any]:
    """Read existing explicit planning intents for the Studio Series projection."""
    root = Path(project_root).resolve()
    directory = root / ".auteur" / "series" / "vertical-slice" / "workflow" / "book-planning-intent"
    if not directory.is_dir():
        return {"state": "absent", "authority": "series_vertical_slice", "books": []}
    numbers = sorted(
        int(path.stem.removeprefix("book-"))
        for path in directory.glob("book-*.yaml")
        if path.stem.removeprefix("book-").isdigit()
        and int(path.stem.removeprefix("book-")) > 1
    )
    books: list[dict[str, Any]] = []
    for number in numbers:
        try:
            books.append(project_repeated_book_planning(root, number, include_facts=False))
        except Exception as exc:  # noqa: BLE001 - one unreadable record stays local to that Book
            books.append({"book_number": number, "state": "unreadable", "reason": str(exc)})
    return {
        "state": "available" if books else "absent",
        "authority": "series_vertical_slice",
        "authority_note": "Planning intent is explicit, noncanonical Series planning context.",
        "books": books,
    }


def enter_repeated_book_planning_from_studio(
    project_root: Path,
    book_number: int,
    *,
    intent: str,
    relevance_tokens: list[str],
) -> dict[str, Any]:
    """Resolve current owner tokens, save explicit intent, and rebuild Map/Focus."""
    root = Path(project_root).resolve()
    service = SeriesVerticalSliceService(root)
    relevance_refs = [
        service.resolve_accepted_fact_selection_token(book_number, token)
        for token in relevance_tokens
    ]
    service.enter_repeated_book_planning(
        book_number,
        entered_by="author",
        intent=intent,
        relevance_refs=relevance_refs,
    )
    service.build_global_map(book_number)
    service.derive_focus_from_global_map(book_number)
    return project_repeated_book_planning(root, book_number)
