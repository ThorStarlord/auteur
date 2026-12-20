# Forward development — Development roadmap

Repository: **ThorStarlord/auteur**

Generated from exact indexed typed continuity records. Do not edit this view.
Update reviewed records through the existing Steward lifecycle and regenerate.
Original authority prevails; source attribution is not independent authentication,
and no record, issue or projection grants action authority.
Missing records mean not assessed, not absent.

Owner-ratification queue: empty.

This view includes the active layer record, its consumed records and context, linked developmental records and retained alternatives.
Record IDs, original pinned source revisions and content-addressed evidence identify this view's inputs;
the rendering does not include its own enclosing commit ID.

## Active development-roadmap record

### auteur-development-roadmap

- Record: `stage:34b4763ea2c70cbcdb3a9b19`
- Forward stage: development-roadmap; standing: **active**
- Statement: The next bounded product work is to continue the Book from Studio: generalize the book-scope Studio working-prose bridge from Chapter 1 to the next planned Chapter. An author with an accepted Chapter N plan from the existing per-Chapter planning owner can choose a scene from the current book-scope Studio source snapshot and stage its exact prose as a Chapter N working draft through the existing imported-draft owner, with the same Studio provenance, planning identity and acceptance freshness checks used for Chapter 1. Earlier accepted Chapters stay unchanged and the existing Keep-this-draft owner remains the only acceptance path. After that, run a real-author Studio to Chapter 2 journey to gather creative-value evidence, then reassess native scope, working-prose history and non-Book sources.
- Effect: Sets later-Chapter Studio handoff as the next bounded product slice, followed by real-author journey evidence and reassessment.
- Claim ceiling: Roadmap recommendation at this revision awaiting owner confirmation; no implementation authority by itself, no calendar, human-usability or creative-value claim.
- Previous state: stage:9edf561fe172617e99cf0192
- Consumes: stage:9edf561fe172617e99cf0192, stage:dc011d955c32f5c24e869d7f, devstate:304715e7b56966820a526f1c, stage:cf785b01d4830eea3b9ae8c0, devstate:21492db45cebdff435c1244f, devstate:a9efdbbd35f150ff014d846e, devstate:0da058eaa760b97f3b7b1218, devstate:52d5d74cf9bc556abf8ecce6, devstate:a44f5cc207f884f993ba8dc9, intent:0b84fabf09a5fd2cd6412603
- Pinned sources:
  - `src/auteur/beginner/application.py` line 2187, revision `cfe69e04b2d509297cd6e484f6dff8948d03bac1`
    (SHA-256: `e5c41c18f7c0a7444d7baec31cb036d6c3aae4b205bd7c75e657222c75f20edc`)
    — Studio working prose staging currently supports Chapter 1 only.
  - `src/auteur/beginner/chapter_planning.py` line 130, revision `cfe69e04b2d509297cd6e484f6dff8948d03bac1`
    (SHA-256: `c95e0fc3a0bba48c9c7f328d018cfa0a067dc34454fbbae1e325b60fe4dca4c0`)
    — Return the selected working Studio division for this Chapter, if present.
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 62, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — \*\*C. Continue the Book from Studio (later-Chapter handoff) - \#1.\*\*

## Multi-horizon completion roadmap

This roadmap record predates the multi-horizon completion contract: it names a next step but records no horizons to a complete product, no compared multi-step trajectories and no architectural-ceiling / throwaway-adapter check. Treat that as an open gap; the next Stage 5 revision must add them.

## Consumed records and context

### author-authority

- Record: `intent:ca3dd1f5df4ede1bc96deddc`
- Owner intent; standing: **recorded\_ratification**
- Statement: Any operation modifying StoryIdentity requires explicit author action, shows the proposed change, persists atomically, retains provenance and rationale, and leaves prior state unchanged on failure.
- Role: constraint
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### backwards-compatibility

- Record: `intent:c9c3016d1810acaaed2619a9`
- Owner intent; standing: **recorded\_ratification**
- Statement: No breaking changes to existing Series, Book, or Story Identity layers.
- Role: constraint
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### beginner-default-with-expert-control

- Record: `intent:da2a63dfee29ed2b367258ce`
- Owner intent; standing: **recorded\_ratification**
- Statement: Creative beginners using guided authoring with progressive disclosure remain the intended default experience, while advanced authors and engineers retain full, inspectable control.
- Role: goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### deterministic-validation

