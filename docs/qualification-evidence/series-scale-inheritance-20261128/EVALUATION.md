# Series-scale inheritance increment: evaluation (2026-11-28)

Agent judgement and owner records, not an author or reader judgement. Nothing here is author-adopted. The Story Vision is the only author-fixed source.

## 1. Starting and current state

- Start: `origin/main` at `ff749988` (PR #657 merged).
- Branch: `feat/series-scale-inheritance`, worktree `.worktrees/series-scale-inheritance`.
- Owner commits: `abf788ff` (enabling capabilities), `0024ac61` (independent-review repairs). Evidence and design commits follow in this branch.
- Design decisions: `docs/design/2026-11-27-long-horizon-creative-synthesis.md`, section 15 (D1–D5), and section 15.5 (review repairs and recorded limits).

## 2. Enabling capabilities implemented

- D1, creative proposal set (`src/auteur/series/creative_proposals.py`): one content-addressed, noncanonical set of source-qualified proposals; a Book names the proposals it needs (`creative_proposal` refs). Relative placements are refused.
- D2, predecessor inheritance: a develop or a revision may name predecessor Books, whose accepted records enter the packet as `accepted_noncanonical_working_record` (`prior_book_element` refs); completion and apply refuse a predecessor that changed.
- D3, placeholder provenance: `CanvasItem.source_authority: operator_placeholder`. A placeholder is labelled in the packet, is never author source, is excluded from the Series architecture, the Studio mentor's disclosure and intentions, and cannot have its intention status set.
- D4, develop instruction version 2: states the owner rules the first answers were refused for; version 1 kept; new develop requests record `develop_instruction: 2`.
- D5, lineage through revision: applied revisions keep the inheritance their record carries (`book_apply_review` previously dropped it); each carried reference is reported as `continued`, `released` or `introduced`. A revision may newly engage creative proposals and predecessor records.

Tests: 86 focused tests in the increment's files pass; 219 tests across the mentor, intention and studio-architecture suites pass (after the review repairs).

## 3. The construction, as the owners recorded it

- Creative set: a fresh agent decomposed the Series construction into 23 source-qualified proposals (every section E item). The owner accepted all 23 on the first pass. Two relative placements (d-psg, d-hom) were recorded as Book placements, because relative placement is refused for creative proposals; the unresolved lists say so.
- Configuration for Book 2: a fresh investigator compared A (restore the token trajectory), B (the marked gap as primary) and C (combine). Selected provisionally: C, in restrained form. The investigator judged A's payoff to rest on history that no record holds, and B to be the fallback if the author closes Book 2 on the gap alone.

| Book | Route | Owner outcome | Refusals on the way |
|---|---|---|---|
| 1 | Holistic reconsideration (revision 1), engages d-drf, d-gap, d-led, d-bnd, d-isl | Applied; 19 elements added, 9 changed | 1 round (seven interpretation fields on agent-proposed elements); corrected by the same agent |
| 2 | Holistic revision (revision 1), configuration C, engages 12 proposals | Applied; 19 added, 7 changed | none |
| 2 | Holistic revision (revision 2), re-grounded on Book 1's three elements | Applied; cites `book-1#eng-waiting-debt`, `book-1#eng-marked-place`, `book-1#lr-absence-open-entry` | 2 rounds (derived claims grounded only in agent-proposed material; corrected) |
| 3 | Develop from Books 1 and 2 (19 predecessor refs), engages d-voy, d-inq, d-drf, d-isl; placeholder source | Accepted as working (63 elements) | 2 rounds (claim dependent on an author decision not marked conditional) |
| 3 | Repair revision 1, holistic: resolves a proximity contradiction, releases four citations | Applied | none |
| 4 | Develop from Books 1 and 2 (26 predecessor refs), engages d-opn, d-led, d-ctg, d-bnd; placeholder source | Accepted as working (61 elements) | 2 rounds (decision refs on open author decisions; dependent claims not conditional) |
| 4 | Repair revision 1, holistic: the heir closure rested on a Book 2 household that Book 2 does not contain; now unresolved | Applied | none |
| 5, 12 | Source relabelled as placeholders in the fork, so both are stale; not reconsidered | Stale | — |
| 6–11 | Not constructed | — | — |

Every refusal, its owner message, and the corrected answers are preserved under `refusals/`, `revisions/`, and `develops/`. The first Book 1 answer was overwritten in place by its agent's correction, so only the owner's refusal text preserves it; the record says so here.

## 4. Independent reviews

- Creative critic on Books 1–4 (`reviews/critic-creative-books-1-4.md`). Strongest objection: the chain inherits labels, not consequences; Books 3 and 4 were built from placeholders; most citations are not used by the events they govern; Book 4's one real closure rested on a Book 2 household that Book 2 does not contain. Repaired: that heir closure (Book 4 repair); the proximity contradiction (Book 3 repair). Not repaired: the removal test the critic proposes (re-develop each Book with each cited element withheld, and diff the staged events). Judgement: the chain carries labels more reliably than consequences; Book 2's citation of Book 1's debt is the clearest real dependency in the set.
- Implementation reviewer (`reviews/review-implementation.md`): one blocker, two major, twelve minor. Repaired (commit `0024ac61`): the blocker (placeholders disclosed as author working material by the Studio mentor); the apply-time predecessor check; the placeholder wiring test; the typed-edge target rule; digest verification on read; refusal of a placeholder intention write. Recorded as limits in design 15.5, not repaired: revision identity changed in place; lineage stored in the record, not the review; predecessor currentness not tracked after acceptance; provenance not transitive through predecessors; creative-proposal cycles accepted; the `author-fixed` source label passes to the packet unexplained; rollback boundary; test-wording weaknesses.

## 5. Validation

- Focused L1 (the increment's own tests): 86 passed.
- Studio, mentor, intention and studio-architecture L1 suites: 219 passed (after the final owner change).
- Wide non-browser L1 run (before the final review fixes): 1704 passed, 8 failed. The same 8 tests fail identically on a clean `origin/main` checkout at `ff749988`, so they are known baseline failures, not regressions: five wording assertions in Series focus, comparison, recomposition and repeated-focus CLI output.
- Served synthesis browser suite (L2 on the canvas/mentor boundary): see section 6.
- Not run: L3 full regression; release qualification; the served suite beyond the synthesis file.

## 6. Served check

The served synthesis browser suite (`tests/test_beginner_studio_synthesis_browser.py`) was run on the system Python with Playwright (`/c/python314/python.exe`; the project venv has no Playwright), in the foreground, at commit `0024ac61`: **8 passed**. An earlier background attempt was cut short by the shell and is not counted. This is an L2 check of the served synthesis path against the canvas and mentor changes; the served mentor and Book pages beyond that file were not run.

## 7. What this increment establishes, and what it does not

Establishes (owner-level, with tests and records): a Series construction can be carried into Working Books as source-qualified, noncanonical creative proposals, cited by reference and checked by the owner; a Book can inherit an accepted predecessor's record and be refused if that record changes; the inheritance survives a revision; a construction placeholder is never presented as the author's material on the Book, mentor, or intention surfaces.

Does not establish: that the inheritance changes what the later Books stage (the removal test has not been run); that any Book is artistically successful (no author or reader has evaluated the material); that Books 5–12 are developed; that the Series-level reflective checkpoints (mission item 19) were performed; that the culmination prerequisites are developed; that the counterfactual challenge was run; that the placeholders represent the author's intent (they represent the study's construction).

## 8. Instruction gaps the increment found, for the next versioned repair

- The develop instruction (version 2) does not state that a `derived` attribution requires an author source, so inherited claims grounded only in agent-proposed or predecessor material are refused on first pass (Book 2, round 2).
- The revision instruction is not versioned; its identity changed in place (design 15.5).
- The author-fixed source label on creative proposals is passed to the packet without an instruction.

## 9. Next frontier (not authorized in this increment)

1. The removal test for Books 3 and 4: withhold each cited Book 1 or 2 element and diff what the Book stages.
2. Reconsider Book 5 and Book 12 against the carried inheritance; relabel the source as a placeholder only with the author's knowledge.
3. Build Books 6–11 through the same route, and perform the Series-level checkpoint at Book 5.
4. A versioned repair of the instruction for the `derived` rule and the revision rules.
