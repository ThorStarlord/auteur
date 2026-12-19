# Forward development — Product architecture and alignment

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

## Active product-architecture record

### auteur-product-architecture

- Record: `stage:dc011d955c32f5c24e869d7f`
- Forward stage: product-architecture; standing: **active**
- Statement: Auteur's architecture remains a five-layer/scoped narrative compiler with separate noncanonical CanvasStore and structured Beginner Project state, explicit existing acceptance owners, and an immutable source manifest bridging them. Guided Project formation already stores the selected scope, Canvas identity, item hashes and optional working Architecture in the Project. The existing imported-draft path (stage\_imported\_chapter\_revision) stages a source-bound Working Chapter candidate and hands it to the existing Chapter review/acceptance path, but it currently records only run\_id, source\_ref, source\_sha256 and imported\_content\_sha256, omits a planning fingerprint, exposes no import provenance in DraftReviewProjection, and acceptance does not currently recheck import freshness. The missing Expression bridge can be added within these boundaries as a bounded Studio-source adapter and explicit workspace action: require a book-scope immutable Studio manifest, a selected scene item, and the current accepted Chapter 1 plan/scene-plan draft handoff; write the accepted Chapter 1 outline through outline\_from\_accepted\_continuation and Project.write\_outline; stage the exact Studio prose through the existing imported-draft path with Studio manifest, scope, Canvas revision, item and content provenance plus planning identity; expose that provenance in the draft review/workspace; and recheck import source and current planning/upstream freshness in the existing acceptance path. No new store, semantic layer, draft writer, generation backend or acceptance owner is required. The two failing Series tests are stale vocabulary expectations, not an architecture defect.
- Effect: Defines the product structural mechanisms and the bounded book-scope Studio-source adapter plus provenance/acceptance extension inside the existing imported-draft and acceptance owners.
- Claim ceiling: Architecture description at this revision; not release qualification, human-usability evidence or semantic truth.
- Previous state: stage:58c3616e26dfb1fb32dfe065
- Consumes: stage:fad1131b6e63bd0127b55733, devstate:a9efdbbd35f150ff014d846e, stage:cf785b01d4830eea3b9ae8c0, devstate:21492db45cebdff435c1244f, devstate:0da058eaa760b97f3b7b1218, devstate:52d5d74cf9bc556abf8ecce6
- Pinned sources:
  - `docs/design/2026-10-09-living-story-studio.md` line 466, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Use guided Project formation. Keep CanvasStore as the exploratory source and existing Project/Beginner state as the structured working destination. Do not merge these stores or create a parallel narrative owner.
  - `docs/design/2026-10-09-living-story-studio.md` line 480, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — A handoff creates working state only. Creating a Project, copying prose, proposing an Identity/Structure, or selecting a source does not accept narrative meaning.
  - `docs/narrative-architecture.md` line 18, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `e26ede0e81906f958994e5850769b25e4429bda06d24d771878958a2952f2387`)
    — These layers describe kinds of knowledge.
  - `docs/narrative-architecture.md` line 70, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `e26ede0e81906f958994e5850769b25e4429bda06d24d771878958a2952f2387`)
    — Author-declared identity contracts and plans are canonical when explicitly
  - `src/auteur/beginner/literary_formalization.py` line 1, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    — """Source-bound working material carried from Studio into a Beginner Project."""
  - `src/auteur/beginner/literary_formalization.py` line 53, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    — """Immutable v1 snapshot; it records working sources and never accepts canon."""
  - `src/auteur/beginner/application.py` line 733, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c5960731cfeb0955840c941aea06b1d001215452e1429a6015e48ec7f7fcef58`)
    — def create\_workspace(
  - `src/auteur/beginner/application.py` line 2119, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c5960731cfeb0955840c941aea06b1d001215452e1429a6015e48ec7f7fcef58`)
    — def draft\_chapter\_one(self, \*, expected\_session\_version: int, command\_id: str) -\> WorkspaceProjection:
  - `src/auteur/beginner/chapter_generation.py` line 150, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — Stage a source-bound import as a Working Chapter candidate for existing review.
  - `src/auteur/beginner/chapter_generation.py` line 140, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — def stage\_imported\_chapter\_revision(
  - `src/auteur/beginner/chapter_generation.py` line 112, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — def assert\_import\_source\_current(
  - `src/auteur/beginner/chapter_generation.py` line 181, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — import\_source = \{\\n            "run\_id": import\_run\_id,\\n            "source\_ref": source\_ref,\\n            "source\_sha256": source\_sha256,\\n            "imported\_content\_sha256": imported\_content\_sha256,\\n        \}
  - `src/auteur/beginner/drafting.py` line 89, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `19c3f426bd029c77362788fe78ae368b99d0c0792e1fbf8d8321e35301e0090f`)
    — def outline\_from\_accepted\_continuation(continuation: ContinuationState) -\> dict\[str, Any\]:
  - `src/auteur/beginner/drafting.py` line 490, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `19c3f426bd029c77362788fe78ae368b99d0c0792e1fbf8d8321e35301e0090f`)
    — def review\_candidate\_chapter(
  - `src/auteur/beginner/drafting.py` line 752, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `19c3f426bd029c77362788fe78ae368b99d0c0792e1fbf8d8321e35301e0090f`)
    — def accept\_beginner\_chapter(project\_root: Path, chapter\_index: int) -\> Any:
  - `src/auteur/beginner/post_draft.py` line 35, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `fefcf391a3af66687efbfab0476c4118944ca82d1fea4f95ef89fdefb9eeeb87`)
    — class DraftReviewProjection:
  - `src/auteur/beginner/post_draft.py` line 438, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `fefcf391a3af66687efbfab0476c4118944ca82d1fea4f95ef89fdefb9eeeb87`)
    — def accept\_latest\_chapter(
  - `src/auteur/project.py` line 128, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c6d742b3accf83712fb4e989de0cfc099bd2806957350410b8c0ad3f13930003`)
    — def write\_draft(
  - `src/auteur/project.py` line 123, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c6d742b3accf83712fb4e989de0cfc099bd2806957350410b8c0ad3f13930003`)
    — def write\_outline(
  - `src/auteur/beginner/literary_formalization.py` line 125, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    — if manifest.scope \!= "book":
  - `src/auteur/beginner/continuation_workflow.py` line 103, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `864f0acc4417bc5406d67d97aabd29fb507c55a1c0a4d33f4841687c7d676a10`)
    — the selected manuscript has no supported source organization for a native Outline; the source is preserved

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

