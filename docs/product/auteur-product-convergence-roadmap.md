# Auteur — Integrated Product Construction and Convergence Roadmap

**Date:** 2026-12-05  
**Status:** owner-authorized development planning direction; documentation candidate, not an implementation or qualification claim.  
**Baseline:** canonical main `b2f71016e04d11a37a8559008c8d56e59538cc24`; separately inspected runtime candidate [#685](https://github.com/ThorStarlord/auteur/pull/685) at `1730e3c5b43ffeb606bc0039454ff98b2f8ffe36`; independent artistic knowledge candidate [#686](https://github.com/ThorStarlord/auteur/pull/686) at `9db8d348e19027c96a0b44c5404365d7516c01de`.  
**Governing contracts:** [Mission](../../MISSION.md), [PRD](../PRD.md), [Narrative Architecture](../narrative-architecture.md), [Architecture Constitution](../architecture-constitution.md), [1.0 Support Scope](../1.0-scope.md), [release evidence policy](../engineering/release-qualification.md).  
**Related roadmaps:** [Product Evolution Roadmap](../product-evolution-roadmap.md), [Capability Frontier](auteur-capability-frontier-construction-roadmap.md), [Experience Frontier](auteur-experience-frontier-construction-roadmap.md), [Unified Author Experience](auteur-unified-author-experience-architecture.md).

## 1. Governing decision and purpose

The owner requested a coherent development roadmap to complete Auteur's intended product, not another inventory of promising improvements or isolated tasks. The owner endorsed the proposed integrated narrative atelier and delegated ordinary planning and implementation decisions. Select **the evolved atelier as the target; the existing bounded 1.0 support scope is an intermediate milestone**, not a replacement or enlargement of the 1.0 release promise.

This choice realizes the existing Mission and November 15 PRD: sustained creative collaboration and realized narrative value. It does not select a new product thesis, change a permanent non-goal, create a new semantic layer, or authorize automatic acceptance, merging, publication or release.

Distinguish four things:

- **Capability development:** acquire or deepen an ability.
- **Product convergence:** integrate those abilities into useful, continuous, comprehensible author journeys.
- **Functional product completeness:** the defined bounded target is operable end to end, with essential capabilities, interfaces, persistence and authority behavior working together.
- **Maturity and creative effectiveness:** deepen knowledge, scale, usability, reliability and artistic contribution through ongoing use; demonstrate broader or comparative claims separately.

Completion is relative to the defined scope, not the exhaustion of all future possibilities. Feature presence, green tests, research manuscripts, release readiness and demonstrated artistic superiority are different claims.

## 2. Target product model: the integrated narrative atelier

Auteur is a local-first, single-author, backend-neutral author-agent environment for conceiving, constructing, developing, realizing, transforming and sustaining literary works. Guided authoring with progressive disclosure is the default experience; CLI/library/artifacts remain first-class advanced and agent surfaces. The active host agent is preferred when capable; explicit provider adapters remain optional. The same story authority must govern every surface.

The target is an environment, not a prescribed linear pipeline:

```text
author + creative agent
    artistic desire / situated judgment / delegated exploration
                  |
  discover <-> construct <-> realize <-> revise <-> resume
      |             |            |           |        |
  creative expertise / context / reasoning / mentorship
                  |
  existing narrative compiler and lifecycle owners
                  |
  Ontology -> Identity -> Structure -> Realization -> Expression
  Universe / Series / Book / Chapter / Scene (independent scope)
                  |
  working possibilities | explicit decisions | accepted literary work
```

The author's recurring loop is: orient to what matters in the work; discover or develop meaningful alternatives; inspect concrete consequences or realized material; decide explicitly where authority changes; continue with the correct accumulated context. It may begin from a premise, a desire, a scene draft, an existing Book or a revision. No mandatory questionnaire, all-stage ceremony, manual graph construction, or universal ranking is imposed.

### Six cooperating product responsibilities

| Responsibility | What the author experiences | Existing foundations |
| --- | --- | --- |
| Creative desire and opportunity discovery | Explore different artistic attractions; compare concrete premises or passages; refine or reject without premature commitment | Story Opportunity Discovery, Premise Fitness, Story Discovery, Vision, inquiry, opportunity discovery, Quick Draft |
| Situated creative expertise | Receive relevant genre/craft/world knowledge and credible contrasting constructions when they help the work; no forced template | Ontology, Genre Packs, Story Design Packs, Tutor, specialist references and exemplars |
| Narrative construction | Rich, inspectable, holistically revisable architecture of character lives, worlds, causal, emotional, relational and thematic development | Studio Architecture, Structure, relationship/state contracts, Working Book, Series and Global Map |
| Literary realization | Work on concrete scenes and chapters; carry earlier Expression, artistic aim and intended experience into drafting and selective revision | Realization, Cartographer, Bard, chapter context/generation, review, Book/Chapter reconciliation |
| Reflective development | Explore consequences, challenge weak directions, compare and transform, distinguish preserving an event from preserving its presentation | Inquiry, reasoning, diagnostics, impact, simulation, portfolio, revision, Mentor |
| Sustained collaboration | Reopen a work, understand accepted vs working state, recover decisions and relevant history, continue or conclude without re-interviewing the author | Project/CanvasStore, provenance, freshness, author authority, continuity, workflow, Book and Series owners |

These are product responsibilities, not new modules, schemas, personas, ontology entities, or autonomous agents. The architecture's existing ownership boundaries remain controlling. Knowledge is delivered selectively at the request boundary; the presence of a reference in the repository is not proof of its use by a generating agent.

## 3. Product completeness contract

The completion target is a **bounded, operable narrative atelier**: an author and a capable agent can work from uncertain desire through construction and a completed literary work, revise it and sustain a connected later-Book undertaking, while recovering accumulated meaning and retaining explicit control. Complete means the following obligations are jointly satisfied in one supported development baseline, not that each subsystem has a separate demonstration.

| ID | Required product outcome | Concrete acceptance observation |
| --- | --- | --- |
| C1 | Reachable entry and orientation | In guided entry, a new author can begin with a meaningful Vision or rough prose and understand the next action; agent/advanced entry reaches the same project and authority, without raw schema editing being mandatory. |
| C2 | Meaningful creative discovery | From a partially articulated desire, the agent can produce materially different plausible directions or concrete scenes, explain artistic tradeoffs, accept rejection/refinement, and route a chosen direction through existing explicit acceptance. |
| C3 | Contextual creative knowledge | A real owner-prepared request consumes relevant source-qualified genre/craft or specialist knowledge when explicitly selected or warranted; unavailable/irrelevant knowledge is disclosed or omitted; it is neither story canon nor a forced convention. Demonstrate one composition of multiple lenses and one honest no-fit/alternative route. |
| C4 | Coherent whole-work construction | A real working Architecture/Book candidate connects consequential character, world, event and experience relationships; the author can inspect meaning in ordinary language, use optional graph views, request a holistic revision and review the result without a parallel authority owner. |
| C5 | Consequence-aware exploration and transformation | A materially different causal or presentational alternative can be explored, compared, traced to relevant sources and carried into reviewed working revision; unchanged commitments and uncertainty remain explicit. An opportunity may be discovered without a pre-existing question. |
| C6 | Realization and artistic revision | Existing Realization and Chapter owners prepare, complete and reopen an actual draft, with intentional scene/Chapter context; an explicitly selected older accepted passage and artistic aim reach the agent when needed; revise one specific Working draft without overwriting it or accepting canon. |
| C7 | Book completion and editorial reconciliation | A finite multi-Chapter work proceeds through planning, drafting, explicit Chapter decisions, Book assembly, one meaningful editorial change/reconciliation, Book acceptance/completion and supported local HTML/EPUB export; accepted source and working candidates remain distinguishable. |
| C8 | Persistent creative continuity | A fresh process/session resumes actual working/accepted material, decisions, relevant source references and author intentions. A stale response is rejected or clearly treated as historical; ordinary continuation does not silently substitute a newer accepted source. |
| C9 | Connected Series-scale development | From actual accepted prior-Book history, plan/develop a subsequent Book with meaningful new attractions, independent character trajectories and at least one earlier obligation or relationship whose significance changes. Explain relevance, inspect source/currentness, and make a bounded cross-Book revision or continuation decision without reconstructing all history manually. Support consolidation/conclusion as well as expansion. |
| C10 | Authority, compatibility and recovery | The five layers/scopes, explicit owning acceptance actions, atomic writes, provenance, stale refusal, no data loss, and versioned compatibility survive the selected journeys and meaningful failure/reopen cases. No automatic canon mutation. |
| C11 | Integrated author experience | The guided browser and agent/CLI paths expose an understandable current work, next creative action, review and resumption; material transitions are reachable without hunting for unrelated commands or manually transferring opaque artifacts. Advanced inspectability remains accessible. |
| C12 | Operable supported baseline | One identified source/install baseline supports the scoped journeys, with relevant focused and integration validation, documented setup, supported limits, and reproducible execution evidence; defects that prevent the target journeys are repaired or the specific support claim is narrowed transparently. |

### Finite support envelope and evidence

For initial functional completeness, choose representative bounded works, not exhaustive literary benchmarks:

- A fresh finite premise-to-accepted direction journey, including a meaningful discovery and a real owner-prepared creative request; may be part of the Book journey.
- A compact multi-Chapter Book (a coherent finite work, not a length quota), using actual owner-mediated planning, realization, revision, acceptance, reopen and export. Reuse valid prior evidence where source/behavior still applies; F2/X3 fixture reconstruction is bounded supporting evidence, not proof of every later journey.
- A connected Series undertaking with accepted earlier Book material and meaningful later-Book development, a fresh context resumption and a cross-horizon decision. A compact completed Book plus developed subsequent Book is sufficient for this initial functional support boundary; do not claim successful native realization across dozens/hundreds of Books from a plan or fixture. The Capability Frontier continues expanding stress and horizon as warranted.
- Exercise the guided experience and advanced/agent routes at materially different transitions; one underlying project/authority model. Deterministic fixtures can verify mechanical paths; actual agent returns verify that requests/outputs travel through real owners. Human ease of use and comparative artistic efficacy need claim-appropriate human or independent evidence and are not prerequisites for every reversible build.

Functional completion requires all C1–C12 at their declared bounded envelope, with no unresolved essential journey blocker and a known exact integrated development baseline. A deliberately narrowed promise must be recorded as a narrower outcome, not treated as a pass for this target. Passing mechanical checks cannot establish that a work is compelling. Author satisfaction, comparative advantage over a capable general LLM, broad artistic depth, naturally recurring multi-Book value, arbitrary horizon scale and human usability remain separate PRD creative-value/maturity claims until warranted. Publication of an Auteur release uses the existing separate freeze/source/artifact/release process; local literary export is not external auto-publication.

Do not select new mandatory experiments merely to prove the roadmap; use normal meaningful construction and proportionate verification. Do not substitute a direct-authored manuscript, stubbed owner, prepared packet, source integration, or simulated-author workflow for a different native or independent claim. Record successes, partial runs, scope and unavailable evidence honestly.

## 4. Baseline and convergence gap map

### Current evidence reconciliation (reviewed 2026-12-15; canonical main `54b3a3df2f8ec1539b4f81d6a62b1af593e1df78`; executable product-code candidate `ce3d3b8387559f02b61cc888810faff01383b53a`)

PR #703's bounded M6 claim belongs to exact candidate `58f76b1eee1c8fe7a68cf97e339f249c45520120`, which is not an ancestor of current main. Its recorded outcome remains valuable historical evidence but does not transfer wholesale to this baseline. The M7 direction in PR #739 merged as `a411913`; it extends development after M6 without changing C1-C12. Engineering packages P01-P50 are integrated through the established sequence. P19a/b were integrated as #740/#741; reconstructed #737/#738 were closed as superseded. The later P43-P50 packages are #762-#764. PR #781 repairs multi-version Chapter-review freshness. PR #782 carries the selected source division and accepted working Outline through Chapter-N planning and Scene projection. PR #783 retains the provisional Bearing Crown Pavilion scene. PR #785 carries the selected division and working Outline into Scene Realization requests. PR #787 adds provisional Book III training prose; it does not establish an accepted Series Book or a completed Book III. These accomplishments do not establish the joint M6 completion contract.

The table below reconciles each obligation on one identifiable baseline. “Bounded earlier use” means the retained source is an ancestor of `72a2a3b` but was exercised at an earlier SHA. “Package evidence” means focused checks exercise the named implementation boundaries. Neither phrase implies a complete current-head journey.

| Obligation | Current evidence and standing | Remaining essential observation |
| --- | --- | --- |
| **C1 — Reachable entry and orientation** | P40–P42 (#758–#759) connect Vision, Book entry, and review. The prose-first Studio adjustment is in #761. Stage-B passed 22/22 on product code `72a2a3b`; the current-main Observatory canvas now opens in served Studio with its Story Vision, working Architecture, and Realization workspace visible. An earlier served handoff/re-entry journey is retained at ancestor `27f24c0`. | The served observation begins from a retained canvas rather than a fresh author entry, and does not connect its next action to reviewed Chapter/Book output and re-entry. Human ease is a separate claim. |
| **C2 — Meaningful creative discovery** | P38–P39 (#756–#757) ground discovery in declared intent and scope with focused checks. The earlier live default-HTTP discovery run at `7cb2d4d` is not an ancestor of current main. PR #760's Crown alternatives are working artistic conceptions, not an accepted direction. | Exercise current-main discovery through real owner-prepared response, materially distinct directions, explicit selection, and continued construction. |
| **C3 — Contextual creative knowledge** | The retained source-composition record at `7fed416` is an ancestor and documents one actual Fantasy Pack plus specialist-reference composition, a no-fit alternative, and 36 focused tests. PR #782 carries the exact selected manuscript division and its accepted working Outline entry into the matching Chapter-N request; this is literary-source context, not selective specialist expertise. | Evidence remains bounded; demonstrate selected specialist knowledge changing an actual connected current-main creative decision. Do not infer broad pack coverage or artistic effectiveness. |
| **C4 — Coherent whole-work construction** | P07–P18 and P40–P42 integrate Identity, Structure, Chapter planning, Vision, and Book workflow boundaries with package checks. The earlier `27f24c0` Studio record demonstrates working Architecture from Vision. A current-main disposable Studio journey carries Story Vision and selected passages into working Architecture and Realization. PR #782 continues accepted five-Chapter source organization into matching native Chapter-N planning and its existing Scene projection, preserving native predecessor requirements. | No connected source-based journey has yet realized reviewed Chapter prose through existing owners, reconciled the whole Book, and resumed it in a fresh process. |
| **C5 — Consequence-aware exploration and transformation** | Impact and source-bound artistic-revision owners are integrated and package-tested (P02, P29). PR #760 explored competing Crown ending conceptions and a working passage while leaving the source manuscript unchanged. The reviewed Book transformation reported in #703 is specific to non-ancestor `58f76b1`. The current-main Observatory journey preserves two competing ending readings and a revised working scene, while leaving its source unchanged. | Exercise materially different alternatives through the existing inquiry/revision owners and retain a reviewed source-bound transformation, including freshness and unaffected commitments. |
| **C6 - Literary realization and artistic revision** | P06/P09/P13-P18/P24-P29/P32/P45-P50 cover Expression, Chapter planning, source-bound Scene review/revision, and recovery. Earlier P5/P6 records at ancestor `27f24c0` show Chapter and Book work. The Observatory carries an excerpt and artistic aim into a current-main Realization request and noncanonical Canvas revision. PR #782 exercises selected source-bound Chapter-N planning, stale refusal, native Chapter acceptance, and Scene projection with a disposable source fixture. PR #785 continues that fixture through Chapter drafting/acceptance and confirms only its selected division plus reviewed working Outline reach the Scene Realization request. | A meaningful retained source has not yet gone through source-bound Chapter review and author deliberation. The fixture journey does not establish creative-provider output or artistic effectiveness. |
| **C7 — Book completion and editorial reconciliation** | Completion, reconciliation, acceptance, and local export owners are integrated. The ancestor P5 record at `27f24c0` covers a two-Chapter Book, accepted Book revision/completion, HTML/EPUB export, and fresh orientation; P6 records a separate owner-mediated reconciliation. A current-main replay of the retained accepted three-Chapter *Before the Strip Turns* snapshot reopened its completion/acceptance records, read all three accepted Chapters, and regenerated HTML/EPUB. | This current-main replay consumed prior accepted decisions rather than replaying a new meaningful editorial change through the full reconciliation lifecycle. No new editorial change was warranted for this bounded re-entry. |
| **C8 — Persistent creative continuity** | P19–P23 and P48–P50 add and test source freshness, safe persistence, re-entry, and recovery. A fresh process reopened the accepted Book 5 project and Series facts through Book 6. PR #782 binds Chapter-N requests and accepted Chapter provenance to the selected Studio workspace and exact source section. | No connected source-bound creative decision has yet been resumed in a fresh process with stale refusal and no-loss recovery jointly exercised. |
| **C9 — Connected Series-scale development** | P03/P05/P08/P30–P37/P50 implement accepted-history, later-Book, outcome, and map-freshness paths with package checks. The P6 record develops Books 3–6 and a conclusion-versus-continuation choice; current-main accepted-facts re-entry confirms the retained Books 3–6 source receipts. The current-main Book 7 map/review correctly require an explicit planning intention. | A meaningful current-main subsequent-Book intention and bounded development decision remain absent. No intention was fabricated or Series extension made solely to satisfy evidence. |
| **C10 — Authority, compatibility, and recovery** | P19–P50 strengthen ownership, source identity, freshness, provenance, and recovery. PR #781 covers retained draft versions, freshness races, duplicate review, and interrupted persistence. PR #782 refuses stale source-bound responses and acceptance while preserving source-free planning and native predecessors. | A current-main creative journey has not jointly demonstrated stale refusal, no-loss behavior, and failure/reopen recovery. Release qualification is not an M6 requirement. |
| **C11 - Integrated author experience** | P40-P50 connect Studio, Book/Chapter context, prose-first writing (#761), and recovery. Stage-B passes 22/22 on earlier product code `72a2a3b`; served handoff/re-entry is retained at ancestor `27f24c0`. Current-main Observatory work exercised a served Studio Architecture-to-Realization transition. PR #782 routes the selected workspace into Chapter-N planning; PR #785 verifies the source-bound owner path continues to a Scene Realization request. | The source-selected Chapter-N-to-Scene journey has not been served in the browser or resumed in a fresh process through Book continuation. Human usability remains a separate claim. |
| **C12 - Operable supported baseline** | Exact product-code candidate `ce3d3b8387559f02b61cc888810faff01383b53a`; canonical main `54b3a3df2f8ec1539b4f81d6a62b1af593e1df78` contains later docs and working literary-resource changes, with no runtime-code changes after the candidate. PR #785's Chapter-N and Scene Realization slice collected 31 cases: 30 passed and 1 symlink case was skipped. PR #781's Chapter-review module passed 13/13 on the unchanged boundary. Ruff, diff checks, and independent review passed. No hosted CI or release qualification was run. | No actual source-bound Chapter-N-to-Book browser journey or critic response has been exercised; the retained Observatory lacks accepted native predecessors and this environment has no configured provider credentials. Human usability, complete supported setup, and release qualification remain separate claims. |

**M6 standing:** not yet established. On exact main `54b3a3df2f8ec1539b4f81d6a62b1af593e1df78`, the source-bound Chapter-N tests remain fixture-based and do not amount to a complete native literary journey. The retained Observatory snapshot is a Studio CanvasStore only; it has no accepted native Beginner Project or Chapter I. This execution environment has neither Anthropic nor OpenAI API credentials configured, so actual Chapter critic execution could not proceed. No provider or critic result was fabricated. A future faithful Chapter-N journey must form and accept predecessors through the native owners before continuing. The P6 Book 3-6 journeys are distinct retained evidence and remain applicable to their own projects; they do not supply Observatory history. Do not promote prior M6 candidate evidence to current main.

**M7 standing:** PR #739 selected whole-Book experiential composition as the developmental center, with artistic intelligence and author experience advancing together. PR #760 retains noncanonical Crown ending alternatives and craft learning; PR #761 makes working prose the primary Studio experience. The current-main Observatory journey applied existing knowledge about independent character excellence to a consequential revision: Ren's archival interest changes Sorrel's next question while her desire remains distinct, and the record's limits remain visible. An independent read found and corrected a possible false location implication. Follow-up literary review recommends retaining the corrected ending: an added Kio/evidence exchange would risk repeating the Gate/location distinction and lacks support in his established expertise. Jessa and Kio retain independent accomplishments; the story does not require every character to enter the same reciprocal mechanism. The five numbered literary sections provide a source-grounded starting point for Progressive Literary Formalization while preserving the distinction between literary organization and accepted native Structure. The work remains a disposable, agent-authored candidate; no human-usefulness or comparative-effectiveness claim follows. PR #790 adds *The next mark* as provisional Book III training material. This candidate adds a later seasonal bridge through seven/eight-block holds, a separate peak-reserve check, and a full published-condition movement trial before the Pavilion; it leaves the existing result working and unaccepted. Independent technical review found no conflict with the plan. Blind four-scene reception found the cumulative training-to-performance arc coherent and the crowd response distinct from the time-board result. These remain subagent-drafted and primary-revised working scenes outside the Auteur runtime, not accepted Book/Series history or whole-Book effectiveness evidence.

Evidence snapshot, not a second status tracker. C1-C12 retain the roadmap acceptance observations above. The current exact canonical main is `54b3a3df2f8ec1539b4f81d6a62b1af593e1df78`; executable product code remains candidate `ce3d3b8387559f02b61cc888810faff01383b53a`, with subsequent documentation and working literary material on main. Read [STATUS](../../STATUS.md) for the operational checkpoint. `pyproject.toml` 1.0.0 remains development metadata; published release [v0.37.1](https://github.com/ThorStarlord/auteur/releases/tag/v0.37.1) is separate.
## 5. Cumulative construction roadmap

A milestone is a recognizable usable product state, not a sprint, test gate for unrelated work, package version, or exhaustive feature list. Milestones build on one another; a later capability may already exist, and independently useful work may proceed in parallel. The dependency order is about integrated completion claims, not a rigid coding queue.

```text
M0 coherent development baseline / independent retained knowledge
          |
M1 bounded core narrative compiler (existing 1.0 support scope)
          |
M2 continuous author-agent atelier (one coherent interaction system)
          |
M3 situated creative intelligence in real construction
          |
M4 complete literary Book journey
          |
M5 connected Book/Series journey and continuity
          |
M6 bounded functional product completeness
          |
M7 ongoing maturity, horizon expansion and creative effectiveness
```

M0/M1 and M2/M3 integration may overlap; M4/M5 may exercise existing later-scope owners before earlier milestones are declared complete. M6 is an aggregation of actual outcomes, not a new feature or permanent campaign. The existing F/X ladders describe stress and exposure envelopes within these milestones: F2/X3 are relevant to M4, F3+ and X4+ may inform M4/M5 extensions, not a compulsory pass of every future ladder rung. The artistic accomplishment lens informs all construction, not a parallel mandatory gate.

| Milestone | Starting position | Product-state exit | Main obligations / dependency |
| --- | --- | --- | --- |
| M0 — Baseline coherence | Substantial main plus #685 code draft and #686 docs candidate; some isolated lifecycle evidence | Traceable current integration candidate, explicit evidence/branch disposition, no lost creative source, named actionable next responsibility. An external block remains visible; no claim of runtime ready merely from source union. | C12 enabling; no prerequisite for independent docs/knowledge work. |
| M1 — Core narrative compiler | Existing supported path and historical tests; not current exact-head 1.0 qualified | Actual supported premise→identity→structure→bounded scene/chapter→review/accept→local HTML/EPUB path, with safety/recovery, setup and focused boundary evidence. 1.0 release qualification remains separate if chosen. | C1,C4,C6,C7,C10,C12 at existing bounded 1.0 promise; M0 identifies tested baseline. |
| M2 — Integrated authoring environment | Existing Studio/guided CLI plus working lifecycle and pending #685 interactions | A fresh author/agent can enter, create rich working Architecture, explore, revise, move toward Realization, reopen and understand the next action without manually wiring subsystems. Graph optional, source identity and working/accepted distinction intact. | C1,C4,C5,C8,C10,C11; consumes M1 shared lifecycle, can be constructed alongside core checks. |
| M3 — Situated creative intelligence | Pack and specialist research; source-level composition candidate | Relevant genre/craft/exemplar/author context actually reaches owner-prepared creative work, meaningful different possibilities and artistic tradeoffs result, and selected knowledge and alternatives carry into later work. Author can challenge or reject. No claim of general creative uplift. | C2,C3,C4,C5,C6; M2 interaction/owner boundaries. |
| M4 — Complete literary Book environment | Chapter/Book owners, bounded F2/X3 fixture, #685 Expression improvement | A coherent finite multi-Chapter work is developed, completed, revised and locally exported; old prose is available when it matters; actual working/accepted state resumes correctly. Book completion and reconciliation stay separate. | C6,C7,C8,C10,C11; consumes M1 core, M2/M3 creative collaboration. |
| M5 — Long-horizon narrative atelier | Book/Series working architecture, continuity review and retained research | Accepted prior Book history informs a meaningful subsequent Book development, preserves prior meaning, supports a later creative decision and re-entry without manual reconstruction; a cross-Book relationship/obligation is handled honestly. | C8,C9,C10,C11; M4 completed/accepted source, or valid existing accepted material with clear provenance. |
| M6 — Functional convergence | All above bounded capabilities may exist at different evidence levels | Reconcile C1–C12 against one exact integrated supported baseline, usable journeys and documented limitations. No essential unresolved target blocker. Explicitly label remaining maturity questions. | All obligations; not a declaration based on file count, merge, or tests alone. |
| M7 — Progressive maturity | After bounded functional completion; knowledge and research can also grow earlier | Ongoing artistic domain depth, longer horizons, human usefulness, reliability, performance, real comparative advantage and richer workflow scope; evidence and support claims expand together. | No terminal exhaustion; separate deliberate version/support extensions. |

### Six development directions as coordinated streams

| Stream | Primary milestone contribution | Cross-stream connection |
| --- | --- | --- |
| Repository and product consolidation | M0,M1,M6 | Integrates and preserves, keeps executable evidence legible; not bulk branch closure. |
| Integrated Creative Atelier | M2,M6 | Connects the author loop, source-bound requests, review and persistence. |
| Artistic Desire Discovery | M2,M3 | Feeds desired experience into Architecture and Realization; do not conflate inferred taste with consent. |
| Deep Creative Domain Expertise | M3,M4,M7 | Contextual craft knowledge informs concrete construction, receives lessons back from real literary work. |
| Longitudinal Literary Realization | M3,M4,M5 | Realized prose and artistic aims inform subsequent development; working revision preserves selected source. |
| Long-Horizon Narrative Architecture | M4,M5,M7 | Supports growth, renewal, thematic and relational trajectories, and knowing when to conclude. |

### M7 developmental roadmap — progressive artistic and experiential maturity

M7 is the continuing development of artistic capability after, and where independently useful alongside, bounded M6 convergence. It does not enlarge the C1–C12 contract. The purpose is to increase what authors and agents can accomplish together in consequential literary work, while preserving explicit author choice and the existing five-layer architecture.

Three centers of development are plausible. Desire discovery can help an author recognize the experience they want by constructing materially different realizations, with a risk of endless comparison. Whole-Book experiential composition can make accomplishments, separate character desires and expertise change the meaning of later events, with a risk of overdetermining character life. Longitudinal renewal can give carried meaning new functions across Books and generations, with a risk of expanding scope before the work earns it. The selected center is whole-Book composition. Desire discovery serves as an entry; situated expertise supports construction; Series renewal follows demonstrated Book-scale value.

#### Purpose and vision

Auteur should help an author move from an imprecise artistic appetite through meaningful construction to a work whose characters, events, images and later perceptions transform one another. The author can inspect alternative interpretations, select useful knowledge, revise direction after discovery, and explicitly decide what becomes accepted narrative state. The agent contributes grounded invention and judgment. It does not claim that available knowledge has been understood or that a proposed effect has been achieved merely because a source was supplied.

#### Target product states

| State | New artistic and author experience |
| --- | --- |
| M7-A Situated appropriation | Relevant craft or genre knowledge changes a concrete creative decision. The author can see which mechanism applies, where it does not, and what a different choice would cost. |
| M7-B Interacting Book trajectories | Across multiple Chapters, independent desires and accomplishments intersect. A later choice changes the audience's and protagonist's understanding of earlier work without erasing either character's purpose. |
| M7-C Experiential composition | The author can shape thematic, dramatic and aesthetic relationships as experiences in scenes, then revise them when realized prose yields a discovery. |
| M7-D Longitudinal renewal | Meaning carried across Books or generations can acquire a new function through transformed relationships and capabilities. The product helps the author conclude a trajectory as deliberately as extend it. |

These states are qualitative directions, not a new acceptance gate or fixed backlog. Human usefulness, comparative artistic effectiveness and expanded support claims require evidence appropriate to those claims.

#### Developmental architecture

Continue using existing owners. Desired experience and intention inform working Architecture. Selected references and genre expertise inform inquiry and Realization. Concrete Chapters and prose reveal capabilities, relationships, and consequences that were not evident in plans. Discovery and revision return those consequences to author deliberation. The author may change an intention, reinterpret an earlier event, retain a rival reading, or decline the proposed transformation. If the author explicitly accepts a narrative decision, the existing semantic owner remains responsible for that mutation.

The developmental loop is reciprocal: artistic desire guides expertise selection; expertise opens possibilities; literary construction tests and transforms those possibilities; new consequences alter desire and interpretation; author deliberation determines the next construction. Context availability is a precondition for some judgments, not proof of effective appropriation. Do not add a runtime subsystem where bounded selection, inquiry, discovery, and revision already support the work.

#### Roadmap, programs, and work packages

| Transition | Product work | Meaningful dependency |
| --- | --- | --- |
| From relevant knowledge to changed decision | Select a bounded source for a live author question, explain the operative mechanism and its limits, and construct a materially different alternative in existing prose. | Existing context selection, inquiry, and author-controlled revision. |
| From changed decision to interacting Chapter trajectories | Carry distinct character desires and consequences across a finite multi-Chapter work; show how one trajectory changes another's available actions or perception. | Current Chapter planning/review owners and a connected recoverable Book journey. |
| From interacting trajectories to experiential composition | Construct and revise an earned thematic, dramatic, or aesthetic relationship in scenes while keeping rival interpretations legible. | Realized prose, continuity and revision evidence from the same working Book. |
| From Book composition to longitudinal renewal | Let accepted prior work inform a later Book or generation through a consequential transformation, then preserve the earlier work's meaning and closure. | A completed and explicitly accepted source, with existing Series authority. |

Program A continues canonical M6 convergence against C1–C12 and one identifiable supported baseline. Program B develops artistic intelligence through selected expertise, construction, judgment and transformation. Program C makes those capabilities an understandable author experience from entry through re-entry and explicit decision. Programs B and C share actual creative journeys, but neither requires completion of every M6 integration package before bounded, reversible work may proceed. Conversely, speculative maturity work does not substitute for unresolved essential completion obligations.

Work packages remain adaptive. For each warranted increment: identify the consequential author decision; select the smallest relevant knowledge and existing owner; construct or revise actual literary material; inspect what changed for character and reader; record competing interpretations and tradeoffs; then make any justified software improvement at the lowest owning boundary. A package is executable only when its source material, working project, author decision boundary, focused evidence and stop point are named. This roadmap does not authorize a permanent feature inventory, new scoring system, manuscript quota, automatic canon mutation, hosted qualification campaign, or release.

## 6. Executable work program

Work packages are bounded transitions serving milestones and C obligations. The first lane is already selected by existing [#673](https://github.com/ThorStarlord/auteur/issues/673); the roadmap does not create a duplicate issue. Remaining packages are ordered actionable intentions: use existing owners and issues, inherit work only after verifying the prerequisite that could change scope, and select the next smallest useful responsibility from real evidence. Multiple independent lanes may proceed. Do not automatically implement every possible feature within a package.

| WP / state at snapshot | Target, prerequisite, retained deliverable | Completion evidence and next decision |
| --- | --- | --- |
| P0 — independent docs retention; reviewable | M0/M3. Review #686 independently of runtime, retain specialist references and original works at direct-authored research ceiling; verify exact Markdown-only diff and links, preserve ancestry. | Existing doc review or equivalent exact-head checks; separately authorized integration. Does not discharge any runtime claim. |
| P1 — active native integration, external dependency | M0/M2/M3/M4. Resume #673 on **current #685 head**, reconcile its source/evidence-only movement, real checkout and package setup, affected Chapter/Project/Bard and Studio/Genre/Realization suites. Repair actual failures only in owning modules. | Source/import identity, exact focused L1 and named L2/served boundary checks; real owner use or precise partial boundary. No repeated isolated reconstruction solely to make progress. Code-bearing merge only under governing evidence/authority. |
| P2 — core V1 path closure | M1. Use known canonical reference and actual installed source; map supported 1.0 path and check concrete remaining gaps in Story Discovery/Identity, Blueprint/Structure, Scene/Chapter, Book reconciliation, local exports. Reuse applicable exact-head tests. | Supported paths have documented runnable commands, bounded owner outcomes and failure safety; identify omissions separately. Do not require F3+/advanced Book intelligence for this milestone. |
| P3 — continuous authoring spine | M2. Exercise current Studio entry, working Vision/Architecture, actual agent response, review/revision, Realization handoff and resume. Inspect host bridge and visible pending/complete interaction, where the prior Quick Draft friction matters. | Native request/response/currentness records and usable guided/CLI re-entry. Repair concrete navigation/response/persistence seams; no second orchestrator, new mandatory manual editor or new owner. |
| P4 — context and creative composition | M3. On the integrated candidate after P1 prerequisites, use an actual creative undertaking and relevant selected genre/design/specialist sources, purpose-sensitive Explore/Compare and contextual Realization. Develop alternatives that serve the work; optionally use direct consultation even before runtime qualification. | Captured sources, exact actual owner request and real output; source-bounded contextual decision and review, no forced pack. Repair missing context or misleading presentation when observed. No required four-arm experiment or arbitrary alternative count. |
| P5 — sustained Book construction | M4. Use the native P2/P3 owners, a meaningful finite project or valid existing accepted material. Develop contiguous Chapters, early Expression recall, artistic Working revision, reviewed acceptance, Book assembly, one meaningful reconciliation and export. | Actual retained accepted and working artifact identities, re-entry, context delivery, accepted-source reconciliation, safe export. Separate creative judgment from mechanical completion. F2/X3 evidence may inform cases; no artificial six-Chapter quota or novel word-count target. |
| P6 — connected Series construction | M5. Use P5 accepted work or legitimate prior Book history; existing Series/Working Book/Global Map/continuity owners. Develop a subsequent Book's distinctive attraction, prior obligation, character/relationship development, review and fresh-context resume; handle a real cross-Book decision. | Source-qualified accepted history, a substantive subsequent Book candidate, consequence/uncertainty handling, preserved author control; honest limits on horizon. Expand frontier only if actual construction requires it. |
| P7 — product experience and closure reconciliation | M2–M6 continuous; final pass at M6. Crosswalk all C obligations to actual evidence at current integrated baseline; remove observed user-facing duplication, document supported journey entry, setup, ordinary continuation, limits and advanced paths. | No essential journey gap hidden behind isolated subsystem success; issue/evidence disposition and focused validation. Separate unmet C obligations from deferred maturity and release work. |
| P8 — ongoing artistic knowledge and maturity | Independent valuable research may proceed alongside M0–M6; post-M6 sustained evolution. Select next creative commission/knowledge deepening from desired accomplishment and actual use, not automatic sequel. | Retained original work or genuinely reusable contextual knowledge; any runtime change traces to actual gap and existing owner. Comparative/human/scale claims use appropriate evidence when selected. |

P1 exact reentry: read the current #673 execution package and verify latest #685 ref. At the recorded source, first run the existing Project/Chapter/context/Bard pytest slice; then the named Architecture/Genre/Realization/engine-composition owner suites, Node bridge/composition tests and served Studio browser checks from #673. The 16/16 recovered lifecycle cases and real revision at #685's latest evidence checkpoint reduce uncertainty at that boundary; they do not replace the actual checkout or the listed integration tests. If a connected executor is unavailable, retain the blocker, proceed only on independently warranted work such as P0 and bounded useful planning/knowledge, and do not invent source changes to compensate.

P2–P7 are not permission to merge drafts, alter the permanent scope, perform unrelated maintenance or pre-build all possible features. Before each package starts, inspect the current baseline and applicable product/authority contract; identify the owning boundary, concrete user outcome, cheapest sufficient evidence, stop condition and exact next action. Prefer direct retained construction plus use over duplicative experiment when safe and warranted.

## 7. Operational execution and progress

### Stable destination, adaptive path

- Keep the target model and completion obligations stable unless evidence/owner intent materially changes the target. Do not reopen the product thesis merely because a branch advanced or a local defect appeared.
- At an actual milestone transition, reconcile what capability or experience changed, which C obligations have sufficient evidence, what remains, and the next package. Ordinary commits update PR/issue evidence and STATUS as appropriate, not the roadmap every time.
- Prioritize a missing prerequisite of the next meaningful integrated user journey; do not let an isolated opportunity displace the roadmap simply because it is interesting. A cheap valuable independent increment can proceed when it serves the target without bypassing a blocked claim.
- A work package is complete when its declared deliverable and appropriate evidence are returned, not when a long-horizon product is declared complete. A later required milestone may be blocked while independently useful construction continues.
- Treat superseded/intermediate PRs as historical evidence, candidates or integration ancestors; verify exact ancestry and unique content before proposing closure. Never delete or close creative research merely to improve counts.

### Progress representation (no new tracker or score)

Use the existing [STATUS](../../STATUS.md), PRs/issues and qualification records for current execution state. At meaningful reentry, reconstruct the following compact view from actual evidence; it is a reporting convention, not a new schema or runtime:

| Question | Initial snapshot |
| --- | --- |
| Target | Bounded functional narrative atelier; M6 |
| Current product state | Substantial M1/M2 mechanisms; M3/M4 candidate/research; M5 partial. None newly declared complete by this plan. |
| Leading responsibility | P1 / #673, integrated candidate #685; newer recovered Chapter evidence available, full native execution still outstanding |
| Independent responsibility | P0 / #686 docs candidate, independently reviewable; no requirement for a new manuscript |
| Next product-state decision | On actual integration results, repair the lowest owning defect or proceed to core/continuous authoring closure; no new foundation selected |
| Remaining scope | C1–C12 gap closure through P2–P7; P8 maturity is nonterminal |
| Claim boundaries | Code candidate not merged/qualified; direct-authored fiction not native product efficacy; local release scope separate |

At any review, mark an obligation as demonstrated only with an identified supported baseline, source path/issue or actual receipt, relevant context, outcome and explicit claim ceiling. Partial/unavailable evidence stays partial/unavailable. No percentage-complete claim from number of files, PRs, or C rows. Reuse valid previous work rather than rerun every milestone at every head; reverify affected boundaries when evidence/currentness warrants.

### Terminal condition and autonomous continuation

Continue within the granted repository envelope until the authorized responsibility is done, a new independently warranted one is selected, or a genuine external, protected authority or scope boundary is reached. The **program's functional terminal condition** is M6 at the defined support envelope with C1–C12 reconciled. This is distinct from the terminal condition for a particular execution session. Do not equate completion of this planning document, a merged feature, or an externally blocked test with completion of the atelier. Do not indefinitely add new directions to the completion contract. Once M6 is established, maintain and expand the product under M7 rather than reopening its foundational completion on every useful idea.

## 8. Deliberate non-goals and residual decisions

No sixth semantic layer, parallel canon, mandatory new retrieval/orchestration system, global persona taxonomy, automatic acceptance, cloud/collaboration/native GUI, billing, scraping or external auto-publishing. No new artistic score or required comparison protocol. No automatic release or merge. No exhaustive genre coverage, full-length novel quota, fixed Book count beyond the bounded representative journey, or guaranteed artistic quality.

The delegated planning decisions in this document are the evolved target, bounded support envelope, milestone dependencies, lead integration lane and parallel knowledge lane. The existing PRD's artistic-value ambition remains controlling. A change to permanent product constraints, canonical semantic ownership, irreversible migration, protected publication/release, or a different product thesis requires the applicable separate authority. This plan itself does not change user story canon or expand the 1.0 release guarantee.

The role of this document is the durable target-to-completion construction plan. The Product Evolution Roadmap retains candidate directions; Capability and Experience Frontiers retain stress and selection guidance; PRD and Mission govern purpose and scope; STATUS/issues/PRs own operational truth. Earlier strategic artifacts remain historical, not overwritten. Implementation and evidence return through existing repository surfaces, not a new master strategic controller.

> A development milestone is a new usable product state, not merely an accumulation of tasks. The architecture enables the work; the literary work is the purpose.
