# Auteur Product Evolution Roadmap

**Role:** forward-looking product/repository evolution map.  
**Authority:** advisory; listing an idea here does not authorize implementation.  
**Operational status:** [../STATUS.md](../STATUS.md).  
**Product contract:** [PRD.md](PRD.md) and [../MISSION.md](../MISSION.md).  
**Canonical architecture:** [narrative-architecture.md](narrative-architecture.md).  
**Architecture roadmap:** [architecture-roadmap.md](architecture-roadmap.md).

## Purpose
This document keeps promising directions for evolving Auteur in one place without turning brainstorming into implementation authority. Auteur now has substantial narrative architecture and an integrated guided decision loop; future work should be selected from concrete workflow friction rather than continuing the previous sequence automatically. Cheap scripted simulation is valid evidence for provisional, reversible work when its claim is kept mechanical/workflow-bounded.

This file answers **“what directions are worth considering?”** `STATUS.md`, approved issues, bounded plans, and qualification records answer **“what are we actually building now?”**

**Cumulative product construction:** the [Integrated Product Construction and Convergence Roadmap](product/auteur-product-convergence-roadmap.md) defines the owner-endorsed bounded narrative atelier target, its functional completeness contract, current-to-target gap map, cumulative product milestones and executable work program. The existing 1.0 support scope remains an intermediate milestone. This document retains its advisory candidate landscape; the convergence roadmap coordinates how selected capabilities accumulate into the intended product. Capability/Experience Frontier selection and ordinary evidence/authority rules remain controlling at each changed boundary.

For UI-specific, **unranked pre-selection exploration**, see the
[UI Possibility Landscape](research/auteur-ui-possibility-landscape.md).
It cross-references already-selected, implemented, partial and speculative
interaction directions; it does not add roadmap commitments, override the
selected graph-first Studio direction or bypass the active frontier.


## Strategic Thesis
Default to **product integration before foundational architecture expansion**. The five semantic layers, authority/provenance, transformations, diagnostics/reasoning, StoryIdentity, Structure, Realization/state, Expression workflows, Series continuity, long-horizon projections, and a bounded guided decision loop already exist in operational forms.

The integrated product loop is now:

```text
accepted narrative authority
→ derived context / diagnostics / craft knowledge
→ one bounded author decision
→ recommendation + explanation + trade-offs
→ author response
→ derived authority handoff
→ concrete noncanonical proposal when supported
→ explicit selection + revision planning + preview
→ explicit existing story-authority workflow
→ bounded reassessment + project orientation
```

Admit a new architectural concept only when observed product friction cannot be solved cleanly by existing concepts, workflow, presentation, or reusable craft knowledge.

### Frontier architecture admission guard

While an active controlled frontier remains unresolved, default to **NO NEW ARCHITECTURE** outside the smallest owning boundary of an observed failure.

In particular, do not add a new semantic layer, global story-state model, generalized retrieval subsystem, dashboard family, or lifecycle enum merely because it is conceptually attractive.

For a proposed durable state distinction, require both:

1. normal workflow evidence shows the existing model cannot express the needed distinction cleanly; and
2. the new state permits or forbids an operation differently from every existing state.

If the distinction changes explanation but not legal behavior, keep it as explanatory vocabulary rather than runtime state.

```text
interesting concept
!= architectural responsibility

observed recurring failure
+ irreducible behavioral distinction
-> architecture may become eligible
```

This is an admission guard, not a permanent freeze: a later frontier may supply the evidence that reopens the question.

## High-order UX synthesis boundary

The current Beginner ergonomics wave has produced enough local integration work
that further UX evolution should now reconcile against the unified author
experience architecture rather than defaulting to another isolated surface fix.

Primary synthesis:

- `docs/product/auteur-unified-author-experience-architecture.md`
- `docs/product/auteur-system-interaction-map.md`
- `docs/product/auteur-ux-product-requirements.md`

Historical decision path:

```text
#305 conditional human evidence
+
#310 host-agent runtime evidence
+
unified experience architecture
-> #313 high-order reconciliation (closed)
-> #318 selected F2/X3 controlled product-use frontier (active, not passed)
```

**Currentness (2026-10-15):** PR #436 graph-first Studio/mentorship is merged
and mechanically qualified; PR #438 repaired exact-byte Chapter persistence
on Windows and merged at `ef5ae8c7910fe7b3db38f6e2af87d1f45ed6182c`.
#318 **actually began** the frozen Book: Chapter 1 was accepted and reopened;
Chapter 2 surfaced the planned discovery but stopped unaccepted after repeated
under-length prose. #310 **actually ran** four host-agent Quick Draft scenarios;
two outputs were short and the Browser's waiting-to-completion handoff required
manual agent intervention. Neither the complete six-Chapter journey nor
human author usefulness is qualified. Do not reopen #313 or
turn prior #305 uncertainty into an automatic participant/approval gate.

