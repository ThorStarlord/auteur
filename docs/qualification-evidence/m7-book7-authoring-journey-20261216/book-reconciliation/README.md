# Book 7 source-grounded Book reconciliation

This record preserves a disposable four-Chapter authoring journey for *The Light Behind the Fold*. Its source is the retained [punctuation revision](../../m7-book7-authoring-journey-20261215/native-chapters/book-expression/punctuation-revision.md), SHA-256 `3198f4bc3ff338c359b2aa46e549ab2708f61b8d5adf6a8c5a0813bc5ee8b362`.

## What changed

Inspection against Book Expression v002 surfaced two Chapter-local differences: Chapter 1 carried a trailing `---` as Chapter prose even though the Book owner also emitted a Book separator; Chapter 2 retained question-mark substitutions where the source has quotation and apostrophe characters. The manuscript markers attributed both changes to their Chapters. No prose moved between Chapters.

The old reconciliation heuristic treated any two modified Chapters as a cross-boundary move and blocked routing. The bounded correction now requires a distinctive, unchanged paragraph of at least 60 normalized characters to disappear from one Chapter and appear in another. The known moved-paragraph case remains unresolved. Independent Chapter edits route through their marked owners.

The exact retained manuscript was inspected again against Book Expression v002. Both Chapter findings routed to their Chapter owners and their complete candidates were staged using the existing import and draft-promotion path. Chapter 1's review and acceptance changed the upstream fingerprint, so Chapter 2's earlier review was correctly treated as stale. The same Chapter 2 candidate was imported again and received a fresh critic request against the current predecessor context.

Both exact candidates passed all five Chapter critics with empty findings. In a disposable Project, the Chapter owner accepted them, their accepted prose was carried through Chapter Expressions v003 and v002, and the Book owner composed Book Expression v003. Its inspection against the retained source reported no Chapter, Book, or unresolved findings. The simulated author explicitly accepted that Book; a new process reopened it as fresh.

The only literary-material changes were removing the duplicated Book divider from Chapter 1 and restoring punctuation glyphs from the retained source in Chapter 2. The existing ending and all four Chapters remain intact.

## Claim limits

- All Chapter and Book acceptances belong to a disposable simulated-author Project. The retained manuscript and canonical narrative state were not changed.
- The source Project loaded with the existing schema-v0 compatibility warning.
- This is local integrated product exercise, not human usability evidence, release qualification, or an M6 completion claim.
- Movement detection currently recognizes unchanged paragraphs of 60 or more normalized characters. A paragraph substantially changed during movement may not trigger the unresolved warning; marker-based Chapter candidates still require Chapter review and explicit author acceptance.

See [run-report.json](run-report.json) and [MANIFEST.json](MANIFEST.json) for exact identities and retained owner artifacts.
