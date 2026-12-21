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

- **What it is:** Development Roadmap: fix the four T4 Step 1 native-route blockers found by an agent-operated trial before pursuing C, then put a human writer on the fixed route, converge Chapter entry with a coding-agent critic step, and finish a 6-8 Chapter Book.
- **What you gain:** Sets fixing the T4 Step 1 native-route blockers as the current slice, ahead of C, followed by human writing on the fixed route, Chapter-entry convergence with a coding-agent critic step, and a finished Book.
- **What it leaves unproven:** Owner-directed roadmap at this revision; the trial behind it was agent-operated, so it carries no human-usability or creative-value claim.
- **Fit with owner intent:** The owner read the trial report and directed: stop pursuing C and fix the real T4 Step 1 blockers first.
- **Fit with the Product Definition:** Sustained long-form work needs a route a writer can follow past Chapter 1; the trial showed the native route reaches Chapter 3 but hides Chapter 2 planning and commits silent defaults.
- **Verified codebase prerequisites and risks:** The fixes touch app.js, discovery.py, projections.py, open\_app.py and scene\_realization\_handoff.py on the existing owners; no new store or second Chapter-N route.
- **Why it wins:** It beats C because no Studio prose was copied by hand in the trial, so C solves no observed problem, and beats a human-first run on the unfixed route, which would mostly rediscover known blockers.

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
- **What it would give you:** Would produce the first human creative-value evidence; an agent-operated run already exercised the route.
- **Current standing:** Deferred alternative; not the active roadmap.
- **Fit with owner intent:** It directly serves the stated objective of realized creative value.
- **Fit with the Product Definition:** It tests the definition's beneficiary claim instead of adding capability.
- **Verified codebase prerequisites and risks:** No human-author evidence exists, and today the Studio journey stops at Chapter 1 because the continuation hands off Chapter 1 only.
- **Why it lost:** It lost only on ordering: run now, it would mostly measure the Chapter-1 limit; it is recommended immediately after the later-Chapter bridge.
- **Revisit when:** The T4 Step 1 blocker fixes land; a human writer then runs Chapters 1-3 on the fixed route.

**Deferred (kept open): Auteur roadmap studio later chapter bridge**

- **What it is:** Deferred roadmap alternative C: generalize the Studio working-prose bridge so Studio prose can seed Chapter 2 and later drafts.
- **What it would give you:** Would let writers who draft in Studio carry that prose into later Chapters.
- **Current standing:** Deferred alternative; not the active roadmap.
- **Fit with owner intent:** The owner selected C in PR \#867 and stopped it after the T4 Step 1 trial.
- **Fit with the Product Definition:** It serves Studio-first drafting, a need no writer has yet shown on the native route.
- **Verified codebase prerequisites and risks:** It needs a later-Chapter adapter beside the existing Chapter-N owner and two Chapter 1 gates replaced.
- **Why it lost:** It lost to fixing the native blockers because the trial needed no Studio prose copying and C would add a second Chapter-N route.
- **Revisit when:** A human writer on the fixed native route copies Studio prose into Chapter 2 or later by hand, or refuses the native route and writes only in Studio.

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

<sub>Traceable record: `stage:08896fa82b0ba2a5155c97a8` (identity only; read the text above).</sub>

### Adaptive stage selection - what to do next

**Chosen: carry out construction or verification work (target: construction)**

- **Reasoning:** Execute the roadmap slice that fixes the four T4 Step 1 native-route blockers found by an agent-operated trial: optional Scene Realization and no Open-Chapter loop, visible Identity and Structure defaults with explicit Book length and labelled exclusions, project-safe auteur open, and Scene Realization validation at submission. C stays deferred.
- **What it does:** Supersedes the T4 Step 1 routing selection; the blocker fixes are the current construction, and a human writer on the fixed route is the next verification.
- **Other dispositions considered:** advance to the next Forward stage; stop and ask the owner; reopen a previously deferred option; go back and revise an earlier stage. The selection record states why none of them is warranted now.
- **Revisit when:** A human writer on the fixed route still cannot reach Chapter 3, or copies Studio prose into later Chapters by hand.

<sub>Traceable record: `adaptive:80848177f992f54a96dbdb9a` (identity only; read the text above).</sub>

## 3. Final development roadmap (Stage 5)