- Record: `intent:9e7f37a6ff7dd69d4d178120`
- Owner intent; standing: **recorded\_ratification**
- Statement: Deterministic validation: same input, same choices, same verdict, always.
- Role: constraint
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### execution-backend-neutrality

- Record: `intent:7a43eec9d79f0241382d01ab`
- Owner intent; standing: **recorded\_ratification**
- Statement: Author-facing behavior must not depend on a specific coding-agent vendor, model family, session format, tool name or provider credential; a capable active coding agent is preferred as the generation backend.
- Role: constraint
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### local-first-single-author

- Record: `intent:3831e98eeb28af46015dabc7`
- Owner intent; standing: **recorded\_ratification**
- Statement: No cloud, multi-author, or real-time collaboration service; Auteur is single-author and local-first.
- Role: non\_goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### no-author-data-loss

- Record: `intent:2ea02b1c0314e0da80ba20b8`
- Owner intent; standing: **recorded\_ratification**
- Statement: A failed write never corrupts or half-destroys the prior state.
- Role: constraint
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### no-auto-accept

- Record: `intent:dc31397c10e1b17adeb51d6c`
- Owner intent; standing: **recorded\_ratification**
- Statement: No auto-accept: a recommendation never becomes canonical state without an explicit author action, and no request may add an auto-accept mode.
- Role: non\_goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### no-auto-publishing

- Record: `intent:e0d84214c2a7ae0000215012`
- Owner intent; standing: **recorded\_ratification**
- Statement: No auto-publishing to external platforms such as Kindle, WebNovel or RoyalRoad.
- Role: non\_goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### no-native-gui

- Record: `intent:61c7c2017a10c2517e730d0e`
- Owner intent; standing: **recorded\_ratification**
- Statement: No native GUI app; the browser phase visualization stays, and a desktop app does not appear.
- Role: non\_goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### no-payments

- Record: `intent:c7c2ace31487d3ff3162c7f6`
- Owner intent; standing: **recorded\_ratification**
- Statement: No payments or subscription billing.
- Role: non\_goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### no-third-party-story-import

- Record: `intent:add64fce261ba4203aa70ba7`
- Owner intent; standing: **recorded\_ratification**
- Statement: No scraping or importing third-party story content.
- Role: non\_goal
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### realized-creative-value

- Record: `intent:89ff5eb70128fa5fe0f32cf7`
- Owner intent; standing: **recorded\_ratification**
- Statement: Auteur exists to expand what creators and intelligent agents can conceive, create, develop, transform, and sustain together, with realized creative value as the objective.
- Role: purpose
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### series-wording-and-next-product-priority

- Record: `intent:0b84fabf09a5fd2cd6412603`
- Owner intent; standing: **direct\_owner\_statement**
- Statement: The owner selected the current plain Series wording, directed the two stale tests to be reconciled as maintenance, and named the Studio-to-Project transition as the next product priority for Cycle 2.
- Role: commitment
- Owner attribution: Owner selected this option in response to the fresh-context review's Owner Confirmation item in this session on 2026-12-19; the selected option is reproduced in the cited evidence file.
- Consumes: none

### whole-story-first

- Record: `intent:93758270d354cb1b6e2b17d4`
- Owner intent; standing: **recorded\_ratification**
- Statement: The whole-story structure engine comes first; chapter drafting comes second.
- Role: preference
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### auteur-product-definition

