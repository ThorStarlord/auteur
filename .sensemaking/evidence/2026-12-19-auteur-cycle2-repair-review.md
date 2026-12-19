# Auteur Cycle 2 repair review (2026-12-19)

Reviewed head: `e3dd99c7` (repair commit `285916f6` plus initial review and repaired
verification/selection records).
Reviewer: a second independent fresh-context subagent applying
`fresh-context-substantive-review-v1.md` and the pre-merge product-boundary rule. It did not
produce the implementation or the repair.

## Verdict

The repair is substantively sound. No remaining High or Medium code or product-boundary
defect was found. PR 2 is mergeable under Auteur's known-baseline-failure policy once this
follow-up review is recorded as the post-repair reviewed state and the hosted L1 result is
reported. It cannot be CI-green on the current job/base selection.

## Findings

1. **Medium - L1 cannot turn green.** `validation.yml` adds every non-browser
   `tests/test_beginner_*.py` when any `src/auteur/beginner/*.py` changes. This branch changes
   those files, so a correct-base L1 run includes the two known pre-existing failures
   `tests/test_beginner_premise_to_chapter2_simulation.py` and
   `tests/test_beginner_synthetic_walkthrough_claims.py`. A default dispatch would use the
   selected ref's parent (`ddc03f96`, a knowledge commit) and select only smoke tests, looking
   green while validating none of this PR. Their actual PR base is `667572b7`. The current
   "remaining gate" wording should be corrected to "run and report; expected known-baseline
   failures", or the two stale tests would need a separate authorized maintenance change.
2. **Required record action - no post-repair reviewed state yet.** The only Cycle 2 review
   state was `devstate:530fa267fa99867b535b35db`, standing blocked. The repair verification
   `devstate:a94b561515d8beb0431e1569` was not a review-gate state. This receipt was recorded
   as the post-repair reviewed state.
3. **Low - count wording.** `tests/test_beginner_prd_history_contracts.py` has 21 tests total;
   six are the malformed-metadata parameter cases. The repair did not add a new
   malformed-metadata test; it relied on that pre-existing contract test that had been
   failing and now passes. The fix is verified; only the summary wording was overstated.
4. **Low/open residual items (non-blocking).** The review projection still does not mark a
   changed import source stale before acceptance; the author learns on Keep, where both
   acceptance paths refuse. `planning_fingerprint` is recorded/displayed but not independently
   recomputed at acceptance; the guard checks the import source and upstream fingerprint, and
   legacy imports without an upstream fingerprint already skipped a planning check. The
   original build evidence file still contains its superseded rejection/idempotency and
   direct-CLI wording; the repair evidence explicitly supersedes it. The direct CLI
   acceptance guard is not under `chapter-review.lock` (the Keep path is), leaving only a
   tiny pre-existing-style TOCTOU. The Adaptive object identity remains inherited and
   misleading in the heading, as disclosed.

## Verification observed by the reviewer

- Focused set: 21 passed (11 Series, 9 application, 1 served browser).
- `tests/test_beginner_prd_history_contracts.py`: 21 passed (including the malformed-metadata
  cases).
- Related backend set: 100 passed.
- Related served-browser set: 16 passed.
- Additional acceptance-owner tests (post-draft, scene handoff, Chapter-N planning, CLI
  handlers, status publication, drafting review): 163 passed.
- Roundtrip/import tests: 31 passed.
- The two known baseline tests: both failed on the pre-existing `seed-blueprint` action
  shape.
- Ruff, `node --check`, `git diff --check`, and the scoped repository check passed.
- The new browser test has a module-level `pytest.importorskip("playwright.sync_api")`; it
  passed locally with Playwright and will skip in L1.
- `knowledge-build` at `e3dd99c7`: 143 claims / 554 relations; all seven packs verified;
  continuity-context and adaptive-context complete; owner-ratification queue empty.
- Regenerated views matched committed bytes; all packs under 512 KiB (largest
  `forward-stages.json` 486,544 bytes).

## Baseline disposition

Both baseline tests fail identically at base `667572b7`; the test files and
`projections.py` are unchanged since that base, and `seed-blueprint` already existed. Under
the known-baseline-failure policy they do not block merge and must be reported as failures,
never as passing. A green hosted L1 run would require a separate authorized maintenance fix.
No Owner Confirmation was required.
