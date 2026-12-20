# Fresh-Context Substantive Review (v1)

Load this reference when a Forward stage or the full Forward `1 -> 2 -> 3 -> 4 -> 5`
chain is about to be treated as converged for handoff, or before its Stage 5
roadmap is used as the current development roadmap. This is a review gate under
`using-sensemaking`; it is not a new Skill ID, a stage 6, a second controller or
an automatic router.

## Why the gate exists

A producer can satisfy the schema, pin checks and projection checks while still
producing a chain that does not genuinely derive from upstream constraints,
misstates the codebase, offers weak alternatives, introduces unratified
priorities or duplicates typed state in manually maintained narrative. Structural
checks are necessary but not sufficient. The gate adds a fresh-context
substantive critique through existing independent critic roles.

## Independence

The reviewer must not have produced the stage or chain under review. Use a
separate context, session, subagent or receiving agent. A same-context pass may
be recorded as provisional, but it does not satisfy this gate. If no independent
context is available, the gate remains open; do not label the chain independently
reviewed. The producer can answer findings but cannot be the sole reviewer.

## Roles

- **Controller:** `using-sensemaking` selects the gate, frames the review object
  and owns disposition. It does not delegate its judgment or treat review as
  approval.
- **Primary critic:** `adversarial-review` challenges causal coherence, circular
  self-justification, weak alternatives, quiet owner drift and selective
  evidence.
- **Architecture critic (when architecture or alignment is in scope):**
  `architectural-review` challenges code/reality grounding, producer/consumer
  boundaries, actual realization and the limits of the evidence.
- **Structural and knowledge check:** `repository-semantic-steward` AUDIT and
  RELATE check source pins, currentness, relations and uncertainties. They do not
  establish semantic truth.

A chain review normally uses the adversarial lens plus the architecture lens
where the chain includes architecture. A stage review uses the lens relevant to
that stage; architecture-bearing stages include the architecture lens.

## Review object

For a chain review, review the current Forward chain: current owner intent, the
active Stages 2-5, their current findings and reviews, retained alternatives,
pinned sources and generated projections, together with the actual code, tests,
Skill contracts and governing documents they cite. For a stage review, review
that stage's active record, current findings, alternatives, sources and the
actual implementation.

Read the typed records and original sources directly. Do not rely only on the
producer's statement, the generated Markdown view, a self-authored excerpt file
or a green validator.

## Mandatory structural checks

- `verify_pins` over all current continuity records, including durable commit
  and immutable evidence-file pins.
- `knowledge-build` at the exact committed revision; `knowledge-query
  continuity-context --complete` with `truncated=false` and the
  owner-ratification queue reported.
- `forward-render --check` for each stage and `owner-brief-render --check` for
  `docs/owner-decision-brief.md`. Do not hand-edit generated views. The review
  outcome appears in the brief's critic section; present that section to the
  owner with the review result.
- Exactly one current active `forward_stage` per stage; `references` and
  `derived_from` edges for every forward-stage consumption; each next stage
  consumes the previous active record and every current finding for it.
- Alternatives target the current active record, carry a reconsideration trigger
  and preserve superseded alternatives through `previous_state`.
- Consequential developmental transitions exist and are linked. No silent
  truncation.

These checks are necessary, not sufficient.

## Mandatory substantive critique

1. **Causal coherence.** Does Stage `N+1` genuinely derive from and resolve Stage
   `N`'s constraints, or are there logical leaps, circular self-justifications or
   hand-waved gaps? Does each handoff change a decision or merely restate the
   previous layer?
2. **Code and reality grounding.** Verify claims against actual code, tests, CLI
   behavior, packaging and real limitations. Are sources original files at
   durable revisions rather than only producer-authored excerpt snapshots? Is the
   claim narrower than the evidence where the evidence is incomplete?
3. **Non-strawman alternatives.** Are deferred and rejected alternatives genuine
   competing choices, including the strong ordinary or simpler practice? Do
   reconsideration triggers name observable conditions rather than presupposing
   the alternative itself? Are alternatives linked to the converged record?