A blocking product defect discovered during validation may still receive a
bounded repair. Ordinary hesitation, preference, or local friction should not be
converted directly into a sequence of micro-patches before #313 reconciles the
system-level evidence.

## Capability Frontier construction model

Future repository construction should also be guided by:

- `docs/product/auteur-capability-frontier-construction-roadmap.md`

The repository should expand the **Narrative Stress Envelope** across six
dimensions:

```text
A — Interpretive Difficulty
B — Input / Process Messiness
C — Narrative Breadth
D — Narrative Depth
E — Longitudinal Horizon
F — Change / Revision Pressure
```

The preferred construction loop is:

```text
select controlled story frontier
-> run complete author workflow
-> find first material systemic failure
-> classify owning layer
-> build smallest capability that expands the envelope
-> rerun same frontier
-> advance only when coherent
```

This is intentionally different from a feature queue. Capabilities should be
admitted because the next deliberately harder story requires them.

Current frontier interpretation:

```text
F0 — Coherent Scene                      mechanically established
F1 — Messy Discovery                     bounded prior evidence, broader feel unqualified
#313                                     closed; current mental model conditionally retained
F2 — Small-Book Longitudinal Coherence   selected ACTIVE frontier in #318; six-Chapter run unqualified
F3 — Multi-Thread Book
F4 — Narrative Depth
F5 — Evolving Long Book
F6 — Complex Long Book
F7 — Series
```

F2 was **selected through the concluded #313 reconciliation**; #318 now owns
its actual six-Chapter evidence. This authorizes a controlled attempt, **not**
an F2 PASS, automatic F3 build, or speculative new narrative subsystem.
Retain #305 as conditional human calibration and #310 as separate Quick Draft
host-agent evidence rather than treating them as unfulfilled preactivation
gates.

## Experience Frontier construction model

UX/UI construction is governed separately by:

- `docs/product/auteur-experience-frontier-construction-roadmap.md`

The Experience Stress Envelope uses:

```text
UX-A — Decision Density
UX-B — Workflow Branching
UX-C — State / Continuity Load
UX-D — Interaction Horizon
UX-E — Mode Switching
UX-F — Expertise Range
UI-G — Information Density
UI-H — Visual / Spatial Complexity
```

Preferred experience-frontier sequence:

```text
X0 — Single-Task Clarity
X1 — Guided First Session
X2 — Reversible Creative Exploration
#305 + #310 -> #313
X3 — Persistent Book Workspace
X4 — Multi-Thread Workspace
X5 — Deep Narrative Workspace
X6 — Professional Long-Form Workspace
X7 — Series Workspace
```

Narrative and experience frontiers are coordinated but pass/fail
independently.

The selected paired product-use qualification is now active in #318:

```text
F2 — Small-Book Longitudinal Coherence
+
X3 — Persistent Book Workspace
```

Use the **same frozen six-Chapter Glass Archive**, record independent F2 and X3
verdicts, and let the first material recurring failure select the smallest
owning repair. The frozen protocol/fixture currentness is also tracked by
the currentness reconciliation PR #437 (superseding closed-unmerged #345); an attempted frontier is not a passed frontier.

Do not preselect a Dashboard, sidebar, graph, timeline, or multi-pane layout.
Let the first meaningful experience failure determine the lowest correct UX/UI
intervention.

## Development Rule

### Discovery before hardening — proportionate evidence

Match evidence to the **decision being made**, and safeguards to the **consequences**. Exploration asks whether an interaction is worth keeping; stabilization asks whether selected behavior is dependable. Automated correctness checks cannot substitute for real author experience, and human preference does not prove crash recovery.

- **Disposable UX spike:** build the shortest clickable interaction in a scratch workspace; observe a human using it; freely revise or discard layouts. Do not automatically demand full regression suites, mocked-browser harnesses, pinned test candidates, or a new qualification issue before first-look feedback.
- **Integrated sandbox:** preserve isolation from valued projects and accepted story authority; run only cheap startup/containment checks when a concrete consequence warrants them. Do not impose an absolute zero-testing rule.
- **Trusted development/beta/release:** progressively verify preserved authored work, restart/recovery, explicit authority, accessibility, fallbacks and interoperability when those behaviors become relied upon; scale qualification to the claim and affected users.
- **Process learning:** avoid premature hardening (freezing wet design), proxy substitution (mistaking green tests for UX value), and gate inflation (applying release checks to disposable preview). Diagnose and repair decision processes rather than blaming contributors.

**Stop rule:** if additional assurance cannot change the next discovery decision, put the product in front of the author instead. This is guidance on proportionality, not an exemption from protected repository or release rules.

Living Story Studio's [owner-selected first-look and staged-adoption decision](product-validation/living-story-studio/2026-10-10-staged-default-product-decision.md) is one concrete application.

