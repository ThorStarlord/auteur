# Forward development — Product design and adequacy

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

## Active product-design record

### auteur-product-design

- Record: `stage:e0ca8de64ae433d8c5fd416a`
- Forward stage: product-design; standing: **active**
- Statement: The intended experience is a single, inspectable creative loop over Auteur's existing narrative owners. A creator can begin from a Story Vision or rough idea, work through Story Lenses and a provisional Narrative Architecture, move into prose from a scene in the local Browser Studio or use the Python CLI and YAML/JSON/Markdown artifacts, inspect source-backed explanations and provenance, and return to the same writing task without losing the working document or confusing working material with accepted story. Accepted identity, plans and prose become canonical only through explicit author actions with provenance and no hidden mutation. The experience also holds for changed cases: a read-only preview or failed save that must not silently change the active writing task; a changed or unavailable source; a pending owner decision; a rejected or returned creative choice; a fresh browser session that re-enters the durable working document; and advanced-author Series Focus/Continuity Review read-only views that must explicitly disclose provenance and that no narrative authority has changed.
- Effect: Defines the target author/agent experience, ordinary and changed cases, authority/provenance obligations and the Series CLI disclosure expectation for the next adequacy assessment.
- Claim ceiling: Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.
- Consumes: stage:c7427633137087210f82702f, devstate:4cbf1ee5d147ed8cd063b00e
- Pinned sources:
  - `docs/product/auteur-unified-author-experience-architecture.md` line 112, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2ebee84fc24acdd4fac20a5bd886fc800f3ede00c8d861d0f532676f46c493fd`)
    — The author decides the story. Auteur manages the machinery required to realize, remember, and revise those decisions.
  - `docs/design/2026-10-09-living-story-studio.md` line 13, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — A writer can reach prose directly from a scene.
  - `docs/design/2026-10-09-living-story-studio.md` line 51, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — The paused origin never stores prose, story authority, task history or source links.
  - `docs/design/2026-10-09-living-story-studio.md` line 15, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Graph-first Studio is the \*\*selected target default\*\*
  - `tests/test_beginner_studio_return_to_writing_browser.py` line 182, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `045e1b457b3bb33c083f7f64eddc649624066c2e75aecdb7c6bbf1dd6a20b296`)
    — def test\_inspecting\_a\_connected\_item\_pauses\_writing\_and\_return\_restores\_exact\_position
  - `tests/test_series_productization.py` line 171, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "PROVENANCE" in output
  - `tests/test_series_productization.py` line 221, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "No narrative authority has changed." in default\_output
  - `docs/narrative-architecture.md` line 70, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `e26ede0e81906f958994e5850769b25e4429bda06d24d771878958a2952f2387`)
    — Author-declared identity contracts and plans are canonical when explicitly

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

### whole-story-first

- Record: `intent:93758270d354cb1b6e2b17d4`
- Owner intent; standing: **recorded\_ratification**
- Statement: The whole-story structure engine comes first; chapter drafting comes second.
- Role: preference
- Owner attribution: Auteur repository mission record; recorded authority assertion, not independently authenticated human evidence.
- Consumes: none

### auteur-product-definition

- Record: `stage:c7427633137087210f82702f`
- Forward stage: product-definition; standing: **active**
- Statement: Auteur serves creators undertaking sustained long-form and long-series narrative development. It is a local-first, author-agent narrative compiler: deterministic code owns schemas, project files, validation, persistence, provenance and retry rails; the active coding agent is the preferred generation backend, with optional provider adapters for standalone use. Creative beginners use guided authoring with progressive disclosure; advanced authors retain full inspectable control through the Python CLI and YAML/JSON/Markdown artifacts. The current owner-authorized direction is an integrated local narrative atelier extending the original toolkit; the whole-story structure engine remains primary and chapter drafting follows. Auteur is not an auto-accepting author, cloud or multi-author service, auto-publishing platform, native desktop GUI, payment or subscription service, or scraper/importer of third-party story content.
- Effect: Establishes the served beneficiaries, domain, real product boundary, authority and out-of-scope constraints, and current owner-authorized development direction for design.
- Claim ceiling: Source-grounded product definition at this revision; not a new product thesis, market or qualification claim, or permission to change mission invariants.
- Consumes: intent:2ea02b1c0314e0da80ba20b8, intent:3831e98eeb28af46015dabc7, intent:61c7c2017a10c2517e730d0e, intent:7a43eec9d79f0241382d01ab, intent:89ff5eb70128fa5fe0f32cf7, intent:93758270d354cb1b6e2b17d4, intent:9e7f37a6ff7dd69d4d178120, intent:add64fce261ba4203aa70ba7, intent:c7c2ace31487d3ff3162c7f6, intent:c9c3016d1810acaaed2619a9, intent:ca3dd1f5df4ede1bc96deddc, intent:da2a63dfee29ed2b367258ce, intent:dc31397c10e1b17adeb51d6c, intent:e0d84214c2a7ae0000215012, devstate:abbdcf8a66bde946475e2450, devstate:52d5d74cf9bc556abf8ecce6

### auteur-owner-intent-recheck

- Record: `devstate:abbdcf8a66bde946475e2450`
- Developmental state (evidence; review); standing: **reviewed**
- Statement: Auteur's 14 current owner-intent records and MISSION.md were cross-checked against the current CLI, Browser Studio, five-layer narrative architecture and owner-authorized product-convergence direction at main 1aea7da2. The current product extends the mission's narrative toolkit and browser visualization into an integrated local authoring atelier without contradicting the recorded out-of-scope boundaries or the structure-first and author-authority invariants. No genuine MISSION/actual-behavior contradiction was found; Stage 1 is retained as the starting input and no Owner Confirmation item is raised.
- Effect: Records the Stage 1 re-check and permits the Forward chain to proceed from the existing owner intent.
- Claim ceiling: Source-grounded continuity re-check at this revision; not a new owner intent, general qualification, human-usability claim or permission to alter product identity.
- Consumes: intent:2ea02b1c0314e0da80ba20b8, intent:3831e98eeb28af46015dabc7, intent:61c7c2017a10c2517e730d0e, intent:7a43eec9d79f0241382d01ab, intent:89ff5eb70128fa5fe0f32cf7, intent:93758270d354cb1b6e2b17d4, intent:9e7f37a6ff7dd69d4d178120, intent:add64fce261ba4203aa70ba7, intent:c7c2ace31487d3ff3162c7f6, intent:c9c3016d1810acaaed2619a9, intent:ca3dd1f5df4ede1bc96deddc, intent:da2a63dfee29ed2b367258ce, intent:dc31397c10e1b17adeb51d6c, intent:e0d84214c2a7ae0000215012, devstate:52d5d74cf9bc556abf8ecce6

### auteur-product-definition-established

- Record: `devstate:4cbf1ee5d147ed8cd063b00e`
- Developmental state (capability; review); standing: **reviewed**
- Statement: The Auteur product definition is established for this Forward pass: a local-first, author-agent narrative compiler with guided beginner authoring, expert CLI/artifact control, whole-story structure first, explicit author authority and provenance, and no auto-accept, cloud collaboration, auto-publishing, native desktop GUI, payments or third-party story import. The current owner-authorized direction extends the toolkit into an integrated local atelier without changing the mission invariants.
- Effect: Carries the product definition into design and preserves the central product boundary.
- Claim ceiling: Definition-stage state at this revision; not new authority, qualification or benefit claim.
- Consumes: stage:c7427633137087210f82702f

### semantic-continuity

- Record: `devstate:52d5d74cf9bc556abf8ecce6`
- Developmental state (capability; verification); standing: **verified**
- Statement: Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty.
- Effect: The repository now has durable source-pinned owner intent and continuity verification evidence usable by later Skills and sessions.
- Claim ceiling: Source-inspected implementation and focused native index/projection checks on this repository; no independent comparative qualification or general benefit.
- Previous state: devstate:ea1781d9964880be6a222e31
- Consumes: devstate:ea1781d9964880be6a222e31, intent:89ff5eb70128fa5fe0f32cf7, intent:ca3dd1f5df4ede1bc96deddc

## Linked developmental records

### auteur-product-design-adequacy

- Record: `devstate:1297f12130ae8cb9e60a3a4b`
- Developmental state (adequacy; review); standing: **reviewed**
- Statement: The design is adequate for the current bounded authoring path and for the next product repair: the five-layer narrative architecture, explicit acceptance owners, local CLI, Browser Studio, and the Explore→Write→Investigate→Return Studio slice exist and have focused browser coverage. It is not yet fully realized across every author-facing Series output: the Series Focus and Continuity Review CLI formatters currently emit 'SOURCE HISTORY' and 'No accepted story material has changed.' while the Series contract tests expect the explicit provenance heading and 'No narrative authority has changed.'; two tests fail on main. The design is not adequate evidence for full unified-author-UI completion, Investigation Notebooks, Relationship Navigator, multi-task navigation, human usability or creative effectiveness.
- Effect: Identifies the specific authority/provenance disclosure gap in the Series CLI and keeps the larger unified-author-UI and human-value claims unassessed.
- Claim ceiling: Bounded design adequacy at the inspected main revision; no product-wide, human-usability, creative-quality or release-qualification claim.
- Consumes: stage:e0ca8de64ae433d8c5fd416a
- Pinned sources:
  - `tests/test_series_productization.py` line 171, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "PROVENANCE" in output
  - `tests/test_series_productization.py` line 221, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "No narrative authority has changed." in default\_output
  - `src/auteur/series/vertical_slice_formatters.py` line 387, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `02c41bc6bd08c642870af79ad84da128125b3d545ea4adc963158854fab544b0`)
    — lines.extend(\["", "SOURCE HISTORY"\])
  - `src/auteur/series/vertical_slice_formatters.py` line 530, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `02c41bc6bd08c642870af79ad84da128125b3d545ea4adc963158854fab544b0`)
    — "No accepted story material has changed."
  - `tests/test_beginner_studio_return_to_writing_browser.py` line 182, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `045e1b457b3bb33c083f7f64eddc649624066c2e75aecdb7c6bbf1dd6a20b296`)
    — def test\_inspecting\_a\_connected\_item\_pauses\_writing\_and\_return\_restores\_exact\_position
  - `docs/design/2026-10-09-living-story-studio.md` line 15, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Graph-first Studio is the \*\*selected target default\*\*

## Deferred or rejected alternatives

### auteur-design-chat-first

- Record: `stage:3291b949671a9dfe51015f82`
- Forward stage: product-design; standing: **rejected**
- Statement: Make Auteur a generic chat/document writing assistant where model suggestions can become working story material without explicit accepted-state ownership, provenance boundaries or author acceptance.
- Effect: Would lower ceremony but conflict with author authority and accepted-state ownership.
- Claim ceiling: Rejected alternative; conflicts with owner intent.
- Alternative to: stage:e0ca8de64ae433d8c5fd416a
- Reconsider when: The owner retires the narrative-authority, provenance and no-auto-accept invariants and selects a generic writing-assistant product.
- Consumes: stage:e0ca8de64ae433d8c5fd416a, stage:c7427633137087210f82702f, devstate:4cbf1ee5d147ed8cd063b00e
- Pinned sources:
  - `MISSION.md` line 18, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `09743d4f7b99371af92fa7809bdda9d8725f5417aae526e788783c7dba09bddb`)
    — keeps canonical story state under the author's control.
  - `MISSION.md` line 48, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `09743d4f7b99371af92fa7809bdda9d8725f5417aae526e788783c7dba09bddb`)
    — explicit author action. No request may add an auto-accept mode.

### auteur-design-cli-first

- Record: `stage:a60d32580a65d56a896dd4fe`
- Forward stage: product-design; standing: **deferred**
- Statement: Make the Python CLI and YAML/JSON/Markdown artifacts the default authoring path, with the Browser Studio as an optional aid rather than the selected target default.
- Effect: Would keep advanced inspectability but make guided browser discovery optional rather than the default author experience.
- Claim ceiling: Deferred alternative; not the active product design.
- Alternative to: stage:e0ca8de64ae433d8c5fd416a
- Reconsider when: The owner reverses the selected Studio default after human evidence, or a target environment cannot support the local browser Studio and still needs authoring.
- Consumes: stage:e0ca8de64ae433d8c5fd416a, stage:c7427633137087210f82702f, devstate:4cbf1ee5d147ed8cd063b00e
- Pinned sources:
  - `docs/design/2026-10-09-living-story-studio.md` line 15, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Graph-first Studio is the \*\*selected target default\*\*
  - `README.md` line 5, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `61d2504f8018cd2dc4046b9945be813dfbc1e01a928fc0e38e4b692803b955b9`)
    — The Python CLI and YAML/JSON/Markdown artifacts remain the transparent engineering and advanced-author surface.