### semantic-continuity

- Record: `devstate:52d5d74cf9bc556abf8ecce6`
- Developmental state (capability; verification); standing: **verified**
- Statement: Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty.
- Effect: The repository now has durable source-pinned owner intent and continuity verification evidence usable by later Skills and sessions.
- Claim ceiling: Source-inspected implementation and focused native index/projection checks on this repository; no independent comparative qualification or general benefit.
- Previous state: devstate:ea1781d9964880be6a222e31
- Consumes: devstate:ea1781d9964880be6a222e31, intent:89ff5eb70128fa5fe0f32cf7, intent:ca3dd1f5df4ede1bc96deddc

## Linked developmental records

### auteur-product-architecture-alignment

- Record: `devstate:304715e7b56966820a526f1c`
- Developmental state (architecture; review); standing: **reviewed**
- Statement: The implementation aligns with the design for the bounded book-scope Studio-to-Project Expression bridge, but the existing imported-draft path needs the bounded extension the design and roadmap require. CanvasStore and Project state remain separate; literary\_formalization persists the immutable source manifest and validates its hashes; the Beginner application owns Project creation and the Chapter 1 drafting handoff; the existing imported-draft path stages a source-bound Working Chapter candidate; and the existing review/acceptance owners retain approval. Current draft metadata records only four import-source fields and no planning fingerprint, DraftReviewProjection exposes no import provenance, and acceptance does not currently recheck import freshness. The slice must add Studio provenance and planning identity to the existing metadata, surface it in the review/workspace, and recheck source and current planning/upstream freshness in the existing acceptance path. Chapter-scope source manifests are not supported by current source-bound outline/Chapter planning and are outside this slice. The missing piece is a bounded adapter and extension, not a new architecture layer. The Series test failures are stale vocabulary expectations, not an alignment defect. Native scope configuration, full revision history, snapshot lineage, later-Chapter handoff, human usability and release qualification remain unassessed.
- Effect: Confirms the implementation/design correspondence for the bounded path and identifies the required imported-draft provenance and acceptance extension.
- Claim ceiling: Source-inspected code and focused-test alignment at this revision; no human value, release qualification or semantic truth claim.
- Previous state: devstate:62451adecd354168ed3b27fc
- Consumes: stage:dc011d955c32f5c24e869d7f
- Pinned sources:
  - `src/auteur/beginner/application.py` line 733, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c5960731cfeb0955840c941aea06b1d001215452e1429a6015e48ec7f7fcef58`)
    — def create\_workspace(
  - `src/auteur/beginner/application.py` line 2119, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c5960731cfeb0955840c941aea06b1d001215452e1429a6015e48ec7f7fcef58`)
    — def draft\_chapter\_one(self, \*, expected\_session\_version: int, command\_id: str) -\> WorkspaceProjection:
  - `src/auteur/beginner/literary_formalization.py` line 1, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    — """Source-bound working material carried from Studio into a Beginner Project."""
  - `src/auteur/beginner/chapter_generation.py` line 150, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — Stage a source-bound import as a Working Chapter candidate for existing review.
  - `src/auteur/beginner/chapter_generation.py` line 140, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — def stage\_imported\_chapter\_revision(
  - `src/auteur/beginner/chapter_generation.py` line 112, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — def assert\_import\_source\_current(
  - `src/auteur/beginner/chapter_generation.py` line 181, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c7daba5e2ff33bd648338b8e4a20b4bd438f2dc2ac52addb8022c993f83c3e6a`)
    — import\_source = \{\\n            "run\_id": import\_run\_id,\\n            "source\_ref": source\_ref,\\n            "source\_sha256": source\_sha256,\\n            "imported\_content\_sha256": imported\_content\_sha256,\\n        \}
  - `src/auteur/beginner/drafting.py` line 89, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `19c3f426bd029c77362788fe78ae368b99d0c0792e1fbf8d8321e35301e0090f`)
    — def outline\_from\_accepted\_continuation(continuation: ContinuationState) -\> dict\[str, Any\]:
  - `src/auteur/beginner/drafting.py` line 490, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `19c3f426bd029c77362788fe78ae368b99d0c0792e1fbf8d8321e35301e0090f`)
    — def review\_candidate\_chapter(
  - `src/auteur/beginner/drafting.py` line 752, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `19c3f426bd029c77362788fe78ae368b99d0c0792e1fbf8d8321e35301e0090f`)
    — def accept\_beginner\_chapter(project\_root: Path, chapter\_index: int) -\> Any:
  - `src/auteur/beginner/post_draft.py` line 35, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `fefcf391a3af66687efbfab0476c4118944ca82d1fea4f95ef89fdefb9eeeb87`)
    — class DraftReviewProjection:
  - `src/auteur/beginner/post_draft.py` line 438, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `fefcf391a3af66687efbfab0476c4118944ca82d1fea4f95ef89fdefb9eeeb87`)
    — def accept\_latest\_chapter(
  - `src/auteur/project.py` line 128, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c6d742b3accf83712fb4e989de0cfc099bd2806957350410b8c0ad3f13930003`)
    — def write\_draft(
  - `src/auteur/project.py` line 123, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `c6d742b3accf83712fb4e989de0cfc099bd2806957350410b8c0ad3f13930003`)
    — def write\_outline(
  - `src/auteur/beginner/literary_formalization.py` line 125, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    — if manifest.scope \!= "book":
  - `src/auteur/beginner/continuation_workflow.py` line 103, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `864f0acc4417bc5406d67d97aabd29fb507c55a1c0a4d33f4841687c7d676a10`)
    — the selected manuscript has no supported source organization for a native Outline; the source is preserved
  - `docs/design/2026-10-09-living-story-studio.md` line 466, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `ec35a4d8bcc9f5740384bb89c6e0df150d8510cd77279e23aa4471873c540565`)
    — Use guided Project formation. Keep CanvasStore as the exploratory source and existing Project/Beginner state as the structured working destination. Do not merge these stores or create a parallel narrative owner.