Prefer:

```text
real workflow boundary
→ scripted simulation when sufficient
→ concrete friction
→ bounded product gap
→ classify the owning layer
→ smallest useful intervention
→ verify in the workflow
→ human validation when the claim/consequence requires it
```

Avoid the default `interesting idea → new ontology/model/subsystem → search for product value later`.

Before authorization, classify the problem as primarily:
- **UX / presentation** — capability exists but is hard to understand or operate;
- **workflow** — existing capabilities do not connect into a coherent author action;
- **craft knowledge** — reusable narrative-design guidance is missing;
- **domain model** — accepted/candidate/derived state cannot express a recurring need;
- **infrastructure** — reliability, portability, performance, packaging, or qualification blocks use.

Choose the smallest correct layer. Do not turn a UX problem into ontology by default.

## Roadmap States
| State | Meaning |
| --- | --- |
| `NOW` | Selected/authorized work; exact progress belongs in `STATUS.md`. |
| `NEXT` | Strong post-milestone candidate, not automatically authorized. |
| `CANDIDATE` | Worth preserving and evaluating. |
| `EVIDENCE-GATED` | Do not implement until the named trigger exists. |
| `DEFERRED` | Intentionally postponed. |
| `REJECTED` | Deliberately declined unless evidence changes. |
| `SHIPPED` | Implemented/merged; exact production state belongs elsewhere. |

These are not release states:

```text
idea exists ≠ authorized
selected ≠ implemented
implemented ≠ qualified
qualified ≠ released
```

## SHIPPED — Decision-Oriented Tutor M1
**State:** `SHIPPED`

The bounded Decision-Oriented Tutor M1 is complete on `main` through PRs #187, #191, #192, and #193.

```text
safe advisory sessions
→ root Tutor workflow
→ authority/staleness boundary tests
→ production Tutor documentation
```

Non-negotiable M1 contract remains:
- Decision Cards are `DERIVED / NOT CANON`.
- Tutor sessions are `LOCAL / NONCANONICAL`.
- Tutor responses do not themselves accept StoryIdentity, rewrite canon, update a blueprint, or apply Structure repair.
- Canonical changes continue through existing explicit author-authority paths.

## SHIPPED — Guided Author Decision Loop
**State:** `SHIPPED`

The post-M1 evidence sequence is now integrated and qualified. It began with the Beginner Decision Golden Path, which exposed the missing post-choice authority route, then closed that gap without creating a second acceptance system.

```text
raw premise
→ Story Discovery
→ explicit StoryIdentity acceptance
→ blueprint / Structure
→ Tutor Decision Card
→ explanation + advisory choice
→ derived Decision Handoff
→ Tutor-generated noncanonical Structure proposal
→ explicit proposal inspection / selection
→ revision plan + validation
→ derived Narrative Change Preview
→ explicit Structure revision apply --confirm
→ deterministic / bounded Decision Reassessment
→ dashboard Author Attention
→ Guided Author Workspace V1
```

Delivered capabilities include:
- **Decision-to-Authority Handoff** — routes supported resolved Tutor choices to an existing authority workflow without executing it.
- **Tutor → Structure Proposal Bridge** — creates one schema-valid, unselected, noncanonical concrete proposal while deterministic code owns currentness, IDs, paths, allowed fields, and persistence.
- **Proposal review / selection** — records explicit proposal choice without changing the blueprint.
- **Revision correctness hardening** — proposal-backed planning fails closed on unselected/empty proposals and invalid blueprint replacement cannot fall back to destructive direct YAML write.
- **Narrative Change Preview** — read-only projection over an existing revision plan and existing dependency evidence; no second impact engine.
- **Decision Reassessment** — exact native Structure diagnostic rules can be re-run; Tutor/craft changes return `not_assessable` rather than an invented quality verdict.
- **Unified Project Orientation** — the existing dashboard gains deterministic Author Attention over Tutor sessions, proposals, and revision plans.
- **Full Beginner Decision Loop** — hermetic proof that StoryIdentity remains byte-identical and the blueprint changes only at explicit confirmed Structure application.
- **Guided Author Workspace V1** — local `127.0.0.1`, GET-only browser presentation over dashboard/attention state with no mutation endpoints.

The beginner-facing walkthrough is [guides/guided-author-decision-loop.md](guides/guided-author-decision-loop.md).

### Post-milestone selection rule

Completing this sequence does **not** authorize another package automatically. Run/use the integrated loop and select the next bounded change from concrete friction. If the next problem is discoverability, solve discoverability; if relevance is weak, consider intent/decision-source coverage; if craft guidance is thin, admit a demand-driven Story Design Pack. Do not invent a new semantic layer because the roadmap needs another item.

## SHIPPED — Beginner Story Development Continuation
**State:** `SHIPPED` on development `main`; not a separate package-release claim.

