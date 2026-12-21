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
- **Divergent exploration:** the chosen definition was compared with distinct candidate definitions, each argued below in section 2.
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

**Deferred (kept open): Auteur definition agent atelier**

- **What it is:** Auteur becomes a Studio-first atelier: the author and their coding agent explore and write in the Studio first, and the compiler stages become a background consistency service. This inverts the current structure-first order, where the whole-story structure engine leads and drafting follows.
- **What it would give you:** Would put Studio exploration first and make the compiler a backend.
- **Current standing:** Deferred alternative; not the active product definition.
- **Fit with owner intent:** It fits the owner's authorized atelier direction but strains the ratified rule that the whole-story structure engine comes first.
- **How this definition differs (identity, beneficiary or boundary):** It changes product identity by inverting the order: Studio exploration leads and the compiler follows, where today the structure engine leads; the beneficiaries stay the same.
- **Verified codebase prerequisites and risks:** The Studio store, Canvas and Studio-to-Project bridge exist, but acceptance authority lives in the compiler owners, so this would demote existing owners.
- **Why it lost:** It lost because the owner already absorbed its useful part as the atelier direction, and nothing recorded shows the structure-first order costs authors value.
- **Revisit when:** Author evidence shows most realized value is created in Studio and the compiler stages are routinely skipped or felt as ceremony, and the owner chooses to reorder structure-first.

**Rejected (closed unless its revisit condition occurs): Auteur definition agent narrative substrate**

- **What it is:** Auteur is agent-facing narrative state infrastructure: deterministic schemas, validation and provenance that any coding agent drives, with no author-facing UI ambition.
- **What it would give you:** Would shrink the product boundary to the deterministic core.
- **Current standing:** Rejected alternative; not the active product definition.
- **Fit with owner intent:** It honors vendor-neutral generation and deterministic validation but drops the ratified guided beginner experience and browser phase visualization.
- **How this definition differs (identity, beneficiary or boundary):** It changes the core operating boundary from an author product to infrastructure for agents.
- **Verified codebase prerequisites and risks:** The deterministic core is real and separable, but the served Beginner workspace and Studio are large owner-ratified surfaces it would orphan.
- **Why it lost:** It lost because it hands realized creative value, the stated objective, to someone else and conflicts with ratified out-of-scope and default-experience commitments.
- **Revisit when:** The owner withdraws the guided beginner and browser Studio commitments and asks for Auteur to be a library for other agent products.

**Deferred (kept open): Auteur definition series continuity engine**

- **What it is:** Auteur is a Series-scale continuity and revision engine for experienced serial authors managing many Books; guided beginner authoring is secondary.
- **What it would give you:** Would narrow the served beneficiary to experienced serial authors.
- **Current standing:** Deferred alternative; not the active product definition.
- **Fit with owner intent:** It serves the long-series part of owner intent but contradicts the ratified commitment that beginners remain the intended default experience.
- **How this definition differs (identity, beneficiary or boundary):** It changes the target beneficiary from any creator to experienced serial authors.
- **Verified codebase prerequisites and risks:** Series and Book owners, cross-Book reconciliation and inheritance code already exist, so the code could support it without new layers.
- **Why it lost:** It lost because it abandons a ratified beneficiary without evidence, while the current definition already serves serial authors through the same owners.
- **Revisit when:** The owner retires the beginner-default commitment, or evidence shows beginners rarely reach multi-Book work while experienced serial authors depend on Series continuity.

<sub>Traceable record: `stage:cf785b01d4830eea3b9ae8c0` (identity only; read the text above).</sub>

### Stage 3 - Product Design - How the product should be experienced

**Chosen: Auteur product design**

