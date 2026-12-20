# Owner Decision & Roadmap Brief

Repository: **ThorStarlord/auteur**

Generated from the same indexed typed records as the Forward stage views. Do not edit;
regenerate with `sensemaking-skills semantic owner-brief-render`. Where a record does not
state something, this brief says so instead of filling the gap. Nothing here grants
action authority or establishes semantic truth.

## 1. Upstream stage choices (Stages 1 -> 4)

What each upstream stage actually decided, what it carries forward, what it deliberately does not claim, and what is still open.

### Stage 1 - Owner Intent

**Stated directly by the owner:**

- The owner selected the current plain Series wording, directed the two stale tests to be reconciled as maintenance, and named the Studio-to-Project transition as the next product priority for Cycle 2.

**Recorded in repository documents as owner-ratified:**

- Any operation modifying StoryIdentity requires explicit author action, shows the proposed change, persists atomically, retains provenance and rationale, and leaves prior state unchanged on failure.
- No breaking changes to existing Series, Book, or Story Identity layers.
- Creative beginners using guided authoring with progressive disclosure remain the intended default experience, while advanced authors and engineers retain full, inspectable control.
- Deterministic validation: same input, same choices, same verdict, always.
- Author-facing behavior must not depend on a specific coding-agent vendor, model family, session format, tool name or provider credential; a capable active coding agent is preferred as the generation backend.
- No cloud, multi-author, or real-time collaboration service; Auteur is single-author and local-first.
- A failed write never corrupts or half-destroys the prior state.
- No auto-accept: a recommendation never becomes canonical state without an explicit author action, and no request may add an auto-accept mode.
- No auto-publishing to external platforms such as Kindle, WebNovel or RoyalRoad.
- No native GUI app; the browser phase visualization stays, and a desktop app does not appear.
- No payments or subscription billing.
- No scraping or importing third-party story content.
- Auteur exists to expand what creators and intelligent agents can conceive, create, develop, transform, and sustain together, with realized creative value as the objective.
- The whole-story structure engine comes first; chapter drafting comes second.

### Stage 2 - Product Definition - What the product is

- **Decision:** Auteur serves creators undertaking sustained long-form and long-series narrative development. It is a local-first, author-agent narrative compiler: deterministic code owns schemas, project files, validation, persistence, provenance and retry rails; the active coding agent is the preferred generation backend, with optional provider adapters for standalone use. Creative beginners use guided authoring with progressive disclosure; advanced authors retain full inspectable control through the Python CLI and YAML/JSON/Markdown artifacts. The current owner-authorized direction is an integrated local narrative atelier extending the original toolkit; the whole-story structure engine remains primary and chapter drafting follows. Auteur is not an auto-accepting author, cloud or multi-author service, auto-publishing platform, native desktop GUI, payment or subscription service, or scraper/importer of third-party story content.
- **What it carries forward:** Establishes the served beneficiaries, domain, real product boundary, authority and out-of-scope constraints, and current owner-authorized development direction for design.
- **What it does not establish (governing assumption):** Source-grounded product definition at this revision; not a new product thesis, market or qualification claim, or permission to change mission invariants.
- **Open gaps:** none recorded as proposed, blocked or unassessed for this stage.

<sub>Traceable record: `stage:cf785b01d4830eea3b9ae8c0` (identity only; read the text above).</sub>

### Stage 3 - Product Design - How the product should be experienced

- **Decision:** The owner-selected Guided Project formation remains the author experience for moving exploratory Studio work into a Project: the author explicitly continues selected Studio source, chooses the intended scope, inspects the source-bound working Project and its provenance, resolves representational gaps through the existing composition and promotion owners, and enters the native Identity, Structure, Chapter and Expression lifecycle without pretending the source is already accepted. The current design focus is the missing Expression bridge within that transition for a book-scope source manifest: a selected Studio working-prose scene should be able to enter a new Chapter 1 working draft through the existing Chapter owner and its Keep-this-draft acceptance path, with exact source-manifest, scope, Canvas revision, item identity and content-hash provenance. The review surface must show the Studio source origin, and acceptance must refuse a draft whose import source or accepted planning context is no longer current. Creating or copying the draft does not accept it; the author retains acceptance authority. The design covers changed cases including a stale or unavailable source, changed upstream planning, an unsupported scope or item, a failed write, fresh-process resumption, and retention of earlier drafts. Chapter-scope, series, universe and scene source manifests require a larger source-bound planning expansion and are outside this slice, as are complete working-prose revision history, in-place snapshot refresh or lineage, later-Chapter working-prose handoff and the broader Unified Author UI.
- **What it carries forward:** Defines the book-scope author experience, provenance display and acceptance-freshness obligations for the next adequacy assessment.
- **What it does not establish (governing assumption):** Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.
- **Open gaps:** none recorded as proposed, blocked or unassessed for this stage.