## Deferred or rejected alternatives

### auteur-architecture-generalized-layer

- Record: `stage:f4441711da781b1319e496d2`
- Forward stage: product-architecture; standing: **rejected**
- Statement: Replace the five-layer/scoped author-owned architecture with a single generalized narrative graph/store and generalized retrieval or orchestration layer.
- Effect: Would centralize cross-layer access but add a new semantic/runtime layer and risk bypassing existing owners and acceptance boundaries.
- Claim ceiling: Rejected alternative; conflicts with the architecture owner-based boundary.
- Previous state: stage:7395a9a4d879aee38e2bfeed
- Alternative to: stage:dc011d955c32f5c24e869d7f
- Reconsider when: Repeated cross-layer operations cannot be expressed through existing owners without duplicated contracts or lost provenance, and the owner authorizes a new semantic or runtime layer.
- Consumes: stage:dc011d955c32f5c24e869d7f, stage:fad1131b6e63bd0127b55733, devstate:a9efdbbd35f150ff014d846e
- Pinned sources:
  - `docs/narrative-architecture.md` line 3, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `e26ede0e81906f958994e5850769b25e4429bda06d24d771878958a2952f2387`)
    — This is the canonical architecture specification for Auteur.
  - `docs/product/auteur-product-convergence-roadmap.md` line 13, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `d30f9856f393e543a4c556749edaef6c5ab098d9f491b980129f33ad636773de`)
    — It does not select a new product thesis, change a permanent non-goal, create a new semantic layer, or authorize automatic acceptance, merging, publication or release.

### auteur-architecture-shared-provenance-presentation

- Record: `stage:934e75047d39a85f9de78431`
- Forward stage: product-architecture; standing: **deferred**
- Statement: Create a shared author-facing provenance presentation across Studio source views and Project source views rather than surface-local displays.
- Effect: Would centralize the provenance display contract across multiple Studio and Project surfaces.
- Claim ceiling: Deferred alternative; not the active architecture.
- Previous state: stage:3baa6b372e9e02f5160c48f8
- Alternative to: stage:dc011d955c32f5c24e869d7f
- Reconsider when: Multiple Studio or Project surfaces must show the same source manifest and their labels or selected items begin to diverge.
- Consumes: stage:dc011d955c32f5c24e869d7f, stage:fad1131b6e63bd0127b55733, devstate:a9efdbbd35f150ff014d846e
- Pinned sources:
  - `docs/narrative-architecture.md` line 37, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `e26ede0e81906f958994e5850769b25e4429bda06d24d771878958a2952f2387`)
    — provenance operate across the semantic layers.
  - `src/auteur/beginner/literary_formalization.py` line 53, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `2b404166843d11084e62a4cd609f84cca171c26a7941b5a94c7d2c7c55d1ab47`)
    — """Immutable v1 snapshot; it records working sources and never accepts canon."""