- **Next milestone:** Development Roadmap: fix the four T4 Step 1 native-route blockers found by an agent-operated trial before pursuing C, then put a human writer on the fixed route, converge Chapter entry with a coding-agent critic step, and finish a 6-8 Chapter Book.
- **What it unlocks:** Sets fixing the T4 Step 1 native-route blockers as the current slice, ahead of C, followed by human writing on the fixed route, Chapter-entry convergence with a coding-agent critic step, and a finished Book.
- **Depends on:** Auteur product definition; Auteur product architecture
- **Explicit non-goals:**
  - Owner-directed roadmap at this revision; the trial behind it was agent-operated, so it carries no human-usability or creative-value claim.
  - Not: Build Studio working-prose revision history and in-place draft refresh before extending the bridge.
  - Not: Configure the chosen scope into native Project, Book, Series, Universe or Scene owners before extending the Studio bridge.
  - Not: Support chapter-scope, Series, Universe and Scene Studio source manifests in the Project bridge.
  - Not: Run a real-author Studio to Chapter 2 journey to gather creative-value evidence before more construction.
  - Not: Deferred roadmap alternative C: generalize the Studio working-prose bridge so Studio prose can seed Chapter 2 and later drafts.
  - Not: Make no product change this cycle beyond maintenance.
  - Not: Prioritize another Unified Author UI follow-on before the Studio bridge work.
- **Real-world evidence of success so far (distinct from unit tests):**
  - Auteur's project-scope Sensemaking Skills match the ad5a9370 CLI with no skew; forward-stages and adaptive-selections packs are compacted without losing claim ids or pins; the Owner Decision and Roadmap Brief is rendered; and the five pre-existing hosted-L1 baseline failures (three Playwright collection errors and two stale seed-blueprint expectations) are repaired by test maintenance only, superseding the earlier known-baseline disposition. _Limit:_ Focused local tests, independent review and hosted L1 focused validation; no full-suite, human-usability or release-qualification claim.
  - The repaired Studio working-prose bridge has passed the second independent fresh-context review with no remaining High or Medium code or product-boundary defect. The malformed-metadata contract file passes 21 tests total, including six malformed-metadata cases; the earlier '21 malformed-metadata tests' wording is corrected. The optional hosted L1 run must use PR base 667572b7, will include two known pre-existing baseline failures, and will skip the new browser test without Playwright; it is to be run and reported, not treated as a green gate. Under the known-baseline-failure policy the PR can merge after that report; a green run would require a separate authorized maintenance change. _Limit:_ Focused local tests and independent review at the repaired head; hosted L1 is not yet run and is expected to show two pre-existing baseline failures; no green-CI, human-usability, creative-value or release-qualification claim.
  - Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty. _Limit:_ Source-inspected implementation and focused native index/projection checks on this repository; no independent comparative qualification or general benefit.
- **Downstream build and verification results recorded against this roadmap:**
  - None yet. Success has not been demonstrated on the milestone itself.

<sub>Traceable record: `stage:08896fa82b0ba2a5155c97a8` (identity only; read the text above).</sub>

### Multi-horizon completion roadmap

**Horizon 1 - immediate core**

- Outcome: A writer can go from a Studio Story Vision to three kept Chapters on the native route with no hidden gate, no silent default and no cross-project server.
- Steps:
  1. Fix the four T4 Step 1 blockers on the native route: optional Scene Realization, visible Identity and Structure defaults with explicit Book length, project-safe auteur open, and Scene Realization validation at submission.
  2. Record the agent-operated trial and its friction as evidence, not as human adequacy.
- How it builds toward completion: Removes the blockers that would otherwise dominate any human trial.

**Horizon 2 - empirical adequacy and user validation**

- Outcome: A human writer completes T4 Step 1 on the fixed route and the owner judges whether the chapters are worth continuing.
- Steps:
  1. The owner reads the three agent-written Chapters and a human writer repeats T4 Step 1 on the fixed route, recording friction.
  2. Add a host-agent Chapter critic step if the human run confirms review is missed.
- How it builds toward completion: Supplies the first real-writer observations that decide convergence and prose-history work.

**Completion horizon - a genuinely complete, usable product**

- Outcome: A writer finishes and exports a 6-8 Chapter Book, starts Book 2, and the release is qualified on an exact frozen candidate.
- Steps:
  1. Converge Chapter entry onto the Chapter-N owner and add a host-agent critic step, so every Chapter gets the same review on the coding-agent route.
  2. A human writer finishes a compact 6-8 Chapter Book with export, then starts Book 2; then release qualification.
- How it builds toward completion: A complete, usable long-form product on one Chapter-N route.

#### Trajectories to completion compared

**Selected: fix-native-blockers-first**

- Steps:
  1. Fix the four T4 Step 1 blockers on the native route: optional Scene Realization, visible Identity and Structure defaults with explicit Book length, project-safe auteur open, and Scene Realization validation at submission.
  2. The owner reads the three agent-written Chapters and a human writer repeats T4 Step 1 on the fixed route, recording friction.
  3. Converge Chapter entry onto the Chapter-N owner and add a host-agent critic step, so every Chapter gets the same review on the coding-agent route.
  4. A human writer finishes a compact 6-8 Chapter Book with export, then starts Book 2; then release qualification.
