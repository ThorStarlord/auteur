# Re-review: repair commit, series-scale-development

**Verdict: REQUEST-CHANGES**

Scope: the repair diff only, checked against `review-implementation.md`. That file records each finding and its Fix text but no author disposition wording, so each disposition below is judged against the finding's Fix text and stated failure scenario.

## Dispositions

- **Finding 2 (mixed provenance): repaired-as-claimed.** `working_book_architecture.py`, hunk `@@ -482,10 +482,15 @@`. The override runs after the existing basis chain and only when `author_grounded and proposal_cited` both hold. Author-only items keep `author_source`, proposal-only items keep `series_synthesis_proposal`, and every item gains `series_proposal_cited`.

- **Finding 3 (existing_book rules): repaired-as-claimed.** `studio_architecture_synthesis.py`, `_placement_problems`, hunk `@@ -578,6 +578,13 @@`. The new checks sit inside `if stage.horizon == "existing_book":`, so proposed_book stages skip them. Both refusal strings match the regexes in the tests. The instruction (hunk `@@ -181,7 +181,7 @@`) now agrees with the validator. The check lives in `_placement_problems` rather than `_check_answer` as the Fix suggested; the effect is the same.

- **Finding 5 (horizon parsing): not-as-claimed (partial).** Browser JS, hunk `@@ -286,8 +286,11 @@`. `Number()` replaces `parseInt`, so `12.5` and `1e1` are no longer truncated or misread. The Fix also asked for an `Number.isInteger` check and a client-side error; neither is present. Non-integers now reach the server, which the earlier review records as refusing them. A residual silent path remains (see New defect 2).

- **Finding 6 (whitespace culmination): repaired-as-claimed.** Browser JS, hunk `@@ -305,7 +308,7 @@`. Precedence is correct (`||` binds looser than `!`, and the conditional binds loosest). A whitespace-only culmination sends no origin. A valid culmination with an origin is unchanged.

- **Finding 8 (sorted proposals): repaired-as-claimed.** `working_book_architecture.py`, `book_prepare`, hunk `@@ -771,7 +776,8 @@`. The sort is applied before `_prepare_develop`, so the packet's `syntheses` order and the settings are both sorted. The new order test would fail on the pre-repair code, so it discriminates.

- **Finding 9 (superseded label): not-verifiable.** `_series_proposals`, hunks `@@ -785,8 +791,9 @@` and `@@ -796,8 +803,13 @@`. Labelling rather than refusing is repaired: no new refusal appears in the diff. The pointer key is not confirmed. The directory is named `latest_by_developments`, which suggests `developments_sha256`, yet the code prefers `configuration_sha256`. The origin test in the same diff shows prepared requests carry `configuration_sha256`, while the new test fixture sets only `developments_sha256`. So the branch real requests take is never exercised. A missing pointer is also labelled `superseded` rather than unknown.

## New defects

1. **Two new instruction assertions may not test the new rules.** `tests/test_architecture_synthesis_placement.py`, hunk `@@ -230,7 +246,8 @@`, `test_the_instruction_separates_...`. The assertions are `"prospective placement." in system` and `"an existing_book stage is a record, never a proposal" in system`. The visible instruction has "Prospective placement." and "An existing_book stage ..." with capital letters, and no lowercase match appears in the visible text. Either the assertion fails, or it matches unseen text unrelated to the new rule. The unchanged `"reader knowledge"` assertion has the same case issue, so the second possibility is more likely. Fix: assert the exact capitalised sentences.

2. **Horizon of `1e400` is silently dropped.** Browser JS, `declaredHorizon()`, hunk `@@ -286,8 +286,11 @@`. A number input accepts `1e400`. `Number` gives `Infinity`, `isNaN` is false, and `JSON.stringify` sends `null`. The server then sees no horizon, which is the silent substitution finding 5 describes. Fix: use `Number.isInteger(entered)` and return the raw text otherwise. Severity low.

3. **Weak assertion.** `test_an_existing_book_stage_may_not_be_a_proposal...` ends with `assert complete(store, wide, ...)`, which checks only truthiness. It does not fail on a wrong placement result. Severity low.

## Not checked

- Whether `grounding` (hunk 482) and `horizon` (hunk 578) are bound in the enclosing scope. Neither definition is in the diff, and no source was read.
- The pointer writer's key in the synthesis code (outside the diff). This decides whether finding 9's key choice is a defect.
- Whether `_placement_problems` runs for every answer.
- Tests in these files with `horizon_books=12` and an existing Book above 12 that the diff did not update, and exact-dict assertions on `items` that the new `series_proposal_cited` key would break.
- Findings 1, 4, 7 and the rest of 10 are not addressed by this diff. Their status is not assessed here.
- The `book_artifact`, `series_candidate`, `book_numbers` and `_BOOK_SYSTEM` helpers.
- No tests were run.