- **What it is:** The owner-selected Guided Project formation remains the author experience for moving exploratory Studio work into a Project: the author explicitly continues selected Studio source, chooses the intended scope, inspects the source-bound working Project and its provenance, resolves representational gaps through the existing composition and promotion owners, and enters the native Identity, Structure, Chapter and Expression lifecycle without pretending the source is already accepted. The current design focus is the missing Expression bridge within that transition for a book-scope source manifest: a selected Studio working-prose scene should be able to enter a new Chapter 1 working draft through the existing Chapter owner and its Keep-this-draft acceptance path, with exact source-manifest, scope, Canvas revision, item identity and content-hash provenance. The review surface must show the Studio source origin, and acceptance must refuse a draft whose import source or accepted planning context is no longer current. Creating or copying the draft does not accept it; the author retains acceptance authority. The design covers changed cases including a stale or unavailable source, changed upstream planning, an unsupported scope or item, a failed write, fresh-process resumption, and retention of earlier drafts. Chapter-scope, series, universe and scene source manifests require a larger source-bound planning expansion and are outside this slice, as are complete working-prose revision history, in-place snapshot refresh or lineage, later-Chapter working-prose handoff and the broader Unified Author UI.
- **What you gain:** Defines the book-scope author experience, provenance display and acceptance-freshness obligations for the next adequacy assessment.
- **What it leaves unproven:** Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.

**Rejected (closed unless its revisit condition occurs): Auteur design chat first**

- **What it is:** Use a generic chat-first writing assistant. It may ask the author to confirm changes, but it would not preserve Auteur's five-layer accepted-state owners, explicit scope acceptance or the Studio-to-Project source-manifest provenance.
- **What it would give you:** Would lower ceremony but conflict with the accepted-state, provenance and author-authority boundary.
- **Current standing:** Rejected alternative; conflicts with owner intent.
- **Revisit when:** The owner retires the five-layer accepted-state, provenance and no-auto-accept invariants and selects a generic writing-assistant product.

**Deferred (kept open): Auteur design cli first**

- **What it is:** Make the Python CLI and YAML/JSON/Markdown artifacts the default authoring path, with the Browser Studio and Guided Project formation as optional aids.
- **What it would give you:** Would keep advanced inspectability but make guided Studio discovery optional rather than the selected default author experience.
- **Current standing:** Deferred alternative; not the active product design.
- **Revisit when:** The owner reverses the selected Studio default after human evidence, or a target environment cannot support the local browser Studio and still needs authoring.

**Deferred (kept open): Auteur design explicit transfer**

- **What it is:** Use explicit transfer/export between Studio and the Project, leaving the author to reconstruct scope, source choices and earlier decisions in the next workspace.
- **What it would give you:** Would preserve a simpler transfer surface but leave the central continuity work with the author.
- **Current standing:** Deferred alternative; not the active product design.
- **Revisit when:** Guided Project formation adds more ceremony than continuity value for a simple project, or the author needs only a one-way direct transfer without preserved source identity.

**Rejected (closed unless its revisit condition occurs): Auteur design one workspace**

- **What it is:** Use one continuous workspace/store that merges CanvasStore and Project authorities into a single authoring surface.
- **What it would give you:** Would make transitions seamless but risk collapsing the exploratory and accepted-state authorities.
- **Current standing:** Rejected alternative; not the active product design.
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
- **Current standing:** Rejected alternative; conflicts with the architecture owner-based boundary.
- **Revisit when:** Repeated cross-layer operations cannot be expressed through existing owners without duplicated contracts or lost provenance, and the owner authorizes a new semantic or runtime layer.

**Deferred (kept open): Auteur architecture shared provenance presentation**

- **What it is:** Create a shared author-facing provenance presentation across Studio source views and Project source views rather than surface-local displays.
- **What it would give you:** Would centralize the provenance display contract across multiple Studio and Project surfaces.
- **Current standing:** Deferred alternative; not the active architecture.
- **Revisit when:** Multiple Studio or Project surfaces must show the same source manifest and their labels or selected items begin to diverge.

<sub>Traceable record: `stage:dc011d955c32f5c24e869d7f` (identity only; read the text above).</sub>

### Stage 5 - Development Roadmap - What to build next

**Chosen: Auteur development roadmap**

