# Implementation review: series-scale-development (feat/series-scale-development vs main)

**Verdict: REQUEST-CHANGES**

Findings: 1 High, 2 Medium, 7 Low.

## Findings

### 1. High: every synthesis request changes identity, including requests that use neither new feature

- **File and hunk:** `src/auteur/beginner/studio_architecture_synthesis.py`, `_packet_for` (diff lines 276-283). The hunk adds `prospective_placements` and `culmination_origin` to the user packet with no condition.
- **Evidence:** the request body is built from `packet.user` (source lines 497-499). The candidate id is `_digest({"settings": settings, "user": user_text})` (source line 517), so any change to `user_text` changes the identity. The file's own rule says optional keys are added "so that requests ... keep their identities" (diff lines 319-320, source lines 490 and 513). This hunk breaks that rule.
- **Failure scenario:** after upgrade, the author re-prepares an identical synthesis (same question and developments, no horizon, no origin). A new request folder is created. `_standing` (diff lines 393-395) then marks the earlier completed synthesis "superseded". Existing answers stop reading as current without any author action.
- **Test gap:** `test_the_same_inputs_with_the_same_horizon_prepare_the_same_request` compares requests only within the new code. No test pins a pre-change request sha, so this goes undetected.
- **Fix:** add both keys only when used. Make the placement requirement an unconditional validator rule in `_placement_problems` instead of a payload field.

### 2. Medium: an element that cites a Series proposal is classified as author source when it also cites author source

- **File and hunk:** `src/auteur/series/working_book_architecture.py`, `_inherited_provenance` (diff hunk at 474-480; source lines 469-480).
- **Evidence:** `author_grounded` is tested first (source lines 469-472, 475-476). An inherited element with one visible `source_item` and one `series_proposal` ref gets basis `author_source` and `author_grounded` True. The proposal citation appears in no output.
- **Failure scenario:** a Book element rests partly on a noncanonical Series proposal and is reported as author-grounded. This is the case the invariant "a proposal must never be classified as author source" is meant to catch.
- **Note:** the `series_node` branch (source line 477) uses the same precedence, so the new branch copies an existing pattern. The test `test_a_carried_proposal_is_reported_as_a_synthesis_proposal_and_never_as_author_source` covers proposal-only refs, not mixed refs.
- **Fix:** give mixed grounding its own basis, or check `series_proposal` before `source_item`, and add a mixed-ref test.

### 3. Medium: the instruction contradicts the validators on Book numbers under a horizon and on proposed stages in existing Books

- **Instruction (diff lines 251 and 259):** "every Book number and range end must lie within 1 to H"; "Every proposed stage states its placement"; "A proposed stage never names a Book in that field".
- **Validator:**
  - `_placement_problems` (diff lines 362-371) bounds placements only. An existing-Book stage's `book` is checked only for membership in the existing Books (source lines 631-633), never against H.
  - Placement is required only when `horizon == "proposed_book"` (diff lines 365-366). A stage with basis `proposed` and horizon `existing_book` needs no placement.
  - The `book` field is blocked only when `horizon == "proposed_book"` (source lines 634-635). A proposed existing-Book stage with a valid Book number passes.
- **Failure scenario:** the author declares a horizon of 12; an existing Working Book 24 is accepted. The page then shows "Declared Series horizon: 12 Books" and "Every placement below lies inside it" (browser JS, the `renderTrajectory` hunk) above "Book 24", and the page text is false.
- **Fix:** bound existing-Book numbers against H in `_check_answer`. Align the instruction with the validator on whether a proposed existing-Book stage needs a placement and whether it may name a Book.

### 4. Low: a revision cannot keep a Series-proposal citation carried from the Book's develop

- **File and hunk:** `working_book_architecture.py`, `_check_references` (diff lines 483-498, default `frozenset()`), `book_complete` (diff lines 591-598), `book_prepare` (diff lines 514-515).
- **Evidence:** `proposal_refs` comes only from the develop packet. Revision packets carry no `series_proposals`, and `book_prepare` refuses proposals on revisions.
- **Failure scenario:** a Book developed with proposals carries `series_proposal` refs in its artifact. A revision that keeps one is refused. The refusal is loud and does not corrupt data.
- **Test gap:** `test_proposals_are_refused_on_a_revision_request` checks only the prepare-time refusal.
- **Fix:** resolve carried proposal ids in revision packets, or require revisions to drop them and test that path.

### 5. Low: the declared horizon is silently truncated or misread

- **File and hunk:** browser JS, `declaredHorizon()` (diff lines 86-90), `parseInt(view.horizonBooks, 10)`.
- **Failure scenario:** `12.5` becomes 12, and `1e1` (which a number input accepts) becomes 1. The server validates only the parsed integer. Placements are then checked against a horizon the author did not enter.
- **Fix:** use `Number()` and an `Number.isInteger` check, and show an error on a non-integer.

### 6. Low: a whitespace-only culmination with an origin selected is refused