The Beginner product path now continues beyond the original guided-decision milestone:

```text
premise / narrative architecture
→ explicit accepted foundation
→ whole-story outline
→ Chapter 1 plan
→ scene plan
→ draft handoff
→ post-draft review
→ noncanonical revision handoff or explicit existing-owner acceptance
→ accepted chapter outcome
→ contextual Chapter N+1 plan
→ whole-book progress / reconciliation orientation
→ existing Book and publication handoffs
```

PR #244 connected accepted whole-story Structure to first-draft planning. PR #246
reconstructed the generalized post-draft / Chapter N → N+1 capability on
contemporary `main`, preserving the richer Beginner Workspace contracts rather
than merging the stale historical branch.

Authority remains unchanged: review and planning are derived; the Beginner layer
does not directly create `final.md` or mutate `bible.json`; acceptance delegates
to the existing owning workflow and replay is reconciled rather than re-executed.
The whole-book Beginner surface added later is also read-only: it reuses the
existing status, Book reconciliation, and publishing owners rather than creating
a parallel Beginner Book authority.

The repository is therefore in a **product-integration and maintainability
consolidation** phase more than a missing-foundation phase. Prefer connecting,
simplifying, exposing, and qualifying existing capability before admitting new
conceptual architecture.

The simulation-first evidence responsibility in issue #249 is now **complete**.
Its first run found one post-Structure projection seam; PR #280 corrected that
bounded workflow defect, and the repeated journey reached contextual Chapter 2
planning with no further simulated material friction. That result does not
promote another roadmap candidate automatically.

The current product responsibility is therefore **NO_CHANGE until warranted**.
New claim-appropriate workflow evidence or deliberate product-lane selection
may select a provisional, reversible intervention when it identifies concrete
friction or a concrete goal. Human use remains stronger evidence and is
required before making real-author usability, comprehension, relevance,
confidence, preference, or subjective-quality claims.

## CANDIDATE — Unified Decision Inbox / Broader Attention Sources
**State:** `CANDIDATE`

Author Attention currently composes a bounded set of decision artifacts. A broader inbox may be useful if real use shows important decisions from other existing systems are being missed.

Potential sources include:

```text
Story Discovery
Structure diagnostics
Story Design Packs / Tutor
Series continuity
Impact / reconciliation
Planning
Simulation / portfolio
→ Decision Cards / attention projection
```

The underlying systems keep their semantics and authority. The inbox should answer **“what important decision needs my attention now?”** with stable ordering where possible, clear blocker/advisory distinctions, visible evidence/currentness, and no opaque creative-quality score.

Do not create a parallel project-state database; extend the existing projection only when omitted sources produce concrete product friction.

## CANDIDATE — Current Author Intent
**State:** `CANDIDATE`; promote only if real Tutor/orientation use reveals relevance friction.

Add a small local/noncanonical statement of what the author is trying to decide now, e.g. “Should the revelation happen in Book 2 or Book 3?”

```text
Current Author Intent
+ accepted narrative state
+ diagnostics / craft knowledge
→ more relevant Decision Card / attention item
```

Guardrails: local/noncanonical by default; never silently promoted into accepted Direction; prefer plain-language author input; do not build a universal intent ontology without recurring evidence.

