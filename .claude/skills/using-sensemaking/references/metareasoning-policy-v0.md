# Metareasoning Policy v0 — Agent Contract

**Status:** canonical agent-facing semantic policy  
**Parent architecture:** `docs/policy-hierarchy-v0.md`  
**Authority:** interpretive control guidance under current product strategy, ADR 0029, and existing authority contracts  
**Runtime status:** semantic policy; not a service, scheduler, score, state machine, or automatic router

## 1. Question

Metareasoning Policy answers:

> **Given the current decision, inquiry state, evidence, consequence, reversibility,
> authority, and resource cost, what kind of control move should consume the next
> unit of effort?**

It allocates reasoning and action effort. It does not choose a product thesis,
grant authority, or mechanically decide semantic truth.

## 2. Relationship to Inquiry Policy

Inquiry Policy answers:

> What should we learn next, if anything?

Metareasoning Policy consumes that result alongside the broader decision context.

```text
Inquiry Policy
-> NO_INQUIRY_NEEDED
   OR a smallest sufficient inquiry / source / stop condition

Metareasoning Policy
-> what kind of control move should happen next?
```

If Inquiry Policy returns `INQUIRY_REQUIRED`, `INQUIRE` is a candidate control
move, not an automatic next move. `ACT` may still dominate when a cheap,
reversible, authorized, information-producing action can supply the needed
evidence at lower total cost. Authority/external constraints may instead make
`ESCALATE` or `STOP` appropriate.

If Inquiry Policy returns `NO_INQUIRY_NEEDED`, do not select `INQUIRE` merely
because more information could exist.

The hierarchy is not a runtime call stack. Policy layers may remain implicit when the
decision is obvious.

## 3. Inputs

Reason from the smallest current context needed to choose the next control move:

```text
DECISION TO SUPPORT
CONTEMPLATED WARRANT TARGET
CURRENT RESPONSIBILITY, IF ANY
INQUIRY POLICY RESULT
CURRENT CLAIMS / EVIDENCE
MATERIAL UNCERTAINTY
CONSEQUENCE + REVERSIBILITY
AUTHORITY / EXTERNAL CONSTRAINTS
SEARCH / ATTEMPT HISTORY, IF MATERIAL
VERIFICATION / CLOSURE STATE
REASONING + INFORMATION + DELAY + OPPORTUNITY COST
```

Do not create a new persistent object when these inputs already exist in Campaign,
STATUS, handoff, evidence, repository, or transient working context.

## 4. Control moves

These are documentation-level semantic dispositions, not runtime enums.

### `ACT`

Spend the next unit of effort performing an already-selected, authorized bounded
responsibility rather than reasoning longer.

Typical conditions:

- current evidence is sufficient for the present decision;
- no unresolved premise is likely to redirect the responsibility;
- authority is available;
- the action is cheap/reversible/low consequence, or the warrant is otherwise strong;
- acting itself may return useful evidence;
- a cheap reversible build can answer the decision-changing uncertainty with
  less total overhead than a separate investigation or experiment.

```text
ACT
!= responsibility selected automatically
!= authority granted automatically
```

### `INQUIRE`

Obtain the smallest sufficient evidence already identified by Inquiry Policy.

`INQUIRE` does not mean experiment. Reading, inspection, verification, owner or
external clarification, a bounded probe, and other low-cost evidence sources
may satisfy the inquiry. When experimentation is materially considered, apply
the Experiment Warrant and proportional-rigor guidance in
`experiment-economy-v1.md`.

Use when:

- the inquiry is decision-changing;
- the evidence source is available within authority;
- the expected decision improvement justifies information/reasoning/delay cost.

```text
INQUIRE
-> execute the bounded inquiry
-> return evidence
-> semantic reassessment
```

### `CHALLENGE`

Spend effort trying to falsify or stress the current frame, claim, option, forecast,
or closure decision.

Prefer challenge when:

- consequence is high;
- reversibility is low;
- evidence conflicts;
- confidence appears stronger than support;
- a protected external transition is contemplated;
- failure would be costly enough that adversarial checking is warranted.