- Record: `stage:cf785b01d4830eea3b9ae8c0`
- Forward stage: product-definition; standing: **active**
- Statement: Auteur serves creators undertaking sustained long-form and long-series narrative development. It is a local-first, author-agent narrative compiler: deterministic code owns schemas, project files, validation, persistence, provenance and retry rails; the active coding agent is the preferred generation backend, with optional provider adapters for standalone use. Creative beginners use guided authoring with progressive disclosure; advanced authors retain full inspectable control through the Python CLI and YAML/JSON/Markdown artifacts. The current owner-authorized direction is an integrated local narrative atelier extending the original toolkit; the whole-story structure engine remains primary and chapter drafting follows. Auteur is not an auto-accepting author, cloud or multi-author service, auto-publishing platform, native desktop GUI, payment or subscription service, or scraper/importer of third-party story content.
- Effect: Establishes the served beneficiaries, domain, real product boundary, authority and out-of-scope constraints, and current owner-authorized development direction for design.
- Claim ceiling: Source-grounded product definition at this revision; not a new product thesis, market or qualification claim, or permission to change mission invariants.
- Previous state: stage:c7427633137087210f82702f
- Consumes: intent:0b84fabf09a5fd2cd6412603, intent:2ea02b1c0314e0da80ba20b8, intent:3831e98eeb28af46015dabc7, intent:61c7c2017a10c2517e730d0e, intent:7a43eec9d79f0241382d01ab, intent:89ff5eb70128fa5fe0f32cf7, intent:93758270d354cb1b6e2b17d4, intent:9e7f37a6ff7dd69d4d178120, intent:add64fce261ba4203aa70ba7, intent:c7c2ace31487d3ff3162c7f6, intent:c9c3016d1810acaaed2619a9, intent:ca3dd1f5df4ede1bc96deddc, intent:da2a63dfee29ed2b367258ce, intent:dc31397c10e1b17adeb51d6c, intent:e0d84214c2a7ae0000215012, devstate:0da058eaa760b97f3b7b1218, devstate:52d5d74cf9bc556abf8ecce6

### auteur-product-design

- Record: `stage:fad1131b6e63bd0127b55733`
- Forward stage: product-design; standing: **active**
- Statement: The owner-selected Guided Project formation remains the author experience for moving exploratory Studio work into a Project: the author explicitly continues selected Studio source, chooses the intended scope, inspects the source-bound working Project and its provenance, resolves representational gaps through the existing composition and promotion owners, and enters the native Identity, Structure, Chapter and Expression lifecycle without pretending the source is already accepted. The current design focus is the missing Expression bridge within that transition for a book-scope source manifest: a selected Studio working-prose scene should be able to enter a new Chapter 1 working draft through the existing Chapter owner and its Keep-this-draft acceptance path, with exact source-manifest, scope, Canvas revision, item identity and content-hash provenance. The review surface must show the Studio source origin, and acceptance must refuse a draft whose import source or accepted planning context is no longer current. Creating or copying the draft does not accept it; the author retains acceptance authority. The design covers changed cases including a stale or unavailable source, changed upstream planning, an unsupported scope or item, a failed write, fresh-process resumption, and retention of earlier drafts. Chapter-scope, series, universe and scene source manifests require a larger source-bound planning expansion and are outside this slice, as are complete working-prose revision history, in-place snapshot refresh or lineage, later-Chapter working-prose handoff and the broader Unified Author UI.
- Effect: Defines the book-scope author experience, provenance display and acceptance-freshness obligations for the next adequacy assessment.
- Claim ceiling: Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.
- Previous state: stage:4e250eaebe52d9aff36310db
- Consumes: stage:cf785b01d4830eea3b9ae8c0, devstate:21492db45cebdff435c1244f

### auteur-product-design-adequacy

- Record: `devstate:a9efdbbd35f150ff014d846e`
- Developmental state (adequacy; review); standing: **reviewed**
- Statement: The design is adequate for the next bounded book-scope Expression bridge, defined to include the imported-draft provenance and acceptance extension below. Current code already carries selected Studio source, scope and optional applied Architecture into an immutable Project manifest; exposes them in the beginner workspace; supports source-grounded Identity, Structure, Outline and Chapter planning for a book-scope manifest with recognized source organization; and uses existing explicit acceptance owners. Focused formalization and browser tests cover that path. The design is not yet fully realized for Expression: the current code has no Studio working-prose adapter into the existing source-bound imported-draft path, and the design records that working prose and revision history are not yet part of this bounded handoff. The existing imported-draft path records only run\_id, source\_ref, source\_sha256 and imported\_content\_sha256, omits a planning fingerprint, exposes no import provenance in DraftReviewProjection, and acceptance does not currently recheck import freshness; the slice must extend those existing boundaries rather than claim they already support Studio provenance. Current source-bound Outline and Chapter planning also supports only book-scope manifests; chapter-scope is a larger future expansion. The two failing Series productization tests are stale expectations from the owner-merged vocabulary pass, not a design defect; the owner has directed their test-only reconciliation as maintenance. The design does not establish native scope configuration, full working-prose revision history, snapshot lineage, later-Chapter working-prose handoff, full Unified Author UI completion, human usability or creative effectiveness.
- Effect: Identifies the missing Studio working-prose adapter and the existing imported-draft provenance/acceptance limits, and keeps the slice book-scope only.
- Claim ceiling: Bounded design adequacy at the inspected main revision; no full transition, chapter-scope support, human-usability, creative-quality or release-qualification claim.
- Previous state: devstate:d3f20e6e09b3ba67fd14c378
- Consumes: stage:fad1131b6e63bd0127b55733