4. **Quiet owner drift.** Do Stages 2-5 introduce priorities, scope, autonomy or
   product assumptions that stretch or contradict ratified Stage 1 owner intent?
   Distinguish owner-ratified constraints, delegated decisions, proposals and
   open owner choices. Never manufacture owner intent.
5. **Single-source-of-truth.** Do manually maintained roadmaps or status files
   duplicate generated projections or typed state? Does a generated view claim
   more authority than its records? Identify competing trackers and implement a
   single authority with thin pointers where the owner has authorized that
   correction.
6. **Divergence depth.** Did Stage 2 compare two or three genuinely distinct
   definitions (identity, beneficiary or boundary), or adopt the first
   extraction? Do next-path recommendations carry a grounded rationale for
   every path and an argued #1 recommendation, or a thin menu? Check that each
   `prerequisites` claim matches the cited code.

## Pre-merge product boundary

If a fresh-context review challenges **Product Identity (Stage 2)** or
**Major Roadmap Direction (Stage 5)**, or finds an apparent mismatch with
Owner Intent, the reviewer and producer MUST raise a plain-language
**Owner Confirmation** item *before* any merge. They must not unilaterally
rewrite Product Definition or Development Roadmap and merge that rewrite to
`main` first.

- The Owner Confirmation item states in plain language what governs now, what
  the review challenges, the concrete consequence of each choice and the
  evidence the owner can inspect. It is a product/intent question, never a
  schema, JSON, naming or other clerical detail.
- Until the owner answers, the chain may be retained, narrowed, marked
  provisional or corrected only in non-product respects. The product or
  roadmap finding stays open rather than being treated as settled by a rewrite.
- A finding that changes only evidence, scope, wording or date without changing
  Product Identity, Major Roadmap Direction or the owner's stated intent may be
  remediated and recorded under the normal gate.

Record the Owner Confirmation item in plain language in the fresh-context review
record and, while it is open, as a source-pinned `developmental_state` record
with `standing: blocked` that consumes the challenged active stage, or as an
`owner_intent` record with `standing: unresolved` and a `ratification_question`.
Keep the challenged stage provisional rather than converged. The owner's answer
is recorded as a new `owner_intent` record with the owner-supplied source and
the matching standing. The item, the answer and the resulting revision live in
`.sensemaking/knowledge/`; a `.sensemaking/evidence/` file may hold the owner's
words.

The independent critic remains separate from Forward producers. This rule adds
an owner-facing confirmation step; it does not create a second controller or
grant the reviewer authority to approve, block or merge ordinary work.

## Record the gate

Record a current `developmental_state` with `dimension` `evidence` or
`architecture`, `stage` `review`, `standing` `reviewed`, and a `producer`
naming the actual critic role(s), for example `adversarial-review /
architectural-review`. It consumes the reviewed active stage record; a chain-level
review consumes the active Stage 5 record and reviews Stages 2-5. State the
findings, what was remediated, what remains open and the claim ceiling.

The authoritative review output is that source-pinned typed record in
`.sensemaking/knowledge/`, read through its deterministic projections. Future
fresh-context substantive reviews are persisted there rather than accumulated
as standalone manual essays in `docs/normal-use/`. A human-readable note in
`docs/normal-use/` may summarise or link the typed record, but it is not the
record and adds no authority.

Fix material findings by superseding affected records, preserving
`previous_state` / `supersedes` history, adding original-source pins, correcting
alternatives or claims, regenerating projections and recording the resulting
developmental transitions. If the finding is an owner product choice, record it
as an open owner choice rather than inventing ratification.

The review record is evidence and a gate result, not approval, owner
ratification, implementation authorization, release qualification or semantic
truth. The owner-ratification queue is for owner intent, not for Forward stage
decisions; active stage records remain delegated decisions unless the owner
separately ratifies them.
