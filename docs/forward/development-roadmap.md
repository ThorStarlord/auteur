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

- Record: `stage:405461eb55e0e8a7ae9d98c5`
- Forward stage: development-roadmap; standing: **active**
- Statement: The next bounded product step is to repair the Series author-facing authority and provenance disclosure in the existing Series Focus and Continuity Review CLI formatters: explicitly include the provenance heading and term and the unchanged-narrative-authority assurance expected by the Series productization tests, while preserving the plain-language wording introduced for author readability. Then run the focused Series productization tests and the relevant Auteur checks. After that, reassess the next step from actual evidence: continue the owner-selected Unified Author UI follow-ons only as bounded, owner or ticket-authorized work, or address another concrete author-facing seam. Do not implement the full Unified Author UI design at once, do not add a new semantic layer, store or runtime, and do not weaken author authority, provenance or no-auto-accept. The broader M6/M7 convergence, human usability, creative value and release qualification remain open.
- Effect: Sets the next bounded product repair and evidence-based reassessment order without selecting a new product thesis or large unratified feature.
- Claim ceiling: Roadmap proposal at this revision; no implementation authority by itself, no calendar or qualification claim, and later UI follow-ons remain owner or ticket-gated.
- Consumes: stage:f372bac8b207c80be816752a, devstate:a83b0dbcbab7397d2baea22d, devstate:4cbf1ee5d147ed8cd063b00e, devstate:1297f12130ae8cb9e60a3a4b, devstate:abbdcf8a66bde946475e2450, devstate:52d5d74cf9bc556abf8ecce6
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
  - `docs/product/auteur-product-convergence-roadmap.md` line 11, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `d30f9856f393e543a4c556749edaef6c5ab098d9f491b980129f33ad636773de`)
    — Select \*\*the evolved atelier as the target; the existing bounded 1.0 support scope is an intermediate milestone\*\*
  - `docs/product/auteur-product-convergence-roadmap.md` line 13, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `d30f9856f393e543a4c556749edaef6c5ab098d9f491b980129f33ad636773de`)
    — It does not select a new product thesis, change a permanent non-goal, create a new semantic layer, or authorize automatic acceptance, merging, publication or release.
  - `docs/design/2026-10-09-living-story-studio.md` line 15, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Graph-first Studio is the \*\*selected target default\*\*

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

### auteur-product-design

- Record: `stage:e0ca8de64ae433d8c5fd416a`
- Forward stage: product-design; standing: **active**
- Statement: The intended experience is a single, inspectable creative loop over Auteur's existing narrative owners. A creator can begin from a Story Vision or rough idea, work through Story Lenses and a provisional Narrative Architecture, move into prose from a scene in the local Browser Studio or use the Python CLI and YAML/JSON/Markdown artifacts, inspect source-backed explanations and provenance, and return to the same writing task without losing the working document or confusing working material with accepted story. Accepted identity, plans and prose become canonical only through explicit author actions with provenance and no hidden mutation. The experience also holds for changed cases: a read-only preview or failed save that must not silently change the active writing task; a changed or unavailable source; a pending owner decision; a rejected or returned creative choice; a fresh browser session that re-enters the durable working document; and advanced-author Series Focus/Continuity Review read-only views that must explicitly disclose provenance and that no narrative authority has changed.
- Effect: Defines the target author/agent experience, ordinary and changed cases, authority/provenance obligations and the Series CLI disclosure expectation for the next adequacy assessment.
- Claim ceiling: Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.
- Consumes: stage:c7427633137087210f82702f, devstate:4cbf1ee5d147ed8cd063b00e

### auteur-product-design-adequacy

- Record: `devstate:1297f12130ae8cb9e60a3a4b`
- Developmental state (adequacy; review); standing: **reviewed**
- Statement: The design is adequate for the current bounded authoring path and for the next product repair: the five-layer narrative architecture, explicit acceptance owners, local CLI, Browser Studio, and the Explore→Write→Investigate→Return Studio slice exist and have focused browser coverage. It is not yet fully realized across every author-facing Series output: the Series Focus and Continuity Review CLI formatters currently emit 'SOURCE HISTORY' and 'No accepted story material has changed.' while the Series contract tests expect the explicit provenance heading and 'No narrative authority has changed.'; two tests fail on main. The design is not adequate evidence for full unified-author-UI completion, Investigation Notebooks, Relationship Navigator, multi-task navigation, human usability or creative effectiveness.
- Effect: Identifies the specific authority/provenance disclosure gap in the Series CLI and keeps the larger unified-author-UI and human-value claims unassessed.
- Claim ceiling: Bounded design adequacy at the inspected main revision; no product-wide, human-usability, creative-quality or release-qualification claim.
- Consumes: stage:e0ca8de64ae433d8c5fd416a

### auteur-product-architecture

- Record: `stage:f372bac8b207c80be816752a`
- Forward stage: product-architecture; standing: **active**
- Statement: Auteur's canonical architecture is a five-layer narrative compiler (Ontology, Identity, Structure, Realization, Expression) across optional Universe/Series/Book/Chapter/Scene scopes, with validation, orchestration, editing, versioning, diagnostics, import/export and provenance as cross-cutting systems. Author-declared identity contracts and plans become canonical only through explicit acceptance; compiled graphs, reports and working material are derived/noncanonical. The local Python CLI and Browser Studio call the same narrative owners; a backend-neutral host-agent boundary supplies creative generation, with optional provider adapters. Series Focus and Continuity Review are derived read-only views produced by the Series productization layer; the identified authority/provenance gap is owned by \`src/auteur/series/vertical\_slice\_formatters.py\`, which already receives the report provenance and can render the expected disclosure without a new store, semantic layer or orchestration runtime.
- Effect: Defines the product structural mechanisms, owner boundaries and the localized Series formatter boundary for the identified gap.
- Claim ceiling: Architecture description at this revision; independent review is recorded separately; not release qualification, human-usability evidence or semantic truth.
- Consumes: stage:e0ca8de64ae433d8c5fd416a, devstate:1297f12130ae8cb9e60a3a4b, devstate:4cbf1ee5d147ed8cd063b00e, devstate:abbdcf8a66bde946475e2450, devstate:52d5d74cf9bc556abf8ecce6

