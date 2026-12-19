# Auteur Cycle 2 fresh-context review (2026-12-19)

Reviewed head: `70f87e74` (Studio working-prose bridge implementation, Build/Verification
states and Adaptive #2 selection).
Reviewer: independent fresh-context subagent using
`fresh-context-substantive-review-v1.md` (adversarial, architectural and
repository-semantic-steward scrutiny). The reviewer did not produce the implementation.

## Verdict

Not ready for PR 2 merge as-is. One High merge-blocking regression, one Medium
acceptance-boundary gap, and several accuracy/robustness findings. No plain-language Owner
Confirmation was required.

## Findings

1. **High - malformed review metadata crash.** The new `import_source` and
   `planning_fingerprint` reads in `project_draft_review` called `.get()` on metadata that
   could be JSON `null` or `[]`. Existing `tests/test_beginner_prd_history_contracts.py`
   failed for the malformed-metadata cases. The review confirmed the same tests passed at
   base `667572b7`.
2. **Medium - acceptance freshness guard was only in the Keep-this-draft wrapper.** The
   guard in `accept_latest_chapter` did not cover the documented direct CLI acceptance path
   through `handle_accept`/`auteur accept`; a stale imported draft could still be accepted
   there. The guard was also outside `chapter-review.lock`.
3. **Low/Medium - crash reconciliation blocked.** The freshness guard ran before the
   started-receipt/matching-`final.md` reconciliation, so a stale imported draft whose
   acceptance had already written `final.md` could not reconcile.
4. **Low - build evidence overclaimed idempotency.** The Studio adapter puts the planning
   fingerprint in `import_source`, so changed planning produces a new draft candidate rather
   than a rejection. The build evidence claimed rejection.
5. **Low - planning fingerprint was recorded/displayed but not directly recomputed at
   acceptance.** Acceptance compared the current upstream fingerprint; the practical risk
   was low because the Beginner continuation planning cannot change while a draft exists.
6. **Low - review projection did not mark changed import source as stale.** Only acceptance
   refused it; the author learned on Keep.
7. **Low - "seeded Blueprint" evidence wording was stronger than the actual presence check.**
   Accepted Identity/Structure/plans and current handoff were enforced by the existing
   `_chapter_generation_inputs` path.

## Baseline and test-scope observations

The reviewer ran the L1-equivalent non-browser beginner set. Two further failures existed at
base `667572b7` and were not caused by this cycle:
`tests/test_beginner_premise_to_chapter2_simulation.py` and
`tests/test_beginner_synthetic_walkthrough_claims.py`. The optional L1 job would include
those tests because the change touches `src/auteur/beginner/*.py`. The new browser test is
expected to skip in L1 because the `[dev]` extra does not install Playwright.

## Verified

The book-scope Chapter 1 design, Studio provenance metadata, existing imported-draft and
acceptance owners, Keep-this-draft refusal behavior, Series test reconciliation, Cycle 1
consumption, Build -> Verification lineage, Adaptive #2 selection, pins, contexts,
projections and pack sizes were otherwise sound.