- **What it is:** The next bounded product work is to continue the Book from Studio: generalize the book-scope Studio working-prose bridge from Chapter 1 to the next planned Chapter. An author with an accepted Chapter N plan from the existing per-Chapter planning owner can choose a scene from the current book-scope Studio source snapshot and stage its exact prose as a Chapter N working draft through the existing imported-draft owner, with the same Studio provenance, planning identity and acceptance freshness checks used for Chapter 1. Earlier accepted Chapters stay unchanged and the existing Keep-this-draft owner remains the only acceptance path. After that, run a real-author Studio to Chapter 2 journey to gather creative-value evidence, then reassess native scope, working-prose history and non-Book sources.
- **What you gain:** Sets later-Chapter Studio handoff as the next bounded product slice, followed by real-author journey evidence and reassessment.
- **What it leaves unproven:** Roadmap recommendation at this revision awaiting owner confirmation; no implementation authority by itself, no calendar, human-usability or creative-value claim.
- **Fit with owner intent:** It advances the owner's named Studio-to-Project priority past a single Chapter without auto-accept, new compiler semantics or a new store.
- **Fit with the Product Definition:** Sustained long-form development is the definition's core; a Studio bridge that stops at Chapter 1 cannot carry a Book, so this is the smallest step that makes the bridge serve that beneficiary.
- **Verified codebase prerequisites and risks:** Per-Chapter planning already plans any chapter\_index, reads the selected Studio division per Chapter and is served; the imported-draft owner accepts any chapter index. The work is a bounded adapter plus replacing two explicit Chapter-1 gates with Chapter-N plan freshness checks.
- **Why it wins:** It beats native scope and working-prose history because their prerequisites are absent or larger (new history storage; several scope owners) and no author decision is recorded as blocked by them, and it beats real-author qualification-first because today that journey ends at Chapter 1 and would mainly measure this gap.

**Deferred (kept open): Auteur roadmap full working prose history first**

- **What it is:** Build Studio working-prose revision history and in-place draft refresh before extending the bridge.
- **What it would give you:** Would replace stale-source refusals with history and refresh.
- **Current standing:** Deferred alternative; not the active roadmap.
- **Fit with owner intent:** It fits provenance and no-auto-accept intent but answers friction nobody has reported yet.
- **Fit with the Product Definition:** It deepens the existing Chapter 1 bridge rather than extending long-form reach.
- **Verified codebase prerequisites and risks:** The Studio store keeps only a revision counter and overwrites content, so history needs new storage and a data-model decision.
- **Why it lost:** It lost because its prerequisite is absent and its need is unobserved; it reopens on real stale-refusal friction.
- **Revisit when:** An author repeatedly hits stale-source refusals or loses needed revision context from the single current snapshot.

**Deferred (kept open): Auteur roadmap native scope first**

- **What it is:** Configure the chosen scope into native Project, Book, Series, Universe or Scene owners before extending the Studio bridge.
- **What it would give you:** Would remove book-only gates before adding new writing capability.
- **Current standing:** Deferred alternative; not the active roadmap.
- **Fit with owner intent:** It respects owner intent but does not by itself advance the named Studio-to-Project priority.
- **Fit with the Product Definition:** It strengthens the five-scope model in the definition without serving the long-form loop sooner.
- **Verified codebase prerequisites and risks:** Scope is a manifest field with book-only gates in formalization, the Outline handoff and the prose bridge, so the change spans several owners.
- **Why it lost:** It lost because it is larger and no author decision is recorded as blocked by the label; it reopens when one is.
- **Revisit when:** A recorded author decision is blocked by the scope label, or the owner prioritizes non-Book sources.

**Deferred (kept open): Auteur roadmap non book sources**

- **What it is:** Support chapter-scope, Series, Universe and Scene Studio source manifests in the Project bridge.
- **What it would give you:** Would widen which Studio sources can enter a Project.
- **Current standing:** Deferred alternative; not the active roadmap.
- **Fit with owner intent:** It broadens the Studio-to-Project priority but with no recorded demand.
- **Fit with the Product Definition:** It widens scope coverage in the definition rather than long-form depth.
- **Verified codebase prerequisites and risks:** Source-derived Chapter organization requires a selected Book, so this needs expanded source-bound planning plus native scope work.
- **Why it lost:** It lost because it depends on native scope and is the largest path with the least evidence of need.
- **Revisit when:** Native scope configuration lands, or authors bring non-Book Studio material they cannot use.

**Deferred (kept open): Auteur roadmap real author journey first**

