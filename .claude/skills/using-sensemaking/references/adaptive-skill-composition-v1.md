# Adaptive Skill Composition (v1)

**Purpose:** How the active agent applying `using-sensemaking` composes
specialized reasoning: who owns each activity, when it is warranted, how
results feed back, and what a specialist returns. This reference belongs to the
distributed `using-sensemaking` Skill. It is guidance for one semantic
controller, not a router, pipeline, planner or new artifact.

**Load when:** choosing, sequencing or interpreting method/specialist
composition, a specialist has just returned, or integrated cognitive
capability development is explicitly warranted.
**Skip when:** the next action is a single obvious step.

## 1. Activity owners

| Activity | Owner (procedure) | Durable product |
| --- | --- | --- |
| Semantic foundation, recall, audit, reconciliation | `repository-semantic-steward` (BOOTSTRAP, RECALL, AUDIT, RECONCILE) | `.sensemaking/knowledge/*.json`, query receipts |
| Relational verification of an absence, dependency, relation or runtime-behavior claim | `repository-semantic-steward` (RELATE) | `RELATIONAL_VERDICT` in the report or receipt finding; reconciled knowledge when warranted |
| Repository orientation when boundaries or ownership are unclear | `repo-sensemaker` | `repository_sensemaking_brief` |
| Divergent and convergent exploration within strategic repository analysis | `strategic-repository-analysis` (Strategic Exploration Funnel) | report; `poss:` records when retained |
| Architectural synthesis under the Steward contract | `repository-semantic-steward` (architecture exploration) | `architectural_synthesis`; `arch:` and consequence records when retained |
| Strategic construction-path synthesis and comparative selection | `strategic-repository-analysis` (construction-path synthesis) | `strategic_repository_analysis` |
| Adversarial challenge of a provisional direction | `architectural-review`; `pre-mortem` only when the PM domain pack is installed (if absent, state that the second lens was not applied) | review report |
| Reconsideration after strategic evidence | `strategic-repository-reconciliation`; Steward RECONCILE for knowledge | reconciliation; record history |
| Owner-reserved choice | `owner-decision-capsule` | decision capsule |
| Cross-session continuation of a reasoning mission | `strategic-sensemaking-loop` | session receipts |
| Authorized realization of a selected direction | portable construction loop (`portable-construction-loop-v1.md`) | code change, PR, implementation receipt |

The table names owners of specialist responsibilities, not an order or the
exclusive home of each intellectual method. Bounded methods explicitly
available as conditional references under the controller can serve an inquiry
without invoking the parent Skill. See section 4 for the invocation boundary.
Skills stay directly invokable by maintainers; ordinary users need only
`using-sensemaking`.

## 2. When each activity is warranted

| Activity | Warranted when |
| --- | --- |
| Semantic foundation | No adequate current model exists for the goal's scope (`ontology-first-entry-v1.md`) |
| Divergent exploration | Possibility coverage is inadequate, or the future is materially open |
| Convergent exploration | The landscape is sufficient and candidates need qualification |
| Architectural synthesis | Alternative structures would materially change a future's value or feasibility |
| Construction-path synthesis | A coherent trajectory toward a future capability needs developing |
| Convergent evaluation | Material alternatives are developed enough to compare |
| Consequence depth | A provisional preference may cause downstream effects that change the choice |
| Adversarial challenge | Important assumptions, commitments or consequences need scrutiny |
| Reconsideration | New evidence changes the premises behind an earlier preference |
| Relational verification | A recommendation or owner escalation rests on an absence, or on a relation the reviewed graph does not settle |

Skip an activity whose result could not change the decision. Skipping is a
judgment to state when it is consequential, not a failure.

For software development-strategy composition, see [Adaptive Developmental Strategy Reasoning](adaptive-development-strategy-v1.md): alternative developmental mechanisms, lifecycle and practice choices can change the receiving responsibility. Optional reference, not another specialist owner or stage.

## 3. Feedback moves

For practical receiving patterns, use [Integrated Capability Experiences](integrated-capability-experiences-v1.md). These examples make the transformation between results explicit: a new causal possibility can change the value criterion, a developed alternative can defeat an architectural assumption, and an observed outcome can change the next strategic question. The controller remains responsible for composing, interpreting and stopping; profiles are neither a pipeline nor an independent catalogue of authority.