- Fit with owner intent: Matches the owner direction after the trial.
- Fit with the Product Definition: Keeps one native Chapter-N route at the center of long-form work.
- Verified codebase prerequisites and risks: All owners exist on main; the fixes are bounded and regression-tested.
- Why it wins: Chosen: it removes observed blockers before spending human time or adding a second route.
- Throwaway-adapter / hard-gains risk: Low: fixes land in the existing owners and browser surface rather than new adapters.
- What gets harder in Horizons 2-3 if taken now: Little: convergence and critics build on the same Chapter-N owner.
- Condition that forces pivoting to the foundational refactor: A human writer on the fixed route refuses the native route and writes only in Studio prose, which would justify a converged Studio entry.

**Not selected: bridge-c-first**

- Steps:
  1. Build C first: let Studio working prose seed Chapter 2 and later drafts through the later-Chapter bridge.
  2. Then fix whichever native-route blockers still matter once writers draft in Studio.
  3. Then run the real-author journey on the bridge route.
- Fit with owner intent: The owner chose C before the trial and has now stopped it.
- Fit with the Product Definition: Serves writers who draft in Studio, a need the trial did not show.
- Verified codebase prerequisites and risks: Needs a later-Chapter adapter beside the native owner.
- Why it lost: Lost: it adds a second Chapter-N route and leaves the observed blockers in place.
- Throwaway-adapter / hard-gains risk: High: a narrow Studio-to-Chapter-N adapter beside the native owner.
- What gets harder in Horizons 2-3 if taken now: Convergence must later remove or absorb the second route.
- Condition that forces pivoting to the foundational refactor: Writers hand-copy Studio prose into later Chapters.

**Not selected: human-trial-on-unfixed-route**

- Steps:
  1. Run a human T4 Step 1 on the unfixed route before any code, to measure the blockers on a real writer.
  2. Then fix the blockers that human run confirms.
  3. Then converge Chapter entry and complete a Book as in the fix-first path.
- Fit with owner intent: Matches the original T4 intent of human notes before code.
- Fit with the Product Definition: Measures real-writer adequacy directly.
- Verified codebase prerequisites and risks: No code needed first, but the known blockers stay.
- Why it lost: Lost: the agent run already exposed the showstoppers, so a human would spend the session rediscovering them.
- Throwaway-adapter / hard-gains risk: None in the near term; no code.
- What gets harder in Horizons 2-3 if taken now: Delays every horizon by one human session spent on known defects.
- Condition that forces pivoting to the foundational refactor: The fixes are disputed and only human evidence can settle them.

### The #1 recommendation right now

- **Recommendation:** Execute the roadmap slice that fixes the four T4 Step 1 native-route blockers found by an agent-operated trial: optional Scene Realization and no Open-Chapter loop, visible Identity and Structure defaults with explicit Book length and labelled exclusions, project-safe auteur open, and Scene Realization validation at submission. C stays deferred.
- **Why it serves owner intent:** The owner read the trial report and directed fixing these blockers ahead of C.
- **How it advances the Product Definition:** A long-form route must carry a writer past Chapter 1 without hidden gates or silent commitments.
- **What the codebase requires first, and the risks:** Each fix lands in an existing owner with a regression; no new store or route.
- **Why it beats the other paths:** It beats C, which no trial observation needs, and a human run on the unfixed route, which would rediscover known defects.
- **What would change this recommendation:** A human writer on the fixed route still cannot reach Chapter 3, or copies Studio prose into later Chapters by hand.

Approve it, or redirect by choosing any path in section 2.

<sub>Traceable record: `adaptive:80848177f992f54a96dbdb9a` (identity only; read the text above).</sub>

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
- Stage 5 - Development Roadmap: Owner-directed roadmap at this revision; the trial behind it was agent-operated, so it carries no human-usability or creative-value claim.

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
  - or Swap Option to "Auteur roadmap real author journey first" - sensible if: The T4 Step 1 blocker fixes land; a human writer then runs Chapters 1-3 on the fixed route.
  - or Swap Option to "Auteur roadmap studio later chapter bridge" - sensible if: A human writer on the fixed native route copies Studio prose into Chapter 2 or later by hand, or refuses the native route and writes only in Studio.
  - or Swap Option to "Auteur roadmap test only reconcile" - sensible if: The owner determines that no bounded Studio-to-Project change is warranted this cycle.
  - or Swap Option to "Auteur roadmap ui follow on first" - sensible if: The owner selects a different UI priority before this roadmap is executed.
  - or Adjust Priority: name a different next milestone or reorder the roadmap; the agent records it as a new roadmap decision.

No owner question is currently pending in the records.

## 5. Adaptive Assessment & Stage-Routing Brief

Whether the recent work is compounding toward a complete product, what real outcome evidence exists, which upstream assumptions and revisit triggers hold, the stage moves compared, and the condition that stops the next cycle.