### auteur-product-architecture

- Record: `stage:dc011d955c32f5c24e869d7f`
- Forward stage: product-architecture; standing: **active**
- Statement: Auteur's architecture remains a five-layer/scoped narrative compiler with separate noncanonical CanvasStore and structured Beginner Project state, explicit existing acceptance owners, and an immutable source manifest bridging them. Guided Project formation already stores the selected scope, Canvas identity, item hashes and optional working Architecture in the Project. The existing imported-draft path (stage\_imported\_chapter\_revision) stages a source-bound Working Chapter candidate and hands it to the existing Chapter review/acceptance path, but it currently records only run\_id, source\_ref, source\_sha256 and imported\_content\_sha256, omits a planning fingerprint, exposes no import provenance in DraftReviewProjection, and acceptance does not currently recheck import freshness. The missing Expression bridge can be added within these boundaries as a bounded Studio-source adapter and explicit workspace action: require a book-scope immutable Studio manifest, a selected scene item, and the current accepted Chapter 1 plan/scene-plan draft handoff; write the accepted Chapter 1 outline through outline\_from\_accepted\_continuation and Project.write\_outline; stage the exact Studio prose through the existing imported-draft path with Studio manifest, scope, Canvas revision, item and content provenance plus planning identity; expose that provenance in the draft review/workspace; and recheck import source and current planning/upstream freshness in the existing acceptance path. No new store, semantic layer, draft writer, generation backend or acceptance owner is required. The two failing Series tests are stale vocabulary expectations, not an architecture defect.
- Effect: Defines the product structural mechanisms and the bounded book-scope Studio-source adapter plus provenance/acceptance extension inside the existing imported-draft and acceptance owners.
- Claim ceiling: Architecture description at this revision; not release qualification, human-usability evidence or semantic truth.
- Previous state: stage:58c3616e26dfb1fb32dfe065
- Consumes: stage:fad1131b6e63bd0127b55733, devstate:a9efdbbd35f150ff014d846e, stage:cf785b01d4830eea3b9ae8c0, devstate:21492db45cebdff435c1244f, devstate:0da058eaa760b97f3b7b1218, devstate:52d5d74cf9bc556abf8ecce6

### auteur-product-architecture-alignment

- Record: `devstate:304715e7b56966820a526f1c`
- Developmental state (architecture; review); standing: **reviewed**
- Statement: The implementation aligns with the design for the bounded book-scope Studio-to-Project Expression bridge, but the existing imported-draft path needs the bounded extension the design and roadmap require. CanvasStore and Project state remain separate; literary\_formalization persists the immutable source manifest and validates its hashes; the Beginner application owns Project creation and the Chapter 1 drafting handoff; the existing imported-draft path stages a source-bound Working Chapter candidate; and the existing review/acceptance owners retain approval. Current draft metadata records only four import-source fields and no planning fingerprint, DraftReviewProjection exposes no import provenance, and acceptance does not currently recheck import freshness. The slice must add Studio provenance and planning identity to the existing metadata, surface it in the review/workspace, and recheck source and current planning/upstream freshness in the existing acceptance path. Chapter-scope source manifests are not supported by current source-bound outline/Chapter planning and are outside this slice. The missing piece is a bounded adapter and extension, not a new architecture layer. The Series test failures are stale vocabulary expectations, not an alignment defect. Native scope configuration, full revision history, snapshot lineage, later-Chapter handoff, human usability and release qualification remain unassessed.
- Effect: Confirms the implementation/design correspondence for the bounded path and identifies the required imported-draft provenance and acceptance extension.
- Claim ceiling: Source-inspected code and focused-test alignment at this revision; no human value, release qualification or semantic truth claim.
- Previous state: devstate:62451adecd354168ed3b27fc
- Consumes: stage:dc011d955c32f5c24e869d7f

### auteur-cycle2-fresh-context-review

