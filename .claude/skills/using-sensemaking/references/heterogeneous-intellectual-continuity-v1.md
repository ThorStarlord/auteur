# Heterogeneous Intellectual Continuity (v1)

**Standing:** portable guidance for preserving relationships among different
kinds of intellectual material without collapsing their authority or meaning.
It extends the [Generative Intellectual Development](generative-intellectual-development-v1.md)
practice and the [generative continuity](generative-continuity.md) lifecycle.
It does not widen the current `development.origins` validator, add a new record
type or introduce a machine ontology. Use native records and existing
relationships where they mean what they say.

## Different objects, different authority

| Object | What it establishes | What it does not establish | Usual record |
| --- | --- | --- | --- |
| Owner intent | An owner commitment or unresolved preference, within its source scope | Truth of a causal explanation or delegated design choice | `owner_intent`; goal, constraint, non-goal or preference |
| Hypothesis | A conjecture whose explanatory or predictive adequacy is open | An observation, a decision or a tested effect | hypothesis record |
| Observation | A bounded source, event or measurement described under a contract | A general mechanism or universal effect | observation record |
| Explanatory understanding | A conceptual account of mechanisms, conditions and variation | Empirical verification or authority to intervene | developmental state or explanatory note |
| Possibility | A possible future or worthwhile direction | Selection, feasibility, priority or authority | ProductPossibility |
| Alternative | A possibility considered relative to a particular choice | Rejection or selection of either option | alternative or forward-stage alternative |
| Proposal | A formulated course of action or design | Commitment, implementation or acceptance | proposed developmental state or design proposal |
| Decision | A commitment within the applicable authority | Realization, observed benefit or continued validity of its rationale | decision or active forward-stage record |
| Realization | Construction or observed operation at a named scope | Acceptance, beneficiary benefit or transfer | implementation evidence, observation or state |
| Discovery | A new understanding produced by inquiry or experience | A claim that the system created it or that it generalizes | observation, explanation or hypothesis with provenance |

These are roles, not a mandatory sequence. One object can participate under
different roles, but its authority does not change because it was mentioned by
another role. An owner aspiration can inspire a hypothesis without making the
hypothesis true. A decision can remain authoritative while its rationale is
revised.

## Relationships and prohibited inferences

Use the closest existing relation only when its meaning is truthful:

- **Provenance and navigation:** `references` can connect a later record to
  material it consulted. It does not establish entailment, causality or support.
- **Named derivation:** `derived_from` applies when a record was produced from
  another through a method that can be named. Inspiration alone is not derivation.
- **Support and challenge:** an authored statement and evidence reference can
  explain that an observation supports or challenges a hypothesis. A graph edge
  or a shared endpoint is not proof. `contradicts` names material incompatibility
  within stated scope; it is not a universal verdict.
- **Possibility and goal:** `candidate_opportunity_for` can relate a proposed
  possibility to a goal. It does not select the possibility.
- **Decision:** `decided_by` can relate a choice to its authority. A decision is
  not a realization and does not become one through a later mention.
- **Realization:** `implemented_by` can relate a capability or proposal to a
  mechanism. Implementation does not establish observed beneficiary benefit.
- **Learning and revision:** `learned_from` and `affected_by_change` can record
  a bounded relation to experience or change. They do not establish causation
  or universal transfer.

Do not import a conceptual term as a machine predicate merely because it is
useful in prose. Do not recast a hypothesis, decision or owner statement as a
possibility to satisfy a validator. The current `development` field is for
proposed possibility states derived from indexed ProductPossibility claims or
other development-bearing proposals. Keep other kinds in their native records.

## Worked chain: the writing product

The following is an illustrative intellectual chain, not a user study.

| Step | Expression | What it establishes | What remains open |
| --- | --- | --- | --- |
| Owner intent | Help a beginner writer discover and articulate what they want from a chapter | A governing aspiration within the commissioned scope | Which experience actually helps |
| Hypothesis | Comparing treatments can let a writer recognize a relation between qualities before naming it | A credible explanatory mechanism | Whether comparison or another process does the work |
| Observation | A writer prefers dialogue in one version and uncertainty in another, yet dislikes both endings | A bounded event that a vote would conceal | Whether this is a preference, a disclosure effect or a mistaken interpretation |
| Discovery | The writer may want the reader to know more than the protagonist | A more consequential explanation of the desire | Whether it generalizes beyond this scene |
| Possibility | Compare treatments while preserving voice and varying when the reader learns a fact | A candidate product direction | Whether the effect survives the variation |
| Alternative | Hand-author two variants or build a general disclosure model | Two materially different realization routes | Which one is warranted for the next decision |
| Decision | Keep the comparison decision; test disclosure in a bounded construction | A commitment within the delegated design authority | Whether the result supports the explanation |
| Realization | Two hand-authored variants; ask the writer what they want the reader to suspect | An actual construction | Observed writer benefit and transfer |
| Effect | The writer names a specific intention | A bounded observation after the construction | Whether the capability generalizes or is durable |

The governing comparison decision can survive while the purpose, the contrast
worth constructing and the evidence sought change. Preserve that distinction.
A later architecture specialist can separate event order from disclosure order;
a later strategy specialist can propose a reversible experiment. Neither needs
to pretend that the decision or the original aspiration was a possibility
record.

## Returning to the chain

On return, inspect the actual relationship that matters:

- Did an observation challenge a hypothesis, or merely appear beside it?
- Did an explanation open a possibility, or was the possibility already chosen?
- Did a decision preserve its authority while its rationale changed?
- Did a realization produce an observed effect, or only a successful build?
- Which link would a later agent need to reconstruct the argument rather than
  merely cite the conclusion?

Preserve source revision, the specific statement, the evidence boundary and the
unresolved tension. Do not collapse the chain into a single "development"
narrative. The relation is the intellectual content; the edge is only a pointer.

## Practice and evidence

A heterogeneous continuity practice is useful when a later agent can recover a
distinction that would otherwise be lost: a conjecture that was challenged, an
assumption that a decision depended on, a discovery that opened a possibility,
or a change in understanding that left a sound decision intact. A record that
merely repeats the conclusion does not develop that practice.

Use the existing [continuity execution contract](../../repository-semantic-steward/references/continuity.md)
for typed records and the [relations and epistemics](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/semantic-architecture/relations-and-epistemics.md)
reference for the conceptual vocabulary. No new ontology, controller or
automatic relation inference follows.