- **What it is:** Run a real-author Studio to Chapter 2 journey to gather creative-value evidence before more construction.
- **What it would give you:** Would produce the first human creative-value evidence.
- **Current standing:** Deferred alternative; not the active roadmap.
- **Fit with owner intent:** It directly serves the stated objective of realized creative value.
- **Fit with the Product Definition:** It tests the definition's beneficiary claim instead of adding capability.
- **Verified codebase prerequisites and risks:** No human-author evidence exists, and today the Studio journey stops at Chapter 1 because the continuation hands off Chapter 1 only.
- **Why it lost:** It lost only on ordering: run now, it would mostly measure the Chapter-1 limit; it is recommended immediately after the later-Chapter bridge.
- **Revisit when:** The later-Chapter bridge lands, or the owner wants evidence before any further construction.

**Rejected (closed unless its revisit condition occurs): Auteur roadmap test only reconcile**

- **What it is:** Make no product change this cycle beyond maintenance.
- **What it would give you:** Would keep the codebase green without advancing the product.
- **Current standing:** Rejected alternative; not the active roadmap.
- **Fit with owner intent:** It ignores the owner's named priority.
- **Fit with the Product Definition:** It advances nothing in the definition.
- **Verified codebase prerequisites and risks:** Hosted L1 is already green after PR \#866, so there is no maintenance backlog to justify it.
- **Why it lost:** It lost because there is no remaining maintenance need.
- **Revisit when:** The owner determines that no bounded Studio-to-Project change is warranted this cycle.

**Rejected (closed unless its revisit condition occurs): Auteur roadmap ui follow on first**

- **What it is:** Prioritize another Unified Author UI follow-on before the Studio bridge work.
- **What it would give you:** Would advance the broader Studio UI before the Studio-to-Project priority.
- **Current standing:** Rejected alternative; not the active roadmap.
- **Fit with owner intent:** It does not serve the owner's named Studio-to-Project priority.
- **Fit with the Product Definition:** It polishes surfaces rather than extending long-form reach.
- **Verified codebase prerequisites and risks:** No specific UI gap is recorded as blocking authors.
- **Why it lost:** It lost because the owner named a different priority.
- **Revisit when:** The owner selects a different UI priority before this roadmap is executed.

<sub>Traceable record: `stage:34b4763ea2c70cbcdb3a9b19` (identity only; read the text above).</sub>

### Adaptive stage selection - what to do next

**Chosen: reopen a previously deferred option (target: development-roadmap)**

- **Reasoning:** Correct the Development Roadmap upstream by reopening the deferred real-author journey alternative: the Cycle 3 premise that Chapter 2 is blocked without C is broken, because the native route (Studio, source-grounded Outline, Chapter-N planning from accepted prior-Chapter context) already reaches later Chapters. The owner chose T4; the current next step is T4 Step 1, an owner-run real writing session for Chapters 1 to 3 on that route, with no product code changes until its notes return.
- **What it does:** Supersedes the C construction selection; routes the roadmap upstream with T4 Step 1 as the next action.
- **Other dispositions considered:** advance to the next Forward stage; carry out construction or verification work; stop and ask the owner; go back and revise an earlier stage. The selection record states why none of them is warranted now.
- **Revisit when:** T4 Step 1 shows the native route is unusable and the writer will only write in Studio working prose, which would justify C on evidence.

<sub>Traceable record: `adaptive:a73075bdc445dd83dcd39d5d` (identity only; read the text above).</sub>

## 3. Final development roadmap (Stage 5)

- **Next milestone:** The next bounded product work is to continue the Book from Studio: generalize the book-scope Studio working-prose bridge from Chapter 1 to the next planned Chapter. An author with an accepted Chapter N plan from the existing per-Chapter planning owner can choose a scene from the current book-scope Studio source snapshot and stage its exact prose as a Chapter N working draft through the existing imported-draft owner, with the same Studio provenance, planning identity and acceptance freshness checks used for Chapter 1. Earlier accepted Chapters stay unchanged and the existing Keep-this-draft owner remains the only acceptance path. After that, run a real-author Studio to Chapter 2 journey to gather creative-value evidence, then reassess native scope, working-prose history and non-Book sources.
- **What it unlocks:** Sets later-Chapter Studio handoff as the next bounded product slice, followed by real-author journey evidence and reassessment.
- **Depends on:** Auteur product definition; Auteur product architecture
- **Explicit non-goals:**
  - Roadmap recommendation at this revision awaiting owner confirmation; no implementation authority by itself, no calendar, human-usability or creative-value claim.
  - Not: Build Studio working-prose revision history and in-place draft refresh before extending the bridge.
  - Not: Configure the chosen scope into native Project, Book, Series, Universe or Scene owners before extending the Studio bridge.
  - Not: Support chapter-scope, Series, Universe and Scene Studio source manifests in the Project bridge.
  - Not: Run a real-author Studio to Chapter 2 journey to gather creative-value evidence before more construction.
  - Not: Make no product change this cycle beyond maintenance.
  - Not: Prioritize another Unified Author UI follow-on before the Studio bridge work.