<sub>Traceable record: `stage:fad1131b6e63bd0127b55733` (identity only; read the text above).</sub>

### Stage 4 - Product Architecture - How the product is built

- **Decision:** Auteur's architecture remains a five-layer/scoped narrative compiler with separate noncanonical CanvasStore and structured Beginner Project state, explicit existing acceptance owners, and an immutable source manifest bridging them. Guided Project formation already stores the selected scope, Canvas identity, item hashes and optional working Architecture in the Project. The existing imported-draft path (stage\_imported\_chapter\_revision) stages a source-bound Working Chapter candidate and hands it to the existing Chapter review/acceptance path, but it currently records only run\_id, source\_ref, source\_sha256 and imported\_content\_sha256, omits a planning fingerprint, exposes no import provenance in DraftReviewProjection, and acceptance does not currently recheck import freshness. The missing Expression bridge can be added within these boundaries as a bounded Studio-source adapter and explicit workspace action: require a book-scope immutable Studio manifest, a selected scene item, and the current accepted Chapter 1 plan/scene-plan draft handoff; write the accepted Chapter 1 outline through outline\_from\_accepted\_continuation and Project.write\_outline; stage the exact Studio prose through the existing imported-draft path with Studio manifest, scope, Canvas revision, item and content provenance plus planning identity; expose that provenance in the draft review/workspace; and recheck import source and current planning/upstream freshness in the existing acceptance path. No new store, semantic layer, draft writer, generation backend or acceptance owner is required. The two failing Series tests are stale vocabulary expectations, not an architecture defect.
- **What it carries forward:** Defines the product structural mechanisms and the bounded book-scope Studio-source adapter plus provenance/acceptance extension inside the existing imported-draft and acceptance owners.
- **What it does not establish (governing assumption):** Architecture description at this revision; not release qualification, human-usability evidence or semantic truth.
- **Open gaps:** none recorded as proposed, blocked or unassessed for this stage.

<sub>Traceable record: `stage:dc011d955c32f5c24e869d7f` (identity only; read the text above).</sub>

## 2. All explored options (divergent exploration review)

For every decision fork: the chosen option, then every option that was set aside, what each would have meant, why it is not current, and the plain condition that would reopen it.

### Stage 2 - Product Definition - What the product is

**Chosen: Auteur product definition**

- **What it is:** Auteur serves creators undertaking sustained long-form and long-series narrative development. It is a local-first, author-agent narrative compiler: deterministic code owns schemas, project files, validation, persistence, provenance and retry rails; the active coding agent is the preferred generation backend, with optional provider adapters for standalone use. Creative beginners use guided authoring with progressive disclosure; advanced authors retain full inspectable control through the Python CLI and YAML/JSON/Markdown artifacts. The current owner-authorized direction is an integrated local narrative atelier extending the original toolkit; the whole-story structure engine remains primary and chapter drafting follows. Auteur is not an auto-accepting author, cloud or multi-author service, auto-publishing platform, native desktop GUI, payment or subscription service, or scraper/importer of third-party story content.
- **What you gain:** Establishes the served beneficiaries, domain, real product boundary, authority and out-of-scope constraints, and current owner-authorized development direction for design.
- **What it leaves unproven:** Source-grounded product definition at this revision; not a new product thesis, market or qualification claim, or permission to change mission invariants.

No alternative was recorded for this fork. A single-option fork was not explored divergently; treat that as a review gap.

<sub>Traceable record: `stage:cf785b01d4830eea3b9ae8c0` (identity only; read the text above).</sub>

### Stage 3 - Product Design - How the product should be experienced

**Chosen: Auteur product design**