The controller may move:

- from divergent exploration into ontology enrichment, when exploration
  exposes an unmodelled system or distinction;
- from convergence back to divergence, when an important possibility is missing;
- from consequence depth back to architectural synthesis, when a consequence
  defeats or reshapes the preferred option;
- from architectural synthesis into construction-path comparison;
- from evaluation into further evidence gathering;
- from a justified preference into durable knowledge retention;
- from a recommendation or escalation back into relational verification, when
  it rests on a graph miss, an unexercised declaration or an unrecorded
  relation. The verdict then returns to the controller before the choice is
  finalized.

Each move is a fresh controller choice, made because the returned evidence
warrants it.

```text
specialist result      != controller decision
preferred architecture != selected strategic direction
selected direction     != implementation authorization
suggested continuation != next responsibility
```

## 4. Choosing bounded method use or specialist invocation

Match the consumption boundary to the warranted responsibility and its result:

- **Bounded intellectual method:** when its source explicitly permits direct
  use under this controller, read that reference and answer the bounded
  question. A [divergent inquiry](../../strategic-repository-analysis/references/divergent-exploration-v1.md)
  can return a possibility landscape without conducting a full strategic
  repository analysis. [Possibility Assessment](../../strategic-repository-analysis/references/possibility-assessment-v1.md)
  can return a purpose-relative comparison without selecting or implementing a
  direction. [Connected Prospective Inquiry](../../strategic-repository-analysis/references/connected-prospective-inquiry-v1.md)
  can answer a bounded consequence question without claiming a Steward artifact.
  Keep the method's source, scope and evidence limits; return to the controller.
- **Specialist responsibility:** for substantial generative inquiry, invoke
  [Divergent Exploration](../../divergent-exploration/SKILL.md); its
  possibility landscape is not a mandatory contracted artifact or a full
  strategic analysis. For substantial conditional consequence inquiry use
  [Depth Exploration](../../depth-exploration/SKILL.md); for substantial
  comparative judgment use [Convergent Evaluation](../../convergent-evaluation/SKILL.md).
  For substantial integrated design use
  [Architecture Synthesis](../../architecture-synthesis/SKILL.md); for substantial
  explanatory understanding use [Situational Diagnosis](../../situational-diagnosis/SKILL.md);
  for substantial value framing use [Priority Framing](../../priority-framing/SKILL.md).
  For productive conceptual understanding use
  [Generative Understanding](../../generative-understanding/SKILL.md);
  for substantial critique use [Adversarial Review](../../adversarial-review/SKILL.md);
  for failure mechanisms and corrective interventions use
  [Failure Mode Review](../../failure-mode-review/SKILL.md);
  for coherent realization use [Implementation Planning](../../implementation-planning/SKILL.md);
  for consequential experience and transfer use
  [Reflective Learning](../../reflective-learning/SKILL.md);
  and for relationships among possibilities use
  [Possibility Consolidation](../../possibility-consolidation/SKILL.md).
  Each returns its own intellectual result, not a mandatory contracted
  artifact; lightweight methods and direct work remain sufficient when
  warranted. For other specialists, when the question requires a specialist's
  contracted procedure or durable product, invoke that Skill and honor its
  complete contract. If a bounded inquiry reveals this need, reconsider the
  responsibility and authority before crossing the boundary. Do not retrofit
  a specialist artifact name to an informal report.

Use the [Intellectual Method Portfolio](intellectual-method-portfolio-v1.md)
when explicit method discovery matters. Neither the portfolio nor this boundary
adds a required preflight, invokes a Skill or authorizes a state change.

For specialist invocation:

1. Identify the warranted specialist responsibility.
2. Resolve the actual installed or repository-local Skill instructions.
3. Invoke that Skill by name through the host's Skill mechanism (for example
   the Skill tool with `repository-semantic-steward`). This loads its
   `SKILL.md`, which carries its contract: how to validate, which CLI to pin,
   which template an artifact follows. Then read the references it points to.