- Record: `devstate:594850aca831ae9a66ed1092`
- Developmental state (evidence; review); standing: **reviewed**
- Statement: The second independent Cycle 2 fresh-context review found the repair substantively sound, with no remaining High or Medium code or product-boundary defect. It confirmed the malformed-metadata regression is fixed, the shared import-source/planning guard covers both Keep-this-draft and direct CLI acceptance, crash reconciliation is preserved and tested, and the idempotency evidence is corrected and covered. It found two Low accuracy items: the '21 malformed-metadata tests' wording counts all 21 tests in the contract file rather than the six malformed-metadata parameters, and the original build evidence still contains superseded wording. It also confirmed the optional L1 job cannot be green on this base because it includes two known pre-existing baseline failures; the run must use PR base 667572b7 and report them honestly. PR 2 is mergeable under the known-baseline-failure policy once this review is recorded and that hosted run is reported.
- Effect: Closes the post-repair review gate as reviewed and records the known-baseline L1 disposition and minor accuracy corrections.
- Claim ceiling: Independent review at the repaired head; not semantic truth, implementation authority, release qualification or a green-CI claim. Two pre-existing L1 failures remain reported.
- Previous state: devstate:530fa267fa99867b535b35db
- Consumes: adaptive:41e3385811954b8e507ca69c, devstate:a94b561515d8beb0431e1569

### auteur-forward-fresh-context-review

- Record: `devstate:914ccff6a9de09a062dc617b`
- Developmental state (evidence; review); standing: **reviewed**
- Statement: The third independent fresh-context review found the chain substantively sound and ready for PR 1 merge after normal verification, conditional on two record-accuracy corrections: recording this third review state and removing the unsupported 'owner-selected' attribution from the current rejected UI follow-on alternative. Both are now applied. No new plain-language Owner Confirmation is required; the book-scope narrowing is within the owner's selected bounded Studio-to-Project option. The reviewer verified all three corrections from review 2, the owner and adaptive history, the accepted Chapter 1 outline write, pins, contexts, projections and focused tests. Non-blocking precision notes remain about the import-source sub-record wording, recognized source organization for book scope, the first review's blocked/hypothetical standing, and the absence of an extra commit pin for 9e393e09.
- Effect: Closes the PR 1 fresh-context review gate after applying the two required record-accuracy corrections.
- Claim ceiling: Independent review of the chain at the reviewed revision; the two required corrections are now applied; not semantic truth, implementation authority or product release qualification.
- Previous state: devstate:4a68c5cd0dd5254ce694756a
- Consumes: stage:9edf561fe172617e99cf0192, adaptive:5f0b1bf04346850644ac92a1

### auteur-owner-intent-recheck

- Record: `devstate:0da058eaa760b97f3b7b1218`
- Developmental state (evidence; review); standing: **reviewed**
- Statement: Auteur's 14 MISSION-derived owner-intent records remain consistent with the mission and current product. The independent fresh-context review found that the earlier forward chain omitted the owner-merged Series vocabulary decision; the owner then directly selected the current plain Series wording, directed the two stale tests to be reconciled as maintenance, and named the Studio-to-Project transition as the next product priority. Those direct statements are now recorded as current owner intent. Stage 1 is retained as the starting input; no Owner Confirmation item remains open.
- Effect: Records the owner resolution, the stale-test maintenance decision and the next product priority; retains Stage 1 as current intent.
- Claim ceiling: Owner-statement and continuity re-check at this revision; not new product authority beyond the cited owner selection, qualification or permission to alter mission invariants.
- Previous state: devstate:abbdcf8a66bde946475e2450
- Consumes: intent:0b84fabf09a5fd2cd6412603, intent:2ea02b1c0314e0da80ba20b8, intent:3831e98eeb28af46015dabc7, intent:61c7c2017a10c2517e730d0e, intent:7a43eec9d79f0241382d01ab, intent:89ff5eb70128fa5fe0f32cf7, intent:93758270d354cb1b6e2b17d4, intent:9e7f37a6ff7dd69d4d178120, intent:add64fce261ba4203aa70ba7, intent:c7c2ace31487d3ff3162c7f6, intent:c9c3016d1810acaaed2619a9, intent:ca3dd1f5df4ede1bc96deddc, intent:da2a63dfee29ed2b367258ce, intent:dc31397c10e1b17adeb51d6c, intent:e0d84214c2a7ae0000215012, devstate:52d5d74cf9bc556abf8ecce6

### auteur-product-definition-established