- **What it is:** The owner-selected Guided Project formation remains the author experience for moving exploratory Studio work into a Project: the author explicitly continues selected Studio source, chooses the intended scope, inspects the source-bound working Project and its provenance, resolves representational gaps through the existing composition and promotion owners, and enters the native Identity, Structure, Chapter and Expression lifecycle without pretending the source is already accepted. The current design focus is the missing Expression bridge within that transition for a book-scope source manifest: a selected Studio working-prose scene should be able to enter a new Chapter 1 working draft through the existing Chapter owner and its Keep-this-draft acceptance path, with exact source-manifest, scope, Canvas revision, item identity and content-hash provenance. The review surface must show the Studio source origin, and acceptance must refuse a draft whose import source or accepted planning context is no longer current. Creating or copying the draft does not accept it; the author retains acceptance authority. The design covers changed cases including a stale or unavailable source, changed upstream planning, an unsupported scope or item, a failed write, fresh-process resumption, and retention of earlier drafts. Chapter-scope, series, universe and scene source manifests require a larger source-bound planning expansion and are outside this slice, as are complete working-prose revision history, in-place snapshot refresh or lineage, later-Chapter working-prose handoff and the broader Unified Author UI.
- **What you gain:** Defines the book-scope author experience, provenance display and acceptance-freshness obligations for the next adequacy assessment.
- **What it leaves unproven:** Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.

**Rejected (closed unless its revisit condition occurs): Auteur design chat first**

- **What it is:** Use a generic chat-first writing assistant. It may ask the author to confirm changes, but it would not preserve Auteur's five-layer accepted-state owners, explicit scope acceptance or the Studio-to-Project source-manifest provenance.
- **What it would give you:** Would lower ceremony but conflict with the accepted-state, provenance and author-authority boundary.
- **Why the chosen option currently wins:** Rejected alternative; conflicts with owner intent.
- **Revisit when:** The owner retires the five-layer accepted-state, provenance and no-auto-accept invariants and selects a generic writing-assistant product.

**Deferred (kept open): Auteur design cli first**

- **What it is:** Make the Python CLI and YAML/JSON/Markdown artifacts the default authoring path, with the Browser Studio and Guided Project formation as optional aids.
- **What it would give you:** Would keep advanced inspectability but make guided Studio discovery optional rather than the selected default author experience.
- **Why the chosen option currently wins:** Deferred alternative; not the active product design.
- **Revisit when:** The owner reverses the selected Studio default after human evidence, or a target environment cannot support the local browser Studio and still needs authoring.

**Deferred (kept open): Auteur design explicit transfer**

- **What it is:** Use explicit transfer/export between Studio and the Project, leaving the author to reconstruct scope, source choices and earlier decisions in the next workspace.
- **What it would give you:** Would preserve a simpler transfer surface but leave the central continuity work with the author.
- **Why the chosen option currently wins:** Deferred alternative; not the active product design.
- **Revisit when:** Guided Project formation adds more ceremony than continuity value for a simple project, or the author needs only a one-way direct transfer without preserved source identity.

**Rejected (closed unless its revisit condition occurs): Auteur design one workspace**

- **What it is:** Use one continuous workspace/store that merges CanvasStore and Project authorities into a single authoring surface.
- **What it would give you:** Would make transitions seamless but risk collapsing the exploratory and accepted-state authorities.
- **Why the chosen option currently wins:** Rejected alternative; not the active product design.
- **Revisit when:** The separate stores repeatedly lose source identity or acceptance boundaries, and the owner authorizes a single store.

<sub>Traceable record: `stage:fad1131b6e63bd0127b55733` (identity only; read the text above).</sub>

### Stage 4 - Product Architecture - How the product is built

**Chosen: Auteur product architecture**

- **What it is:** Auteur's architecture remains a five-layer/scoped narrative compiler with separate noncanonical CanvasStore and structured Beginner Project state, explicit existing acceptance owners, and an immutable source manifest bridging them. Guided Project formation already stores the selected scope, Canvas identity, item hashes and optional working Architecture in the Project. The existing imported-draft path (stage\_imported\_chapter\_revision) stages a source-bound Working Chapter candidate and hands it to the existing Chapter review/acceptance path, but it currently records only run\_id, source\_ref, source\_sha256 and imported\_content\_sha256, omits a planning fingerprint, exposes no import provenance in DraftReviewProjection, and acceptance does not currently recheck import freshness. The missing Expression bridge can be added within these boundaries as a bounded Studio-source adapter and explicit workspace action: require a book-scope immutable Studio manifest, a selected scene item, and the current accepted Chapter 1 plan/scene-plan draft handoff; write the accepted Chapter 1 outline through outline\_from\_accepted\_continuation and Project.write\_outline; stage the exact Studio prose through the existing imported-draft path with Studio manifest, scope, Canvas revision, item and content provenance plus planning identity; expose that provenance in the draft review/workspace; and recheck import source and current planning/upstream freshness in the existing acceptance path. No new store, semantic layer, draft writer, generation backend or acceptance owner is required. The two failing Series tests are stale vocabulary expectations, not an architecture defect.
- **What you gain:** Defines the product structural mechanisms and the bounded book-scope Studio-source adapter plus provenance/acceptance extension inside the existing imported-draft and acceptance owners.
- **What it leaves unproven:** Architecture description at this revision; not release qualification, human-usability evidence or semantic truth.

