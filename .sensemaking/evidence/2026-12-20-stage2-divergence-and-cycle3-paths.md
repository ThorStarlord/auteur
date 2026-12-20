# Stage 2 divergence and Cycle 3 path exploration (2026-12-20)

Target base: `80f762617863d82cdf14ae383f1257f4b8d85299` (main after PR #866).
Tool: `ThorStarlord/sensemaking-skills` at `f126a72a6177344d297b56582c88e3f41ea23554`
(PR #1429), installed project-scope; `skill-compat` COMPATIBLE.

## Verified code prerequisites

1. Chapter 2+ planning exists, outside the Beginner session continuation.
   `src/auteur/beginner/chapter_planning.py` plans any `chapter_index`
   (`prepare_chapter_plan`, `accept_chapter_plan`, `project_chapter_planning`),
   is served by `server.py`, and reads the selected Studio division per Chapter
   (`_studio_chapter_context`). `tests/test_beginner_premise_to_chapter2_simulation.py`
   reaches a ready Chapter 2 handoff with prior accepted Chapter 1 context.
2. The Studio working-prose bridge is hard-wired to Chapter 1 in two places:
   `application.py` refuses with "Studio working prose staging currently supports
   Chapter 1 only." and the session continuation refuses with "the Beginner
   continuation currently hands off Chapter 1". The imported-draft owner
   (`stage_imported_chapter_revision`) already accepts any positive `chapter_index`.
3. Studio working prose has no content history. `studio_store.py` keeps a single
   `revision` counter and overwrites content on each `apply`; only the immutable
   source manifest snapshot is retained. Revision history needs new storage.
4. Scope is a manifest field with book-only gates in `literary_formalization.py`,
   the Outline handoff ("source-derived Chapter organization requires a selected
   Book") and the prose bridge. Native scope would touch several owners.
5. No recorded human-author or creative-value evidence exists; every recorded
   claim ceiling excludes human usability and creative value.

## Stage 2 - candidate Product Definitions

Foothold (current, from `MISSION.md`): a local-first, author-agent narrative
compiler for any creator undertaking sustained long-form and long-series
development; beginners guided by default; experts keep CLI/artifact control.

- **P1 Agent-led narrative atelier (identity shift).** Auteur is primarily a
  creative workspace where the author and their coding agent explore in Studio;
  the compiler becomes a backend. Fits the owner's atelier direction but strains
  "the whole-story structure engine comes first" and the accepted-state owners.
  Deferred: reopen if author evidence shows most value is created in Studio and
  the compiler stages are skipped or felt as ceremony.
- **P2 Series continuity engine for experienced serial authors (beneficiary
  shift).** Narrow the served beneficiary to experienced authors running long
  Series; beginners become secondary. Code supports it (Series/Book owners,
  reconciliation) but it contradicts the ratified "beginners remain the intended
  default experience" and "expertise changes the support, not who the product is
  for". Deferred: reopen if the owner retires the beginner-default commitment or
  evidence shows beginners do not reach multi-Book work.
- **P3 Agent-facing narrative state substrate (boundary shift).** Auteur becomes
  deterministic schemas, validation and provenance that any agent drives; no
  author-facing UI ambition. Strongest code fit for the deterministic core, but
  drops the browser Studio and guided beginner experience the owner ratified, and
  makes "realized creative value" someone else's job. Rejected: reopen only if
  the owner withdraws the author-facing experience commitments.

Convergence: keep the current definition. None of the candidates is materially
better against current Owner Intent; P1 is the closest and is already partly
absorbed as the owner-authorized atelier direction. No identity shift, so no
pre-merge Owner Confirmation is required for Stage 2.

## Cycle 3 - development paths

- **C. Continue the Book from Studio (later-Chapter handoff) - #1.** Generalize the
  Studio working-prose bridge from Chapter 1 to the next planned Chapter using the
  existing per-Chapter planning owner and the existing imported-draft owner.
  Prerequisites mostly exist (items 1-2); work is a bounded adapter plus removing
  two Chapter-1 gates with freshness checks against the Chapter-N plan. It turns
  the Studio-to-Project priority into a sustained long-form loop, which is the
  Product Definition's core beneficiary need.
- **A. Native scope configuration.** Removes book-only gates (item 4) but touches
  several owners, gives no new writing capability alone, and no author decision is
  recorded as blocked by the label. Deferred.
- **B. Working-prose history and in-place refresh.** Needs new history storage
  (item 3) and a data-model decision; justified only once an author hits stale
  refusals. Deferred.
- **D. Real-author journey qualification first.** Run an end-to-end Studio ->
  Chapter 1 -> Chapter 2 journey with a real author to gather creative-value
  evidence (item 5). Strong fit with "realized creative value", but today the
  journey stops at Chapter 1, so it would mostly measure the gap C closes.
  Deferred, and recommended directly after C.
- **E. Chapter-scope and other non-Book source manifests.** Requires expanding
  source-bound planning and A's scope work; larger and less demanded. Deferred.
- **UI follow-on first** and **test-only cycle** remain rejected for this cycle.
