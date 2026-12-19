# Studio working-prose Chapter 1 bridge - verification evidence (2026-12-19)

Repository: `ThorStarlord/auteur`
Cycle 1 base: merge commit `667572b734353dc288d954b0b3cc78f5ba614b91` (PR #864)
Feature commit: `d769d41d83c9643eb40fa6e49fc3f648a0d40163`
Stale-test maintenance commit: `9c1f0baab8c596fac54f623084a71cd19b9d7bfe`

## Focused verification

Command:
`python -m pytest -q tests/test_series_productization.py tests/test_beginner_studio_working_prose_draft.py tests/test_beginner_studio_working_prose_draft_browser.py --tb=short`

Result: `17 passed`.

This covers the two owner-confirmed stale Series assertions after reconciliation, the new
application tests for exact Studio prose staging, review provenance, existing acceptance,
stale-source refusal, changed-planning refusal and chapter-scope refusal, and the served
browser action through the source panel into the existing Chapter review.

## Related backend regression

Command:
`python -m pytest -q tests/test_host_agent_source_outline.py tests/test_beginner_story_development_application.py tests/test_beginner_chapter_generation_handoff.py tests/test_chapter_generation.py tests/test_series_productization.py --tb=short`

Result: `100 passed`.

## Related served-browser regression

Command:
`python -m pytest -q tests/test_beginner_studio_integrated_creative_architecture_browser.py tests/test_beginner_post_draft_browser.py --tb=short`

Result: `15 passed`. Windows emitted the existing local server client-disconnect traceback
during teardown; pytest exited 0 and no test failed.

## Static and repository checks

- `node --check src/auteur/beginner/browser/app.js`: passed.
- `python -m ruff check` on all changed Python and test files: passed.
- `python scripts/check.py --skip-pytest --ruff-paths` with the changed paths: passed
  (validators, vendored contract, release scope, and Ruff).
- `git diff --check`: passed.
- `python -m py_compile` on the changed Python modules: passed.

## Limits and not-run checks

- The full Auteur test suite was not run locally; the broader beginner non-browser suite
  is expected to run in the optional hosted L1 job.
- The new served browser test runs locally where Playwright is installed. The optional L1
  workflow does not install Playwright, so that changed browser test may be skipped in the
  hosted job; the backend and application tests run there.
- The optional hosted validation run is dispatched separately for the PR head. Its result
  is reported in the PR and final report, not in this pre-CI evidence file.
- No human usability, comparative creative value, release qualification or full
  Chapter/Book acceptance qualification is claimed.
