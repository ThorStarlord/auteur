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
