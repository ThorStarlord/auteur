# T4 Step 1: native route trial (2026-12-20)

**Agent-operated, not human-clicked.** Claude Code (claude-opus-5-5) acted as
both the author and the host agent: it wrote the Story Vision, the two Studio
scenes, every agent response and all three chapters, and drove the Beginner
browser pane. This is evidence that the route works end to end and of the
friction an agent meets on it. It is not evidence of human usability or of
creative value; the owner's reading of the chapters is still pending.

## Route

Studio canvas -> "Continue this Story Vision in Auteur" -> source picker
(Book scope) -> source-grounded discovery (host agent) -> Identity ->
recommended Structure -> Blueprint -> source-grounded Outline (8 chapters,
host agent) -> Chapter 1 plan, draft, keep -> Scene Realization -> Chapter 2
plan, draft, keep -> Scene Realization -> Chapter 3 plan, draft, keep ->
server restart and re-entry at Chapter 4.

Not used: the Studio working-prose bridge and any direct model provider.

Tooling disclosures:

- After the first discovery response, long agent responses (6-8 KB JSON) were
  sent to the same endpoints the paste boxes post to, not typed.
- The browser pane answers every `confirm()` with Cancel, so four accepts
  (two Scene Realizations, two Chapter plans) were posted to the endpoints the
  buttons call. This is a tooling limit, not a product defect.

