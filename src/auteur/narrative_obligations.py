"""Read-only narrative setup/payoff planning from declared Book-level records.

This resource knows narrative obligations, not author acceptance, scene order,
actual manuscript events or the artistic adequacy of a payoff. It deliberately
uses only the standard library and accepts mapping or attribute records.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


def _get(record: Any, field: str, default: Any = None) -> Any:
    if isinstance(record, Mapping):
        return record.get(field, default)
    return getattr(record, field, default)


def _book(value: Any) -> int:
    if type(value) is not int or value < 1:
        raise ValueError("Book coordinates must be positive integers")
    return value


@dataclass(frozen=True)
class NarrativeObligation:
    setup_index: int
    setup_id: str
    status: str
    introduced_book: int
    deadline: int
    planned_through_book: int
    payoff_id: str | None
    linked_payoff_book: int | None
    candidate_books: tuple[int, ...]
    eligible_payoff_ids: tuple[str, ...]
    problems: tuple[tuple[str, str], ...]

    def evidence(self) -> dict[str, Any]:
        return {
            "setup_id": self.setup_id,
            "setup_index": self.setup_index,
            "introduced_book": self.introduced_book,
            "expected_payoff_by_book": self.deadline,
            "planned_through_book": self.planned_through_book,
            "payoff_id": self.payoff_id,
            "linked_payoff_book": self.linked_payoff_book,
            "candidate_books": list(self.candidate_books),
            "eligible_payoff_ids": list(self.eligible_payoff_ids),
            "standing": "declared_plan_only",
        }


def review_setup_payoffs(series: Any) -> tuple[NarrativeObligation, ...]:
    """Find link defects and feasible Book-coordinate alternatives.

    Feasible here means within the declared setup/deadline window and among
    supplied Book coordinates. Same-Book ordering is unassessed. Reverse links
    are candidates, not acceptance or proof of resolution. No automatic repair,
    orphan-only payoff audit, inference of unrecorded links, or global timeline.
    """
    books = tuple(sorted({_book(_get(b, "book_number"))
                          for b in (_get(series, "book_plans", []) or [])}))
    setups = tuple(_get(series, "narrative_setups", []) or [])
    payoffs = tuple(_get(series, "narrative_payoffs", []) or [])
    setup_counts = Counter(_get(s, "id") for s in setups)
    by_id: dict[str, list[Any]] = defaultdict(list)
    by_setup: dict[str, list[Any]] = defaultdict(list)
    for payoff in payoffs:
        by_id[_get(payoff, "id")].append(payoff)
        by_setup[_get(payoff, "setup_id")].append(payoff)

    results = []
    for index, setup in enumerate(setups):
        sid = _get(setup, "id")
        status = _get(setup, "status", "unresolved")
        introduced = _book(_get(setup, "book_introduced"))
        deadline = _book(_get(setup, "expected_payoff_by_book"))
        link = _get(setup, "payoff_id") or None
        window = tuple(book for book in books if introduced <= book <= deadline)
        problems: list[tuple[str, str]] = []
        candidates: list[str] = []
        linked_book = None
        if setup_counts[sid] != 1:
            problems.append(("SETUP_ID_AMBIGUOUS", f"Setup ID '{sid}' is not unique."))
        elif status in ("unresolved", "resolved"):
            for payoff in by_setup[sid]:
                pid = _get(payoff, "id")
                if pid and len(by_id[pid]) == 1 and _book(_get(payoff, "book")) in window:
                    candidates.append(pid)
            if not link and status == "resolved":
                problems.append(("SETUP_RESOLVED_NO_PAYOFF_ID", f"Setup '{sid}' is marked resolved without a payoff ID."))
            elif link:
                matches = by_id.get(link, [])
                if not matches:
                    problems.append(("SETUP_PAYOFF_LINK_MISSING", f"Payoff '{link}' referenced by setup '{sid}' is absent from the supplied plan."))
                elif len(matches) != 1:
                    problems.append(("SETUP_PAYOFF_LINK_AMBIGUOUS", f"Payoff ID '{link}' is not unique."))
                elif _get(matches[0], "setup_id") != sid:
                    problems.append(("SETUP_PAYOFF_WRONG_SETUP", f"Payoff '{link}' refers to a different setup."))
                else:
                    linked_book = _book(_get(matches[0], "book"))
                    if linked_book not in books:
                        problems.append(("SETUP_PAYOFF_OUTSIDE_PLAN", f"Payoff '{link}' is in Book {linked_book}, outside the supplied Book plan."))
                    if linked_book < introduced:
                        problems.append(("SETUP_PAYOFF_BEFORE_SETUP", f"Payoff '{link}' is in Book {linked_book}, before its setup in Book {introduced}."))
                    if linked_book > deadline:
                        problems.append(("SETUP_PAYOFF_AFTER_DEADLINE", f"Payoff '{link}' is in Book {linked_book}, after the declared deadline of Book {deadline}."))
        results.append(NarrativeObligation(
            index, sid, status, introduced, deadline, max(books, default=0), link, linked_book,
            window, tuple(sorted(candidates)), tuple(problems),
        ))
    return tuple(results)