### auteur-product-architecture-alignment

- Record: `devstate:a83b0dbcbab7397d2baea22d`
- Developmental state (architecture; review); standing: **reviewed**
- Statement: The current implementation aligns with the canonical architecture for the inspected authoring and Series surfaces: five-layer/scoped owners, explicit acceptance, local CLI and Browser Studio, host-agent generation boundary, and the Series Focus/Continuity Review formatter all exist. The observed provenance/authority disclosure gap is localized to the presentation formatter; the report already carries provenance and no new semantic layer, store or runtime is needed. The two failing Series productization tests are evidence of a localized contract mismatch, not a missing architectural layer. Human usability, the full unified-author-UI target and release qualification remain unassessed.
- Effect: Confirms the architecture/realization correspondence for the bounded path and directs the fix to the existing formatter owner.
- Claim ceiling: Source-inspected code and focused-test alignment at this revision; independent review is recorded separately; no human value, release qualification or semantic truth claim.
- Consumes: stage:f372bac8b207c80be816752a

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

### auteur-development-roadmap-established

- Record: `devstate:b0bc2e539fd6cda3cc6928fc`
- Developmental state (capability; review); standing: **reviewed**
- Statement: The Auteur Forward development roadmap is established for the next bounded step: repair the Series author-facing provenance and narrative-authority disclosure, verify the focused Series tests, then reassess the next UI or Series seam from evidence; the broader Unified Author UI follow-ons remain owner or ticket-gated.
- Effect: Carries the roadmap into the typed continuity state for Cycle 2 and later sessions.
- Claim ceiling: Roadmap state at this revision; no implementation authorization, calendar commitment, human-value or qualification claim.
- Consumes: stage:405461eb55e0e8a7ae9d98c5
- Pinned sources:
  - `tests/test_series_productization.py` line 171, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "PROVENANCE" in output
  - `src/auteur/series/vertical_slice_formatters.py` line 530, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `02c41bc6bd08c642870af79ad84da128125b3d545ea4adc963158854fab544b0`)
    — "No accepted story material has changed."
  - `docs/product/auteur-product-convergence-roadmap.md` line 11, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `d30f9856f393e543a4c556749edaef6c5ab098d9f491b980129f33ad636773de`)
    — Select \*\*the evolved atelier as the target; the existing bounded 1.0 support scope is an intermediate milestone\*\*

## Deferred or rejected alternatives

### auteur-roadmap-test-only-reconcile

- Record: `stage:db1bf2c2c4955f85f6495878`
- Forward stage: development-roadmap; standing: **rejected**
- Statement: Resolve the two failing Series assertions only by changing the tests to the current author-readable wording, leaving the product output unchanged.
- Effect: Would remove the test failures without restoring the explicit provenance and narrative-authority disclosure in the author-facing CLI output.
- Claim ceiling: Rejected alternative; conflicts with the owner author-authority/provenance intent and the current Series contract tests.
- Alternative to: stage:405461eb55e0e8a7ae9d98c5
- Reconsider when: The owner explicitly confirms that the current author-readable wording supersedes the explicit provenance/authority disclosure contract.
- Consumes: stage:405461eb55e0e8a7ae9d98c5, stage:f372bac8b207c80be816752a, devstate:a83b0dbcbab7397d2baea22d, devstate:1297f12130ae8cb9e60a3a4b
- Pinned sources:
  - `tests/test_series_productization.py` line 171, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "PROVENANCE" in output
  - `src/auteur/series/vertical_slice_formatters.py` line 387, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `02c41bc6bd08c642870af79ad84da128125b3d545ea4adc963158854fab544b0`)
    — lines.extend(\["", "SOURCE HISTORY"\])
  - `tests/test_series_productization.py` line 221, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "No narrative authority has changed." in default\_output

### auteur-roadmap-ui-follow-on-first

- Record: `stage:805e472d91bc3557941b9884`
- Forward stage: development-roadmap; standing: **deferred**
- Statement: Prioritize a further owner-selected Unified Author UI follow-on, for example investigation notebooks or relationship navigation, before repairing the Series authority and provenance disclosure.
- Effect: Would advance the broader Studio experience before the localized Series CLI contract repair.
- Claim ceiling: Deferred alternative; not the active roadmap.
- Alternative to: stage:405461eb55e0e8a7ae9d98c5
- Reconsider when: The owner or an authorized ticket selects a specific UI follow-on as the next priority, or independent evidence shows the Series disclosure contract is not a product requirement.
- Consumes: stage:405461eb55e0e8a7ae9d98c5, stage:f372bac8b207c80be816752a, devstate:a83b0dbcbab7397d2baea22d, devstate:1297f12130ae8cb9e60a3a4b
- Pinned sources:
  - `docs/design/2026-10-09-living-story-studio.md` line 15, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Graph-first Studio is the \*\*selected target default\*\*
  - `docs/product/auteur-product-convergence-roadmap.md` line 11, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `d30f9856f393e543a4c556749edaef6c5ab098d9f491b980129f33ad636773de`)
    — Select \*\*the evolved atelier as the target; the existing bounded 1.0 support scope is an intermediate milestone\*\*
