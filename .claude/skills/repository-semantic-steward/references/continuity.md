# Semantic continuity execution contract (v1)

This is the portable operational profile of the existing authored knowledge
contract, not a controller, router, separate database or authority source.

## Producer: owner-intent reconstruction
For any Git target, identify its exact repository identity/revision and inspect
owner-provided sources, accepted ADRs, strategy, rejected alternatives, and
actual contradictory evidence. Interpret the owner's purpose, goal, value,
constraint, preference, non-goal, commitment and commission separately.
Retain candidate inferences, suspected agent-authored drift and unresolved
tensions/questions with discriminating human questions. A repository claim
about owner approval is recorded ratification, not a direct statement or
independent authentication. Direct statements require an actual owner-supplied
source known to the acting agent; a source's label, AI review or delegated
construction decision is insufficient. Do not publish private conversations;
without an authorized source pin, report the statement as unpersisted.
Original ADRs retain authority. Do not rewrite them from these projections.

## Producer: developmental state
Architect, Builder, verification and reconciliation emit separate state
records for consequential capability, architecture, adequacy, evidence,
possibility or risk. Start a stable object at the observed or proposed state;
when evidence changes it, append a new state with the predecessor's exact
claim ID. Record effect, stage and evidence/claim ceiling; proposed is not
realized, observed code is not independently qualified, blocked is not absent.
Do not treat revisions to an intent view as developmental transitions.
Record only consequential changes, including negative outcomes.

## Producer: forward stages
The fixed Forward Logical-Causal sequence uses `forward_stage` records for
Product Definition, Product Design, Product Architecture and Development
Roadmap. The responsible Skills, causal handoff rules and Adaptive Stage
Selection boundary are specified in the [Forward Logical-Causal sequence](../../using-sensemaking/references/forward-logical-causal-v1.md).
Keep one active `forward_stage` per stage. Non-selected choices remain
`forward_stage` records with standing `deferred` or `rejected`, linked to the
active record through `alternative_to` and `consumes`, with `reconsider_when`
stating the exact reconsideration trigger. Adequacy and alignment findings remain
`developmental_state` records that consume the relevant active stage record.
A producer cannot be the sole reviewer of its Forward output. Use the
[Fresh-context substantive review](../../using-sensemaking/references/fresh-context-substantive-review-v1.md)
gate before a stage is treated as converged for handoff or a chain is used as
the current roadmap. Record the review as a source-pinned `developmental_state`
at stage `review`, consuming the reviewed active record and naming the actual
critic producer. A producer's self-check is not an independent review.
Forward-stage alternatives may carry `previous_state` to supersede an earlier
alternative of the same object identity and stage when the active record or the
alternative itself is revised; the successor must target the new active record.

## Producer: adaptive selections
The [Adaptive Stage-Selection Skill Set](../../using-sensemaking/references/adaptive-stage-selection-v1.md)
records which stage responsibility is warranted now, using the same typed
records and evidence. An `adaptive_selection` record stores one disposition
(`advance-forward`, `execute`, `reconsider-alternative`, `return-upstream` or
`owner-question`), its `target`, the exact `consumes` IDs that grounded it,
`alternative_ref` for a reconsidered alternative, an explicit
`reconsider_when`, `effect`, `claim_ceiling` and `previous_state`. It emits
`references` edges for `consumes` and uses `previous_state` to supersede an
earlier selection. It selects no automatic routing, score or implementation
authority. Record resulting developmental changes as separate state
transitions.

Continuity records may live in more than one authored pack under
`.sensemaking/knowledge/`; a pack approaching the ordinary 512 KiB bound may
continue in a new pack. Currentness is determined by the typed predecessor
edges (`previous_state`/`revises`), not by pack location.

## Mechanics (run at the target repository)
The agent supplies a JSON array of interpreted findings. Each has
`object_id` (stable kebab-case concept identity), `record_type`
(`owner_intent`, `developmental_state`, `forward_stage` or `adaptive_selection`), `statement`, `producer`
(actual Skill), `standing`, `sources` (array of
`{"path":"repo/path","quote":"unique literal excerpt"}` at target-ref;
sources under `.sensemaking/evidence/` become immutable file pins, while other
sources become historical commit pins),
and `consumes` (exact typed IDs actually used, not just available).
Intent adds `role`, `owner_attribution` (explain original source/provenance),
`ratification_question` (mandatory for agent_inference, suspected_drift,
unresolved; null otherwise), `revises` (prior intent record ID or null).
Other intent standings: direct_owner_statement, recorded_ratification.
State adds `dimension`, `stage` (understanding/design/build/verification/
review/reconcile), `effect`, `claim_ceiling`, `previous_state`
(prior state ID or null). State standings: proposed, observed, verified,
reviewed, blocked, unassessed. For a new revision reuse object identity
and preserve predecessor; never overwrite an old claim.
Forward stage adds `stage` (product-definition, product-design,
product-architecture, development-roadmap), `effect`, `claim_ceiling`,
`previous_state`, `alternative_to` (the active record for a deferred or
rejected alternative; null for an active record) and `reconsider_when`
(exact trigger for a deferred or rejected alternative; null for an active
record). Active forward records use standing `active`; alternatives use
`deferred` or `rejected` and must include `alternative_to` in `consumes`.
An alternative may carry `previous_state` to supersede a prior alternative
of the same object identity and stage. Forward-stage consumption emits both
`references` and `derived_from` edges. An active record must not have an empty
`consumes` list. A stage has at most one active record; alternatives may only
target the current active record of the same stage.
Adaptive selection adds `disposition` (advance-forward, execute,
reconsider-alternative, return-upstream, owner-question), `target`
(owner-intent, product-definition, product-design, product-architecture,
development-roadmap, construction, verification), `alternative_ref` (the
deferred or rejected alternative for reconsider-alternative; null otherwise and
present in `consumes`), `effect`, `claim_ceiling`, `previous_state` and
`reconsider_when` (mandatory). `consumes` must be nonempty. Its standing is
`selected` and it emits `references` edges only.