Product base: `main` 48c61c3b (via the PR #868 worktree).

## Raw trial files

Kept outside the repository at `H:\Writing\t4-trial` (the owner's writing
folder). Accepted artifacts at the end of the run:

| File | SHA-256 | Words |
|---|---|---|
| chapters/01/final.md | 1eb09887c809945f62f467799c28b72da845d99ba5a4e3b001f2e66d7b427791 | 1303 |
| chapters/02/final.md | 4de21da90d82e2510f71111c67596000120c3021044a76dc8e9c3373bc6e8b2c | 1199 |
| chapters/03/final.md | 963f25228fea70e9ab09c17190101e68a9473e0b154dd4ff8c059ef3392e87a7 | 1419 |
| story_identity.yaml | 2c6e11452ac5c879eca4cd5f299e1a45786fcaad7c6704833e345682e80d0729 | 648 |
| blueprint.yaml | 4ca24471756c37df22ddd8753c73c9e02a34d60dd2e7959f6b6589f250903d2e | 1223 |

## Findings

Showstoppers (each fixed on `fix/t4-native-route-blockers`, with regressions):

1. **Chapter 2 dead end.** "Plan Chapter 2" was hidden until every Chapter 1
   Scene Realization was accepted, which the page presented as optional, and
   "Open Chapter 2" reloaded Chapter 1. The realizations are not read by
   Chapter 2 planning.
2. **Silent wrong defaults.** The discovery answer omitted `story_type`, so
   the `StoryType` model defaults (`mode=tragic`, `genre=grimdark_fantasy`)
   were accepted; the genre was later mapped to mystery but the grimdark
   contract snapshot survived. "Yes, keep going" and "Use recommended story
   shape" accepted a 25-chapter novel, a corruption arc and an invented
   "Culprit" without showing them, and Book length could not be changed after
   acceptance. "Not this" exclusions reached the Chapter planning contract as
   unlabelled hard rules.
3. **`auteur open` attached to another project's server** on port 8791.
4. **Scene Realization validation ran only at Accept**, with an opaque
   message and no way to resubmit to the same request.

Smaller friction: request paths hidden on Scene Realization and Chapter-N
cards; "Create Blueprint" arrow mojibake; "Chapter 1 is kept" shown on
Chapters 2-3; no Outline save confirmation; re-entry listed the premise, not
the title; only the Vision pre-ticked in the source picker; Chapter critics
never offered; a false "older story plan" warning right after keeping
Chapter 2; mechanical deterministic Chapter 1 scene plan (POV "protagonist").

Positive: every Chapter-N request carried the full accepted earlier chapters,
and the drafts kept Chapter 1 facts (coat and folder, broom-handle chip, the
Pons dial, the winch scar, the Nantes buyer). Punctuation survived intact.
A restart resumed at Chapter 4 with Chapters 1-3 kept.

## Follow-ups (owner decisions, 2026-12-21)

- Book length before Identity acceptance stays browser-only. Minor follow-up: enforce it in `accept_story_identity` and update the API fixtures that accept with no length.
- All Studio items stay pre-ticked for the Discovery request (owner kept the default).
- Coding-agent critic step for Chapter review (critics currently need `--provider`).

## Local follow-up experiment — a second reading before Keep

The blocker fixes reached 9c09930. Human writing on that route is still the
decisive next evidence. In parallel, the existing Chapter review server test
demonstrates a five-critic request without a provider, while the browser on
that revision explicitly tells the writer this route is unavailable. Test
whether exposing that path changes a writer's decision before Keep. A second
generation pipeline would duplicate freshness and acceptance rules. A Book
length API change would protect a different decision that already has a
browser control. Leave both alone for this trial.

Open an eligible working Chapter in Beginner and choose **Prepare coding-agent
review**. Inspect the local request and give its Project-relative path to the
agent. Paste the full response envelope and choose **Check and save feedback**.
Inspect the review, reopen the Chapter and decide independently whether to
revise or keep it. No provider setup or automatic acceptance is involved.
If the draft or plan changes, reload and prepare against the current draft.

Replay with a disposable fixture using
`PYTHONPATH=src python -m pytest -o addopts='' tests/test_beginner_post_draft_browser.py -k coding_agent`
and a working Playwright Chromium or CHROMIUM_PATH. The response is synthetic.
The separate server regression lives in test_beginner_post_draft_server.py.
For an authorized writer trial, follow a real warning into revision or deliberate
divergence and verify which detail survives Chapter 2. If the envelope itself
blocks a writer, improve transfer before adding critics. If the feedback has
no bearing on the writer's next choice, examine the critic and its source
material before expanding this interaction. Human usability and literary value
remain open. Reverting the UI change requires no migration.
Local browser replay using Playwright headless shell returned FAIL. The initial system Chromium launcher lacked its binary. A separate Node stub exercised retry, wrong-request rejection and obsolete callbacks.

### Successor experiment — turn one warning into a different reading

The inherited browser replay passed with an explicit wait for the response
box. This shifts the immediate question from obtaining feedback to deciding
what to protect. In the local Chapter 2 fixture, a suggested date clue could
sharpen Mara's inference while an instruction to solve the mystery would
destroy the uncertainty. At 58a1754 the generic Revise handler dispatches
draft-chapter-1 even here. The focused Chapter generation path already carries
accepted passages and an author aim, so use it for later Chapters. Simply
adding more critics would leave that choice unresolved.

On a current Working Chapter after the first, inspect the feedback, add only
the useful observation to the editable aim and state what must survive.
Choose an accepted earlier passage when it helps. Prepare the request, finish
through the displayed Chapter owner instructions, check the revision, then
open **Compare with draft** to reread the aim and source alongside the new
text. Keep remains separate. This comparison applies to new browser revisions
with matching source and result fingerprints. Older requests still work.
The first Chapter retains its existing separate route.

Replay with CHROMIUM_PATH set to a local Playwright-compatible browser and
`PYTHONPATH=src python -m pytest -o addopts='' tests/test_beginner_artistic_revision_handoff.py`.
The fixture supplies warnings and prose. A future authorized writer trial
should ask which line they would restore after reading both versions and
check if the next Chapter respects the protected uncertainty. If writers
cannot locate the change in long drafts, explore aligned passages. If they
cannot express the tradeoff, revisit the critic's evidence first. Neither
human preference nor an improvement in prose follows from a browser replay.

Local results. The initial four-module test run passed 31 cases. The server
returned the expected changed-draft error but exceeded the first eight-second
browser wait. With a longer wait the focused Chapter 2 replay passed in 89s,
including changed-source rejection, one selected warning, one excluded warning,
accepted context, a separate v2, reopen and suppression after replacing v1.
The separate seed-blueprint command returned HTTP 422 in
test_served_blueprint_seed_unlocks_chapter_planning_without_changing_identity
before generation. Reproduce on the baseline before attributing it.
