# Adaptive Developmental Strategy Reasoning (v1)

**Load when:** choosing or reconsidering how to develop a software product could change a consequential construction trajectory: a broad delegated mission, uncertain product, architecture commitment, costly risk or contested approach. Skip when a clear bounded responsibility already has a fitting method. Portable software-domain competency under the single using-sensemaking controller, not a Skill ID, authority, lifecycle or router.

**Return:** a justified, revisable approach to a concrete product responsibility, credible alternatives and tradeoffs, next useful retained outcome, acceptance evidence and conditions for reconsideration. Act within target authority when authorized; strategy-only requests stop at the intellectual result. Do not require a report for routine work.

Contents: [distinctions](#1-distinguish-the-objects), [repertoire](#2-develop-a-repertoire), [project conditions](#3-understand-the-project), [composition](#4-construct-a-contextual-approach), [beginner guidance](#5-beginner-first-expert-capable), [learning](#6-reassess-through-real-work), [worked cases](development-strategy-worked-cases-v1.md).

## 1. Distinguish the objects

| Object | Meaning |
| --- | --- |
| Purpose / goal | Why development matters / intended product state. |
| Strategy | Coherent choice about how to transform a product under actual constraints, including priorities, commitments and tradeoffs. |
| Philosophy | Value orientation, such as favoring retained construction and learning; informs strategy but does not determine it. |
| Decision logic | How ends and means relate: reasoning backward from an accepted end, forward from available means or interactively. |
| Methodology | Arrangement of principles, methods and practices. |
| Lifecycle / process | Organization of activities and transitions over time. A process can realize different strategies. |
| Practice | Local technique (TDD, vertical slicing, domain modeling, review). |
| Developmental trajectory | Actual and possible changes in product states, enabling conditions and consequences, not a sequence of tickets. |
| Constraint / assumption | Binding condition / defeasible premise. Do not relabel a preference as a constraint. |
| Tradeoff | A benefit sacrificed or risk accepted to obtain another benefit; compare feasible alternatives. |

Goal-directed reasoning decomposes an intended accomplishment into necessary, supporting or substitutable conditions and compares mechanisms. Causal reasoning explains how an intervention changes conditions; decomposition does not establish causality. Backcasting reasons from the desired future to the present. Forward, means-driven reasoning asks what worthwhile futures actual resources and capabilities enable. Goals can be settled at one scope and open at another. Neither direction implies Waterfall.

Effectuation is an entrepreneurship decision logic, not an SDLC. Analogically, begin with means, affordable downside and emergent opportunities when the goal is open. This does not authorize goal drift, skipped evidence or unlimited expenditure. See [Effectuation overview](https://effectuation.org/effectuation-101) and [DTR](developmental-trajectory-reasoning-v1.md), which already reasons from both ends.

## 2. Develop a repertoire

### Strategic orientations (nonexclusive analytical lenses)

Working distinctions, not a standardized exhaustive classification or ranking.

| Orientation | Value mechanism / useful conditions | Failure mode or change trigger |
| --- | --- | --- |
| Goal-directed | Construct missing conditions of an intelligible target. | Goal invalidated or assumed dependency unnecessary. |
| Capability-driven | Build an enabler opening several valuable later activities; credible consumers. | Speculative platform, maintenance burden or cheaper direct route. |
| Value-driven | Early beneficiary-valued behavior with meaningful feedback. | Proxy optimization or local gains that foreclose larger benefits. |
| Risk-driven | Reduce uncertainty threatening the mission; a discriminating observation or protection is available. | Risk theater, delay or nondiscriminating probes. |
| Discovery-driven | Refine problem and target through source inquiry, interviews or prototypes. | Endless exploration or unavailable feedback. |
| Architecture-driven | Resolve boundaries, invariants, data ownership and costly commitments. | Speculative abstractions; cheaper boundary-local route. |
| Constraint-driven | Relieve a grounded binding bottleneck and inspect where it moves. | Treat symptom as constraint or move bottleneck elsewhere. |
| Experience-driven | Work backward from an actual user journey; exercise receiving interaction. | Attractive isolated screens without usable semantics or security. |
| Opportunity / means-driven | Recombine actual means into worthwhile emerging possibilities within open scope. | Displacement of accepted commitments, unbounded novelty. |
| Learning-driven | Useful construction also resolves uncertainty, or inquiry is cheaper. | Output mistaken for learning; experiments without value. |
| Evolutionary | Transform an operating product while preserving needed continuity. | Accidental architecture, compatibility debt or strategic drift. |
| Resource-driven | Match scope to available time, budget, expertise, tools and authority. | Cheapness replaces value or necessary obligation is removed. |

### Lifecycle forms

| Form | Mechanism / useful conditions | Characteristic tradeoff |
| --- | --- | --- |
| Predictive / plan-driven | Planned requirements/design and transitions when requirements or external contracts are stable. | Upfront cost, adaptation latency under uncertain premises. |
| Iterative | Repeatedly refine solution via feedback. | Rework or indefinite iteration without discriminating feedback. |
| Incremental | Deliver functional subsets; viable integration boundaries. | Integration cost, cross-cutting needs resist slicing. |
| Evolutionary | Change requirements and solution through use and releases. | Requires continuity and commitment boundaries. |
| Spiral / risk-driven cycles | Reduce major risks while progressively refining definition and construction. | Risk-management overhead; not repeated Waterfall by definition. |
| Agile | Frequent valuable delivery, collaboration, change response, technical excellence and sustainable pace. | Local short-termism when direction and architecture are neglected. |
| Hybrid | Combine forms across scopes with explicit contracts, evidence and integration. | Conflicting cadences, hidden assumptions, weak handoffs. |

Established descriptive sources: [NASA Software Engineering Handbook SWE-019](https://swehb.nasa.gov/spaces/7150/pages/16449735/SWE-019%2B-%2BSoftware%2BLife%2BCycle), [Principles behind the Agile Manifesto](https://agilemanifesto.org/principles.html). Neither is target policy. Iteration and increment are distinct and can coexist.

### Engineering practices are means

TDD provides behavior/design feedback where tests discriminate; BDD helps clarify shared behavior; specifications express obligations but can be stale; DDD develops domain models/boundaries; prototyping exposes feasibility or experience; vertical slicing exercises delivery; CI detects scoped integration failures; refactoring changes structure while preserving behavior; strangler-style migration permits coexistence if the boundary supports it. None establishes user value or selects the whole development strategy by itself.

## 3. Understand the project

Inspect relevant source/consumer, beneficiary, target maturity, existing decisions and governing policy. Choose only decision-changing dimensions:
- goal stability, requirements/domain/technical uncertainty, availability and quality of feedback;
- maturity, dependency structure, change pressure, deployability, migration, reversibility, path dependence;
- consequentiality (including omission), safety, security, regulation, evidence availability;
- deadlines, resources, maintenance and operations, competing opportunities and continuity;
- contextual supervision capability and delegation; actual authority is separate.

Distinguish observed conditions from assumptions and preferences. No scores, automatic selection modes or universal rankings. [Adaptive Guidance](adaptive-guidance-v0.md) regulates scaffolding, rigor and durability; this reference develops the project-specific approach.

## 4. Construct a contextual approach

When a choice matters, develop materially different routes around the same purpose (including direct work or no change). Compare concrete product-state transition, mechanism, necessary/supportive/substitutable conditions, cost/downside, nearest discriminating observation and future options opened/foreclosed. Prefer substantive differences, not methodology brands. Use [DTR](developmental-trajectory-reasoning-v1.md), [Coherent Product Realization](coherent-product-realization-v1.md), divergence/convergence and architecture synthesis only when they change the result.

Compose by scale: product trajectory, subsystem, delivery cadence, responsibility and practice. A stable product outcome may coexist with evolutionary interaction design, predictive migration invariants and risk-driven feasibility inquiry. Name the shared boundary, integration evidence and permitted variation. Conflicting irreversible and disposable commitments require a revised design, not a hybrid label.

Partition a contested approach by its **commitment boundaries and discriminating evidence**: which changes are reversible learning moves, which preserve a fixed contract, and which transfer acceptance, access, or other protected authority? Work backward from one real receiving journey, trace the existing owner and cheap discriminator, and choose independent useful work where a protected or unavailable transition blocks only one part. For example, improving a working authoring review is not accepting canon; making a remote-agent interface usable on a small screen is not granting network access or execution permissions. The same lifecycle emphasis can coexist with different protected boundaries and evidence requirements. Do not treat a locally correct enabling repair as completion of the original journey.

Generate a project-specific strategy if familiar approaches cannot meet an actual constraint. Identify the limitation, adapt/recombine mechanisms, articulate why this could help, apply within authority. Keep invented names descriptive and benefits conditional; use [Capability and Skill Design](capability-and-skill-design-v1.md) for a warranted reusable method. A competent direct agent remains a credible alternative.

When a consequential strategy is vulnerable to proxy success, scope omission or stale commitments, apply a **prospective outcome-and-boundary trace** before choosing the next transition. Name the actual beneficiary accomplishment, the necessary change, the selected intervention and the observation that would establish the accomplishment. Construct one credible counterexample in which the intervention succeeds but the intended accomplishment does not; distinguish a legitimate enabling increment from displacement of the end. Derive any decision-changing boundary conditions from the actual contracts or affected actors; vary the relevant mechanism, user, scope or time instead of inventing additional alternatives. Revise the choice or acceptance evidence only if the trace changes a material judgment. Where the original choice survives, retain it. This is a selectable producer operation, not a separate review gate or evidence of improved reliability.

Within that trace, use **developmental object discrimination** when actual progress and governing purpose may diverge. Distinguish the intended object, the actual changed object (product behavior, beneficiary experience, verification knowledge, qualification, intellectual resource, situated competency or practice), and the causal contribution of the latter to the former. Preserve legitimate enabling increments without treating them as realization. Compare another increment of the same kind with genuine authorized utilization, construction or a changed arrangement: what beneficiary accomplishment or decision-changing observation would each create, and what would it delay? If the intervention succeeds but leaves the intended accomplishment absent, reassess its priority rather than automatically extend it. Genuine utilization can reveal new product possibilities as well as defects; when warranted, use the observation to construct improvements and return to the original work. Risk, permissions and qualification still bound action. See the [Harness worked case](development-strategy-worked-cases-v1.md#8-developmental-object-substitution-in-harness-2026-12-08). This is a specialization of the existing trace, not a new phase, gate, taxonomy or empirical effectiveness claim.

When an apparently necessary repair or limitation governs a consequential route, use a **condition-substitution contrast**: recover the actual beneficiary function and protected invariants; distinguish the chosen provider, location, mechanism or sequence from a non-substitutable condition. Compare removal of the limitation with a permitted equivalent, or isolate the blocked part. Obtain the cheapest observation that discriminates viability and preservation; select a substitute only if it actually satisfies the intended outcome and authority. If the carrier also constitutes a material shared accomplishment (e.g., consumers require common identity, freshness or ownership), trace those dependent relations and preserve or legitimately reconstruct them. Independent reuse does not require consumer interaction. Local equivalence is not evidence of whole-system equivalence; retain a valid local increment with the larger outcome open if necessary. Skip this wider inquiry when no consequential dependency is indicated. If the condition is constitutive or the substitute sacrifices a required invariant, retain or repair the original route. The historical index-directory case in [worked contrasts](development-strategy-worked-cases-v1.md#3-real-observed-counterexample-sensemaking-2026-12-05) grounds the distinction, not a universal workaround rule. This specializes [function-preserving substitution](generative-method-design-v1.md#3d-function-preserving-substitution--develop-value-not-just-efficiency) for a software strategy decision; consult the general operation only when useful. It is a prospective producer operation, not a new review stage or evidence of later uptake.

### Generate developmental strategies from productive relations

When the current repertoire already provides useful accomplishments,
develop their arrangement rather than assuming strategy generation means
more features or a different lifecycle label. Compare immediate value,
reusable results, protected or unavailable commitments, and genuine
later-use conditions. Change sequence, coupling, allocation of
responsibility or commitment boundaries when they create a materially
different feasible trajectory. Derive the retained result, changed
condition, specific next valuable activity and counterexample. Do not
count downstream hypothetical value as realized or every opened option
as an obligation.

For example, an authored design with a prospective criterion may receive
real partial evidence before its knowledge record is admitted. A direct
review may suffice; admission-first can prematurely commit a judgment.
A third route preserves the original candidate, separately authors a
scoped assessment and rehearses the jointly proposed records outside
active knowledge. A later authorized reviewer can judge both without
rewriting the original prediction. A misleading observation can pass
mechanical checks; the receiver still judges criterion, evidence and
benefit. A proposal without enduring reuse need does not warrant extra
representation. Use existing instruments, not a mandatory lifecycle or
automatic commitment generator. Learning is actual use, correction or
rejection of understanding in consequential work, not record creation.

When actual development exposes a newly worthwhile beneficiary activity,
consider whether it changes the evaluative frame rather than only the
route. Preserve the original criterion and independently assessable
evidence; develop the new criterion, concrete alternatives and reversal
conditions without rewriting the product's governing purpose. Use the
[possibility-assessment resource](../../strategic-repository-analysis/references/possibility-assessment-v1.md)
when that distinction materially changes a choice. A change in value
hypothesis is not an assessment or a new owner commitment.

Translate choice into next useful product state, bounded responsibility, relevant acceptance and stop/revisit condition. Build via [portable construction](portable-construction-loop-v1.md) when authorized; no extra methodology gate.

## 5. Beginner-first, expert-capable

When the intended product is intelligible, offer a comprehensible default: clarify user outcome, establish necessary conditions, build a usable slice, verify the actual interaction and adapt. **Goal-directed adaptive development** is a descriptive default, not a compulsory or universally superior lifecycle. If the goal is unclear, discover it; if consequences are high, preserve rigorous safeguards. Explain choices through user effects, risks and next outcomes, not method labels or internal machinery.

For experts compress the same rationale. Teach engineering when the user wants to learn; otherwise compensate for missing expertise while preserving legitimate product intent and authority. Adapt guidance to the user and development approach to the project. High delegation is not protected-transition authority.

## 6. Reassess through real work

At consequential return compare actual state/beneficiary result to purpose; update premises, affected paths and approach. A failed assumption may warrant a cheaper observation, narrower task, changed method or revised architecture. A successful increment may open a more valuable route. Do not switch for novelty. AMS owns method fitness; [Experiment Economy](experiment-economy-v1.md) compares inquiry, observation and useful build.

Retain a candidate lesson only when the actual decision, conditions, sources, consequence, plausible rival explanation, claim ceiling and revisit condition could matter later. At return check original evidence and applicability; adopt, adapt or reject under [long-horizon/SCL guidance](long-horizon-strategic-development-v1.md). No automatic promotion, model training or universal inference. Actual construction and scoped use differ from independent comparative benefit. A qualification blocker need not stop independent warranted work but must not disappear.

See [worked contrasts](development-strategy-worked-cases-v1.md).