```bash
sensemaking-skills semantic continuity-prepare --repo . --target-ref "$REF" \
  --findings /tmp/findings.json > /tmp/continuity-proposal.json
# For maintenance, add --previous .sensemaking/knowledge/development-state.json
# (or owner-intent.json) to append, not overwrite, records.
# With knowledge-edit authority, copy the output into the target's
# .sensemaking/knowledge/owner-intent.json or development-state.json.
sensemaking-skills semantic knowledge-proposal-check --repo . \
  --proposal .sensemaking/knowledge/owner-intent.json --json
# Review the original sources and proposal, then commit by target policy.
sensemaking-skills semantic knowledge-build --repo . --repository "$ID" \
  --target-ref "$COMMITTED_REF" --db "$DB" --json
sensemaking-skills semantic knowledge-query --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --operation continuity-context --limit 250 --json
```

Ordinary `continuity-context` queries remain bounded by the generic envelope
and report truncation. Pass `--complete` for the full continuity record and
relation set without that envelope bound; `continuity-render` uses this so a
long history is not silently refused. Other query operations remain bounded.

Use normal exact-revision index workflow. Pin original committed excerpts.
Historical sources already on `main` use durable commit pins, which still
require that cited commit object. Evidence introduced by a PR belongs in an
immutable `.sensemaking/evidence/...` file pinned by its repository path and
`content_sha256` at the target ref, so it survives squash-merge, branch
deletion and shallow clones. Do not convert evolving documents to tree pins;
keep their historical commit pins. When authored records pin intermediate
construction commits, integrate by a history-preserving merge, not
squash/rebase unless original source commits are retained and accessible
through an explicit durable ref.
Proposal checks are not semantic or authority approval. A queue item stays
pending until actual human confirmation/rejection/clarification is available
with its own evidence; revise with a new record, never use an agent's assent.
A rejected candidate can be revised to an explicit owner non-goal or other
accurate record; keep the prior claim and its source.

## Consumer
Read the exact indexed context before a decision that depends on continuity;
if truncated, retrieve exact IDs with explain; if unavailable, explicitly
report the gap and recover original source rather than inventing history.
Use current_ids to distinguish current state from historical records. Check
original sources, revision alignment, claim ceiling and pending queue.
State which exact IDs changed the actual product/design/strategy decision and
emit the resulting state with consumes links. Reading records alone is not
evidence of influence. Reconcile at a consequential work boundary under the
controller, including a warranted NO_MODEL_CHANGE when no durable change
occurred. Withheld write authority means provisional output, not persistence.

## Synchronized human view
After indexing a reviewed intent update, generate the Markdown view from the
exact native index (not from notes or the findings input):

```bash
sensemaking-skills semantic continuity-render --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --output docs/living-owner-intent.md
sensemaking-skills semantic continuity-render --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --output docs/living-owner-intent.md --check
sensemaking-skills semantic forward-render --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --stage product-design \
  --output docs/forward/product-design.md --check
```

`forward-render` accepts `product-definition`, `product-design`,
`product-architecture` and `development-roadmap`. It projects the active stage
record, its causal predecessors, linked findings and retained alternatives.
The same deterministic record and source-pin rules apply.

```bash
sensemaking-skills semantic knowledge-query --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --operation adaptive-context --complete --json
sensemaking-skills semantic adaptive-render --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --output docs/adaptive-stage-selection.md --check
sensemaking-skills semantic owner-brief-render --repository "$ID" --db "$DB" \
  --target-ref "$COMMITTED_REF" --output docs/owner-decision-brief.md --check
```

`adaptive-context` is the complete-query input for Adaptive Stage Selection:
current active stages, current developmental states, deferred or rejected
alternatives with `reconsider_when`, pending owner questions and current
selections. It deterministically summarizes those records; it chooses no
disposition. `adaptive-render` projects the current and historical selections
beside the same inputs, using the same record and source-pin rules.

The view omits the enclosing commit identity to avoid self-reference; commit
the generated view, rebuild the index for that resulting revision and check
again. Developmental-state records remain separately queryable in the same
index. Rendering refuses truncated context rather than silently omitting
records. Pending intent may not be removed or edited in normal proposal
maintenance; closing it needs new direct human evidence, not reclassification
of the same source. The human-source attribution itself still needs human
verification; mechanical checks cannot authenticate the speaker.

## Optional intellectual origins

For proposed possibility states see [generative continuity](../../using-sensemaking/references/generative-continuity.md).
Preparation emits a derived_from edge per origin. Full snapshot validation
checks target types and cycles. A partial preflight may know only external
identities. Rebuild and query the committed index before relying on the links.