**Rejected (closed unless its revisit condition occurs): Auteur architecture generalized layer**

- **What it is:** Replace the five-layer/scoped author-owned architecture with a single generalized narrative graph/store and generalized retrieval or orchestration layer.
- **What it would give you:** Would centralize cross-layer access but add a new semantic/runtime layer and risk bypassing existing owners and acceptance boundaries.
- **Why the chosen option currently wins:** Rejected alternative; conflicts with the architecture owner-based boundary.
- **Revisit when:** Repeated cross-layer operations cannot be expressed through existing owners without duplicated contracts or lost provenance, and the owner authorizes a new semantic or runtime layer.

**Deferred (kept open): Auteur architecture shared provenance presentation**

- **What it is:** Create a shared author-facing provenance presentation across Studio source views and Project source views rather than surface-local displays.
- **What it would give you:** Would centralize the provenance display contract across multiple Studio and Project surfaces.
- **Why the chosen option currently wins:** Deferred alternative; not the active architecture.
- **Revisit when:** Multiple Studio or Project surfaces must show the same source manifest and their labels or selected items begin to diverge.

<sub>Traceable record: `stage:dc011d955c32f5c24e869d7f` (identity only; read the text above).</sub>

### Stage 5 - Development Roadmap - What to build next

**Chosen: Auteur development roadmap**

- **What it is:** The next bounded product work is the book-scope Studio working-prose to Chapter 1 Expression bridge. Following the owner's direct next-priority decision, add an explicit workspace action that lets an author choose a selected scene from a book-scope immutable Studio source manifest and stage its exact working prose as a new Chapter 1 working draft through the existing source-bound imported-draft path, after the accepted Chapter 1 plan/scene-plan draft handoff is current; write the accepted Chapter 1 outline through the existing continuation-to-outline and Project.write\_outline path. Extend the existing imported-draft metadata with Studio manifest, scope, Canvas revision, item ID/title/kind/content hash and planning identity; surface that provenance in the draft review/workspace; and recheck import-source and current planning/upstream freshness in the existing acceptance path so the Keep-this-draft owner refuses a stale source or planning context. Keep earlier drafts and accepted state unchanged; the existing Keep-this-draft acceptance owner remains the only acceptance path. The two stale Series productization tests are owner-confirmed maintenance and should be updated to the current owner-selected wording. Verify the new adapter, source-manifest and scope refusal cases, provenance display, acceptance freshness refusal, existing imported-draft review/acceptance, browser action and stale-test reconciliation. After that, reassess. Chapter-scope source-manifest support, native scope configuration, full working-prose revision history, in-place snapshot refresh or lineage, later-Chapter working-prose handoff, the broader Unified Author UI and human or creative qualification remain open; chapter-scope support would require expanding source-bound Chapter planning.
- **What you gain:** Sets the next bounded book-scope product repair, including the existing imported-draft provenance/acceptance extension and evidence-based reassessment order.
- **What it leaves unproven:** Roadmap proposal at this revision; no implementation authority by itself, no calendar or qualification claim, and later UI follow-ons remain owner or ticket-gated.

**Deferred (kept open): Auteur roadmap full working prose history first**

- **What it is:** Build complete Studio working-prose revision history and reviewable Project snapshot lineage before a current-snapshot Chapter 1 draft bridge.
- **What it would give you:** Would address the full history and snapshot-lineage limitation before the current-prose bridge.
- **Why the chosen option currently wins:** Deferred alternative; not the active roadmap.
- **Revisit when:** Author evidence shows a single current-prose snapshot loses necessary revision context or in-place refresh is required.

**Deferred (kept open): Auteur roadmap native scope first**

