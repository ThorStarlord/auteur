# M7 moving-garden construction journey

**Date:** 2026-12-13

**Purpose:** retain a bounded product-use journey that informed M7 direction and two source-bound creative-intent handoffs.
**Quick Draft source candidate:** `4c461d91bd4c30150945e69d79eba9b20d266715`, PR [#712](https://github.com/ThorStarlord/auteur/pull/712), based on `main@005e8edc132a70408d1cb81759a9ca1e3c50072a`.

This work used disposable author projects under the local temporary directory. It did not touch a user-owned project or accepted canonical narrative state. Simulated-author choices were made through the existing Studio, Architecture, Story Discovery, and Quick Draft owners. Working proposals remained working unless their owner recorded an explicit decision.

## Creative undertaking

The initial Story Vision, retained in [`canvas.json`](canvas.json), asks for exhilaration at a living place changing together with the ache of deciding what deserves to be carried forward. It places an intimate relationship at the center while leaving open what moves, why anyone follows, and what should be carried.

The Studio Architecture owner prepared three materially different ways for the garden to travel: migrating ground, a living host that carries it, or people carrying the garden's practice. The simulated author selected the host. An owner review exposed that the first candidate had crossed Architecture's abstract-thread boundary by settling character or relationship instances. The follow-up request and reviewed candidate in [`architecture/refinement/`](architecture/refinement/) keep the work at the correct abstraction. [`architecture/working-current.json`](architecture/working-current.json) is a working Architecture candidate, not accepted Story Identity or Blueprint.

The retained [`story-discovery/brief.yaml`](story-discovery/brief.yaml) describes an intimate adult speculative short story with genre left at `other`; no specific Genre Pack or specialist expertise was claimed.

## Quick Draft use

The later Quick Draft run used a separate disposable root. The simulated author restated a working premise and first-scene intent and supplied this desired reader experience: “Exhilaration at a living world changing, held together with an ache over what cannot be carried forward.” The exact host-agent request, response, and provisional scaffold are retained in [`quick-draft/`](quick-draft/).

The request produced one 1,163-word scene. The SHA-256 of its original temporary-file bytes was `7e6fd6c4fe2d63071df72d6f3831b79674b15a1545c4fb1373940e0877dd1d3f`; Git may normalize line endings when checking the manuscript out. In the revision, the host's movement reveals new terrain, flowering life, and a newly open horizon; Sel laughs and wants to see what comes next. The ache remains concrete in the rooted bellwort and Sel's hesitation over the shell bowl. The companions' relationship and the final choice remain open. The prior version is retained under `quick-draft/revisions/`.

An independent agent review found that this scene renders more of the requested exhilaration than its prior version and no longer assigns the companions a family relationship. The review also found that the scene stops at the intended opening; it does not resolve the emotional transformation or establish broad literary effectiveness.

The scaffold carries the stated reader experience into the provisional target and scene request. Its schema still contains `progression: static`, but the adjacent `progression_status: not_author_specified` and note identify that value as provisional schema scaffolding rather than an author decision. The host prompt likewise instructs the agent to leave the emotional trajectory open.

## What this evidence establishes

- The existing Architecture owner can hold materially different working possibilities, and its review boundary can catch over-specific revisions.
- Quick Draft can now carry an optional author-stated reader experience through its request, saved context, and later shape handoff (implementation in PR #712).
- New Story Realization requests can carry current creative intentions from the Architecture owner (implementation in PR #715); changed supplied intentions stale completed proposals or reject pending responses.
- A concrete scene can make a living world's change feel exhilarating while retaining an unresolved cost.

## Supported limits and claim ceiling

- This is one working, unreviewed, unaccepted scene in a short-story setup. Quick Draft remains a scene-sized provisional entry point; it does not complete a Book.
- The Architecture and Quick Draft work happened in separate disposable projects. The scene request restated premise and scene intent; this evidence does not show that Architecture context is automatically carried into Realization.
- PR #715 subsequently adds the Architecture-intention-to-Realization request handoff. New requests include every active intention and up to eight provisional intentions from the current Canvas (which permits at most 200 items); each directive is excerpted at 2,000 characters, and additional provisional entries are counted. Focused owner and served Studio tests verify the handoff and freshness behavior, but the retained scene was created before that change and does not demonstrate it in use.
- No final author choice, Book completion, Series continuation, human usability result, comparative artistic assessment, or general creative-effectiveness claim follows.
- No canonical story state was changed. The host-agent response and independent agent review are retained as development evidence, not as human-author or audience evidence.

To inspect the recorded behavior, compare the request, response, scaffold, and scene files. `SHA256SUMS.txt` records SHA-256 digests of the committed payload blobs (excluding this README and the checksum file), so they are stable across checkout line endings. To repeat the journey, use a fresh disposable project on the source commit above and the same existing owners; do not write these artifacts into an author-owned project.

## Two futures

Read [the revised story](two-futures/scene_draft.md). The limits above concern the original opening. This continuation is a complete working short story with no acceptance or reader study.

On d8d803f7 I copied the original disposable Architecture project, used keep-intention to record [Two appetites](two-futures/canvas.json), and prepared [Story Realization](two-futures/request.json) on intimate_story_thread and ecological_change. The host agent supplied [a scene proposal](two-futures/current.json). To reproduce the transfer, use that element's description as the Quick Draft premise in the same project and the active directive as reader_experience. I passed those values explicitly through the Python owners. The [draft request](two-futures/host_agent_request.json) preserves both. The agent also read the earlier opening separately. Auteur did not automatically retrieve that text or infer how to resolve the choice. On abc68bc7 the proposal reopened ready and the Quick Draft revision owner saved the final acoustic adjustment.

### Making a choice cost something

An independent literary agent suggested three endings. Both could ride while Dara abandons their shared gardening work, leaving Sel reaching for help with a tray. Both could stay while Sel dismantles their irrigation to see how the host flowers freely, costing Dara her nursery stock. The first asks for an earlier history of exhaustion, the second for a reckoning over shared property. I chose separation because the opening already gives Dara an experiment and Sel an appetite for discovery.

Give each person a future the other would want. Show the attraction before the deadline, or staying can read as a penalty for being conscientious. Here the fixed clay and moving shell each reveal a different world. The salt test gives Dara grounds to keep looking and unexpectedly lets Sel taste their first winter again. The same gesture advances the investigation and makes leaving hurt.

Compare [the first ending](two-futures/scene_draft_v001.md) with [the revision](two-futures/scene_draft_v002.md). In the first, the bowl passes between them and the sky returns as an image. In revision the handle briefly offers a last touch. Both coats end up on one side. Sel then uses the hollow shell to find a third note. For another story, try giving the parting object an unfamiliar use that only becomes possible after the loss. Check whether that use changes what the character can do while leaving the loss intact.

The agent invented these events and revised the language. Auteur preserved the working direction, source references and successive drafts. The immediate reader-experience warning in #712 protects that distinction during editing. A changed aim warrants a fresh request before treating an earlier draft as responsive to it.

### What the prose taught us about the proposed ending

The [selected possibility](two-futures/current.json) says the bowl costs the pair their last chance to touch. The [working story](two-futures/scene_draft.md) finds a more painful possibility. Passing the bowl is what makes one more touch possible. Their hands are nearly in place when the moment passes. An author revisiting the proposal might now ask whether the pair lose their habit of working together or carry it into separate lives. Either reading could guide a revision. Neither needs to become a new author commitment.

**Give desire a history of its own.** Cover Sel's lines and follow Dara. The cuts on the bowl record mornings she came alone. Her question about the water would still draw her uphill if Sel never arrived. Now cover Dara's lines. Sel already wants the river flats, so the inverted flowers must offer a stronger attraction. If the first glimpse came after the plate was beyond reach, the flowers could read as consolation for being stranded. That sequence would suit a story about recovering from exclusion. For a story about choosing, let the reader see both routes while both are open.

**Let attachment make a prediction.** Sel expects to take turns at the watch. She fetches two coats. The order on the peg tells us who gets cold first, and after the separation the reader can work out who will have no coat. Try removing the peg and retaining the two coats. The practical mistake survives, but the reader loses a small piece of knowledge the pair took years to acquire. In a different setting, two musicians might leave space for a familiar harmony. An empty bar can give the audience time to supply the missing voice.

**Separate the decision from the instant it becomes irreversible.** Dara swings aboard and Sel steps down. They can still cooperate. “Sideways” works perfectly as an instruction for getting the bowl through. Their skill at a shared task survives just long enough to make the failed touch hurt. A farewell speech here would spend the same seconds differently. It could suit an ending about forgiveness, while the interrupted gesture leaves the reader to feel how much these two took for granted.

**Change the object's use through a physical property.** The rim records, the handle joins, the cavity resonates. In [the second draft](two-futures/scene_draft_v002.md) Sel puts the bowl *over* a mouth, which might muffle it. In the final text she holds it *under* the mouth to catch its breath. A preposition changes what the ear can imagine. If the last sound were Dara answering from the ridge, the bowl could promise reunion. The third note instead gives Sel a new experiment of her own. Dara's coat is still on Sel's arm.

**Choose which question to close.** The [original request](two-futures/host_agent_request.json) asks for a complete short story and also tells the agent to avoid a whole-story ending. The author explicitly leaves the swallowed seed unexplained. The story can settle who goes, who stays and what each does next while leaving the host's biology mysterious. When revising an ending, distinguish the consequence the reader has been waiting to witness from the mystery the author wants the reader to carry away.
