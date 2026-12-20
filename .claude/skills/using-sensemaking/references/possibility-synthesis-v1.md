# Possibility Synthesis v1

Use this optional producer when a goal-family inspection yields a genuinely new
recombination, newly identified gap, or transformed response to an actual source
condition that the active agent decides is worth
retaining as a candidate possibility. It does not activate for a routine
retrieval or for restating an existing record under a new name.

The active agent owns the synthesis. The producer only validates provenance and
materializes an unreviewed proposal.

## 1. Inspect the existing family

Start from the existing product and possibility consumers:

```bash
sensemaking-skills semantic workspace-query \
  --operation product-outline --include-candidates --json

sensemaking-skills semantic workspace-query \
  --operation possibility-ecology \
  --subject goal:domain-general-cognitive-development --json
```

Inspect the candidate statements, dimensions, realization states, goal links,
relationships and shared links. Identify specifically what the new candidate
combines, what gap it addresses, or which condition it transforms. A new
candidate that merely restates an existing one should not be recorded.

For an uncertain or problematic condition, distinguish improving the current
means from changing what the accomplishment depends on. Trace the original
mechanism, then construct a different arrangement that preserves the intended
accomplishment while changing the dependency, allocation of activity or
sequence that made the condition important. Compare the strongest ordinary
route. A transformed means is not automatically feasible or valuable. The
actual recipient, residual conditions and failure case determine adequacy.

## 2. Author the synthesis episode

Create a tracked UTF-8 JSON episode and stage or commit it first:

```json
{
  "possibility_id": "short-lowercase-slug",
  "actor": "the actual synthesizing agent",
  "source_revision": "40-character Git commit SHA",
  "origin_date": "YYYY-MM-DD",
  "title": "Short candidate title",
  "statement": "The new capability possibility and its intended beneficiary behavior.",
  "goal_refs": ["goal:existing-goal"],
  "source_candidate_refs": ["poss:existing-candidate"],
  "capability_refs": ["cap:existing-capability"],
  "assumption_refs": ["hyp:existing-assumption"],
  "contradicts_refs": ["poss:existing-conflicting-alternative"],
  "dimensions": {
    "alignment": {"value": "ALIGNED", "basis": "why the product purpose supports it"},
    "ambition": {"value": "SUBSTANTIAL", "basis": "what new outcome it would enable"},
    "horizon": {"value": "FORESEEABLE", "basis": "which existing records/capabilities seed it"},
    "realization": {"value": "HYPOTHETICAL", "establishment": "inferred", "basis": "no implementation is claimed"}
  },
  "synthesis_basis": "what existing candidates/capabilities/assumptions are combined and why this is distinct",
  "value_hypothesis": "what would become materially better if it worked",
  "revisit_when": "what later evidence would confirm, narrow or retire it",
  "counterevidence": "opposing evidence or NOT_ASSESSED",
  "claim_ceiling": "what this synthesis cannot establish",
  "evidence_refs": ["file:tracked/evidence/path.md"]
}
```

`source_candidate_refs` must name existing `poss:` opportunities at
`source_revision`; `goal_refs` must name existing goals. Capability,
assumption and contradiction refs are optional but validated when present.
A synthesis may instead or additionally name up to eight
`source_condition_refs` (existing authored constraint, hypothesis, observation,
decision or invariant claim IDs). At least one origin across candidate,
capability and condition refs is required. A condition origin is a
hypothetical `derived_from` link, not an assumption or prerequisite. Explain
how the condition generated the proposed design in `synthesis_basis`. If
that design also relies on the condition, nominate it separately in
`assumption_refs`. A missing assumption link is not evidence of independence.
`realization` must be `HYPOTHETICAL` or `NOT_ASSESSED`; the producer refuses an
implementation claim. Evidence paths must be tracked source files.

## 3. Materialize and review

```bash
sensemaking-skills semantic possibility record \
  --repo . --episode path/to/synthesis.json \
  --output .sensemaking/knowledge/possibility-<slug>.json --json

sensemaking-skills semantic knowledge-proposal-check \
  --repo . --proposal .sensemaking/knowledge/possibility-<slug>.json --json
```

The producer creates a hypothetical `opportunity` claim with:

- `candidate_opportunity_for` links to the cited goals;
- `derived_from` links to source candidates, capabilities and source conditions;
- optional `requires_capability`, `assumes` and `contradicts` links.

It never edits existing possibilities, ranks candidates, selects a direction,
commits or grants permissions. The output is an `UNREVIEWED_DRAFT`; ordinary
Git review remains necessary.

When synthesis and review occur in different contexts, keep the hypothetical
proposal outside active knowledge until a compatible reviewer can inspect it:

```bash
sensemaking-skills semantic possibility record \
  --repo . --episode path/to/synthesis.json --draft-only \
  --output .sensemaking/proposals/possibility-<slug>.json --json

sensemaking-skills semantic knowledge-proposal-check \
  --repo . --proposal .sensemaking/proposals/possibility-<slug>.json \
  --destination .sensemaking/knowledge/possibility-<slug>.json --json
```

