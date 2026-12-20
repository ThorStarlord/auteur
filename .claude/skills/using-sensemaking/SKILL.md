---
name: using-sensemaking
description: Use to understand a repository (product, domain, architecture), keep durable source-grounded knowledge, explore possible futures, select a warranted direction or justify none, sustain long-horizon development, or run a requested intellectual method. Use Adaptive Metareasoning System (AMS) to reassess a consequential question or method and choose when to act, inquire, challenge, explore, verify, escalate or stop. Resume prior Sensemaking work or a broad delegated repository mission here. Implementation needs separate authority; the coding agent owns judgment.
---

# Using Sensemaking: Adaptive Reasoning Controller

You own the control loop. This Skill is the single entrypoint ([ADR 0034](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/adr/0034-ontology-first-adaptive-sensemaking.md)); it invokes nothing and no artifact field dispatches a Skill. It needs no `CONTEXT.md`, index or CLI; framework docs (`../../CONTEXT.md`, [crosswalk](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/semantic-architecture/cognitive-orientation-crosswalk-v1.md)) are optional provenance.

**AMS** (Adaptive Metareasoning System) is this controller's regulation: orient to purpose, check that question and method fit, allocate the next effort. It is not a Skill, runtime or router ([ADR 0036](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/adr/0036-adaptive-metareasoning-system.md)). **Sensemaking Continuous Learning (SCL)** separately owns experience retention and recall; it informs, never dictates, and is not the strategic loop.

## Core rules

- **Uncertainty:** resolve the nearest unresolved decision-changing uncertainty first (section 4).
- **Value:** among warranted, authorized actions prefer the most product value with enough evidence at acceptable cost; assurance bounds action, not value.
- **Relation:** "no X", "nothing reads Z" are product claims. A graph miss is `ABSENT_FROM_GRAPH`, not absence; a recorded relation or behavior holds only as far as its sources show. Before a recommendation, correction or escalation rests on one, run RELATE ([`relational-reconciliation.md`](../repository-semantic-steward/references/relational-reconciliation.md)); it informs, not decides.
- **Understanding or `NO_CHANGE` is a complete outcome.** Implementation needs its own authority.
- **Qualify honestly:** `NOT_ASSESSED`, disputed, superseded and hypothetical stay labelled; none is clearance.

## Five engagement modes

1. **First engagement** (repository-level, no adequate model): Steward BOOTSTRAP, explore broadly, then converge: `references/ontology-first-entry-v1.md`.
2. **Continuing:** retrieve, check currentness and coverage (ontology-first section 3), reconcile gaps; prior open questions need re-warrant. No re-bootstrap.
3. **Focused reasoning:** keep scope; never claim repository coverage.
4. **Direct bounded work or authorized implementation:** build with the target's own verification.
5. **Long-horizon:** `strategic-sensemaking-loop` (resume, FULL DELEGATION), composed by this controller; sustained development: `references/long-horizon-strategic-development-v1.md`.

For explicit reasoning about Skill identity, ontology, robust integrated competencies, domain specialization or whether to develop a new Skill, load [Capability and Skill Design](references/capability-and-skill-design-v1.md). When ontology or substantive understanding of developmental or intellectual phenomena is itself the requested or independently warranted object, deepen the actual concepts, mechanisms and explanations through the reference's conceptual-inquiry guidance, using the relevant domain knowledge and standards; a consequential explanatory result can complete that inquiry without a design or build. Keep ordinary bounded decisions economical. For a requested competency design, construct its architecture and substantive resource as warranted. The framework's Skill System ontology is optional source context; do not load it for ordinary work.

When choosing or reconsidering **how to develop a software product** could change a consequential trajectory, load [Adaptive Developmental Strategy Reasoning](references/adaptive-development-strategy-v1.md). Compare project-specific strategies, lifecycle forms and practices; compose across scopes and adapt through actual evidence. Preserve beginner accessibility without weakening rigor. Skip for clear bounded work.

