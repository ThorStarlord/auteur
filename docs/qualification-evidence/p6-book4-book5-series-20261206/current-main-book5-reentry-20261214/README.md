# Current-main Book 5 re-entry

**Observed source:** canonical main `f2b002f7c87dcd40b3e32bb35048ef8c71e88f46` on 2026-12-15. Product source and tests match code baseline `72a2a3bfd99fe017f7fa29fd67ea118e77676b27`.

This bounded replay reuses the retained, accepted three-Chapter *Before the Strip Turns* project at `../book5-project/`. It copied the project to a disposable temporary directory, ran current-main commands in fresh Python processes, and wrote exports only to that copy. No accepted narrative state or source manuscript was changed.

## Observed operations

Using `PYTHONPATH=src` and Python 3.14.3:

1. `python -m auteur.cli status --project <copy> --json` reopened the identity, three planned/accepted Chapters, six accepted Scenes, completed Book reconciliation, accepted Book revision 2, and the prior completion and acceptance records. It initially identified the retained HTML-only publication as stale.
2. `python -m auteur.cli publish --project <copy> --format html,epub --output-dir <copy>/exports-current-main` regenerated both formats through the current publisher.
3. A second `status --json` reported publishing complete with HTML and EPUB, no workflow blockers, and no stale items.
4. `python -m auteur.cli workflow status <copy> --json`, run as a separate fresh process, reported all workflow stages complete.
5. The current Book reconciliation completion and acceptance inspection commands loaded the persisted records successfully. The full outputs are retained beside this note.

The source identity SHA-256 is `51385e0edf6c8e3b8fcb2bf311ab55b05bba28a1afa69442b762fa64d9f11e22`. The regenerated HTML SHA-256 is `5c09915611189954c4c856b519d975cfd4d85a1dad0ef25dcefac8d3340906f0`; EPUB is `ba79e739c9aff7e44d2ab7545ce851908869452a8f39b7109a7b5071f37a7552`.

## Series re-entry boundary

The preserved P6 Series project was also copied to a separate disposable directory. Current-main `series journey accepted-facts <copy> --book 7 --detail` reopened the accepted facts and current source receipts through Book 6. The existing `map` and `review` commands declined Book 7 work with “An explicit Book 7 planning intent is required”. No Book 7 intent was added: the Series owner's author-intent precondition is functioning, and extending this Series solely to satisfy an evidence row would not be a worthwhile creative decision.

## Claim limit

This shows current-main re-entry into a previously accepted Book, current-main status/reconciliation record reading, fresh export, and accepted Series-history availability. It does not replay the earlier creative edit or Book acceptance lifecycle on this head, test stale-request refusal, establish a Book 7 direction, exercise the browser, or qualify M6 or a release. Each CLI invocation emitted the existing Pydantic warning that `StructuredConstraint.schema` shadows a parent attribute; commands completed successfully except for the expected Book 7 map/review precondition responses.

## Later product-code replay — 2026-12-16

The same retained three-Chapter Project was copied again and exercised using product-code baseline `a38a8a229c361942f8253185b9ddee0bb3cd3f7a` (current canonical main `3ddd1c27efb1c9982a2273944b9e0779abdf28a5`; the isolated workspace's `src/`, tests, and packaging match that product-code baseline). The current source reopened all three accepted Chapters, six accepted Scenes, the accepted Book v2, and the completed Book reconciliation. Its initial status reported no stale narrative artifacts or workflow blockers; only the old HTML-only publication was stale.

The existing Book owner composed a fresh **working** Book candidate from the three accepted Chapter Expressions and the already accepted title, *A Count for This Week*. The candidate's complete marked manuscript matched the retained accepted Book v2 byte for byte (`b951670c...`). It remained working; no additional acceptance was recorded. The current publisher regenerated HTML and EPUB. A separate fresh-process status then reported every workflow stage complete, with no stale items or blockers. Eight advisory Structure warnings and the existing Pydantic warning remained visible.

Exact source, acceptance and completion identities, commands, outputs and hashes are in [the current-code replay record](current-code-a38a-reentry-20261216.json). The original recorded editorial choice changed the Book title from *Before the Strip Turns* because the reveal turns on the count interval; it left all three accepted Chapter texts, Book Direction and Story Identity unchanged. This current-source replay demonstrates re-entry, current Chapter-to-Book composition, exact accepted-content recovery, and local export. It does not recreate the earlier Chapter review or title decision, rerun critics, accept the new working candidate, exercise the browser, or establish human usability or M6 completion.

## Later product-code replay — 2026-12-16

The same retained three-Chapter Project was copied again and exercised using product-code baseline `a38a8a229c361942f8253185b9ddee0bb3cd3f7a` (current canonical main `3ddd1c27efb1c9982a2273944b9e0779abdf28a5`; the isolated workspace's `src/`, tests, and packaging match that product-code baseline). The current source reopened all three accepted Chapters, six accepted Scenes, the accepted Book v2, and the completed Book reconciliation. Its initial status reported no stale narrative artifacts or workflow blockers; only the old HTML-only publication was stale.

The existing Book owner composed a fresh **working** Book candidate from the three accepted Chapter Expressions and the already accepted title, *A Count for This Week*. The candidate's complete marked manuscript matched the retained accepted Book v2 byte for byte (`b951670c...`). It remained working; no additional acceptance was recorded. The current publisher regenerated HTML and EPUB. A separate fresh-process status then reported every workflow stage complete, with no stale items or blockers. Eight advisory Structure warnings and the existing Pydantic warning remained visible.

Exact source, acceptance and completion identities, commands, outputs and hashes are in [the current-code replay record](current-code-a38a-reentry-20261216.json). The original recorded editorial choice changed the Book title from *Before the Strip Turns* because the reveal turns on the count interval; it left all three accepted Chapter texts, Book Direction and Story Identity unchanged. This current-source replay demonstrates re-entry, current Chapter-to-Book composition, exact accepted-content recovery, and local export. It does not recreate the earlier Chapter review or title decision, rerun critics, accept the new working candidate, exercise the browser, or establish human usability or M6 completion.