The same schema and provenance checks apply. The detached preflight is read-only,
binds draft bytes by digest and checks against the current committed packs and
index-tracked evidence; it does not make the draft a queryable opportunity.
Retain only decision-relevant unreviewed drafts; never treat them as knowledge.
After semantic review and explicit knowledge-edit authority, compare checked
bytes, copy to the intended new pack, rerun ordinary preflight, commit and
build at the exact clean revision. Existing pack edits remain in-place checks.
If tooling is unavailable, retain the original synthesis episode or draft
outside knowledge, and report preflight NOT_RUN. No automatic promotion.


### Provisional design succession

When an earlier design is still unadmitted, it may nevertheless be useful
intellectual material for a different successor. On versions supporting
`source_draft`, name a single committed detached origin pack in the synthesis
episode, for example:

```json
"source_draft": "artifacts/history/earlier-design.json",
"source_candidate_refs": ["poss:earlier-design"]
```

The path must be a direct JSON file under `artifacts/history/` or
`.sensemaking/proposals/`, tracked and present as a regular file at the
episode's exact `source_revision`. Its working bytes must match the literal
committed blob. The input is limited to 128 KiB, schema version 2, at most
128 hypothetical opportunities/hypotheses and 256 hypothetical relations.
At least one nominated source opportunity must belong to that draft. No
origin claim may overlap current or source-revision active knowledge.
Use `--draft-only` and a new output path; the producer preserves the parent's
records and appends the successor and its authored relations, recording the
origin blob and digest in its result. The parent itself is not rewritten.
The combined output is a new unreviewed draft, not an active pack or a
claim that the parent is true, selected, or required for realization.
Run the existing detached knowledge preflight on the combined output before
any separately authorized admission. It checks endpoints, evidence and
cross-pack identity; producer creation alone does not establish preflight.
A child with an explicit relation to an unadmitted parent cannot be admitted
alone through this route. If the origin has been admitted, cite it through
the ordinary active-origin path instead. Direct source reasoning and manual
draft authoring remain useful alternatives.

### Provisional value reframing

A changed judgment of value does not necessarily require a successor design.
For example, a design that arose from an unavailable execution condition may
have a valid original criterion concerning provenance and authoring, while a
later agent develops a criterion concerning the independently worthwhile
beneficiary accomplishment that the changed arrangement would enable. Preserve
both criteria and the original unfulfilled objective. A new prediction is
neither an assessment nor a replacement of the earlier prediction.

Use the existing `semantic possibility record-value` operation with an
explicit `source_draft` and `source_possibility` in the tracked value episode.
The latter must name an opportunity in the nominated draft. An optional
`prior_prediction_ref` must explicitly belong to the same possibility, including
its authored references relation. The same exact-commit, tracked-byte, bounded
hypothetical-pack and active-identity refusal rules apply as for provisional
design succession. The original pack is preserved, including its earlier value
hypotheses and relationships. The new combined pack remains detached and
unreviewed; the command does not generate the criterion, assess benefit,
supersede a prediction or authorize admission. The ordinary admitted-origin
path remains unchanged.

A concrete source-bearing example is the
[December 9 value-reframing episode](https://github.com/ThorStarlord/sensemaking-skills/blob/main/artifacts/history/2026-12-09-provisional-value-reframing-episode.json).
With the pinned original sources available in a compatible checkout, stage
the episode and run:

```bash
sensemaking-skills semantic possibility record-value \
  --repo . \
  --episode artifacts/history/2026-12-09-provisional-value-reframing-episode.json \
  --draft-only \
  --output artifacts/history/2026-12-09-provisional-value-reframing-DRAFT.json --json

sensemaking-skills semantic knowledge-proposal-check \
  --repo . \
  --proposal artifacts/history/2026-12-09-provisional-value-reframing-DRAFT.json \
  --destination .sensemaking/knowledge/provisional-value-reframing.json --json
```

If the named source has subsequently been admitted, use its admitted identity
instead of the detached-origin operation; do not recreate an admitted claim.
For the example, the earlier condition-origin design and its original prediction
are retained, not restated as a second design. See the source exercise in the
[opportunity-formation workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-09-generative-opportunity-formation.md#6-provisional-value-reframing--separate-accomplishment-from-enabling-evidence).
Use direct reasoning or hand-authored drafts when they better serve the actual
developmental decision.

## 4. Consumer and limits

After review, the new candidate appears in existing `product-outline` and
`possibility-ecology` results under its cited goal(s), with authored dimensions,
realization, relationships and shared links. When the candidate is inspected as
an opportunity focus, `possibility-ecology` also shows its explicit
`required_capability_routes` to reviewed components, so a later agent can
reconstruct the construction bridge without a separate outline lookup. It
remains a possible future, not a selected strategy, shipped capability or proof
of value. A source-condition focus on the existing ecology distinguishes
explicit origin and assumption witnesses. Read the original synthesis and
mechanism to determine whether the condition is still needed; role labels or
missing links do not establish a transformation.

```text
synthesis support != automatic generation
new candidate      != validated opportunity
reviewed record    != implementation
reviewed record    != selection or authorization
```

A later agent must inspect the original evidence, counterevidence and
conditions. Applying, implementing, ranking or rejecting the candidate remains
the agent's decision. Independent later use and comparative benefit require
separate evidence.