- **Real-world evidence of success so far (distinct from unit tests):**
  - Auteur's project-scope Sensemaking Skills match the ad5a9370 CLI with no skew; forward-stages and adaptive-selections packs are compacted without losing claim ids or pins; the Owner Decision and Roadmap Brief is rendered; and the five pre-existing hosted-L1 baseline failures (three Playwright collection errors and two stale seed-blueprint expectations) are repaired by test maintenance only, superseding the earlier known-baseline disposition. _Limit:_ Focused local tests, independent review and hosted L1 focused validation; no full-suite, human-usability or release-qualification claim.
  - The repaired Studio working-prose bridge has passed the second independent fresh-context review with no remaining High or Medium code or product-boundary defect. The malformed-metadata contract file passes 21 tests total, including six malformed-metadata cases; the earlier '21 malformed-metadata tests' wording is corrected. The optional hosted L1 run must use PR base 667572b7, will include two known pre-existing baseline failures, and will skip the new browser test without Playwright; it is to be run and reported, not treated as a green gate. Under the known-baseline-failure policy the PR can merge after that report; a green run would require a separate authorized maintenance change. _Limit:_ Focused local tests and independent review at the repaired head; hosted L1 is not yet run and is expected to show two pre-existing baseline failures; no green-CI, human-usability, creative-value or release-qualification claim.
  - Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty. _Limit:_ Source-inspected implementation and focused native index/projection checks on this repository; no independent comparative qualification or general benefit.
- **Downstream build and verification results recorded against this roadmap:**
  - None yet. Success has not been demonstrated on the milestone itself.

<sub>Traceable record: `stage:34b4763ea2c70cbcdb3a9b19` (identity only; read the text above).</sub>

### Multi-horizon completion roadmap

This roadmap record predates the multi-horizon completion contract: it names a next step but records no horizons to a complete product, no compared multi-step trajectories and no architectural-ceiling / throwaway-adapter check. Treat that as an open gap; the next Stage 5 revision must add them.

### The #1 recommendation right now

- **Recommendation:** Correct the Development Roadmap upstream by reopening the deferred real-author journey alternative: the Cycle 3 premise that Chapter 2 is blocked without C is broken, because the native route (Studio, source-grounded Outline, Chapter-N planning from accepted prior-Chapter context) already reaches later Chapters. The owner chose T4; the current next step is T4 Step 1, an owner-run real writing session for Chapters 1 to 3 on that route, with no product code changes until its notes return.
- **Why it serves owner intent:** The owner chose T4 directly after the long-horizon assessment and asked to stop building bridge adapters until real writing notes exist.
- **How it advances the Product Definition:** Sustained long-form work is the definition core, and the native route already carries a Book past Chapter 1, so the next question is human adequacy, not reachability.
- **What the codebase requires first, and the risks:** Chapter-N planning, drafting, critics, Book reconciliation and export already exist on main; T4 Step 1 needs no code.
- **Why it beats the other paths:** It beats C, whose premise is broken and which would entrench a second Chapter-N route, and beats native scope or prose history, whose need no author has shown.
- **What would change this recommendation:** T4 Step 1 shows the native route is unusable and the writer will only write in Studio working prose, which would justify C on evidence.

Approve it, or redirect by choosing any path in section 2.

<sub>Traceable record: `adaptive:a73075bdc445dd83dcd39d5d` (identity only; read the text above).</sub>

## 4. Independent critic objections and owner choice points

### What independent review found