4. Supply the available source context and relevant artifact references.
5. Receive and interpret its result.
6. Validate consequential artifacts when a validator applies. Give an output a
   specialist's artifact identity (for example `strategic_repository_analysis`)
   only when it follows that specialist's template and passes its validator;
   otherwise present it as a report.
7. Choose the next warranted reasoning activity.

When the host cannot invoke a Skill natively, read the specialist's `SKILL.md`
first and then its references, in the same session; this is an acceptable
fallback. When undertaking a specialist responsibility, reading only a deep
reference (such as `bootstrap.md`) skips the specialist's contract and is not
an acceptable substitute. That restriction does not prohibit the bounded
method use explicitly described above. Installed Skills are not a
host-independent executable call graph; do not claim one.

## 5. Return convention

A specialist returns control without deciding the next specialist. Its return,
expressed through its existing artifact and task report rather than a new
master artifact, states:

- the responsibility it completed (or why it stopped);
- the actual source revision and artifact references;
- consequential findings;
- remaining uncertainties and contradictions;
- a suggested continuation, as evidence for the controller;
- the limits of its claim and of the authority it used.

The controller reads the return, decides what changed, and reconciles before
continuing.

## 5a. Cognitive integration: preserve the decision-relevant effect

When composing consequential intellectual work, distinguish availability and
connectivity from actual influence. A result is integrated when its supported
contribution is interpreted against the governing question and changes a
material premise, possibility, comparison, method, action, or justified
reaffirmation. Calling several Skills or producing compatible artifacts does
not establish better judgment.

Consider the relevant kind of influence, not a required sequence:

- **Enabling:** understanding exposes constraints, affordances or an
  unrepresented distinction that makes exploration or evaluation useful.
- **Corrective:** challenge or verification defeats an assumption or
  unsupported conclusion; reopen the affected question rather than defend
  the old result.
- **Transformative:** a new route, affordable reversible probe or revised
  objective changes what deserves commitment.
- **Generative:** recombine grounded relationships, capabilities and future
  states to discover a genuinely different possibility. Check enabling
  conditions, contrary evidence and downstream costs; novelty is not value.

Carry forward the governing intent, actual decision/question, exact source
identity and authority, affected claims and their epistemic limits, relevant
alternatives, live assumptions, counterevidence, and reconsideration
conditions. Preserve only what the next decision or later consumer needs
through existing evidence, knowledge, decision and receipt surfaces. Do not
preserve private reasoning traces or build a second knowledge store.
When using several projections, pin their source revisions; a shared
snapshot is not proof of current applicability or semantic compatibility.

### Object-centered intellectual exchange

A result becomes material for another activity through its particular
meaning, not merely because an artifact or Skill is compatible. Where
a receiving difference matters, distinguish the source object, its
expression and standing, the receiving object's actual obligation,
the relation taken up, and the concrete change in what the receiver
can meaningfully understand, create, compare or do. Preserve the
relevant invariant and strongest direct alternative. Do not make this
a new return schema or mandatory trace.

An earlier design rejected for a missing function can become useful
material if judgment identifies that function independently of its
former realization. For example, a narrative can preserve a
recipient's private control of a recording but lose the reader's
access to its crucial words. Moving those words to an earlier
viewpoint can create a different possible whole, with a different
suspense/climax tradeoff. The prior verdict does not carry unchanged
to the new object. A simpler retained design can still be best.
This is a substantive exchange among understanding, imagination,
criticism, synthesis and judgment, not an instruction to invoke
each specialist.

A stable question anchor can similarly survive a change from asking
about duration to asking about coverage. Preserve the old evidence
and exact authored scope; reconstruct the current answer obligation
rather than treating the identifier or an authored resolution link
as semantic closure. If the earlier answer and current question
really match, direct reuse is adequate.

Distinguish a meaningful receiving transformation from established
development of the practice across contexts. One useful new object
does not prove that composition outperformed a direct agent, that
a recipient learned, or that a previously rejected course is now
authorized. Reconcile actual changes, preserve unresolved tensions,
and stop when the intended intellectual result is adequate.

### Competency constitution and repertoire