## CANDIDATE — Narrative Architecture Creative Reasoning UI
**State:** `CANDIDATE`; owner-endorsed *strategic orientation*, not a newly selected `NOW` implementation program. **Source:** [November 2 Narrative Architecture creative-reasoning follow-on](research/auteur-ui-strategic-evolution-2026-10-24.md#11-follow-on-strategic-evolution--narrative-architecture-as-a-creative-reasoning-ui-2026-11-02).

Adapt the three knowledge-graph objectives without creating a second canonical story graph:

1. **Represent the architecture** — substantially established through noncanonical Studio Canvas, ArchitectureCandidate v2, focused graph projections, Mentor and Story Realization; a unified authoritative graph is **not** claimed.
2. **Increase useful expressiveness** — investigate causal versus interpretive links, author versus agent attribution, renewable story mechanisms, reader-experience implications and plural engine organization. Introduce new schema only for demonstrated irreducible reasoning needs.
3. **Make the host coding agent reason effectively through the architecture** — highest strategic opportunity. Reuse the already-selected **Connected Creative Thread** to explore, synthesize, evaluate, compare, develop and reconcile working narrative possibilities through existing author authority.

**Conditional implementation plan:** [Narrative Architecture Creative Reasoning UI plan](superpowers/plans/2026-11-02-narrative-architecture-creative-reasoning.md). The plan selects a reproducible R0 investigation first; R1–R3 remain evidence-gated and are not an automatic build queue.

**Preferred small first step:** recover one exact source-bound author-intent journey through Architecture, contextual Mentor, selected Realization, working scene and re-entry. Determine the first material reasoning/continuity failure; perform only a warranted local, reversible repair. Later options include conditional consequence comparisons, richer spatial reasoning, complete alternative-architecture preservation, or quieter re-entry **if concrete author tasks demand them**.

**Hard boundaries:** no silent StoryIdentity/Structure/Realization/Expression acceptance; no new global story-state owner, agent runtime or provider dependence; no inference of fictional causality from artifact dependency graphs; no objective creative-quality scores; no new F3/X4 frontier selection by roadmap inclusion. [STATUS](../STATUS.md) continues to govern the unresolved F2/X3 and S2 host-execution evidence. Schema tests and synthetic proposals cannot establish human literary quality or a qualified live agent journey.

## CANDIDATE — Generative Long-Form and Series-Scale Narrative Architecture (2026-11-07)
**State:** OWNER-ENDORSED STRATEGIC PRIORITY / CANDIDATE INQUIRY; **not** a selected NOW implementation program.  
**Design source:** [Generative Long-Form Narrative Architecture — Ontology and Development Direction](research/2026-11-07-generative-long-form-narrative-architecture-strategy.md).

**Differentiating product question:** can the active coding agent invent, coordinate, critically examine and revise a compelling Narrative Architecture for very long stories and multi-Book Series—not merely generate good scenes/prose or recall distant continuity facts?

Five interconnected ontology-and-reasoning inquiry families: **composition** of multiple narrative engines; **transformation** of the Series while preserving a recognizable creative identity; **coordination across horizons** of Book functions, arcs and long-delayed promises; **generativity and renewal** rather than episode-padding; and **reflective creative regulation** of strategies, inferences and scope of revision. Reuse base ontology, Premise Fitness, Structure Engine, SeriesIdentity, Studio Architecture, theme/character/emotion contracts and long-horizon history/Map/Focus evidence before considering new types.

**Owner-endorsed development priority:** (1) qualify the existing conceptual foundation and any specific gaps; (2) improve the coding agent's effective creative reasoning through warranted concepts and methods; (3) develop Studio for intelligible, holistic, long-horizon architectural inspection/revision; (4) use Realization and Expression as tests and feedback for whether the design generates compelling stories. These priorities are complementary, not an automatic four-phase implementation queue or a block on useful downstream work.

**Planning choice that remains open:** extensive upfront Book-by-Book detail versus progressive/adaptive design. The advisory default is **deep whole-Series architectural foresight with progressively committed detail**, without conflating remote-Book elaboration with accepted authority. The author may choose either mode or a combination; none is inferred merely from Series length. Macro arcs are optional Series/Structure organizations, not new canonical scopes.

**First candidate responsibility:** a bounded Generative Long-Form Narrative Architecture **semantic-and-reasoning coverage assessment**; distinguish formal ontology gaps, craft knowledge, agent method problems, context delivery, and UX before changing contracts. No automatic large-series experiment, graph database, base-ontology extension, schema migration or prompt change follows.

**Existing boundaries remain:** the selected F2/X3 operational frontier is not closed by this strategy; the long-horizon continuity campaign remains in prospective native evidence incubation with its separate reopening gate. User endorsement of this strategic direction does not retroactively authorize that campaign's deferred extraction, generic ontology, scale or Guided Review V2 work.

## SHIPPED — Bounded Episode 1 Direction
**State:** `SHIPPED` in the roadmap sense (implemented/merged); qualification and human-validation follow-ups remain open under issue #218 and `STATUS.md`.

Historical PR #167 remains closed/superseded and was not transplanted. Its ratified bounded contract was reconstructed on contemporary `main` through PRs #291 → #292 → #293.

```text
bounded Episode 1 Direction implemented on contemporary Series architecture
→ repair unrelated L3 regression blocker
→ green full requalification on the required platform / verification stack
→ bounded human validation of workflow semantics
→ real serial use
→ observe whether Episode 2+ is actually needed
```

Non-negotiable boundary:
- Episode 1 is not a sixth canonical scope.
- Canonical scope remains Universe → Series → Book → Chapter → Scene.
- Episode 1 Direction remains a Series-scope, Identity-layer entry-unit Direction artifact for explicitly episodic Series.
- No general Episode 2+, season roadmap, Episode realization, or generalized Book/Episode abstraction follows automatically.

## CANDIDATE — Story Design Pack Growth
**State:** `CANDIDATE`, evidence-driven admission.

Story Design Packs are a preferred home for reusable craft knowledge that does not belong in story-instance canon or core ontology. Potential packs: Character Arc, Relationship Arc, Mystery Construction, Romance, Thriller Escalation, Tragedy, Setup & Payoff, Theme, Pacing, Serial Progression.

**Admission rule:** add a pack when repeated real Decision Cards lack the craft knowledge needed to help the author—not merely because a concept can be represented. Prefer one small pack with observed demand over a broad speculative taxonomy.

## CANDIDATE — Existing-Manuscript Reverse Engineering
**State:** `CANDIDATE`; strategically important now that the guided decision loop is coherent.

Potential second entry path:

```text
existing manuscript
→ derived/candidate analysis
→ Candidate StoryIdentity + Candidate Structure + observed Realization/state
→ author correction/review
→ explicit acceptance
→ normal Auteur project
```

Core rule: **extraction ≠ canon**. Inferred information remains derived/candidate until explicitly accepted through the owning authority workflow.

## CANDIDATE — Book-Level Reasoning and Editing
**State:** `CANDIDATE`

Book reconciliation exists, but richer Book-scale reasoning/editing remains plausible. Prefer bounded Book-level decisions over automatic manuscript rewrites. Useful questions include duplicate chapter function, stalled character trajectory, mistimed setup/payoff, thematic drift, and consequences of late revision. Reuse existing reasoning/Decision Card contracts where possible instead of creating a parallel advisory system.

## Candidate Evolution Sequence — Not an Approved Queue
The previously hypothesized guided-decision sequence through Workspace V1 is now complete. The next shape is intentionally branching rather than linear:

```text
SHIPPED GUIDED DECISION LOOP
        ↓
observe or simulate concrete workflow friction
        ├─ discoverability / orientation UX
        ├─ broader decision-source coverage
        ├─ Current Author Intent
        ├─ demand-driven Story Design Packs
        ├─ Existing-Manuscript Reverse Engineering
        ├─ Book-Level Reasoning / Editing
        ├─ Narrative Architecture creative reasoning (evidence-gated)
        └─ bounded Episode 1 reconstruction when deliberately selected
```

Interpretation rules:
- evidence may reorder, combine, defer, or reject candidates;
- no branch becomes `NOW` merely because it appears here;
- engineering hardening runs independently when risk justifies it;
- broader long-horizon expansion remains subject to its separate campaign evidence gate regardless of this map.

## EVIDENCE-GATED — Long-Horizon Expansion
**State:** `EVIDENCE-GATED`

The long-horizon campaign is in prospective native evidence incubation. Do not manufacture another experiment or start these merely because they are plausible:
- universal causal graph;
- automatic narrative relationship extraction;
- generalized relationship/trajectory ontology;
- Guided Series Continuity Review V2;
- 50/100+ entry scale architecture;
- universal setup/payoff ontology;
- generalized epistemic-state system;
- generic graph database.

Re-enter only when the campaign's documented natural evidence trigger is met, then select the smallest capability addressing the observed failure.

## DEFERRED — Adaptive Learning / Writer Skill Model
**State:** `DEFERRED`

Tutor depth can teach, explain, challenge, or quiz without persistent writer-skill state. Do not infer proficiency, learning progression, or adaptive curriculum until the basic Tutor proves repeated educational value and a specific need requires persistence. Educational scaffolding and story authority remain separate.

## SHIPPED — v0.38.0 UX Polish & Consistency
**State:** `SHIPPED` through PR #233; the Beginner Workspace was human-qualified before merge.

After completing the guided decision loop (Tutor M1 + evidence sequence + Workspace V1), this bounded product-polish package was completed. The architecture remains sound; the next package must be selected from observed author friction rather than extended automatically.

**Scope:** 7-week focused polish cycle targeting:
- CLI output consistency across all commands
- Dashboard clarity and prioritization
- Guided Author Workspace visual refinement
- Error message quality and corrective guidance
- Workflow coherence and session continuity
- Beginner onboarding and in-context help

**Constraint:** No new canonical authority, no new semantic layers, no LLM routing. Improvements must be selected from observed friction, not speculative enhancements.

**Success metrics:**
- Time to complete first decision loop reduced by 30%
- Support questions/errors reduced by 50%
- User confidence rating > 4/5 after first loop
- Zero "What do I do now?" hesitation moments

See `docs/plans/ux-polish-plan-v0.38.md` for the completed implementation tasks, file changes, and validation criteria. PR #233 merged the human-qualified Beginner Workspace slice; Release Qualification remains separate.

## Engineering Hardening Lane
**State:** `CANDIDATE` maintenance lane; schedule independently when risk/cost justify it.

The full Windows Python 3.13 test leg is now integrated alongside Linux 3.11/3.12/3.13 validation and wheel smoke. Historical synthetic-review hardening issues #49–53 were reconciled and closed because their old scripts/authority path no longer own contemporary release qualification. #54 remains partially satisfied pending an actual cross-platform candidate run; #55 remains reproduction-gated on that Windows evidence.

Book/full-suite issue #247 is closed after contemporary L3 evidence showed no reproduced Book authority regression; the repository now carries a focused Book acceptance sentinel plus better L3 duration/JUnit observability. Legacy Realization issue #251 is also closed after obsolete xfails were replaced by current-schema coverage.

Further hardening should protect current product/release paths without reopening obsolete infrastructure programs.

## Product Evolution Loop
### Level 1 — Author Decision Loop
```text
story state → important decision → guidance → author choice
→ explicit safe story change → updated story state
```

### Level 2 — Product Improvement Loop
```text
run or simulate Author Decision Loop → observe concrete friction
→ select one bounded gap → implement → verify
```

### Level 3 — Repository Evolution Loop
```text
repeated product gaps
→ classify UX / workflow / craft knowledge / domain / infrastructure
→ smallest correct layer → bounded milestone → qualify
```

### Level 4 — Product Thesis Loop
Periodically ask: **“Is helping authors make better long-horizon creative decisions still the strongest organizing product thesis for Auteur?”** Outcomes may be reaffirm, revise, reinterpret, or retire. A thesis change must follow the governance path of durable product documents; it must not occur implicitly through a roadmap item.

## Candidate Selection Criteria
Prefer candidates that answer yes to most of these questions:
1. Does it solve friction supported by concrete workflow evidence at a claim-appropriate level?
2. Does it strengthen the author-decision loop?
3. Can existing architecture express it without a new foundation?
4. Is the authority boundary clear?
5. Can it be implemented and qualified as one bounded slice?
6. Does it reduce beginner cognitive load?
7. Does it improve long-horizon coherence or decision relevance?
8. Is its evidence stronger than competing candidates' evidence?

Do not convert this into a false-precision numerical ranking without a concrete future need.

## Document Responsibilities
```text
MISSION.md                     durable purpose / invariants
docs/PRD.md                    product contract
docs/narrative-architecture.md canonical semantic model
docs/architecture-roadmap.md   architecture integrity / extension history
docs/product-evolution-roadmap.md candidate future directions
docs/product/auteur-product-convergence-roadmap.md target-to-completion construction
STATUS.md                      current selected/pending work
issues + bounded plans         implementation contracts
qualification / releases       proof and release claims
```

Historical ADRs, research, experiments, handoffs, qualification records, and campaign documents remain evidence; do not rewrite them to make the current roadmap cleaner.

## Maintenance Rules
Update this roadmap when a repeated friction creates a new candidate, a candidate is selected/deferred/rejected/shipped, evidence changes an admission condition, or the product thesis changes materially. Do **not** update it for every commit or issue transition; those belong in `STATUS.md` and GitHub.

When a candidate becomes active work:
1. record real selection/authorization in the appropriate current-status/planning surface;
2. create bounded issues/specs with explicit scope and authority rules;
3. change roadmap state to `NOW` only when selection is real;
4. after merge/qualification, mark it `SHIPPED` or replace it with the next evidence-driven question.

This keeps Auteur's future visible without allowing future ideas to silently become production scope.

## CANDIDATE — Generative Long-Horizon Product Development (2026-12-22)

**Standing:** owner-endorsed documentation direction; proposed product futures, not selected implementation or qualified capabilities. Transferable methodology belongs in [Sensemaking](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/generative-long-horizon-development.md). Preserve the Mission, whole-story-first orientation, canonical semantic architecture and explicit author acceptance.

### Product futures and beneficiary accomplishments

| Future | Beneficiary accomplishment | Candidate mechanism | Principal risk |
|---|---|---|---|
| Narrative production environment | Complete and export a coherent Book and continue a Series | Reliable native Chapter progression and whole-work revision | Efficient production without artistic distinction |
| Generative creative environment | Discover and experience previously unimagined narrative possibilities | Reversible competing architectures and scene realizations in Studio | Endless exploration without convergence |
| Sustained artistic partnership | Transform earlier decisions with intelligible downstream consequences | Source-bound narrative understanding, criticism and author-selected revision | Overconfident interpretation or excessive formalization |
| Artistic intelligence development | Learn to diagnose and resolve artistic problems through developing one's own work | Compare actual alternative passages, explain their dramatic consequences and transfer the insight to later writing | Didactic friction or substituting agent taste for author judgment |

Investigate productive integration rather than presume all mechanisms must be built. Production provides material for discovery; discovery supplies alternatives for revision; accumulated revision experience can develop the author's craft. For example, an author who feels a reconciliation is unearned could inspect earlier relationship scenes, compare alternative dramatic preparations, realize selected changes in prose and examine the next Chapter. Preserve competing interpretations and explicit acceptance; no automatic canon mutation.

### Integrated developmental trajectory

- **Corrective:** reconcile the four T4 native-route blockers with merged [PR #869](https://github.com/ThorStarlord/auteur/pull/869); verify optional Scene Realization does not obstruct Chapter progression or produce contradictory guidance. Do not repeat completed construction merely because a roadmap is stale.
- **Realization:** exercise independent three-Chapter authorship, interruption/recovery and meaningful revision; progress toward a compact six-to-eight-Chapter Book and subsequent Book only as evidence warrants.
- **Generative:** investigate consequential artistic revision, comparative artistic construction and craft learning through the same evolving manuscript. Compare the experimental [Amber](https://github.com/ThorStarlord/auteur/tree/claude/auteur-trajectory-amber) continuity and [Cobalt](https://github.com/ThorStarlord/auteur/tree/claude/auteur-trajectory-cobalt) criticism trajectories before selecting mechanisms; neither is established main-branch capability or demonstrated superior creative value.

The developmental potential is cumulative: accepted narrative history enables consequence reasoning; criticism can turn that reasoning into alternative artistic aims; actual revised prose and subsequent Chapters reveal whether those aims were realized. This is a hypothesis, not evidence of realized artistic value. Prefer existing Studio, Project, acceptance and review owners before inventing new subsystems.

### Creative-value qualification and feedback

| Horizon | Observation | Adaptation |
|---|---|---|
| Technical | Served progression, persistence and unchanged canon before acceptance | Repair smallest owning boundary |
| Functional | Independent completion and resumption of a writing journey | Simplify or converge workflow |
| Experiential | Author interruptions, confusion, reconstruction effort and desire to continue | Revise interaction design |
| Artistic | Blind reading of actual competing passages and author judgment of dramatic credibility and emotional development | Revise or retire creative mechanisms |
| Comparative | Matched manuscript responsibilities with ordinary tools versus Auteur; record effort and resulting work | Select mechanisms only on discriminating evidence |
| Longitudinal | A fresh collaborator carries a chosen revision into subsequent Chapters or Books without silently changing canon | Revise continuity and developmental strategy |

First investigate a real author-controlled revision of a substantial manuscript, with an earlier decision, competing realizations, interruption, explicit acceptance and subsequent Chapter consequences. Preserve source versions, observations, unresolved uncertainty and decision rationale. If both approaches preserve continuity but neither improves the writing experience, reconsider the creative hypothesis rather than expand infrastructure. Human artistic judgment remains indispensable; synthetic fixtures and green tests cannot establish literary quality.

### Authority and currentness

This advisory candidate extends the opportunity landscape; it does not supersede the generated [Forward roadmap](forward/development-roadmap.md), authorize every future capability, or change product contracts. Reconcile active typed Forward records through the Steward lifecycle when the relevant evidence and selection warrant it; never hand-edit generated projections. The immediate documentation decision is to retain these possibilities for investigation. Actual human trials, comparative superiority and sustained creative benefit remain unqualified.

### Four-horizon developmental brief (2026-12-27, advisory)

**Observed footprint:** `src/auteur/beginner/` (~60,373 lines, led by `application.py` 5,688 and browser JS `studio.js` 4,491 / `app.js` 4,400 / `studio_atelier.js` 3,976) is >3× larger than top-level `src/auteur/*.py` (~19,982 lines). The five-layer semantic model and `MISSION.md` invariants remain sound; the current risk is *surface growth outpacing verified creative leverage*.

| Horizon | Focus | Exit / falsification gate |
|---|---|---|
| **1. Honesty & Contraction** | Fail-fast boundary validation (starting with `guidance_genre` in `create_workspace`), explicit *"host-agent reading required"* fallback instead of fabricated `inward cost` / `outward reckoning` templates, draft PR backlog triage (`#461–#703`), and concise top-of-`STATUS.md` handoff. | Fresh agent can create valid workspaces without hidden defaults/silent invalid writes and separate deterministic structure from creative interpretation. |
| **2. First Real Creative Proof** | Matched 2–3 Chapter trial comparing un-scaffolded control (×2 runs, to observe variance) vs. live host-agent Auteur flow (×2 runs), including a cold restart and one deliberate Ch. 1 causal inversion. | Blind reading confirms continuity and distinct causal alternatives without drowning the author in ceremony; otherwise simplify workflow before expanding. |
| **3. Earned Continuity & Revision** | Selectively adopt **Amber** (distant reversals) and/or **Cobalt** (pre-Keep feedback → revision) *only* for friction directly observed in Horizon 2; decompose `application.py` / `*.js` opportunistically along active edits. | Real 6–8 Chapter Book completed with mid-Book revision, cold restarts, and readable exported prose. |
| **4. Longitudinal Book & Series Partner** | Cross-Book consequence reasoning, competing architecture sandboxes, author-specific craft transfer, and unified UI consolidation (issue `#602`) once real usage clarifies what matters. | Fresh collaborator inherits accepted Book 1 and develops Book 2 without silently mutating canon. |

**Provisional guidance:** Pause speculative merges of `claude/auteur-trajectory-amber` and `claude/auteur-trajectory-cobalt` until Horizon 2 surfaces the concrete authoring failure each solves. Treat fallback honesty and `beginner/` simplicity as higher leverage than new subsystems.