- The second independent Cycle 2 fresh-context review found the repair substantively sound, with no remaining High or Medium code or product-boundary defect. It confirmed the malformed-metadata regression is fixed, the shared import-source/planning guard covers both Keep-this-draft and direct CLI acceptance, crash reconciliation is preserved and tested, and the idempotency evidence is corrected and covered. It found two Low accuracy items: the '21 malformed-metadata tests' wording counts all 21 tests in the contract file rather than the six malformed-metadata parameters, and the original build evidence still contains superseded wording. It also confirmed the optional L1 job cannot be green on this base because it includes two known pre-existing baseline failures; the run must use PR base 667572b7 and report them honestly. PR 2 is mergeable under the known-baseline-failure policy once this review is recorded and that hosted run is reported. _Limit:_ Independent review at the repaired head; not semantic truth, implementation authority, release qualification or a green-CI claim. Two pre-existing L1 failures remain reported.
- The third independent fresh-context review found the chain substantively sound and ready for PR 1 merge after normal verification, conditional on two record-accuracy corrections: recording this third review state and removing the unsupported 'owner-selected' attribution from the current rejected UI follow-on alternative. Both are now applied. No new plain-language Owner Confirmation is required; the book-scope narrowing is within the owner's selected bounded Studio-to-Project option. The reviewer verified all three corrections from review 2, the owner and adaptive history, the accepted Chapter 1 outline write, pins, contexts, projections and focused tests. Non-blocking precision notes remain about the import-source sub-record wording, recognized source organization for book scope, the first review's blocked/hypothetical standing, and the absence of an extra commit pin for 9e393e09. _Limit:_ Independent review of the chain at the reviewed revision; the two required corrections are now applied; not semantic truth, implementation authority or product release qualification.
- The implementation aligns with the design for the bounded book-scope Studio-to-Project Expression bridge, but the existing imported-draft path needs the bounded extension the design and roadmap require. CanvasStore and Project state remain separate; literary\_formalization persists the immutable source manifest and validates its hashes; the Beginner application owns Project creation and the Chapter 1 drafting handoff; the existing imported-draft path stages a source-bound Working Chapter candidate; and the existing review/acceptance owners retain approval. Current draft metadata records only four import-source fields and no planning fingerprint, DraftReviewProjection exposes no import provenance, and acceptance does not currently recheck import freshness. The slice must add Studio provenance and planning identity to the existing metadata, surface it in the review/workspace, and recheck source and current planning/upstream freshness in the existing acceptance path. Chapter-scope source manifests are not supported by current source-bound outline/Chapter planning and are outside this slice. The missing piece is a bounded adapter and extension, not a new architecture layer. The Series test failures are stale vocabulary expectations, not an alignment defect. Native scope configuration, full revision history, snapshot lineage, later-Chapter handoff, human usability and release qualification remain unassessed. _Limit:_ Source-inspected code and focused-test alignment at this revision; no human value, release qualification or semantic truth claim.
- Fresh-context review of the Stage 2 divergence and Cycle 3 path records: sound with findings, Owner Confirmation not required. Code claims were confirmed in source. The producer restated the Studio-first atelier candidate and added the owner's conditions and full build scope to the construction selection. _Limit:_ One read-only fresh-context review; not approval, owner ratification or semantic truth.

### Claims that remain unproven

- Stage 2 - Product Definition: Source-grounded product definition at this revision; not a new product thesis, market or qualification claim, or permission to change mission invariants.
- Stage 3 - Product Design: Design choice at this revision; not an implementation, adequacy, human-usability, creative-effect or owner-ratification claim.
- Stage 4 - Product Architecture: Architecture description at this revision; not release qualification, human-usability evidence or semantic truth.
- Stage 5 - Development Roadmap: Roadmap recommendation at this revision awaiting owner confirmation; no implementation authority by itself, no calendar, human-usability or creative-value claim.

### Decisions you can make

Each line is a plain choice. Saying nothing keeps the current choice.

- **Stage 2 - Product Definition (what the product is):** Keep "Auteur product definition"
  - or Swap Option to "Auteur definition agent atelier" - sensible if: Author evidence shows most realized value is created in Studio and the compiler stages are routinely skipped or felt as ceremony, and the owner chooses to reorder structure-first.
  - or Swap Option to "Auteur definition agent narrative substrate" - sensible if: The owner withdraws the guided beginner and browser Studio commitments and asks for Auteur to be a library for other agent products.
  - or Swap Option to "Auteur definition series continuity engine" - sensible if: The owner retires the beginner-default commitment, or evidence shows beginners rarely reach multi-Book work while experienced serial authors depend on Series continuity.