- **What it is:** Configure the chosen scope into native Project, Book, Series, Universe or Scene owners before building the Studio working-prose to Chapter 1 bridge.
- **What it would give you:** Would address the scope-label limitation before the working-prose Expression bridge.
- **Why the chosen option currently wins:** Deferred alternative; not the active roadmap.
- **Revisit when:** The working-intent scope label blocks author decisions, the owner prioritizes native scope formalization over the Expression bridge, or the owner requires chapter-scope source-manifest support that needs expanded source-bound Chapter planning.

**Rejected (closed unless its revisit condition occurs): Auteur roadmap test only reconcile**

- **What it is:** Resolve only the stale Series tests as maintenance and make no further Studio-to-Project product change this cycle.
- **What it would give you:** Would remove the stale test failures without advancing the owner-selected Studio-to-Project priority.
- **Why the chosen option currently wins:** Rejected alternative for this cycle; not the active roadmap.
- **Revisit when:** The owner determines that no bounded Studio-to-Project product change is warranted this cycle.

**Rejected (closed unless its revisit condition occurs): Auteur roadmap ui follow on first**

- **What it is:** Prioritize another Unified Author UI follow-on before the Studio working-prose bridge.
- **What it would give you:** Would advance the broader Studio direction before the owner-selected Studio-to-Project priority and the bounded Expression bridge.
- **Why the chosen option currently wins:** Rejected alternative for this cycle; not the active roadmap.
- **Revisit when:** The owner later selects a different UI priority before this roadmap is executed.

<sub>Traceable record: `stage:9edf561fe172617e99cf0192` (identity only; read the text above).</sub>

### Adaptive stage selection - what to do next

**Chosen: carry out construction or verification work (target: verification)**

- **Reasoning:** Execute the final hosted L1 run and report for the repaired book-scope Studio working-prose bridge. The repair is independently reviewed; local feature and product tests passed. The validation job must use PR base 667572b734353dc288d954b0b3cc78f5ba614b91 and will include two known pre-existing baseline failures and skip the new browser test without Playwright. Run and report that result honestly; do not treat it as a green gate. Under the known-baseline-failure policy, merge after reporting; a green run would require a separate authorized maintenance change to the two stale baseline tests. The selection does not start another product slice and does not accept narrative state. The adaptive-selection object identity remains inherited from the earlier selection to preserve the supersession chain; the statement states the current responsibility.
- **What it does:** Selects the final hosted-L1 run and honest baseline reporting before merge, with the repaired verification and post-repair review in place.
- **Other dispositions considered:** advance to the next Forward stage; stop and ask the owner; reopen a previously deferred option; go back and revise an earlier stage. The selection record states why none of them is warranted now.
- **Revisit when:** The hosted run exposes a material new product, architecture or evidence problem beyond the two known baseline failures; return to the appropriate upstream or construction responsibility before merge. If the run and report are complete, merge under the known-baseline-failure policy and reassess the next Studio-to-Project roadmap step.

<sub>Traceable record: `adaptive:b0f5e194a21f7c28d85226fe` (identity only; read the text above).</sub>

## 3. Final development roadmap (Stage 5)

- **Next milestone:** The next bounded product work is the book-scope Studio working-prose to Chapter 1 Expression bridge. Following the owner's direct next-priority decision, add an explicit workspace action that lets an author choose a selected scene from a book-scope immutable Studio source manifest and stage its exact working prose as a new Chapter 1 working draft through the existing source-bound imported-draft path, after the accepted Chapter 1 plan/scene-plan draft handoff is current; write the accepted Chapter 1 outline through the existing continuation-to-outline and Project.write\_outline path. Extend the existing imported-draft metadata with Studio manifest, scope, Canvas revision, item ID/title/kind/content hash and planning identity; surface that provenance in the draft review/workspace; and recheck import-source and current planning/upstream freshness in the existing acceptance path so the Keep-this-draft owner refuses a stale source or planning context. Keep earlier drafts and accepted state unchanged; the existing Keep-this-draft acceptance owner remains the only acceptance path. The two stale Series productization tests are owner-confirmed maintenance and should be updated to the current owner-selected wording. Verify the new adapter, source-manifest and scope refusal cases, provenance display, acceptance freshness refusal, existing imported-draft review/acceptance, browser action and stale-test reconciliation. After that, reassess. Chapter-scope source-manifest support, native scope configuration, full working-prose revision history, in-place snapshot refresh or lineage, later-Chapter working-prose handoff, the broader Unified Author UI and human or creative qualification remain open; chapter-scope support would require expanding source-bound Chapter planning.
- **What it unlocks:** Sets the next bounded book-scope product repair, including the existing imported-draft provenance/acceptance extension and evidence-based reassessment order.
- **Depends on:** Auteur product definition; Auteur product architecture
- **Explicit non-goals:**
  - Roadmap proposal at this revision; no implementation authority by itself, no calendar or qualification claim, and later UI follow-ons remain owner or ticket-gated.
  - Not: Build complete Studio working-prose revision history and reviewable Project snapshot lineage before a current-snapshot Chapter 1 draft bridge.
  - Not: Configure the chosen scope into native Project, Book, Series, Universe or Scene owners before building the Studio working-prose to Chapter 1 bridge.
  - Not: Resolve only the stale Series tests as maintenance and make no further Studio-to-Project product change this cycle.
  - Not: Prioritize another Unified Author UI follow-on before the Studio working-prose bridge.
