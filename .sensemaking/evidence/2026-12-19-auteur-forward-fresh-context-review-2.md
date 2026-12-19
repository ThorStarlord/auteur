# Auteur Forward/Adaptive fresh-context review 2 (2026-12-19)

Reviewed chain: the owner-resolved Studio-to-Project selection for Auteur
(head around `4dae3315`). Reviewer: a second independent fresh-context subagent using
`fresh-context-substantive-review-v1.md` (adversarial, architectural and
repository-semantic-steward scrutiny). The reviewer did not produce the chain and was not
the first reviewer.

## Verdict

The first review's five findings were substantively remediated, and projections and pins
verified. The reviewer would not merge PR 1 exactly as written: it required three
corrections. None was a Product Identity or Major Roadmap Direction challenge, so no new
plain-language Owner Confirmation was required if the producer narrowed to book scope.

## Required corrections

1. **Book-scope only.** Current source-bound outline/Chapter planning supports only a
   book-scope manifest with recognized source organization. `source_chapter_sections`
   returns nothing unless `manifest.scope == "book"`; the outline path then refuses a
   manifest with no supported source organization. A chapter-scope manifest could not reach
   the accepted Chapter 1 planning/draft-handoff state that the proposed bridge required.
   The slice must be narrowed to book-scope manifests, and chapter-scope support must be
   recorded as a larger future capability.
2. **Imported-draft provenance and acceptance freshness.** `stage_imported_chapter_revision`
   records only `run_id`, `source_ref`, `source_sha256` and `imported_content_sha256`; it
   omits the generated draft path's `planning_fingerprint`. `DraftReviewProjection` exposes
   no import provenance, and import-source freshness is checked at review but not at
   acceptance (`accept_latest_chapter`/`handle_accept`). The slice must surface the Studio
   provenance in the review/workspace presentation and record/recheck the accepted
   planning/handoff identity, or explicitly gate acceptance on a current review. It should
   pin `assert_import_source_current` and the metadata shape, not only function names.
3. **Record the earlier review.** The first fresh-context review was never recorded as a
   typed `developmental_state`. It must be added with actual critic roles, consuming the
   then-reviewed active Stage 5 record, and then this second review recorded after
   corrections.

## Non-blocking notes

- Stage 5 must include the accepted Chapter 1 outline write that Stage 4 relies on.
- The inherited adaptive-selection `object_id` is acceptable under the tool's predecessor
  identity rule and is documented in the friction log.
- The owner's literal selected option is the line-11 label; the line-15 description is the
  selected option's description, not an independent owner utterance. The owner-intent record
  attributes this correctly.

## Earlier findings confirmed remediated

The stale-test reclassification, removal of unsupported feature names, removal of the false
"independent review recorded separately" wording, inclusion of owner/status/vocabulary
evidence, and resolution of the competing manual roadmap were all confirmed. The two Series
tests still fail exactly as stale expectations; `tests/test_literary_formalization.py` passed
13 tests; the cited browser test passed; the focused import tests passed.

## Verification performed

`knowledge-build` at HEAD `4dae3315` returned `SEMANTIC_KNOWLEDGE_INDEXED` with 114 claims
and 354 relations; continuity-context and adaptive-context returned nontruncated results
with an empty owner queue; forward-render, adaptive-render and continuity-render checks
returned current; the worktree remained clean.
