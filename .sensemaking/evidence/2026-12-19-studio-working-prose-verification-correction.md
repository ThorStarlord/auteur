# Studio working-prose bridge - verification wording correction (2026-12-19)

This file corrects two summary inaccuracies identified by the post-repair independent review
at head `e3dd99c7`. It does not change code, tests or the repair commit
`285916f67da03fef292a9af74de6c894e92bbaca`.

## Corrections

1. **Malformed-metadata count.** The repaired implementation relies on the pre-existing
   parametrized contract test `tests/test_beginner_prd_history_contracts.py`. That file has
   21 tests total; six are the malformed-metadata parameter cases (`null`, `[]`, broken JSON
   and invalid `candidate_sha256` values). The repair did not add a new malformed-metadata
   test. The accurate statement is: the pre-existing malformed-metadata contract cases now
   pass again; the contract file passes 21 tests.
2. **Hosted L1 is not a green gate on this base.** The optional validation workflow adds
   every non-browser `tests/test_beginner_*.py` when any `src/auteur/beginner/*.py` changes.
   This branch changes those files, so a run selected with the actual PR base
   `667572b734353dc288d954b0b3cc78f5ba614b91` includes two known pre-existing baseline
   failures (`tests/test_beginner_premise_to_chapter2_simulation.py` and
   `tests/test_beginner_synthetic_walkthrough_claims.py`). It will also skip the new browser
   test in L1 because the `[dev]` extra does not install Playwright. The run must be
   dispatched with the actual PR base, not the default parent of a knowledge commit, and its
   result must be reported as run, not as green. Under Auteur's known-baseline-failure policy
   the two unrelated failures do not block merge. A green hosted L1 would require a separate
   authorized maintenance change to those two stale tests.

## Reviewed status

The post-repair review is recorded as `devstate:594850aca831ae9a66ed1092` (standing
reviewed, superseding the initial blocked review `devstate:530fa267fa99867b535b35db`). It
found no remaining High or Medium code or product-boundary defect. The low accuracy items
above are corrected in this file and in the superseding verification and selection records.

## Verification counts retained

- Focused feature/Series/browser set: 21 passed (11 Series, 9 application, 1 served browser).
- `tests/test_beginner_prd_history_contracts.py`: 21 passed total, including six
  malformed-metadata cases.
- Related backend set: 100 passed.
- Related served-browser set: 16 passed.
- Post-repair reviewer's additional acceptance-owner tests: 163 passed.
- Post-repair reviewer's roundtrip/import tests: 31 passed.
- The two known baseline tests remain failing at base and on this branch.