For a richer practice, ask what unifies the relevant operations
in the actual accomplishment. A delivery operation may make
resources available to a receiving practice without supplying the
domain judgment that makes use appropriate. A domain practice can
return meaningful distinctions and countercases that develop the
shared repertoire; source retention does not establish later
appropriation. Shared foundations can make independent approaches
economical without proving independent evidence. Preserve legitimate
substitutes and direct paths. Compare what a different condition
changes in the concrete activity before treating a composition as
a developed competency. No need to invoke all available methods.

When results seem incompatible, first distinguish factual contradictions
from different premises, objectives, time horizons, contemplated
commitments or tradeoffs. Resolve genuine contradictions using source
evidence. A valid risk finding and a valuable opportunity can both hold:
compare a reversible build, staged inquiry, another design, deferral or no
change before committing. No synthesis may silently waive an invariant,
qualification requirement or authority boundary.

When opposing valid methodological demands arise from the arrangement of
responsibilities, rather than from genuinely inconsistent evidence, use
[Dialectical and Contradiction Reasoning](../../strategic-repository-analysis/references/dialectical-contradiction-reasoning-v1.md)
if a different allocation or composition could preserve both purposes.
Do not synthesize incompatible factual claims or waive protected constraints.

For decisions that turn on both future possibilities and intellectual
approach, use [developmental trajectory reasoning](developmental-trajectory-reasoning-v1.md)
and the existing [method precedent and trial guidance](method-trial-v1.md)
when warranted. The CLI supports `workspace-query --operation product-outline`
or `--operation possibility-ecology` with `--method-question QUESTION`;
add `--include-method-trials` when earlier trial decisions and observations
could inform the present composition. Question-led discovery is lexical,
not applicability. A trial without a prior lesson link can be recovered;
a trial is not a promoted lesson. Inspect actual conditions and results.
Do not assume a prior method or composition applies just because it matches.

### Integrated generative reasoning — compose through a consequential change

Use this conditional procedure when the question depends on more than one
intellectual operation and the result of one could materially change the
question or work of another. Do not make the generative method family a
required sequence, another control surface, or a substitute for direct work.

Recover the live decision, its present option set, evidence limits and
the best adequate direct or focused approach. Then choose only the
exchanges that could change this decision:

- An interaction or feedback finding from systemic reasoning can expose
  an operative mechanism worth discriminating; a causal distinction can
  change which interaction is relevant or which intervention is possible.
- A mechanism-specific constraint can reveal a real tension; a
  dialectical transformation of its arrangement can change the option
  set, the relevant causal contrasts or the future system boundary.
- A newly warranted option or counterexample can require reconsideration
  of an earlier method's premises, not merely a new downstream step.
  Method design can factor, adapt, combine or omit procedures when the
  resulting intellectual operation has a distinct reusable purpose.

Use the relevant direct references from the public controller's generative
family. For a consequential exchange, preserve a short decision-facing
account in the existing report or artifact: incoming result and source
scope; affected question, premise, option or evidence obligation; what
changed or was reaffirmed; and the remaining limitation. If a later
operation defeats an earlier premise, re-enter only the affected question.
There is no required number of exchanges or mandatory written account
for routine work.

Keep the underlying evidence identities distinct. Shared related records,
direct links between methods and overlapping authored evidence-reference
strings can each identify useful context to inspect. None proves
independent observations, equivalent historical source bytes, common
causes or complementarity. Check actual conditions and original evidence
before treating overlap as common support or eliminating repeated work.
An authored evidence-reference match across two methods is a source
navigation cue, not evidence that they were used together. When exact
nominations are useful, the existing method-context consumer exposes
`composition_evidence.shared_records`, `direct_lesson_links` and
`authored_evidence_overlap` separately. The latter groups literal direct
lesson references with bounded membership and its own completeness;
inspect original conditions and sources before treating overlap as reuse.

Compare the decision or proposed action with the adequate direct
alternative and the smaller combination. Distinguish genuinely changed
questions/options/evidence obligations from unchanged judgments with
better explanation. Prefer the smallest useful composition, and return
to the ordinary controller when more exchanges would not change the
decision. A new intellectual procedure is not necessarily warranted
by one useful integrated application; retain only the decision-relevant
learning under the existing method-design and reconciliation boundaries.

### Let a new obligation change the discriminator

