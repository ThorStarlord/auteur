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

## Local publication

The supported `auteur publish` owner exported the accepted `book_01:expression_v003` to [HTML](exports/book.html) and [EPUB](exports/book.epub) in the disposable Project. Snapshot `pub_9b78c4c239bd807f` records all four Chapters. The publisher run, source identity and exact artifact hashes are retained in `run-report.json` and `MANIFEST.json`. The Windows Project's source Markdown used CRLF; its tracked copy is normalized to LF. Both byte hashes and the relationship are recorded so the source is not misrepresented as byte-identical. This local export does not create Book reconciliation completion or canonical narrative state.

## Served Studio re-entry

On canonical main `660e3fb03670d2b8f9a9814a45bc608ae49598dc`, a fresh headless Chromium session opened the disposable reconciliation Project in the served `studio.html` workspace. The saved canvas list was empty; Studio created a new blank working canvas, then restored read-only Book orientation from the Project's existing narrative state. The visible orientation was `Chapter 5 · Working`, with “Next: Write Chapter 5”; the Book progress API reported four accepted Chapters, 25 planned Chapters, accepted Book Expression revision 3, and local publication readiness. There were no page errors. No Chapter, Book, or Expression content was written or accepted by this interaction.

This verifies served re-entry into the existing Book orientation, not human usability or a decision to continue with Chapter 5. The 25-Chapter estimate remains working Project structure; no fifth-Chapter placement or intention was selected, and this exercise does not establish M6 completion.

The manifest records retained repository SHA-256/byte counts alongside the original disposable-run artifact measurements, because Git normalizes text line endings. For Book v003, the original Windows Project file hash remains `c4ffcab1198a253915856f403aa0fc6a1d38f8c555aa0f3f52a2153cbfc8b8cb`; the LF-normalized retained manuscript and publisher source hash are `fde6b703431ea25b089b3032c4eb91151985598e97586dd2dff1837c2f05156b`.


## Independent whole-Book reception

A blind reader received the accepted Book v003 text only, without the retained source, author notes, prior readings, or product evidence. The copy contained 4,687 words and has SHA-256 `f86aca5f465754ba1cbbd328f31a4c79e20343a14ce0a6a8501e8f2d49ee9916`; the source Book manuscript is `fde6b703431ea25b089b3032c4eb91151985598e97586dd2dff1837c2f05156b`.

The reader found the four-Chapter progression legible: the hinge establishes movement but not a person or time, and viewpoint and light alter the image. Inez's notes and requests for permission keep the inquiry fair. Mara's repair and Tomas's shadow craft each have a distinct purpose; Tomas's brief shadow alignment has its own bounded arc without becoming evidence about the hinge. The ending earns its restraint by resolving what Inez can establish while leaving the screen's history open. The reader found no consequential continuity break and recommended preserving the current structure.

The reader initially reported mojibake in dialogue punctuation. Direct UTF-8 inspection of the exact blind copy confirmed the stored quotation marks (U+201C/U+201D) and apostrophes (U+2019) are correct; the file contains no Unicode replacement characters. The apparent corruption was a display-encoding artifact, so no text change was warranted. This is independent reception of this exact accepted working Book; it does not establish human usability, audience effectiveness, canonical narrative state, or M6 completion.