- **Stage 3 - Product Design (how the product should be experienced):** Keep "Auteur product design"
  - or Swap Option to "Auteur design chat first" - sensible if: The owner retires the five-layer accepted-state, provenance and no-auto-accept invariants and selects a generic writing-assistant product.
  - or Swap Option to "Auteur design cli first" - sensible if: The owner reverses the selected Studio default after human evidence, or a target environment cannot support the local browser Studio and still needs authoring.
  - or Swap Option to "Auteur design explicit transfer" - sensible if: Guided Project formation adds more ceremony than continuity value for a simple project, or the author needs only a one-way direct transfer without preserved source identity.
  - or Swap Option to "Auteur design one workspace" - sensible if: The separate stores repeatedly lose source identity or acceptance boundaries, and the owner authorizes a single store.
- **Stage 4 - Product Architecture (how the product is built):** Keep "Auteur product architecture"
  - or Swap Option to "Auteur architecture generalized layer" - sensible if: Repeated cross-layer operations cannot be expressed through existing owners without duplicated contracts or lost provenance, and the owner authorizes a new semantic or runtime layer.
  - or Swap Option to "Auteur architecture shared provenance presentation" - sensible if: Multiple Studio or Project surfaces must show the same source manifest and their labels or selected items begin to diverge.
- **Stage 5 - Development Roadmap (what to build next):** Keep "Auteur development roadmap"
  - or Swap Option to "Auteur roadmap full working prose history first" - sensible if: An author repeatedly hits stale-source refusals or loses needed revision context from the single current snapshot.
  - or Swap Option to "Auteur roadmap native scope first" - sensible if: A recorded author decision is blocked by the scope label, or the owner prioritizes non-Book sources.
  - or Swap Option to "Auteur roadmap non book sources" - sensible if: Native scope configuration lands, or authors bring non-Book Studio material they cannot use.
  - or Swap Option to "Auteur roadmap real author journey first" - sensible if: The later-Chapter bridge lands, or the owner wants evidence before any further construction.
  - or Swap Option to "Auteur roadmap test only reconcile" - sensible if: The owner determines that no bounded Studio-to-Project change is warranted this cycle.
  - or Swap Option to "Auteur roadmap ui follow on first" - sensible if: The owner selects a different UI priority before this roadmap is executed.
  - or Adjust Priority: name a different next milestone or reorder the roadmap; the agent records it as a new roadmap decision.

No owner question is currently pending in the records.

## 5. Adaptive Assessment & Stage-Routing Brief

Whether the recent work is compounding toward a complete product, what real outcome evidence exists, which upstream assumptions and revisit triggers hold, the stage moves compared, and the condition that stops the next cycle.

**Selected: reopen a previously deferred option (target: development-roadmap)**

- **Selection:** Correct the Development Roadmap upstream by reopening the deferred real-author journey alternative: the Cycle 3 premise that Chapter 2 is blocked without C is broken, because the native route (Studio, source-grounded Outline, Chapter-N planning from accepted prior-Chapter context) already reaches later Chapters. The owner chose T4; the current next step is T4 Step 1, an owner-run real writing session for Chapters 1 to 3 on that route, with no product code changes until its notes return.

**1. Reality and hard-gains health check**

- Verdict: Mixed - some cycles compound, others pile on local or throwaway work.
- Evidence: Owners compound: chapter\_planning.py plans any Chapter, Book reconciliation and publish exist, and Book 7 reached accepted Chapter 5.
- Evidence: Recent cycles add Studio-side entry paths beside the native route: application.py keeps Chapter 1 only gates at lines 1813 and 2186.

**2. Empirical outcome evidence audit**

- Code and unit-test verification (not outcome evidence): Focused tests, served replays and agent critics cover Chapter-N planning, drafting, Book acceptance and export.
- Real user, beneficiary or external-evaluator outcome data: No real writer has used Auteur; all journeys use simulated authors and agent readers.
- WARNING: zero real user or outcome observations across recent build cycles. Passing tests do not show that the product works for anyone.