When the attractive resolution of a problem exposes a second independent
obligation, construct a concrete case that satisfies the original one
but leaves the other unsatisfied. Let that case change the question
rather than simply accumulate objections. An earlier output may remain
correct yet cease to answer the new question. Seek the different
observation or construction that would discriminate the new case; use
direct reasoning or the existing source operation when adequate.

For example, a one-way cart interval can address ordinary traffic while
failing urgent opposing movements; a tabletop model can reveal that
conflict without establishing actual terrain. Separately, a declaration
that admits an explicit timeout keyword can still ignore its value.
An exact call-shape comparison does not answer value forwarding, but a
direct source trace can answer the narrow question without expanding
the tool. [The Passing Place workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-02-generative-intellectual-composition-the-passing-place.md)
develops the creative and actual engineering contrasts. This is a
conditional application-developed move, not a required extra inquiry,
new procedure, proof of independent improvement, or reason to alter the
prior claim ceiling. Skip when the original obligation is sufficient.


### Make the stable obligation productive of adaptive variation

When a consequential accomplishment depends on several properties, do not balance
or independently validate them by default. A stable obligation can identify
what must stay invariant in one comparison and what must deliberately vary to
answer another. Let a substantive finding reveal the different question,
change the owning intervention or generate an alternative arrangement that
preserves both desirable properties. Retain the earlier supported result in its
scope; do not require every evidence lane, force consensus, or infer independence
from a shared object. Where the real constraint cannot be transformed, retain the
tradeoff. Compare the competent direct route and existing conditional methods.

For example, a fixed-target old/new runtime comparison can establish scoped
compatibility while leaving the transformed source evidence or actual import-time
load behavior unanswered. Source inspection may show that sharing a bound by
import preserves its number but removes the upper-bound hints from a
literal-only extractor. This new obligation changes the design question:
preserve local evidence-bearing literals, or, when shared policy truly warrants
it, design a source-identity-preserving static representation rather than
accept the loss of understanding. Where the source-evidence question is absent,
the direct comparison can suffice. This connects specialized understanding,
systematic accountability, adaptive judgment and purposeful constructive work
without imposing a universal dual comparison.

