# Studio working-prose Chapter 1 bridge - build evidence (2026-12-19)

Repository: `ThorStarlord/auteur`
Cycle 1 base: merge commit `667572b734353dc288d954b0b3cc78f5ba614b91` (PR #864)
Cycle 2 branch: `claude/auteur-studio-prose-cycle2`
Feature commit: `d769d41d83c9643eb40fa6e49fc3f648a0d40163`
Stale-test maintenance commit: `9c1f0baab8c596fac54f623084a71cd19b9d7bfe`

## Consumed Cycle 1 records

- `adaptive:5f0b1bf04346850644ac92a1` - active Adaptive #1 selection
- `stage:9edf561fe172617e99cf0192` - active Stage 5 development roadmap
- `stage:dc011d955c32f5c24e869d7f` - active Stage 4 product architecture
- `stage:fad1131b6e63bd0127b55733` - active Stage 3 product design
- `devstate:a9efdbbd35f150ff014d846e` - Stage 3 design adequacy
- `devstate:304715e7b56966820a526f1c` - Stage 4 architecture alignment
- `stage:cf785b01d4830eea3b9ae8c0` - active Product Definition
- `devstate:21492db45cebdff435c1244f` - Product Definition established
- `devstate:99664843ebb0f208d5c72d91` - Development Roadmap established
- `devstate:0da058eaa760b97f3b7b1218` - Stage 1 owner-intent re-check
- `intent:0b84fabf09a5fd2cd6412603` - owner's direct wording and next-priority statement
- `devstate:914ccff6a9de09a062dc617b` - final Cycle 1 fresh-context review state

## Implementation

The implementation is real product code in the existing Beginner owners. It does not add a
semantic layer, a canonical store, a new acceptance owner or a generation backend.

- `src/auteur/beginner/chapter_generation.py`: the existing imported-draft staging path now
  accepts optional extra import-source metadata and planning identity. Its `import_source`
  identity includes the extra fields; its metadata records `planning_fingerprint`; reserved
  base fields cannot be replaced; idempotency rejects a previously staged import with a
  different planning identity.
- `src/auteur/beginner/drafting.py`: adds `stage_studio_working_prose_draft`. It validates
  book scope, a selected scene, non-empty exact content, the seeded Blueprint and a
  project-local immutable source-manifest sidecar; writes the accepted Chapter 1 outline
  through the existing continuation-to-outline/Project path; and stages the exact Studio
  content through `stage_imported_chapter_revision` with manifest, scope, Canvas revision,
  item and content provenance plus planning identity.
- `src/auteur/beginner/application.py`: adds
  `stage_studio_working_prose_draft` as an explicit workspace command. It uses the existing
  `_chapter_generation_inputs` gates (accepted Story Identity and Structure, accepted
  Chapter 1 and Scene plans, current draft handoff, seeded Blueprint, source-manifest
  currentness), rejects non-book snapshots and already accepted Chapter 1, and leaves the
  draft unaccepted.
- `src/auteur/beginner/server.py`: registers the new
  `use-studio-working-prose-draft` command.
- `src/auteur/beginner/post_draft.py`: exposes `import_source` and `planning_fingerprint`
  in `DraftReviewProjection`; before the Existing Keep-this-draft acceptance proceeds, an
  imported draft is checked for current import source and current planning/upstream
  fingerprint. The existing acceptance owner remains the acceptance authority.
- `src/auteur/beginner/browser/app.js`: the Project source panel shows the book-scope
  Studio working-prose action when the existing planning and Blueprint gates are current,
  explains why it is unavailable otherwise, and opens the existing Chapter review after
  staging. The Chapter review displays the working draft source and full provenance.
- `tests/test_beginner_studio_working_prose_draft.py`: focused application tests for the
  new command, provenance, existing acceptance, stale-source refusal, changed-planning
  refusal and chapter-scope refusal.
- `tests/test_beginner_studio_working_prose_draft_browser.py`: served-browser test of the
  source-panel action and review provenance.
- `tests/test_series_productization.py`: owner-directed maintenance updates the two stale
  wording assertions to the existing author-readable Series output. No Series product output
  changed.

## Limits carried by this implementation

- Only book-scope source manifests with recognized source organization can reach the
  accepted Chapter 1 planning state; chapter, series, universe and scene manifests remain
  outside this slice.
- Only Chapter 1 working-prose staging is implemented; later-Chapter handoff is open.
- The source is the current immutable Studio snapshot, not complete working-prose revision
  history, in-place snapshot refresh or snapshot lineage.
- The Blueprint must already be seeded through the existing owner.
- The acceptance freshness check covers the Beginner Keep-this-draft path
  (`accept_latest_chapter`); the separate direct CLI `handle_accept` path is not changed.
- The draft remains working and unaccepted until the author uses the existing acceptance
  path. No narrative state is accepted by staging.
