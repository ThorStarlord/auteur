# Continuing an idea across Skills

Within the active mandate, recover, challenge and develop prior work when
new evidence or a new combination could materially change what a beneficiary
can accomplish. During construction ask what became possible. On return ask
which earlier assumption has changed. Try a different framing, including
doing less. Compare an ordinary use and a case where the difference matters.
Realize and check a warranted improvement within authority. Preserve an
out-of-scope opportunity separately if valuable. Stop when no consequential
difference remains. Routine work needs no idea record.

## Where the development expertise lives

This reference covers recovery, provenance and admission. For the intellectual
work of developing an idea, use [Generative Intellectual Development and
Cumulative Agency](generative-intellectual-development-v1.md). Use
[Intellectual Transformation Expertise](intellectual-transformation-expertise-v1.md)
for the nine operation names and
[Heterogeneous Intellectual Continuity](heterogeneous-intellectual-continuity-v1.md)
when different kinds of material must be preserved without collapsing their
authority.

## Read before writing

Use the [continuity contract](../../repository-semantic-steward/references/continuity.md)
to build the index at the exact committed revision. Query either an exact
ProductPossibility or development ID, or a receiving Skill.

```sh
sensemaking-skills semantic knowledge-query --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --operation development-context \
  --subject recipient:product-design-adequacy-assessment --limit 20 --json
```

Read the proposal, its origin statements, sources, change, effect and
claim ceiling. Follow each parent by ID for another generation. Check
truncation before drawing conclusions. Search the wider knowledge index,
possibility ecology and authorized detached drafts if necessary. Empty
results cover only explicit handoffs. Check for superseding evidence,
changed circumstances and a reason to discard the idea. A recipient is
a retrieval label, never an assignment.

## Decide what to keep

Keep a consequential difference when a later activity can use it and
rediscovery would lose context or cost more than maintenance. Drop synonyms,
routine variants and cheap speculation. Preserve unanswered questions in
inquiry notes. Use [possibility synthesis](possibility-synthesis-v1.md)
for unadmitted futures. Preserve hypotheses, discoveries and intent in their
own evidence records. An alternative relates to a particular choice. Only
the responsible decision process may select it. Verify realization separately.

For a reviewed contribution use an ordinary proposed developmental state
with dimension possibility. Add the following optional field to the finding
before continuity preparation. Replace example values with actual IDs and
a specific change. Review sources and run proposal checks before admission.

```json
{"development":{"origins":["poss:focused-possibility-evolution"],
 "operation":"specialize","change":"Keep a returning specialist focused on a specific combination.",
 "recipient":"product-design-adequacy-assessment",
 "revisit_when":"A result omits one parent."}}
```

Origins are indexed ProductPossibility claims or earlier developed proposals.
Use refine, specialize, generalize, combine (multiple parents), decompose,
recontextualize, reinterpret, revive or supersede. Explain what changed and
why. Intellectual derivation permits branching and joining. Even “supersede”
describes a proposed replacement only. Use previous_state for actual version
history and consumes for typed continuity inputs. Use a fresh object for an
independent branch. Never upgrade authority by derivation. Preserve the
original proposal when recording observations or commitments separately.

Read `development.historical_ids` before reusing a returned version.
The view includes earlier version predecessors when returned; follow exact
IDs for any omitted predecessor.
For each visible contribution, `development.missing_inputs` lists declared
direct parents absent from the response. Requery each missing ID as the
subject at the same revision. A returned edge alone cannot supply the
parent statement. An empty list establishes direct input coverage only.