- Record: `devstate:21492db45cebdff435c1244f`
- Developmental state (capability; review); standing: **reviewed**
- Statement: The Auteur product definition is established for this Forward pass: a local-first, author-agent narrative compiler with guided beginner authoring, expert CLI/artifact control, whole-story structure first, explicit author authority and provenance, and no auto-accept, cloud collaboration, auto-publishing, native desktop GUI, payments or third-party story import. The current owner-authorized direction extends the toolkit into an integrated local atelier without changing the mission invariants.
- Effect: Carries the product definition into design and preserves the central product boundary.
- Claim ceiling: Definition-stage state at this revision; not new authority, qualification or benefit claim.
- Previous state: devstate:4cbf1ee5d147ed8cd063b00e
- Consumes: stage:cf785b01d4830eea3b9ae8c0

### auteur-studio-working-prose-chapter1-draft

- Record: `devstate:a44f5cc207f884f993ba8dc9`
- Developmental state (capability; verification); standing: **verified**
- Statement: The repaired Studio working-prose bridge has passed the second independent fresh-context review with no remaining High or Medium code or product-boundary defect. The malformed-metadata contract file passes 21 tests total, including six malformed-metadata cases; the earlier '21 malformed-metadata tests' wording is corrected. The optional hosted L1 run must use PR base 667572b7, will include two known pre-existing baseline failures, and will skip the new browser test without Playwright; it is to be run and reported, not treated as a green gate. Under the known-baseline-failure policy the PR can merge after that report; a green run would require a separate authorized maintenance change.
- Effect: Reaffirms the reviewed verification and corrects the malformed-metadata count and hosted-L1 disposition.
- Claim ceiling: Focused local tests and independent review at the repaired head; hosted L1 is not yet run and is expected to show two pre-existing baseline failures; no green-CI, human-usability, creative-value or release-qualification claim.
- Previous state: devstate:a94b561515d8beb0431e1569
- Consumes: devstate:594850aca831ae9a66ed1092, adaptive:5f0b1bf04346850644ac92a1, devstate:914ccff6a9de09a062dc617b, intent:0b84fabf09a5fd2cd6412603

### semantic-continuity

- Record: `devstate:52d5d74cf9bc556abf8ecce6`
- Developmental state (capability; verification); standing: **verified**
- Statement: Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty.
- Effect: The repository now has durable source-pinned owner intent and continuity verification evidence usable by later Skills and sessions.
- Claim ceiling: Source-inspected implementation and focused native index/projection checks on this repository; no independent comparative qualification or general benefit.
- Previous state: devstate:ea1781d9964880be6a222e31
- Consumes: devstate:ea1781d9964880be6a222e31, intent:89ff5eb70128fa5fe0f32cf7, intent:ca3dd1f5df4ede1bc96deddc

## Linked developmental records

No indexed findings or reviews consume this active record.

## Deferred or rejected alternatives

### auteur-roadmap-full-working-prose-history-first

- Record: `stage:319d0e197f50035f24fd43d7`
- Forward stage: development-roadmap; standing: **deferred**
- Statement: Build Studio working-prose revision history and in-place draft refresh before extending the bridge.
- Effect: Would replace stale-source refusals with history and refresh.
- Claim ceiling: Deferred alternative; not the active roadmap.
- Previous state: stage:d8a68d188ebc9157126dfc7d
- Alternative to: stage:34b4763ea2c70cbcdb3a9b19
- Reconsider when: An author repeatedly hits stale-source refusals or loses needed revision context from the single current snapshot.
- Consumes: stage:34b4763ea2c70cbcdb3a9b19
- Pinned sources:
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 72, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — - \*\*B. Working-prose history and in-place refresh.\*\*
  - `src/auteur/beginner/studio_store.py` line 350, revision `cfe69e04b2d509297cd6e484f6dff8948d03bac1`
    (SHA-256: `cb503869b865c81d1b771a0def8eec442bd5fe8d6b3db997282a85a693c6b4ad`)
    — raw\["revision"\] = current.revision + 1

### auteur-roadmap-native-scope-first

- Record: `stage:3d372e3485e57eef819b1948`
- Forward stage: development-roadmap; standing: **deferred**
- Statement: Configure the chosen scope into native Project, Book, Series, Universe or Scene owners before extending the Studio bridge.
- Effect: Would remove book-only gates before adding new writing capability.
- Claim ceiling: Deferred alternative; not the active roadmap.
- Previous state: stage:fb14da1c492404e51c3cd267
- Alternative to: stage:34b4763ea2c70cbcdb3a9b19
- Reconsider when: A recorded author decision is blocked by the scope label, or the owner prioritizes non-Book sources.
- Consumes: stage:34b4763ea2c70cbcdb3a9b19
- Pinned sources:
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 69, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — - \*\*A. Native scope configuration.\*\*
  - `src/auteur/beginner/literary_formalization.py` line 125, revision `cfe69e04b2d509297cd6e484f6dff8948d03bac1`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    —     if manifest.scope \!= "book":