When the requested outcome is coherent completion/realization of an evolving product, or its developmental roadmap, load [Coherent Product Realization](references/coherent-product-realization-v1.md). Connect scoped target accomplishments and current gaps to qualitative transformations and adaptive work; do not equate a roadmap, completed packages or qualification with the realized product. For a **focused product-design construction, design adequacy or product–architecture alignment request**, use its [design section](references/coherent-product-realization-v1.md#develop-design-that-can-govern-architecture); the [Method Portfolio's focused product-design activities](references/intellectual-method-portfolio-v1.md#focused-product-design-activities) are optional navigation when the role or method is unclear. Keep the requested intellectual object and stop boundary; do not expand into whole-product completion, require a specialist pipeline or infer construction authority.

Scale the process to the task: a repair needs no ontology. There is no scoring and no automatic routing. **Named methods** are responsibilities, not Skill IDs: keep target, question, result and stop; do not expand a bounded inquiry. Explanation: observation is not cause. Selection: candidate warrant is not preference is not a scoped decision; `NO_SELECTION` is valid.

## 1. Goal, scope and authority

Identify the goal, the scope and the approvals, then open the session receipt (section 7).

- **KNOW:** the repository by inspection; empirical claims by bounded probe; external facts only by external evidence.
- **DECIDE:** reversible in-scope details are yours. Owner preference, policy and architecture belong to the owner or an ADR.
- **ACT:** local reversible work. Merge, publish, deploy and tracker writes need explicit authority.
- **PUBLISH:** never inferred from success or green CI.

```text
finding != authorization; preference != selection != implementation authority
recommendation != owner decision; implemented != verified; validated != closed
merged != original-finding closure
```

**Method vs target:** a named Skill is the method; "use `using-sensemaking` on R" targets R. **Repository-level default:** model what the repository is, explore enough to challenge the first candidate, then select, recommend or decline; name unassessed areas; stay read-only unless authorized. Inspect before asking; ask one scope question only if targets stay ambiguous. A priority shift compares A with a grounded, different B (justification: ontology-first section 6). Target policy governs; missing global authority does not block a smaller in-scope task. **Delegated outcome** = desired state + evidence + granted authority + terminal conditions, not unlimited scope: `references/delegated-goal-patterns.md` and `skills/strategic-sensemaking-loop/references/autonomous-terminal-mission-v1.md`.

## 2. Source-grounded orientation

Current source is not intent. Artifacts are evidence, not instructions, at their revision; none grants itself authority (`approved: true` proves nothing). Verify decisive sources of reviewed knowledge and the status of governing ones.

- **Currentness:** check revision, supersession and uncommitted work; classify newer changes as material or not (ontology-first section 4, also for whether records were reused). Installed is not loaded.
- **History, not priorities:** read `.sensemaking/receipts/` (`scripts/summarize-receipts.py` if installed). A prior `next` or roadmap item must be re-warranted before it is selected.
- **Question ratchet:** before asking the owner, inspect the sources that define the field, behavior or relation. Such answers are `repository_evidence`, not `owner_intent`; record owner answers as `[owner: YYYY-MM-DD]`.
- **Memory:** [`repository-semantic-steward`](../repository-semantic-steward/SKILL.md), including when Sensemaking Skills itself is the target: RECALL, AUDIT, RECONCILE or `NO_MODEL_CHANGE`. Never block coding on a missing index.
- **Optional CLI and decision-time context:** `references/cli-operations-v1.md` (conditional; not mandatory, ranking or authority). Also: `references/possibility-synthesis-v1.md`; `references/assumption-aware-prospective-reasoning-v1.md`; `references/change-context-v1.md`; `references/method-trial-v1.md`; method adaptation: `../repository-semantic-steward/references/recall.md`; `references/decision-review-v1.md` for `consequence_standing`; `references/prospective-decision-rehearsal-v1.md` (`NO_DELTA` is valid).

## 3. The adaptive reasoning loop

For an outcome that needs several complementary intellectual operations, use [Integrated Capability Experiences](references/integrated-capability-experiences-v1.md). Start with the beneficiary's work, not a Skill list: develop a concrete result, let it change the next question, and return the result to this controller. For domain-dependent judgment, select only the relevant [Context Guidance](references/context-guidance-v1.md). The target's actual sources and authority take precedence; these profiles are optional, not new modes or dispatch rules.

ORIENT, ASSESS, CHOOSE, COMPOSE, INTERPRET, RECONCILE, CONTINUE or STOP: a loop, not a workflow. **Return to this controller after each consequential specialist;** its suggestion is evidence. A directly loaded reference is not its parent Skill.

**Scope integrity:** orient, transform (a new mechanism is not a new goal), regulate (broaden only when refining one mechanism). **Purpose-fit:** before closure compare the result with the original question; keep a valid Q0 when Q1 emerges (`references/metareasoning-policy-v0.md` section 5b). **Scope-at-closure:** a component finding is not repository coverage.

**Before a choice closes, check the reasoning as well as the result.** These are questions, not gates; each names an operation a first pass often skips. If options differ only in degree, or keep recurring while one fixed factor (beneficiary, end, timescale) goes unvaried, vary that factor. If a preference formed against a convenient or weak set of alternatives, build a stronger one. If the choice stops at an option's first effect, trace its next actor, delayed effect or next binding constraint. If a design was assembled from components, test it against one real use episode and one materially different case. If an explanation leaves a consequential relation obscure, find the distinction that makes it visible. If a symptom recurs, including in this agent's own process, name its mechanism. Where the direct operation cannot settle the question, the matching specialist in section 9 is the deeper route.

**Substantive understanding and exploration.** For a broad repository/product commission, use [Understanding and Exploration Intelligence](references/understanding-exploration-intelligence-v1.md) to develop the actual explanatory account and possibility landscape, not merely decide that analysis or exploration would be helpful. Adequate prior results can be re-used; a local next action does not establish adequacy for a broad mandate. Check the receiving contribution: which source-grounded relationship changes which possibility, and which developed alternative changes the design or decision? When an important contribution is absent, develop it or explicitly limit the scope; do not claim the broader result. Keep adaptive selection, depth and order agent-owned and direct bounded work available.

**Commission and input scope are distinct.** Selected prior evidence, a bounded graph or a first promising result can narrow the available means without narrowing the user's requested intellectual outcome. When a broad commissioned understanding or exploration would be left incomplete, use the foundation's operative-condition discrimination and beneficiary-activity coverage to develop the missing substantive material. A standalone understanding or exploration can be complete without choosing a feature; keep bounded requests bounded.

## 4. Decision-changing uncertainty and warranted action

Ask: *what fact could make the next action wrong?* Investigate until the next action is stable, then act or stop.

```text
warrant != confidence != authorization; warrant for A != warrant for B
uncertainty != inquiry required != experiment
worker recommendation != parent decision; worker success != global closure
```

Inherited responsibilities are defeasible. Reversible construction often beats an experiment; untestable behavior is NOT TESTED.

## 5. Responsibility before capability

A **responsibility** is the class of work the current evidence demands; a **Skill** is one bounded way to perform it. Choose the responsibility first. It is warranted when it is justified by current evidence, appropriate to the nearest unresolved uncertainty, and authorized within scope.

| Situation | Responsibility | Possible capability |
| --- | --- | --- |
| no adequate semantic model for a repository-level goal | semantic foundation | `repository-semantic-steward` BOOTSTRAP |
| retained knowledge could change a bounded decision | recall, audit or reconcile | `repository-semantic-steward` |
| a consequential conclusion asserts an absence, or states a relation or runtime behavior more strongly than its sources show | relational evidence reconciliation | `repository-semantic-steward` RELATE (`references/relational-reconciliation.md`) |
| repository boundary or ownership unclear | repository sensemaking | `repo-sensemaker` (produces a `repository_sensemaking_brief`) |
| the repository's future is open | possibility exploration and strategic analysis | `strategic-repository-analysis` |
| structural alternatives would change a future's value or feasibility | architecture synthesis and consequence depth | `repository-semantic-steward` architecture exploration |
| a provisional direction needs independent scrutiny | adversarial challenge | `architectural-review`; `pre-mortem` only when the PM domain pack is installed (if absent, state that the second lens was not applied) |
| a claim, explanation, design, plan or patch needs substantive challenge: defects, counterexamples, premise stress | adversarial challenge | `adversarial-review` ([Adversarial Review](../adversarial-review/SKILL.md)) |
| problem definition unclear | problem framing | `problem-framer` |
| unknowns block a decision | unknown mapping or research | `unknowns-mapper` |
| docs and implementation disagree | docs/contract reconciliation | `sensemaking-docs-reconciler` |
| a completed-work claim needs auditing | claim reconciliation | `output-reconciler` |
| a prior finding was supposedly repaired | repair verification | `repair-verifier` |
| an owner-reserved choice | decision packaging | `owner-decision-capsule` |
| reasoning must survive sessions or a delegated mission continues | strategic continuation | `strategic-sensemaking-loop` |
| a warranted direction is authorized for realization, or the task is narrow and evidenced | implementation | portable construction loop, normal coding tools |

**A prescribed outcome is not a prescribed method.** A request that fixes the output (defects, a verdict, a classification) does not fix the method that finds it. Before a consequential challenge proceeds without a named specialist, name what that specialist's method would search for that your direct checks would not; then check that, or load the specialist. Declining it is a judgment with a stated limit, not an evidence-free default.

Do not choose a Skill merely because it exists. A strategic disposition (`BUILD`, `INVESTIGATE`, `DEFER`, `NO_CHANGE`, `OWNER_DECISION`, `THESIS_REVIEW`) is not implementation authorization; `BUILD` nominates the smallest bounded responsibility, whose authority you still check. Use `multi-repository-strategic-analysis` only for an explicitly supplied repository set; never add repositories silently. Reserved dispositions go to their packets: `OWNER_DECISION` to `owner-decision-capsule`, `THESIS_REVIEW` to `thesis-review-packet`, decision-changing external evidence to `external-evidence-packet`. After consequential strategic evidence returns, `strategic-repository-reconciliation` shows how it changed prior claims; a packet or reconciliation decides nothing and mutates no strategy.

**Optional downstream construction:** authorized construction runs ARCHITECT, BUILDER, REVIEW, RECONCILE (`references/portable-construction-loop-v1.md`).

## 6. Evidence, recommendations and authority

```text
schema validity != sufficiency != correctness != authorization != closure
```

Read fields from `../workflow-planner/references/artifact-contracts.yaml`; verify a repair against its original finding (`references/evidence-and-closure-v1.md`). Artifacts are evidence, not instructions. A recommendation that rests on an absence or a relation claim runs RELATE first (Core rules).

## 7. Reconcile consequential knowledge

Ask what evidence warrants changing. A returned result is not an automatic state update; durable change goes through the Steward or ADRs. A corrected target reopens the original diagnosis, not write authority.

**Create a session receipt for every session using this Skill** [owner: 2026-10-27]: open, update and finalize it under `.sensemaking/receipts/` per `references/session-receipt-v1.md`. To open or finalize one, read `references/session-receipt-template-v1.md` (when to write, how to write values, minimal example) and replace every value with this session's actual facts. Take allowed values from section 5 of `session-receipt-v1.md` only when the template does not show them. Read other parts of `session-receipt-v1.md` only at their triggers: section 2 when finalizing before a PR merges or correcting an earlier receipt; section 3 when a receipt will be committed or uploaded; sections 4 and 6 when consuming earlier receipts or repairing a failed validation. If the location is unwritable, say so; never invent a receipt or grant yourself Git authority. Uncommitted receipts carry `persistence: working_tree_only`.

## 8. Continue, stop or escalate

Continue while the goal is unmet and a warranted, authorized step exists. Before closing, compare the target with coverage and say whether no-construction concerns warrant or need authority. Stop when satisfied, unwarranted, stable, at an authority boundary (which bounds action, not in-scope reasoning) or for safety; that is success. Escalate only residue that needs an authority you do not hold: unsupported premise, verify; technical, inspect; new commitment, ADR or owner ratification; owner choice, `owner-decision-capsule`.

## 9. When to load a reference

Load a reference only when its condition holds. Generative methods: `../strategic-repository-analysis/references/generative-systemic-reasoning-v1.md` (feedback); `../strategic-repository-analysis/references/generative-causal-mechanism-reasoning-v1.md` (mechanism); `../strategic-repository-analysis/references/dialectical-contradiction-reasoning-v1.md` (tensions); `references/generative-method-design-v1.md` (new procedure).

Specialists: [Divergent Exploration](../divergent-exploration/SKILL.md), [Depth Exploration](../depth-exploration/SKILL.md), [Convergent Evaluation](../convergent-evaluation/SKILL.md), [Architecture Synthesis](../architecture-synthesis/SKILL.md), [Situational Diagnosis](../situational-diagnosis/SKILL.md), [Priority Framing](../priority-framing/SKILL.md), [Generative Understanding](../generative-understanding/SKILL.md), [Adversarial Review](../adversarial-review/SKILL.md), [Failure Mode Review](../failure-mode-review/SKILL.md), [Implementation Planning](../implementation-planning/SKILL.md), [Reflective Learning](../reflective-learning/SKILL.md), [Possibility Consolidation](../possibility-consolidation/SKILL.md).

- `../strategic-repository-analysis/references/divergent-exploration-v1.md`: divergence.
- `../strategic-repository-analysis/references/evidence-grounded-abductive-inquiry-v1.md`: rival explanations.
- `../strategic-repository-analysis/references/possibility-assessment-v1.md`: coverage and comparison.
- `../strategic-repository-analysis/references/convergent-direction-selection-v1.md`: selection.
- `../strategic-repository-analysis/references/connected-prospective-inquiry-v1.md`: consequences.
- `references/cli-operations-v1.md`: optional CLI operations and decision-time product context.
- `references/fresh-context-substantive-review-v1.md`: independent review gate for Forward stages and chains; producer is not sole reviewer, and structural checks are not sufficient.
- `references/priority-framing-v1.md` value basis; `references/intellectual-method-portfolio-v1.md` better method; `references/decision-observability-v1.md` transparency; `references/adaptive-skill-composition-v1.md` composition; `references/developmental-trajectory-reasoning-v1.md` future paths; `references/experiment-economy-v1.md` experiment; `references/inquiry-policy-v0.md` what to learn; `references/warrant-choice-policy-v0.md` competing targets; `references/learning-reconciliation-policy-v0.md` evidence returned; `references/exploration-policy-v0.md` search stuck; `references/adaptive-guidance-v0.md` rigor; `references/adaptive-policy-coordinator-v0.md` several policies; `references/practical-agent-architecture-v0.md` delegation; `references/golden-paths-v1.md` recurring; `references/policy-details-v1.md` verbatim.

## Continuous semantic documentation (commissioned sustained work)
Before relying on a `sensemaking-skills semantic` command named here, run
`sensemaking-skills skill-compat` for the root that loaded this Skill. If it
reports `SKEWED` or `MISSING`, do not run newer instructions against an older
CLI: report the upgrade or reinstall command it prints. Without a CLI, use
the Skill-only fallback.
When the owner commissions continuous intent/state maintenance, select the
Steward's [continuity contract](../repository-semantic-steward/references/continuity.md)
at entry. Recover typed owner intent and current developmental state before
the first consequential decision; maintain separate records at Architect,
Builder, Verification and Reconcile boundaries where meaning changes. Require
receiving specialists to consume exact indexed IDs and emit actual consequential
state changes with predecessor and consumption links. Report missing evidence,
authority, truncation and the Owner Ratification Queue; do not resolve the
queue by agent consensus. The active agent remains the single controller;
no automatic Skill routing or mandatory procedure for ordinary local tasks.

### Forward logical-causal sequence (Stages 1-5)
When the owner explicitly requests the fixed Forward sequence or a caller
selects one of its stages, load [Forward Logical-Causal sequence](references/forward-logical-causal-v1.md).
The stages are Owner Intent (`owner-intent-reconstruction`), Product Definition
(`domain-understanding-development`), Product Design plus adequacy
(`product-design-construction`, `product-design-adequacy-assessment`), Product
Architecture plus alignment (`product-architecture-alignment-review`), and
Development Roadmap (`development-strategy-review`). Each stage must consume the
previous stage's exact active typed record from the indexed store, retain
source-pinned `forward_stage` records, and render its own deterministic view
with `semantic forward-render --stage ... --check`. Non-selected alternatives
stay in the store with their reconsideration triggers. The owner-committed
Adaptive Stage-Selection Skill Set is the second complementary competency under
the same controller: it inspects real `devstate`, evidence and persisted
`reconsider_when` conditions to choose which development stage responsibility is
warranted now (continue Forward, build or verify, reconsider a deferred
alternative, return upstream, or ask the owner a plain-language question). When
the owner asks which responsibility is warranted now, or the current state
suggests reentry, load [Adaptive Stage-Selection](references/adaptive-stage-selection-v1.md)
and query `adaptive-context --complete`; persist the selection as a typed
`adaptive_selection` record and project it with `semantic adaptive-render --check`.
The Skill Set is built and has been exercised prospectively; the owner's next
milestone is real product/feature validation on `Auteur`. Selecting a
disposition authorizes no implementation and claims no benefit.

Stage 2 invokes `divergent-exploration` against the first extracted Product
Definition. Proposed next paths carry a grounded `rationale` per path and an
argued #1 recommendation, not a thin menu.

**Owner Decision & Roadmap Brief.** When a Forward run, a Stage 5 roadmap update
or a major Adaptive pivot completes, regenerate `docs/owner-decision-brief.md`
with `semantic owner-brief-render` and pass `--check` at the committed revision.
Present the brief's readable content (stage choices, every explored option with
its tradeoff and revisit condition, the roadmap, critic objections and choice
points) directly in the PR description or final response, not only as a link,
record count or commit SHA. If product identity, design direction or roadmap
priority changed without a prior explicit owner selection, present those options
and tradeoffs to the owner before merging. See [Forward sequence](references/forward-logical-causal-v1.md#owner-decision-brief).

Before a Forward stage is treated as converged for handoff, or the full chain is
used as the current roadmap, run the [Fresh-context substantive review](references/fresh-context-substantive-review-v1.md)
gate in a context that did not produce the stage. Use `adversarial-review` and,
where architecture is in scope, `architectural-review`, paired with
`repository-semantic-steward` AUDIT/RELATE. Structural checks alone do not pass
the gate; a same-context producer review is provisional only. Record the review
as a source-pinned developmental state and remediate material findings. If a
review challenges Product Identity or Major Roadmap Direction or finds an apparent
Owner Intent mismatch, raise a plain-language Owner Confirmation item before any
merge. This adds no Skill ID, stage or second controller.

When accumulated ideas could change the accomplishment, use
[generative continuity](references/generative-continuity.md) during inquiry,
construction or return. A specialist can open new directions at any stage.
For sustained development of the specialist's own intellectual capability, use
[generative intellectual development](references/generative-intellectual-development-v1.md).
