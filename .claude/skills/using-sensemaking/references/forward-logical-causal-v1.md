# Forward Logical-Causal sequence (v1)

Load this reference when the owner requests the fixed Forward sequence
`1 Owner Intent -> 2 Product Definition -> 3 Product Design -> 4 Product Architecture -> 5 Development Roadmap`,
or when a caller explicitly selects one of those stages. `using-sensemaking`
remains the single controller; this reference defines the stage contract, not
an automatic router or a hidden controller.

## Stage contract

| Stage | Responsible Skill(s) | Converged record |
| --- | --- | --- |
| 1 Owner Intent | `owner-intent-reconstruction` | current `owner_intent` records |
| 2 Product Definition | `domain-understanding-development` | active `forward_stage` `product-definition` |
| 3 Product Design | `product-design-construction` | active `forward_stage` `product-design` |
| 3 Adequacy | `product-design-adequacy-assessment` | `developmental_state` dimension `adequacy` consuming the active design |
| 4 Product Architecture | `product-architecture-alignment-review` | active `forward_stage` `product-architecture` |
| 4 Alignment | `product-architecture-alignment-review` | `developmental_state` dimension `architecture` consuming the active architecture |
| 5 Development Roadmap | `development-strategy-review` | active `forward_stage` `development-roadmap` |

`strategic-repository-analysis` and `strategic-repository-reconciliation` may
supply reviewed strategic inputs, but they do not replace the stage owners or
the typed stage records. A responsible Skill can produce a stage but cannot be
the sole reviewer of its Forward output.

## Causal contract

- Stage 2 consumes current `owner_intent` records. Owner Intent is input, not an
  inference target; never invent speculative alternatives for it. If the
  owner-ratification queue is non-empty, keep those questions open and do not
  present pending intent as converged.
- Stage 3 consumes the active `product-definition` record and every current
  finding or review that consumes it.
- The adequacy finding consumes the active `product-design` record.
- Stage 4 consumes the active `product-design` record and every current finding
  or review that consumes that design, including adequacy findings.
- The alignment finding consumes the active `product-architecture` record.
- Stage 5 consumes the active `product-architecture` record and every current
  finding or review that consumes that architecture, including alignment
  findings.

Every `forward_stage` consumption must be an exact indexed record ID. The
preparation path emits both `references` and `derived_from` edges for those
consumptions; use the typed store rather than ad-hoc prose summaries. A stage
has at most one active `forward_stage` record. Its non-selected alternatives are
additional `forward_stage` records with `standing` `deferred` or `rejected`,
`alternative_to` set to the active record ID, `reconsider_when` containing the
exact triggering condition, and `alternative_to` included in `consumes`.
`previous_state` on a `forward_stage` record supersedes a prior active record
with the same object identity and stage. An alternative may also carry
`previous_state` to supersede an earlier alternative of the same object identity
and stage; its successor must target the current active record.

## Fresh-context substantive review

Before a stage is treated as converged for handoff, or the full chain is used as
the current development roadmap, run the [Fresh-context substantive review](fresh-context-substantive-review-v1.md)
gate with a reviewer that did not produce the stage. Use `adversarial-review`
and `architectural-review`, paired with `repository-semantic-steward` AUDIT and
RELATE. Structural checks (pins, complete query, `--check`, causal edges,
alternatives, transitions) are required but not sufficient. For a chain review,
the review finding consumes the active Stage 5 record and covers Stages 2-5;
for a stage review it consumes that stage's active record, and the next stage
must consume it when current. Record the review as a source-pinned
developmental state and remediate or surface findings rather than rewriting
history. A producer cannot be the sole reviewer; a same-context pass is
provisional only.

## Stage 2: challenge the first definition

Do not adopt the first Product Definition you extract from `MISSION.md`,
`README` or existing docs. Invoke `divergent-exploration` with that extraction as
its foothold. Develop two or three genuinely distinct candidate definitions, each
differing in product identity, target beneficiary or core operating boundary;
wording variants and strawmen do not count. Evaluate each candidate against the
current Owner Intent records and against real code that you pin as sources. Then
converge on one active definition, and persist each non-selected candidate as a
deferred or rejected `product-definition` record with an observable
`reconsider_when` and a `rationale`. New Stage 2 alternatives without a
rationale are refused at preparation.