- **Real-world evidence of success so far (distinct from unit tests):**
  - Auteur's project-scope Sensemaking Skills match the ad5a9370 CLI with no skew; forward-stages and adaptive-selections packs are compacted without losing claim ids or pins; the Owner Decision and Roadmap Brief is rendered; and the five pre-existing hosted-L1 baseline failures (three Playwright collection errors and two stale seed-blueprint expectations) are repaired by test maintenance only, superseding the earlier known-baseline disposition. _Limit:_ Focused local tests, independent review and hosted L1 focused validation; no full-suite, human-usability or release-qualification claim.
  - The repaired Studio working-prose bridge has passed the second independent fresh-context review with no remaining High or Medium code or product-boundary defect. The malformed-metadata contract file passes 21 tests total, including six malformed-metadata cases; the earlier '21 malformed-metadata tests' wording is corrected. The optional hosted L1 run must use PR base 667572b7, will include two known pre-existing baseline failures, and will skip the new browser test without Playwright; it is to be run and reported, not treated as a green gate. Under the known-baseline-failure policy the PR can merge after that report; a green run would require a separate authorized maintenance change. _Limit:_ Focused local tests and independent review at the repaired head; hosted L1 is not yet run and is expected to show two pre-existing baseline failures; no green-CI, human-usability, creative-value or release-qualification claim.
  - Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty. _Limit:_ Source-inspected implementation and focused native index/projection checks on this repository; no independent comparative qualification or general benefit.
- **Downstream build and verification results recorded against this roadmap:**
  - None yet. Success has not been demonstrated on the milestone itself.

<sub>Traceable record: `stage:9edf561fe172617e99cf0192` (identity only; read the text above).</sub>

## 4. Independent critic objections and owner choice points

### What independent review found

- The second independent Cycle 2 fresh-context review found the repair substantively sound, with no remaining High or Medium code or product-boundary defect. It confirmed the malformed-metadata regression is fixed, the shared import-source/planning guard covers both Keep-this-draft and direct CLI acceptance, crash reconciliation is preserved and tested, and the idempotency evidence is corrected and covered. It found two Low accuracy items: the '21 malformed-metadata tests' wording counts all 21 tests in the contract file rather than the six malformed-metadata parameters, and the original build evidence still contains superseded wording. It also confirmed the optional L1 job cannot be green on this base because it includes two known pre-existing baseline failures; the run must use PR base 667572b7 and report them honestly. PR 2 is mergeable under the known-baseline-failure policy once this review is recorded and that hosted run is reported. _Limit:_ Independent review at the repaired head; not semantic truth, implementation authority, release qualification or a green-CI claim. Two pre-existing L1 failures remain reported.
- The third independent fresh-context review found the chain substantively sound and ready for PR 1 merge after normal verification, conditional on two record-accuracy corrections: recording this third review state and removing the unsupported 'owner-selected' attribution from the current rejected UI follow-on alternative. Both are now applied. No new plain-language Owner Confirmation is required; the book-scope narrowing is within the owner's selected bounded Studio-to-Project option. The reviewer verified all three corrections from review 2, the owner and adaptive history, the accepted Chapter 1 outline write, pins, contexts, projections and focused tests. Non-blocking precision notes remain about the import-source sub-record wording, recognized source organization for book scope, the first review's blocked/hypothetical standing, and the absence of an extra commit pin for 9e393e09. _Limit:_ Independent review of the chain at the reviewed revision; the two required corrections are now applied; not semantic truth, implementation authority or product release qualification.
- The implementation aligns with the design for the bounded book-scope Studio-to-Project Expression bridge, but the existing imported-draft path needs the bounded extension the design and roadmap require. CanvasStore and Project state remain separate; literary\_formalization persists the immutable source manifest and validates its hashes; the Beginner application owns Project creation and the Chapter 1 drafting handoff; the existing imported-draft path stages a source-bound Working Chapter candidate; and the existing review/acceptance owners retain approval. Current draft metadata records only four import-source fields and no planning fingerprint, DraftReviewProjection exposes no import provenance, and acceptance does not currently recheck import freshness. The slice must add Studio provenance and planning identity to the existing metadata, surface it in the review/workspace, and recheck source and current planning/upstream freshness in the existing acceptance path. Chapter-scope source manifests are not supported by current source-bound outline/Chapter planning and are outside this slice. The missing piece is a bounded adapter and extension, not a new architecture layer. The Series test failures are stale vocabulary expectations, not an alignment defect. Native scope configuration, full revision history, snapshot lineage, later-Chapter handoff, human usability and release qualification remain unassessed. _Limit:_ Source-inspected code and focused-test alignment at this revision; no human value, release qualification or semantic truth claim.