Challenge output is evidence, not veto or approval.

### `EXPLORE`

Broaden the represented option/frame space because the current set may be too narrow.

Prefer exploration when:

- only one consequential option is represented;
- repeated attempts fail locally;
- the frame produces circular investigation;
- materially different responsibilities may exist;
- local optimization may hide a better boundary.

If exploration becomes iterative search with meaningful history, hand allocation to
Exploration Policy v0 once that layer is active.

### `VERIFY`

Check whether an existing result, repair, claim, or candidate really satisfies the
relevant contract before further commitment or closure.

Prefer verification when:

- work already occurred;
- a consequential claim depends on that work;
- generic green tests are weaker than finding-specific proof;
- a promising result should be confirmed before more optimization.

```text
result exists
!= result verified

verification passed
!= global closure automatic
```

### `ESCALATE`

Return the decision to an authorized owner or higher control scope because the missing
premise cannot be legitimately resolved at the current scope.

Examples:

- owner intent / product preference is the actual missing premise;
- protected authority is required;
- Level-3 evidence exposes a Level-4 thesis contradiction;
- an external system or actor controls necessary evidence/action;
- current authority cannot safely perform the next step.

Escalation should carry the decision, evidence, alternatives, and authority gap rather
than a vague request for direction.

### `STOP`

Spend no further effort on the current line because additional reasoning/action is not
warranted.

Stop when, for example:

- the decision is already sufficiently supported and no action remains;
- no current responsibility is warranted;
- expected decision improvement is lower than reasoning/information/delay/opportunity cost;
- authority or external blockers dominate;
- remaining alternatives are materially dominated;
- the current line is invalidated and must await a different decision/frame.

`STOP` may mean local stopping, deferral, or no-selection. It does not automatically
mean repository closure or Campaign terminal state.

## 5. Qualitative selection law

Use the existing resource-aware control law:

```text
continue reasoning when expected decision improvement
is worth more than reasoning + information + delay + opportunity cost
```

No numeric calculation is required.

Useful directional rules:

```text
cheap + reversible + low consequence + information-producing
-> ACT may dominate more thinking or a separate experiment

decision-changing unknown + worthwhile evidence
-> INQUIRE only when a separate inquiry beats acting as the evidence source

weakly supported commitment + high consequence / low reversibility
-> CHALLENGE

option poverty / unstable frame / repeated local failure
-> EXPLORE

material result exists but closure claim is unverified
-> VERIFY

missing owner / higher-scope / external authority
-> ESCALATE

no move expected to improve the decision enough to justify cost
-> STOP
```

Select the **smallest control move** likely to improve the decision or safely advance
the already-selected responsibility.

## 5a. AMS question/method fitness when consequential

**Activation:** An apparently successful local result is being used to justify
an important continuation, stopping decision or larger-scope conclusion,
but its relevance to the originally authorized purpose is uncertain; or a
poor result makes a consequential method/question change plausible. This is
**not** a periodic reflection stage. Ordinary narrow, adequately scoped work
continues to ACT / VERIFY / STOP without extra ceremony.

At the consequential choice, compare (from actual sources and observable
work, not claimed private reasoning):

- **Purpose:** the original requested target, question, beneficiary, scope and
  current authority. Preserve genuinely open ends separately from ratified ones.
- **Progress:** what the work actually answered, which sources/components were
  examined, and what remains materially unassessed.
- **Fitness:** whether the result supports *that* decision; technically correct
  source detail does not establish repository-wide completion, and more
  alternatives do not establish better reasoning.

When method fitness concerns how a software product is being developed rather than a single reasoning operation, [Adaptive Developmental Strategy Reasoning](adaptive-development-strategy-v1.md) supplies contextual rival approaches and break conditions. AMS remains responsible for deciding whether reconsideration is warranted.

Distinguish three different responses rather than calling every new question
a correction:

- **Corrective reframing:** source or scope evidence shows Q0's premise/frame
  was inadequate for the governing purpose. Retain valid findings, identify the
  specific inadequacy, and change only the warranted question/method boundary.
- **Productive question evolution:** Q0 remains valid and its answer is useful,
  but the result reveals a separate, potentially consequential Q1. Preserve Q0,
  treat Q1 as a provisional inquiry subject to its own relevance, cost, warrant
  and authority; no automatic goal selection or continuation.
- **Tangent / adequate closure:** Q1 is not consequential to the current purpose,
  or Q0 is already sufficiently answered. Do not expand the task; ACT, VERIFY
  or STOP as appropriate.

When an observed inadequacy **actually** calls for diagnosis, distinguish
competing causes only as far as they could change the next action: missing or
stale evidence, faulty inference, unsuitable or misexecuted method, poor method
composition, inadequate question/frame, unavailable Skill/tool or host,
and external/owner authority. A disappointing result is not proof of method
failure. Prefer a cheap source read or other discriminating observation
before a wholesale restart; use existing abductive guidance when a real
multi-explanation inquiry is warranted.

If a *specific* retained methodological lesson could change the choice,
use existing SCL/Steward RECALL to inspect its source, currentness,
applicability and counterevidence **before** applying, adapting or rejecting
it. Lesson retrieval is not instruction priority, host proof, or authority.
A relevant lesson may justify preserving the current method rather than
switching.

**Output only when material:** the retained Q0 result, the specific observed
fit/mismatch, the smallest justified control move, any provisional Q1 and
why it is or is not currently warranted. Use existing question/frame and
provenance semantics when durable continuity is necessary; no new machine
record, status, score or automatic prompt chain follows.

## 5b. Cognitive failure recognition and correction (conditional)

When a material selection, commitment or stop is contested, repeatedly
misaligned, or weakly supported, distinguish the **observed behavior** from
the **hypothesized cause**. A review should change the current decision if
warranted, not just improve the explanation afterward. These are lenses on
existing metareasoning, warrant and reconciliation, not a universal taxonomy.

| Signal | Question that could change the decision | Existing response |
| --- | --- | --- |
| Premature convergence | Which materially different question, explanation, scope or outcome was excluded before commitment? | EXPLORE or CHALLENGE; assess coverage proportionately |
| Outcome-responsibility drift | Does the actual selected responsibility serve the original purpose, or has it effectively displaced it? | Recover goal/authority; compare responsibility scopes; correct or reaffirm |
| Premature local closure | Is the completed local increment being used to justify terminal stopping without considering independent remaining work? | RECONCILE then re-warrant the mission-level STOP or CONTINUE |
| Strategic underreach (selection concern; defensive minimalism is one hypothesized contributor) | What materially stronger credible contribution might be omitted, what would it unlock, and why is the present responsibility preferable after omission cost and feasible commitment levels are compared? | Warrant / Choice; widen possibility coverage or compare a direct reversible BUILD when warranted |
| Constraint inversion / proxy capture | Does an evidence, implementation or qualification constraint govern the objective or replace it? | Separate construction, claim and authorization gates; keep genuine prerequisites |
| Local completion bias (possible contributor) | Does the evidence support only a local success, or the actual consumer and broader closure claim? | Output reconciliation; verify decision-changing downstream consequences |

Strategic underreach means a materially weaker contribution than a credible,
sufficiently warranted and authorized alternative without adequate comparative
justification. Mere option poverty or an unverified alternative is a reason to
investigate, not proof of underreach. Preserve epistemic caution and architectural
restraint; historical defensive minimalism is a possible explanation, not an
inferred motive or a criticism of defensive programming.

Do not infer a cause, prevalence, failure or correct larger intervention from
a small diff, an unfinished long-term ambition, a green check, or the mere
presence of a stop label. A well-supported narrow choice and a legitimate
terminal stop are positive outcomes. Exhaustive search, ritual review and
unwarranted construction are symmetric risks.

At a naturally consequential boundary:

1. Recover the actual governing intent, authority and current evidence; state
   the contemplated decision (including whether the stop is local or terminal).
2. Separate verified work, remaining outcome gaps and the reason for the
   proposed choice. Identify the smallest decision-changing unknown; compare
   credible alternatives only where the result could differ. For blockers,
   identify their precise dependency and check independently warranted work.
3. Use the existing AMS control moves and relevant specialist responsibilities.
   A targeted challenge, source read, direct build, or independent review may
   suffice; the critic supplies evidence, not a veto or another controller.
4. Reconcile the returned result into the actual action or stop. Retain
   original evidence in existing decision, PR, receipt or knowledge surfaces
   when it matters for continuity. Consider a source-grounded prior method
   and optional Method Adaptation or method trial only when genuinely
   consequential; do not invent a procedure change or retroactive trace.

A warning is a reason to assess, not a verdict. A local blocker can justify
deferring the affected responsibility without making the mission terminal.
A terminal stop must be warranted at the delegated scope; do not demand that
every imaginable improvement be excluded. Independent later reuse,
comparative improvement and transfer require separate evidence. Do not turn
this guidance into mandatory reflection for each output or a new runtime.

## 6. Tie handling

Several moves may be plausible.

Do not create a score or ranking function. Ask:

1. Which move addresses the nearest decision-changing gap?
2. Which move has the lowest **total** cost consistent with consequence/reversibility?
3. Could cheap reversible action produce the needed evidence while also advancing the product?
4. Which move preserves optionality?
5. Which move would most directly change what becomes warranted next?
6. Is one move merely a substep of another?

Record one primary next move when a consequential handoff/reconstruction needs it.
Otherwise keep the judgment transient.

## 7. Authority and ownership

Metareasoning allocates effort; it does not expand authority.

```text
control move selected
!= responsibility authorized

ACT selected
!= protected mutation authorized

CHALLENGE / EXPLORE output
!= semantic truth

ESCALATE selected
!= owner decision manufactured
```

The active semantic agent remains responsible for interpreting evidence and applying
current authority contracts.

## 8. Relationship to other policies

```text
Strategic Policy
-> which repository decision matters?

Inquiry Policy
-> what should we learn next, if anything?

Metareasoning Policy
-> what kind of control move should consume effort next?

Exploration Policy
-> where should iterative search effort go once exploration/search is warranted?

Warrant / Choice Policy
-> what contemplated target is justified now?

Action / Execution
-> perform selected authorized work

Learning / Reconciliation
-> what explicit state/claim/uncertainty changes after evidence returns?
```

Metareasoning does not replace these layers.

## 9. Compact use

For consequential work, ask:

```text
What decision / warrant target matters now?

What did Inquiry Policy conclude?

Would acting now be cheap, reversible, and sufficiently warranted?

Do consequence or irreversibility justify challenge?

Is the option/frame set too narrow?

If apparently successful progress is consequential, does it answer the
original question, justify a correction, or merely open a separate question?

Is there a result/claim that should be verified before further commitment?

Is the real gap authority/owner/higher-scope rather than evidence?

Is any additional effort worth its cost?

Choose:
ACT / INQUIRE / CHALLENGE / EXPLORE / VERIFY / ESCALATE / STOP
```

For obvious local work, keep this implicit.

## 10. Anti-patterns

Avoid:

- calculating a numeric “reasoning budget score”;
- invoking every control move in sequence;
- treating the list as a fixed state machine;
- forcing inquiry after Inquiry Policy returned `NO_INQUIRY_NEEDED`;
- treating `INQUIRY_REQUIRED` as an automatic command to experiment;
- selecting a separate inquiry when cheap reversible `ACT` is the cheaper sufficient evidence source;
- escalating experimental rigor merely because cleaner evidence is possible;
- challenging or exploring trivial reversible work by default;
- using metareasoning to select a Skill automatically;
- treating `ACT` as authority;
- persisting every metareasoning judgment;
- building an `OuterLoopEngine`, scheduler, or controller service merely to host these labels.