**3. Upstream assumption and reconsider_when audit**

- `stage:cf785b01d4830eea3b9ae8c0` (upstream assumption): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:fad1131b6e63bd0127b55733` (upstream assumption): **strained** - Guided Project formation holds, but Chapter entry has three code paths with different Chapter 1 rules, which T4 Step 2 will converge.
- `stage:1d117c91b43c170b26e13ce0` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:dab55c878e170a1e91a3f745` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:689a195fcfd79ecaadb27279` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:f9220226236e3d1b632e05a7` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:dc011d955c32f5c24e869d7f` (upstream assumption): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:f4441711da781b1319e496d2` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:934e75047d39a85f9de78431` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:34b4763ea2c70cbcdb3a9b19` (upstream assumption): **BROKEN** - Its premise that Chapter 2 is blocked without C is false: chapter\_generation.py accepts accepted\_prior\_chapter\_context plans and Book 7 accepted Chapters 1-4 on the native route.
- `stage:ad4836581df12a0541c5e92b` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:cb05b1e3d697b00c8780cb45` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:3d372e3485e57eef819b1948` (revisit trigger): **unverified** - Book-only scope gates remain in literary\_formalization.py; no author decision is recorded as blocked by them.
- `stage:319d0e197f50035f24fd43d7` (revisit trigger): **unverified** - studio\_store.py still overwrites working prose on each apply; no author has yet hit a stale refusal or overwrite.
- `stage:a07d8b51da65a80bfd00e9c0` (revisit trigger): **FIRED** - Its trigger fired: the native route already reaches Chapter N, so a real-author journey no longer only measures the C gap; the owner chose it as T4 Step 1.
- `stage:1282d32fd2a28ea55e0081e4` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:265963c1e88700417f0a243f` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:e4cbd749072984ab658a4821` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.
- `stage:82e900594836f30e54ef08ec` (revisit trigger): **held** - Rechecked against main 48c61c3b and the 2026-12-20 global long-horizon assessment; nothing observed changes it.

**4. Competing stage moves**

- **#1 selected: reconsider-alternative -> development-roadmap** - Supersede C and reopen the real-author journey alternative as T4, with T4 Step 1 as the next action.
  - Fit with owner intent: Matches the owner choice of T4.
  - Fit with the Product Definition: Keeps the long-form core central.
  - Verified codebase prerequisites and risks: Needs only a records change now.
  - Why it wins: Corrects a broken premise before more code is built on it.
- **Alternative 2: return-upstream -> product-architecture** - Design one converged Chapter-N entry before any writing trial.
  - Fit with owner intent: Addresses the seam the owner wants fixed before more adapters.
  - Fit with the Product Definition: Serves long-form continuity across Chapters.
  - Verified codebase prerequisites and risks: Needs design work across several owners with no author evidence yet.
  - Why it lost: It lost because the seam to fix should be chosen from real writing friction, which T4 Step 1 supplies first.
- **Alternative 3: execute -> verification** - Run T4 Step 1: an owner real writing session for Chapters 1 to 3 on the native route.
  - Fit with owner intent: The owner asked for real writing evidence first.
  - Fit with the Product Definition: Tests realized creative value directly.
  - Verified codebase prerequisites and risks: The route exists on main; no code is needed.
  - Why it lost: It is the action this correction routes to, not a competing build.
- **Alternative 4: execute -> construction** - Build C anyway: generalize the Studio working-prose bridge to later Chapters.
  - Fit with owner intent: The owner previously confirmed it.
  - Fit with the Product Definition: It eases Studio prose into later Chapters.
  - Verified codebase prerequisites and risks: Its adapter prerequisites exist.
  - Why it lost: It lost because Chapter N is already reachable and it would add a second Chapter-N route.

**5. Next-cycle stop / pivot guardrail**

- Stop when: In T4 Step 1 the writer must copy Studio prose into Chapter 2 or 3 by hand, or hits a stale refusal or overwrite.
- Then: Stop and return upstream to design one converged Chapter-N entry with prose history, not the narrow C adapter.

<sub>Traceable record: `adaptive:a73075bdc445dd83dcd39d5d` (identity only; read the text above).</sub>