**Selected: carry out construction or verification work (target: construction)**

- **Selection:** Execute the roadmap slice that fixes the four T4 Step 1 native-route blockers found by an agent-operated trial: optional Scene Realization and no Open-Chapter loop, visible Identity and Structure defaults with explicit Book length and labelled exclusions, project-safe auteur open, and Scene Realization validation at submission. C stays deferred.

**1. Reality and hard-gains health check**

- Verdict: Mixed - some cycles compound, others pile on local or throwaway work.
- Evidence: The native route reached three kept Chapters and re-entered at Chapter 4 after a restart.
- Evidence: It needed four workarounds an ordinary writer could not find: a hidden gate, silent defaults, a cross-project server and an opaque validation refusal.

**2. Empirical outcome evidence audit**

- Code and unit-test verification (not outcome evidence): Regression tests and served Playwright journeys cover each blocker fix.
- Real user, beneficiary or external-evaluator outcome data: One agent-operated run; no human writer has used the route.
- Real outcome observations recorded: 1.

**3. Upstream assumption and reconsider_when audit**

- `stage:cf785b01d4830eea3b9ae8c0` (upstream assumption): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:fad1131b6e63bd0127b55733` (upstream assumption): **strained** - Guided Project formation holds, but the trial showed Identity and Structure defaults accepted unseen; the fix makes them visible and requires an explicit Book length.
- `stage:1d117c91b43c170b26e13ce0` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:dab55c878e170a1e91a3f745` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:689a195fcfd79ecaadb27279` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:f9220226236e3d1b632e05a7` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:dc011d955c32f5c24e869d7f` (upstream assumption): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:f4441711da781b1319e496d2` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:934e75047d39a85f9de78431` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:ad4836581df12a0541c5e92b` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:cb05b1e3d697b00c8780cb45` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:82e900594836f30e54ef08ec` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:08896fa82b0ba2a5155c97a8` (upstream assumption): **held** - The roadmap was set from the T4 Step 1 trial and the owner direction on 2026-12-21; the fixes it names are implemented with regressions on fix/t4-native-route-blockers.
- `stage:f5c7c384a6602afd8dbdd926` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:9b9ef21542010add10458913` (revisit trigger): **held** - The trial ran at Book scope and no author decision was blocked by the Book-only scope gates.
- `stage:3646eff6696ef2b52d81224d` (revisit trigger): **held** - The trial hit no stale refusal or overwrite on Chapter entry, so working-prose history is still not needed.
- `stage:76aa5ed1dcc7a5c0c9b6489e` (revisit trigger): **FIRED** - Its trigger fired: an agent-operated real-author journey ran Chapters 1-3 and found four blockers; a human run on the fixed route is now the next step.
- `stage:50bf719a5b1d77201183322f` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:7deb2c84a6f4531c95cff317` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.
- `stage:ca4ad2e8454e4129542fe283` (revisit trigger): **held** - Rechecked against the T4 Step 1 agent trial of 2026-12-20; nothing observed changes it.

**4. Competing stage moves**

- **#1 selected: execute -> construction** - Fix the four blockers on the native route now.
  - Fit with owner intent: The owner directed fixing the T4 Step 1 blockers ahead of C.
  - Fit with the Product Definition: It unblocks sustained long-form work past Chapter 1 on one route.
  - Verified codebase prerequisites and risks: Each fix is a bounded change in an existing owner with a regression test.
  - Why it wins: Chosen because it removes every observed blocker before human time is spent.
- **Alternative 2: execute -> verification** - Put a human writer on the unfixed route first.
  - Fit with owner intent: It matches the earlier plan of human notes before any code.
  - Fit with the Product Definition: It would measure real-writer adequacy directly on the current route.
  - Verified codebase prerequisites and risks: It needs no code, but every known blocker would remain in place.
  - Why it lost: It lost because the agent trial already exposed the blockers a human would hit.
- **Alternative 3: reconsider-alternative -> development-roadmap** - Resume C, the later-Chapter Studio bridge.
  - Fit with owner intent: The owner chose C in PR \#867 and has since stopped it.
  - Fit with the Product Definition: It serves Studio-first drafting, which no writer has yet needed.
  - Verified codebase prerequisites and risks: It needs a later-Chapter adapter beside the existing Chapter-N owner.
  - Why it lost: It lost because the trial needed no Studio prose copying at all.

**5. Next-cycle stop / pivot guardrail**

- Stop when: A human writer on the fixed route hits a hidden gate or silent default again, or copies Studio prose by hand.
- Then: Stop construction and return upstream to the Development Roadmap with that evidence.

<sub>Traceable record: `adaptive:80848177f992f54a96dbdb9a` (identity only; read the text above).</sub>