- **File and hunk:** browser JS, `prepare()` (diff line 102).
- **Evidence:** the guard `!view.culmination` runs on the untrimmed value. The server strips the text (`culmination_text = (culmination or "").strip() or None`, source) and refuses an origin without culmination text (diff lines 309-311).
- **Failure scenario:** the author types spaces in the culmination and selects an origin. The request fails with "a culmination origin is recorded only with a named culmination", which the author cannot explain.
- **Fix:** trim in the JS guard.

### 7. Low: the follow-up provenance path is reachable only through the API, and the UI label for it is dead

- **Evidence:** the page sends `culmination: null` on a follow-up (browser JS line 302). The culmination and origin controls sit inside `if (!view.followUp)` (browser JS line 203). So `changed_in_follow_up` and a follow-up origin cannot come from the page.
- **Affected code:** `ROLE_LABEL.changed_in_follow_up` (diff lines 24-25) is never shown. `test_a_follow_up_that_changes_the_culmination_is_marked_changed_in_follow_up` passes an origin on a follow-up that the UI never sends.
- **Fix:** expose the path in the UI or remove the dead label and narrow the test.

### 8. Low: proposal packet order depends on caller order

- **File and hunk:** `working_book_architecture.py`, `_series_proposals` (diff lines 521-560) and `_prepare_develop` (diff lines 572-574).
- **Evidence:** `syntheses` is emitted in input order, while `settings["series_proposals"]` is sorted (diff line 583).
- **Failure scenario:** the same set of proposals passed in a different order gives a different packet and candidate id. This affects identity, not verdicts, so it is Low.
- **Fix:** sort the proposals before building the packet.

### 9. Low: proposals can come from a superseded synthesis

- **File and hunk:** `working_book_architecture.py`, `_series_proposals` (diff lines 521-535).
- **Evidence:** it checks only that the request exists and has a result. It does not check the current/superseded standing the synthesis projection uses (`_standing`), or the Series revision the synthesis was built on.
- **Failure scenario:** a superseded proposal informs a Book after the owner has replaced the synthesis. Proposals stay noncanonical, so no invariant is breached.
- **Fix:** refuse superseded syntheses, or label them in the packet.

### 10. Low: several tests do not assert what their names say

- `test_origin_does_not_create_a_parallel_configuration_of_the_same_culmination` asserts that the two request shas differ, which means origin changes identity. The name says the opposite.
- `test_a_proposal_about_an_existing_book_is_still_a_proposal_and_creates_no_record` uses a `proposed_book` stage placed at Book 25, not an existing Book.
- `test_a_culmination_with_no_recorded_origin_says_not_recorded_and_is_not_assigned_one`: the helper drops the culmination when origin is None (diff lines 984-994), so the `not_recorded` branch (diff line 541) never runs. The test asserts `culmination is None`.
- `test_the_instruction_separates_...` ends with `or "placement" in system`, which passes for any text containing "placement". The placement rules are not asserted.
- `test_a_book_developed_without_proposals_has_no_proposal_section_and_no_proposal_identity` checks only key absence, not `candidate_id`.

## Checks that passed

- Placement models are discriminated unions with `extra="forbid"`, `strict=True`, and bounds of 1 to 60.
- The horizon check in `prepare_architecture_synthesis` rejects bools, non-ints and values outside 1 to 60; placements are checked against the horizon stored in the request payload, so the verdict is deterministic.
- A culmination origin is refused without a culmination and limited to the three values; `not_recorded` is only a derived default, never inferred.
- An existing-Book stage carrying a placement is refused (diff lines 368-369).
- A Book develop without proposals is byte-identical: `series_proposals` appears in the packet and settings only under `if proposals` (diff lines 572-573, 582-583), and the candidate id is unchanged.
- A revision can never accept a `series_proposal` reference: proposals are refused on revision (diff lines 514-515) and `_check_references` defaults to an empty set.
- Placement and provenance code writes no Book record; the new write adds only the `series_proposals` key to the develop record.
- Proposal-only items classify as `series_synthesis_proposal` with `author_grounded` False.
- The instruction now says `schema_version (2)`, matching `Literal[2]` (source line 159). Main said (1), so this fixes an existing contradiction.
- The page text is built with `el`, `createTextNode` and `option.value`; no `innerHTML` is added.
- `server.py` passes both fields through to `prepare_architecture_synthesis`, which validates them.
- Follow-up horizon is inherited, and the horizon and origin controls are hidden on follow-up, so no author input is silently discarded.
- `reset()` clears the new state (diff line 50).

## Not verified

- The `_check_references` error text against the regex `series_proposal reference`.
- The helpers `book_numbers`, `text_of`, `book_artifact`, `make_store` and `series_candidate`.
- The `labelledLine` helper and the `el` implementation.
- The shape of `prior_judgement`, and whether revision completion goes through `book_complete`.
- `_BOOK_SYSTEM`, which is not in the diff and may or may not list the reference kinds.