If the exploration finds a materially better definition that would shift the
current product identity, do not lock it on `main`. Present the full comparison
and rationale for Owner Confirmation under the
[pre-merge product boundary](fresh-context-substantive-review-v1.md#pre-merge-product-boundary).

## Rationale field

`forward_stage` and `adaptive_selection` records may carry an optional
`rationale` object. When present, all four parts are required as plain sentences:

- `intent_fit`: how the option advances or strains current Owner Intent.
- `definition_fit`: how it advances or strains the active Product Definition.
  For a Stage 2 candidate, how it differs in identity, beneficiary or boundary.
- `prerequisites`: the codebase prerequisites, dependencies and risks, verified
  against code you cite in `sources`, not guessed.
- `comparison`: for the chosen option, why it wins. For a non-selected option,
  why it lost; its `reconsider_when` names what reopens it.

Packs written before the field existed remain valid, and the owner brief marks
their missing reasoning as a gap.

## Targeted divergence

Before converging Product Design, Product Architecture or Development Roadmap,
compare the strong ordinary or simpler conception with the materially different
live alternatives that could change the choice. Do not manufacture a fixed
number of alternatives or a strawman. Converge on one active choice per stage.
Persist each genuinely distinct non-selected option as a deferred or rejected
record with its reconsideration trigger; do not leave it only in prose. Owner
Intent is never generated by speculative divergence.

## Invocation and projections

Query the typed store at the committed revision before preparing the next
stage:

```bash
sensemaking-skills semantic knowledge-query --db "$DB" --repository "$ID" \
  --target-ref "$REF" --operation continuity-context --complete --json
sensemaking-skills semantic continuity-prepare --repo . --target-ref "$REF" \
  --findings "$FINDINGS" --previous "$PACK" > proposal.json
sensemaking-skills semantic knowledge-proposal-check --repo . \
  --proposal "$PACK" --json
# Review, then commit the reviewed pack.
sensemaking-skills semantic knowledge-build --repo . --repository "$ID" \
  --target-ref "$NEW_REF" --db "$DB" --json
sensemaking-skills semantic forward-render --db "$DB" --repository "$ID" \
  --target-ref "$NEW_REF" --stage product-design \
  --output docs/forward/product-design.md --check
```

`forward-render` accepts `product-definition`, `product-design`,
`product-architecture` and `development-roadmap`. `--check` is non-writing and
fails if the projection is missing or different. The generated view omits its
own enclosing commit ID and is deterministic from indexed records. A complete
`continuity-context` query is required; do not project from a truncated result.

## Owner decision brief

The stage views are audit surfaces. The owner reads
`docs/owner-decision-brief.md`, a fifth deterministic projection of the same
records:

```bash
sensemaking-skills semantic owner-brief-render --db "$DB" --repository "$ID" \
  --target-ref "$NEW_REF" --output docs/owner-decision-brief.md --check
```

It shows the rationale of every option that has one, a Stage 2 divergence check,
and the reasoned #1 recommendation. It has four sections: upstream stage choices (Stages 1-4), all explored options
with what each gives, why the chosen option wins and when to revisit, the Stage 5
roadmap with non-goals and real-world evidence, and critic objections with
Keep / Swap Option / Adjust Priority choice points. When a Forward run or a
Stage 5 update completes:

1. Render it and pass `--check` at the committed revision.
2. Paste its readable sections into the PR description or final response. A
   link, a count such as "6 alternatives recorded" or a commit SHA is not a
   presentation.
3. If product identity, design direction or roadmap priority changed without a
   prior explicit owner selection, present the options and tradeoffs to the
   owner before merging.

Where the brief reports "not recorded", the record lacks that content. Fix the
record through the Steward lifecycle, not by editing the brief.

## Adaptive boundary

This v1 fixes the Forward order and the stage records. The owner-committed
Adaptive Stage-Selection Skill Set is the second complementary competency under
the single `using-sensemaking` controller: it inspects the same typed records,
evidence, open findings and persisted `reconsider_when` conditions to choose
which development stage responsibility is warranted now (continue Forward,
build or verify construction, reconsider a deferred alternative, return
upstream, or ask the owner a plain-language question). It introduces no
automatic routing, scoring or hidden controller. Its contract, dispositions and
typed records are specified in [Adaptive Stage-Selection](adaptive-stage-selection-v1.md).
This contract defines the boundary, not implementation authority or a claim of
beneficiary benefit.