The [actual source-based synthesis and filled engineering workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/research/developmental-tensions-and-intellectual-instruments.md#6-develop-instruments-a-and-b-together-an-architecture-workpiece-that-generates-the-next-discriminator)
uses the historical fixed-target/current-source and import-acquisition
countercases and a current direct source derivation. It preserves the two
conditional existing lessons, not another general method or runtime. Its
exercise establishes the specific judgment and new design possibility, not
comparative cognitive effectiveness or independent appropriation.

When a broad committed review risks obscuring its own scope, the optional
`workspace-review-context --scope-only` presentation preserves the actual
producer's exact operands, known omission counts and unassessed categories
without requiring all detail in the receiving context. Use it to choose a
specific source inquiry or recover the full packet; it does not check
semantic coverage, select an obligation, or reduce acquisition work.
Explicit paths narrow the assessed object, not the meaning of completion.
The [constitutive design and filled workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/research/developmental-tensions-and-intellectual-instruments.md#9-constitutive-design-of-intellectual-practice)
show the alternative organizations and their actual limits. Direct source
reading remains valid, including when the CLI is unavailable.

## 5b. Develop the composition itself when actual experience warrants it

The active agent can adapt how it combines existing methods rather than
only improving their individual outputs. For example, insufficient option
coverage may warrant backcasting from a desired capability state before
divergence and comparison. A conflict between consequence depth and
architecture may warrant a reversible feasibility probe before selection.
These are possibilities, not prescriptions.

When the question is how to invent or substantially redesign the intellectual
procedure itself, use [Generative Method Design](generative-method-design-v1.md)
for procedural alternatives, result interfaces, accountability and appropriate
packaging. This is conditional guidance inside the same controller; it does
not automatically promote compositions to shared Skills.

If a consequential real episode exposes an integration barrier, identify
whether it concerns method quality, activation, context delivery, semantic
compatibility, interpretation, selection influence, cross-session retention,
or unnecessary cost. Compare alternative explanations and source evidence;
do not infer an intrinsic agent trait or diagnose failure from absent traces.
Use SCL and Method Adaptation for a conditional procedural change only when
the actual method before/after, scope, evidence, outcome and limitations
support it. Optional method trials can preserve an attributable predecision
commitment; later observation remains separate from effect or causality.

Use the least costly composition that preserves a strong warranted decision,
not the least ambitious product responsibility. Account for the value of
discovered options, avoided rework, information, omitted opportunities,
retained complexity and future context burden. Direct work, a brief source
check, a focused specialist, a parallel independent review, or a richer
composition can each be preferable. Return to direct action when further
cooperation would not materially change the decision. There is no mandatory
integration artifact, stage, score, controller or qualification gate.

## 5c. Integrated cognitive capability development

A capability is the intellectual activity the beneficiary can meaningfully
perform, not the package that delivers instructions or the list of methods
used. Treat the following as **conditional compositions for developing a
particular intellectual result**. They extend sections 5a–5b; they do not
select the next responsibility, rank methods, require an additional
artifact, or introduce five new specialist roles.

Use a profile when an explicit capability-development question or a real
beneficiary decision depends on a productive exchange between operations.
Start with the best adequate direct approach and the desired intellectual
result. Select only exchanges that could improve it; skip the entire
profile when direct work or an existing focused method suffices. Neither
a named composition nor a successful product change proves that the
capability is better than ordinary agent reasoning.

### Generative Understanding — explanations that reveal affordances

For practical generative operations and worked transformations, read
[Generative Understanding](generative-understanding-v1.md) when the
explanatory result itself needs development; the focused methods below
remain available independently.

**Question:** Which grounded explanation would make an important
possibility, limitation or discriminating inquiry intelligible that a
description alone does not? Start with a meaningful observation, outcome
or surprising relationship. Where explanations compete, use
[Abductive Inquiry](../../strategic-repository-analysis/references/evidence-grounded-abductive-inquiry-v1.md)
to separate them, and
[Causal and Mechanism Reasoning](../../strategic-repository-analysis/references/generative-causal-mechanism-reasoning-v1.md)
to distinguish conditions from operative mechanisms. A
[Systemic Reasoning](../../strategic-repository-analysis/references/generative-systemic-reasoning-v1.md)
or multiscale contrast can change the explanatory boundary.

**Transform the result:** use a supported mechanism or explicitly
conditional rival explanation to identify a manipulable relationship,
overlooked affordance, new inquiry or defeated possibility. Feed that
distinction into discovery or the actual action decision only if it
changes the options. Where causal uncertainty remains, retain the
corresponding alternative consequences rather than collapsing them.
Return the explanation, its source/evidence ceiling, the specific
possibility or question it changes and the missing discriminator if
material. A descriptive result or no new possibility is valid; never
invent a mechanism just to produce novelty.

### Strategic Imagination — credible valuable futures and trajectories

For concrete future construction and the development of ends, use
[Strategic Imagination](strategic-imagination-v1.md) when it can change
the beneficiary future or present choice, rather than merely extend a
roadmap.

**Question:** What worthwhile future could become conceivable or feasible
through a different understanding of value, capabilities and development?
Use [Creative Prospective Discovery](../../strategic-repository-analysis/references/creative-prospective-discovery-v1.md)
and its value/goal profile where the beneficiary end is open; use
[Priority Framing](priority-framing-v1.md) if that changes the basis of
comparison. With [Developmental Trajectory Reasoning](developmental-trajectory-reasoning-v1.md),
compare reachable conditions, shared enablers, independent paths,
recombination and commitments that change later possibilities.

**Transform the result:** let a new end change which present capabilities
matter, or let a grounded enabling condition revise the candidate future
and route. Preserve both the current end and the new candidate's identity;
do not smuggle new ends into accepted strategy. Use divergence, coverage,
depth or prospective decision rehearsal only where their contribution
could change the landscape or commitment. Return distinct beneficiary
futures, enabling mechanisms, counterconditions, remaining uncertainty
and the nearest useful decision, including deferral or rejection.
Imagination is not feasibility, prediction or implementation authority.

### Transformative Design — arrangements that change the conditions

**Question:** Can a different arrangement preserve important functions
while changing a relationship that limits a valuable outcome? Establish
the actual problem, present architecture, protected constraints and
affected consumers. Use the
[Dialectical Reasoning](../../strategic-repository-analysis/references/dialectical-contradiction-reasoning-v1.md)
constraint-transformation profile when the tension is real, and systemic
or causal reasoning when propagation or the mechanism matters.

A productive boundary transformation is to separate the conditions that
must remain common across alternatives from the conditions that should
vary with each alternative. In paired prospective construction, an exact
committed BASE and its reviewed intent remain common, but the candidate
source and proposed knowledge can vary together. Compare each concrete
configuration using its own evidence; don't force proposals to share a
knowledge representation or let one supply the other's missing evidence.
Use this move only when the separation changes the beneficiary's actual
construction or decision. See [paired developmental intervention contrast](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/semantic-architecture/persistent-knowledge-cli.md#paired-developmental-intervention-contrast)
for the repository implementation (ordinary direct comparison also works).

**Transform the result:** the identified binding relation must change
the proposed architecture, not merely add a critique. Compare retain,
repair, explicit tradeoff and structural transformation; trace what
remains necessary, what is removed or displaced, who bears residual
costs and how the altered arrangement would change beneficiary activity.
Use [Connected Prospective Inquiry](../../strategic-repository-analysis/references/connected-prospective-inquiry-v1.md)
for consequence/design depth when warranted, and preserve specialist
architecture contracts when that responsibility is undertaken. Return
the proposed configuration or justified unchanged arrangement, the
mechanism of change and its verifying observation. A local repair may
be the strongest choice. A changed guard or coherent proposal does not
prove improved outcomes, authorize implementation or resolve every tension.

### Reflective Judgment — develop criteria and preferences together

**Question:** Would a consequential judgment change if its criteria,
premises, evidential basis or method were reconsidered? Identify the
actual decision and reconstruct the historical frame if there is one.
Use [Priority Framing](priority-framing-v1.md), then
[Possibility Assessment](../../strategic-repository-analysis/references/possibility-assessment-v1.md)
for the relevant comparison when needed; use depth, counterevidence or
adversarial challenge to test the load-bearing criterion or premise.

For a consequential criterion, distinguish the beneficiary outcome from
an enabling condition or a convenient proxy. Construct the nearest real
case where the proxy improves without improving the outcome, and a case
where the outcome can be achieved by a simpler route. Recompare the
actual alternatives, including their marginal contribution and displaced
costs. A revised criterion may narrow when an arrangement is worthwhile
without reversing the chosen architecture. For example, faithful durable
memory can be valuable, but more retained representation does not establish
later decision leverage: compare the actual use opportunity and ordinary
source/report recall before adding another retention responsibility.

A judgment about a proposed repair can change when its original failure
world is not admissible under an existing contract. Reconstruct the
strongest valid neighboring case before retaining or withdrawing the
diagnosis. For a real invariant, distinguish whether the issue is
creation of an invalid object, misinterpretation of a valid object,
or a different scope at a later consumer. A source-inspected counterexample
can narrow the reason for intervention without establishing that any
user encountered it. Do not keep a disproven mechanism merely because
the original repair sounds attractive.

**Transform the result:** distinguish changed evidence under the same
frame from a warranted change of evaluative purpose or criterion.
Preserve the earlier dated judgment. If a newly discovered consequence
changes what matters, revise only the affected frame and recompare
material alternatives; a criterion must not be changed merely to
justify the desired winner. If the problem is the procedure rather
than a conclusion, reconsider the method through AMS and Method Design.
Return the changed or reaffirmed preference, why, remaining uncertainty,
and the scope of any selection under Warrant / Choice. Rank, preference,
selection, authority and construction remain distinct.

### Adaptive Intellectual Development — turn useful activity into better procedures

**Question:** What should be retained, adapted, composed or discontinued
so the next real intellectual responsibility can be performed more
effectively? Start from actual application, its source and result,
or an independently worthwhile prospective procedural opportunity.
Use [Generative Method Design](generative-method-design-v1.md), including
its methodological transfer and cognitive economy profiles, and existing
[Learning / Reconciliation](learning-reconciliation-policy-v0.md)
guidance; use Method Trial only where an attributable predecision
commitment would add value.

**Transform the result:** discriminate the technical/domain outcome
from the intellectual operation that produced or interpreted it.
Map the procedure to the next concrete question and receiving context:
which steps still serve the purpose, which must change, which result
will actually be consumed, and what would disconfirm the adaptation?
Retain only a conditional lesson or authorized shared revision when
warranted. Compare direct work, retaining existing methods, adaptation,
composition and simplification; do not automatically generalize from
success, perform a maintenance workflow without its contract or
manufacture a follow-on task. Return the decision-relevant procedural
delta, attributable source and applicability limits, with a real
receiving responsibility or a justified stop.

### Additional decision-changing exchanges — frontier refinements

These are ways to deepen the existing five capabilities, not another layer
of capability names or a mandatory pipeline.

| Exchange | Changed intellectual result | Skip or limit |
| --- | --- | --- |
| Conceptual engineering -> epistemic dependency -> Generative Understanding | A discriminating case revises a concept; only conclusions that depend on the conflated distinction are reconsidered. | Definitions already adequate; independent support preserved. |
| Exaptation -> option-creating construction -> Strategic Imagination | A realized mechanism suggests a different beneficiary end; its concrete enabling conditions alter the choice of present transition. | New use merely renames the old one; no independently warranted transition. |
| Multidimensional value -> constraint transformation -> Transformative Design / Reflective Judgment | An interaction among values changes an architecture or the basis of comparison rather than merely its score. | Settled constraint or simple tradeoff; no supported interaction. |
| Division of labor -> adversarial collaboration -> Reflective Judgment | Distinct inquiries reveal conflicting premises; a discriminator changes a conclusion or the uncertainty retained. | One actor adequate; shared evidence is not independence; unresolved disagreement valid. |
| Actual application -> method-gap diagnosis -> Adaptive Intellectual Development | A consequential limitation discriminates between method, delivery, evidence and framing changes; later application may warrant a scoped revision. | No distinct contribution or no warranted shared change. |

The referenced procedures are indexed in the [Intellectual Method
Portfolio](intellectual-method-portfolio-v1.md#frontier-refinements--conditional-procedural-additions).
Preserve the identity of original observations and the actual receiving
decision. Each exchange must change a real intellectual result to warrant
its use; hypothetical integration is not evidence of independent improvement.

### Interactions and capability-level accountability

A generative explanation can expose a constraint that changes a design;
a transformed design can open a new future; a new future can alter the
priority frame; a failed or successful decision can change the next
intellectual procedure. These are contingent exchanges, not a five-stage
cycle. The active controller owns all question, method, scope and
authority changes. Use only materially relevant exchanges.

When developing one of these capabilities, identify the actual
beneficiary and needed intellectual result, the prior adequate
procedure, the proposed contribution, an observable output or changed
decision and a contrary condition. An unchanged judgment with clearer
explanation is distinguishable from a new option or changed action.
Use the existing report, decision/receipt or learning surfaces if the
account merits retention; no required new records or fields.

Keep authored guidance, delivered/loaded source, actual application,
decision influence, domain result, independent comparative benefit
and longitudinal development separate. Qualify only the claim made.
A single integrated same-agent episode may justify useful construction
or refinement; it does not establish comparative or transferable
cognitive improvement.

## 6. Anti-patterns

- A fixed pipeline that runs every activity for every request.
- Numeric scores or a selector that picks the next Skill.
- A specialist that hands work directly to another specialist.
- Treating a strategic selection as a request to implement.
- Treating a graph miss, `NOT_ASSESSED` or an unexercised declaration as
  product absence, or escalating such a gap to the owner without relational
  verification.
- Recording a relation or runtime behavior stronger than its governing and
  implementing sources show, for example a constraint on an implementation that
  the governing source constrains only as a support claim.
- A second controller: continuation procedures resume and preserve reasoning;
  they do not redefine responsibility selection.

## 7. Optional decision observability

When the user requests maximum decision transparency, apply
`decision-observability-v1.md` at consequential selection and return boundaries.
Record the rationale before acting, separate actual host events from self-report,
and classify skips, failures and undocumented omissions accurately. This does
not change the activity owners, introduce a fixed sequence or require an audit
in ordinary use.