### Claims that remain unproven

- Stage 2 - Product Definition: Source-grounded product definition at this revision; not a new product thesis, market or qualification claim, or permission to change mission invariants.
- Stage 3 - Product Design: Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.
- Stage 4 - Product Architecture: Architecture description at this revision; not release qualification, human-usability evidence or semantic truth.
- Stage 5 - Development Roadmap: Roadmap proposal at this revision; no implementation authority by itself, no calendar or qualification claim, and later UI follow-ons remain owner or ticket-gated.

### Decisions you can make

Each line is a plain choice. Saying nothing keeps the current choice.

- **Stage 2 - Product Definition (what the product is):** Keep "Auteur product definition"
- **Stage 3 - Product Design (how the product should be experienced):** Keep "Auteur product design"
  - or Swap Option to "Auteur design chat first" - sensible if: The owner retires the five-layer accepted-state, provenance and no-auto-accept invariants and selects a generic writing-assistant product.
  - or Swap Option to "Auteur design cli first" - sensible if: The owner reverses the selected Studio default after human evidence, or a target environment cannot support the local browser Studio and still needs authoring.
  - or Swap Option to "Auteur design explicit transfer" - sensible if: Guided Project formation adds more ceremony than continuity value for a simple project, or the author needs only a one-way direct transfer without preserved source identity.
  - or Swap Option to "Auteur design one workspace" - sensible if: The separate stores repeatedly lose source identity or acceptance boundaries, and the owner authorizes a single store.
- **Stage 4 - Product Architecture (how the product is built):** Keep "Auteur product architecture"
  - or Swap Option to "Auteur architecture generalized layer" - sensible if: Repeated cross-layer operations cannot be expressed through existing owners without duplicated contracts or lost provenance, and the owner authorizes a new semantic or runtime layer.
  - or Swap Option to "Auteur architecture shared provenance presentation" - sensible if: Multiple Studio or Project surfaces must show the same source manifest and their labels or selected items begin to diverge.
- **Stage 5 - Development Roadmap (what to build next):** Keep "Auteur development roadmap"
  - or Swap Option to "Auteur roadmap full working prose history first" - sensible if: Author evidence shows a single current-prose snapshot loses necessary revision context or in-place refresh is required.
  - or Swap Option to "Auteur roadmap native scope first" - sensible if: The working-intent scope label blocks author decisions, the owner prioritizes native scope formalization over the Expression bridge, or the owner requires chapter-scope source-manifest support that needs expanded source-bound Chapter planning.
  - or Swap Option to "Auteur roadmap test only reconcile" - sensible if: The owner determines that no bounded Studio-to-Project product change is warranted this cycle.
  - or Swap Option to "Auteur roadmap ui follow on first" - sensible if: The owner later selects a different UI priority before this roadmap is executed.
  - or Adjust Priority: name a different next milestone or reorder the roadmap; the agent records it as a new roadmap decision.

No owner question is currently pending in the records.
