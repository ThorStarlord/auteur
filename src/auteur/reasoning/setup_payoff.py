"""Deterministic setup/payoff reasoning adapter for accepted series structure."""

from __future__ import annotations

from typing import Any

from auteur.narrative_obligations import review_setup_payoffs

from .runtime import CriticRegistry, CriticSpec


def register_setup_payoff_critic(registry: CriticRegistry) -> None:
    registry.register(CriticSpec(
        critic_id="structure.setup_payoff",
        version="1.1.0",
        input_keys=("series", "scope"),
        run=run_setup_payoff,
    ))


def run_setup_payoff(*, series: Any, scope: str = "series", **_: Any) -> list[dict[str, Any]]:
    """Return explainable findings without changing the supplied series."""
    obligations = review_setup_payoffs(series)
    total_books = len(series.get("book_plans", [])) if isinstance(series, dict) else len(series.book_plans)
    findings: list[dict[str, Any]] = []
    for obligation in obligations:
        for code, message in obligation.problems:
            findings.append({
                "rule": f"setup_payoff.{code.lower()}",
                "message": message,
                "severity": "warning",
                "evidence": {**obligation.evidence(), "scope": scope},
                "recommendations": [
                    "inspect the recorded setup and payoff identities and Book coordinates",
                    "review eligible recorded payoffs or candidate Book positions",
                    "revise the declared plan only with author approval",
                ],
                "requested_change": "Review the declared narrative obligation; no change has been accepted.",
            })
        if obligation.status != "unresolved" or obligation.payoff_id or obligation.problems:
            continue
        setup_id = obligation.setup_id
        deadline = obligation.deadline
        within_scope = deadline <= obligation.planned_through_book
        if not within_scope and scope == "series":
            continue
        findings.append({
            "rule": "setup_payoff.unresolved",
            "message": f"Setup '{setup_id}' has no linked payoff within the {scope} scope.",
            "evidence": {
                "setup_id": setup_id,
                "introduced_book": obligation.introduced_book,
                "candidate_books": list(obligation.candidate_books),
                "eligible_payoff_ids": list(obligation.eligible_payoff_ids),
                "standing": "declared_plan_only",
                "expected_payoff_by_book": deadline,
                "available_books": total_books,
                "planned_through_book": obligation.planned_through_book,
                "scope": scope,
            },
            "hypotheses": [
                "the payoff is missing",
                "the setup is intentionally unresolved for a later scope",
                "the payoff exists but is not linked",
                "the setup should be removed or weakened",
            ],
            "recommendations": [
                "link an existing payoff",
                "record a future-scope carryover",
                "add a payoff beat",
                "remove or weaken the setup",
            ],
            "requested_change": "Review the setup and choose an author-approved resolution.",
        })
    return findings
