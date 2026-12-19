# Studio working-prose bridge - repair and re-verification (2026-12-19)

Reviewed pre-repair head: `70f87e74`
Repair commit: `285916f67da03fef292a9af74de6c894e92bbaca`
Repository: `ThorStarlord/auteur`

## Repair applied after the independent Cycle 2 review

1. **Malformed review metadata crash fixed.** `project_draft_review` now resets the
   metadata value to an empty object when parsing/validation fails. The existing
   `tests/test_beginner_prd_history_contracts.py` malformed-metadata cases pass again. The
   new `import_source` and `planning_fingerprint` fields are therefore safe for `null`, `[]`
   and malformed JSON metadata.
2. **Acceptance freshness now lives in the acceptance owner path.** The shared guard
   `assert_imported_draft_current` checks an imported draft's current import source and
   current upstream/planning fingerprint. `accept_latest_chapter` keeps its early refusal for
   the Keep-this-draft path; `handle_accept` also calls the guard before writing `final.md`,
   so the documented direct CLI acceptance path cannot keep a stale imported draft. The
   Keep-this-draft owner path holds the existing chapter-review lock; the direct CLI path was
   already outside that particular lock and remains so, but the import/planning refusal now
   happens at the acceptance owner.
3. **Crash reconciliation preserved.** `accept_latest_chapter` now computes the
   started-receipt/matching-`final.md` reconciliation condition first and skips the source
   guard when the final already matches the candidate. A crash after the owner wrote the
   matching final can reconcile even if the source changed afterward.
4. **Idempotency semantics corrected.** Same source and same planning identity is idempotent
   and returns the existing imported draft. The Studio adapter includes the planning
   fingerprint in `import_source`; a changed planning identity therefore creates a new
   imported draft candidate rather than being rejected. The earlier build evidence statement
   that "idempotency rejects a previously staged import with a different planning identity"
   is superseded by this correction. New tests cover repeated staging and changed-planning
   staging.
5. **Blueprint wording corrected.** The check is that the existing Blueprint file is present;
   the broader native gates (accepted Story Identity and Structure, accepted Chapter 1 and
   Scene plans, current draft handoff, recognized source organization) come from the
   existing `_chapter_generation_inputs` path. The earlier "seeded Blueprint" wording is
   interpreted as this presence gate, not as a new provenance check.
6. **Planning-fingerprint limit recorded.** The draft records and displays the planning
   fingerprint, but the acceptance helper recomputes the current upstream fingerprint rather
   than independently recomputing the session handoff fingerprint. The acceptance endpoint is
   not session-scoped; the Beginner continuation guards prevent planning changes while a
   draft exists and the source is bound through the current accepted inputs. This is a
   known, low-risk limitation rather than a claim that the handoff fingerprint is directly
   recomputed at acceptance.
7. **Review-source staleness remains an acceptance-time refusal.** The review projection still
   derives `stale` from the upstream fingerprint only; a changed import source is surfaced
   when the author attempts to keep the draft, at which point the acceptance guard refuses
   it. The reviewer considered this non-blocking.

## Verification after repair

- Focused feature/Series/browser set:
  `python -m pytest -q tests/test_series_productization.py tests/test_beginner_studio_working_prose_draft.py tests/test_beginner_studio_working_prose_draft_browser.py`
  -> `21 passed` (11 Series, 9 application, 1 served browser).
- Malformed-metadata regression (`tests/test_beginner_prd_history_contracts.py`): `21 passed`.
- Related backend regression set (source outline, beginner continuation/draft handoff,
  Chapter generation and Series): `100 passed`.
- Related served-browser regression set (Studio source integration, post-draft and the new
  served Studio feature test): `16 passed`.
- Ruff on all changed Python/test files: passed.
- `node --check src/auteur/beginner/browser/app.js`: passed.
- `python scripts/check.py --skip-pytest --ruff-paths` with the changed paths: passed.
- `git diff --check` and Python compilation: passed.

## Baseline failures and hosted L1

Two unrelated failures are present at Cycle 1 base `667572b7` and remain unchanged:
`tests/test_beginner_premise_to_chapter2_simulation.py` and
`tests/test_beginner_synthetic_walkthrough_claims.py`. They expect the pre-Blueprint-step
available action shape. They were not changed by this branch. The optional L1 job includes
all non-browser `tests/test_beginner_*.py` files because the branch changes
`src/auteur/beginner/*.py`, so those two baseline failures are expected to remain visible in
that job. The PR reports the hosted run exactly rather than hiding them.
