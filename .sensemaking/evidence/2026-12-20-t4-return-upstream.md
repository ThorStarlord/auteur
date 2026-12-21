# Return upstream: Chapter 2 is not blocked without C (2026-12-20)

Recorded by the active coding agent from the owner's chat message, after the
owner read the global long-horizon Owner Decision and Roadmap Brief (tool
`sensemaking-skills` 80c52379, Stage 5 multi-horizon and Adaptive diagnostics).

Owner decision: choose T4 and supersede the Cycle 3 path C selection.
Next step: T4 Step 1, an owner-run real writing session through the native route for Chapters 1, 2 and 3.
No product code changes until the owner returns real writing notes from T4 Step 1.

## Broken premise

PR #867 selected C on the premise that a Studio Book cannot continue past Chapter 1 without the later-Chapter Studio prose bridge.
Code on main 48c61c3b shows Chapter N is already reachable without C: Chapter 2+ planning uses accepted prior-Chapter context.
`src/auteur/beginner/chapter_generation.py` accepts a Chapter-N plan whose provenance kind is `accepted_prior_chapter_context`.
The browser offers "Ask your agent to plan Chapter N" and "Prepare Chapter N draft" after an accepted Chapter (`src/auteur/beginner/browser/app.js`).
Book 7 accepted Chapters 1-4 through a source-derived Outline and the Chapter owners (`docs/qualification-evidence/m7-book7-authoring-journey-20261215/native-chapters/README.md`).
Only the Studio working-prose staging control is Chapter 1 only: "Use this working prose as a new Chapter 1 draft".

## T4 trajectory

1. Owner real-writing session: Studio, source-grounded Outline, Chapters 1, 2, 3 on the native route; no code.
2. Converge Chapter entry onto the existing Chapter-N owner, adding prose history only if Step 1 hits staleness or overwrite.
3. A writer completes a compact 6-8 Chapter Book with export, then starts Book 2; then release qualification.

Pivot: if the native route proves unusable and the writer will only write in Studio prose, C becomes justified by evidence.
Real outcome observations so far: 0 real writer sessions.