### auteur-roadmap-non-book-sources

- Record: `stage:1282d32fd2a28ea55e0081e4`
- Forward stage: development-roadmap; standing: **deferred**
- Statement: Support chapter-scope, Series, Universe and Scene Studio source manifests in the Project bridge.
- Effect: Would widen which Studio sources can enter a Project.
- Claim ceiling: Deferred alternative; not the active roadmap.
- Alternative to: stage:34b4763ea2c70cbcdb3a9b19
- Reconsider when: Native scope configuration lands, or authors bring non-Book Studio material they cannot use.
- Consumes: stage:34b4763ea2c70cbcdb3a9b19
- Pinned sources:
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 80, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — - \*\*E. Chapter-scope and other non-Book source manifests.\*\*
  - `src/auteur/beginner/application.py` line 1462, revision `cfe69e04b2d509297cd6e484f6dff8948d03bac1`
    (SHA-256: `e5c41c18f7c0a7444d7baec31cb036d6c3aae4b205bd7c75e657222c75f20edc`)
    — source-derived Chapter organization requires a selected Book

### auteur-roadmap-real-author-journey-first

- Record: `stage:a07d8b51da65a80bfd00e9c0`
- Forward stage: development-roadmap; standing: **deferred**
- Statement: Run a real-author Studio to Chapter 2 journey to gather creative-value evidence before more construction.
- Effect: Would produce the first human creative-value evidence.
- Claim ceiling: Deferred alternative; not the active roadmap.
- Alternative to: stage:34b4763ea2c70cbcdb3a9b19
- Reconsider when: The later-Chapter bridge lands, or the owner wants evidence before any further construction.
- Consumes: stage:34b4763ea2c70cbcdb3a9b19
- Pinned sources:
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 75, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — - \*\*D. Real-author journey qualification first.\*\*
  - `src/auteur/beginner/application.py` line 1814, revision `cfe69e04b2d509297cd6e484f6dff8948d03bac1`
    (SHA-256: `e5c41c18f7c0a7444d7baec31cb036d6c3aae4b205bd7c75e657222c75f20edc`)
    — the Beginner continuation currently hands off Chapter 1

### auteur-roadmap-test-only-reconcile

- Record: `stage:e4cbd749072984ab658a4821`
- Forward stage: development-roadmap; standing: **rejected**
- Statement: Make no product change this cycle beyond maintenance.
- Effect: Would keep the codebase green without advancing the product.
- Claim ceiling: Rejected alternative; not the active roadmap.
- Previous state: stage:533167a282239e03939cbf78
- Alternative to: stage:34b4763ea2c70cbcdb3a9b19
- Reconsider when: The owner determines that no bounded Studio-to-Project change is warranted this cycle.
- Consumes: stage:34b4763ea2c70cbcdb3a9b19
- Pinned sources:
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 82, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — - \*\*UI follow-on first\*\* and \*\*test-only cycle\*\* remain rejected for this cycle.

### auteur-roadmap-ui-follow-on-first

- Record: `stage:265963c1e88700417f0a243f`
- Forward stage: development-roadmap; standing: **rejected**
- Statement: Prioritize another Unified Author UI follow-on before the Studio bridge work.
- Effect: Would advance the broader Studio UI before the Studio-to-Project priority.
- Claim ceiling: Rejected alternative; not the active roadmap.
- Previous state: stage:7b7806ad3fa2790d8b211c30
- Alternative to: stage:34b4763ea2c70cbcdb3a9b19
- Reconsider when: The owner selects a different UI priority before this roadmap is executed.
- Consumes: stage:34b4763ea2c70cbcdb3a9b19
- Pinned sources:
  - `.sensemaking/evidence/2026-12-20-stage2-divergence-and-cycle3-paths.md` line 82, immutable file at target revision
    (SHA-256: `79a996d4e81b59f80f0cbb1507c2ffbf894b512baede28775ec6982681908eb7`)
    — - \*\*UI follow-on first\*\* and \*\*test-only cycle\*\* remain rejected for this cycle.
