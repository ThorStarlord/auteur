# Typed, source-bound knowledge contract

The canonical model and validator live in `src/sensemaking_skills/semantic_architecture/knowledge.py` and `knowledge_sources.py`. **Use the implementation's actual currently accepted types**; do not invent an unvalidated ontology. Current v1 families include goal, non_goal, domain_concept, capability, constraint, invariant, contract, component, source, verification, decision, alternative, incident, lesson, hypothesis, opportunity and observation. The bootstrap candidate adds a mechanically observed `directory` kind.

Relations include `serves_goal`, `requires_capability`, `constrained_by`, `depends_on`, `implemented_by`, `tested_by`, `decided_by`, `supersedes`, `contradicts`, `derived_from`, `affected_by_change`, `learned_from`, `candidate_opportunity_for`, `defines`, `references`; the bootstrap candidate adds lexical `contained_in`.

## Authoring

Write a reviewed, Git-tracked file under `.sensemaking/knowledge/*.json`:

```json
{
  "schema_version": 1,
  "claims": [
    {
      "id": "cap:book-reentry",
      "kind": "capability",
      "statement": "Show the current Book and its working Chapter state when reopening the workspace",
      "authority_kind": "document",
      "authority_ref": "docs/product/book-workspace.md",
      "evidence_refs": ["file:docs/product/book-workspace.md"],
      "epistemic_status": "declared"
    },
    {
      "id": "comp:workspace-session",
      "kind": "component",
      "statement": "Restores the open Book and Chapter when the workspace reopens",
      "authority_kind": "code",
      "authority_ref": "src/workspace/session.py",
      "evidence_refs": ["file:src/workspace/session.py"],
      "epistemic_status": "observed"
    }
  ],
  "relations": [
    {
      "id": "rel:book-reentry-implemented-by-session",
      "subject": "cap:book-reentry",
      "predicate": "implemented_by",
      "object": "comp:workspace-session",
      "evidence_refs": ["file:src/workspace/session.py"]
    }
  ]
}
```

A file contains exactly `schema_version`, `claims` and `relations`; put revision or provenance notes in claim attributes or the session receipt, not new top-level keys. Every claim needs `id`, `kind`, `statement`, `authority_kind`, `authority_ref` and `evidence_refs`. Every relation needs `id`, `subject`, `predicate`, `object` and `evidence_refs` (the source that establishes the relation itself). Run `semantic knowledge-proposal-check` on each file as a **file-scoped mechanical draft preflight** before review; a file that has not passed it is a draft. The selected file and Git-index-tracked evidence are read from the current worktree; other authored packs are read from committed HEAD. The check catches proposed cross-pack identity collisions and incoming relations affected by the proposal, but does **not** validate the staged index, other dirty packs, an entire hypothetical commit or any `knowledge-build` option (notably structural/import modes). A pass is not proof of indexability. If a draft needs to survive another context before review, retain it separately in `artifacts/history/*.json` or `.sensemaking/proposals/*.json`. On a compatible checkout, `semantic knowledge-proposal-check --repo . --proposal artifacts/history/draft.json --destination .sensemaking/knowledge/new-pack.json --json` checks those exact working draft bytes as a new, unoccupied logical pack using the same validator. The destination must not exist in HEAD, the index or the worktree. No file is written, copied, staged, indexed or promoted. The reported SHA-256 identifies the checked draft, not the evidence snapshot. Source-check and review before copying; compare bytes, re-run ordinary preflight at the actual knowledge path and preserve the exact clean-commit build gate. Detached drafts are not reviewed knowledge and remain outside knowledge discovery. Existing pack edits still use the ordinary in-place check. For an actual coupled source-and-knowledge patch, explicitly nominate all changed direct packs with repeated `semantic patch-rehearsal --knowledge-pack PATH` to obtain a scoped joint preflight in a disposable overlay. Independent single-pack passes are not a joint validation; the joint result is not a reviewed snapshot or authority and does not waive the exact committed build. When an agent already has explicitly nominated detached drafts and supporting working files, `semantic knowledge-intervention-draft --file SOURCE#DESTINATION ... --output EXTERNAL.patch` constructs a bounded, mechanically preflighted candidate patch without modifying active knowledge or the active index; it is not admission or permission to apply. After reviewing and committing all intended files, use `knowledge-build` at the exact clean commit with the actual required options; if it fails, reconcile the source state and records instead of treating the preflight PASS as authority.

The example paths are illustrative, not a claim that the documents exist. All `file:` references and authority paths must resolve to legitimate tracked evidence on the target repository before a committed index is built.

### Hard boundaries

- `epistemic_status=observed` requires source-inspected evidence, not a design aspiration.
- **Keep normative authority separate from an observed implementation.** The authored-record parser accepts `observed` only with `authority_kind` `code`, `test`, `document` or `mechanical` (`semantic_architecture/knowledge.py`, `read_authored_claim`). A delegated/owner/policy decision remains a `declared` decision record, even if its chosen guidance or code has been merged; describe the as-built fact separately with an `observed` `observation` and actual source evidence. A hypothetical option is not an observed decision. PR #693 corrected this exact authority/status error in the strategic comparison records after hosted Product Validation rejected it. Do not weaken the parser to accept normative observations.
- A declared decision/status may be a *document observation*, without thereby verifying policy authority.
- `authority_verified`, `semantic_truth_established` and `action_authorized` cannot be author-promoted.
- Evidence must be locally source-linked, currentness-reconciled and properly scoped. Histories and uncertainty are legitimate first-class outcomes.
- A dependency relation must be sourced in actual architecture/code evidence; same-directory placement and syntax-only imports are insufficient.
- Only accepted domain ownership workflows can change target-repository canonical/product state.

## Target domain ontology

A target repository's domain ontology (its concepts, states, rules and boundaries) is expressed as knowledge instances of the existing vocabulary, not as new types:

- a domain noun or distinction is a `domain_concept`; confusable terms use `distinct_from` or `synonym_of` (schema_version 2);
- a user-visible behavior is a `capability` linked to its `component` (with `owned_paths` in v2) by `implemented_by`;
- a product rule is an `invariant` or `constraint`; a placement, naming, dependency or other path-scoped code rule is an `architecture_rule` with `rule_type`, `severity` and `applies_to`;
- states and their transitions are `lifecycle_state` claims linked by `transitions_to`; data passed between components is `flows_to`; meaningful partitions are `layer` and `bounded_context` with `belongs_to`;
- intent is `goal` and `non_goal`; governing choices are `decision` claims cited by `decided_by`.

The version-2 constructs have exact constraints (checked by `knowledge-proposal-check`; source of truth: `semantic_architecture/knowledge.py`):

| Construct | Constraint |
| --- | --- |
| any claim or relation | `epistemic_status` is one of `declared`, `observed`, `hypothetical`, `contested`, `superseded`, `invalidated`. An inference across sources is `hypothetical`, not `derived` |
| `component.owned_paths` | Exact, distinct, tracked repository files; no directories and no globs (list the files). File-level `context-for` matches these paths exactly. A file no component owns can still receive verification relevance from a `verification` claim that names it as `authority_ref` or cites it as `file:` evidence; that link is never ownership |
| `architecture_rule` | `rule_type` is one of `convention`, `dependency_direction`, `forbidden_term`, `naming`, `placement`; `severity` is `warning` or `error`; `applies_to` lists repository paths or globs (scope a directory as `dir/**`; a bare `dir/` matches no file) or is empty with an `applies_to` relation. `dependency_direction` needs `allowed_targets` or `forbidden_targets`; `naming` and `placement` need `pattern`; `forbidden_term` needs `terms`. A path-scoped authority boundary is a `convention`; one without a path scope is an `invariant` or `constraint` |
| `flows_to` | component -> component, with `attributes.carries` naming a `contract` claim. A progression between domain concepts uses `derived_from` or `references` with `attributes.conceptual_relation` |
| `belongs_to`, `transitions_to`, `exposes`, `applies_to` | target `layer` or `bounded_context`; `lifecycle_state` -> `lifecycle_state`; `component` -> `contract`; `architecture_rule` -> `component`, `layer` or `bounded_context` |
| `synonym_of`, `distinct_from` | two `domain_concept` claims |
| `relates_to` | the validator accepts any two claims and requires `cardinality` (`1:1`, `1:N`, `N:M`); ADR 0033 scopes it to domain-concept cardinality. Use `references` with `attributes.conceptual_relation` for one-way or field-level relations |

Areas not yet assessed go in the bootstrap coverage report, not in claims. A new type is justified only through [schema evolution](schema-evolution.md).

## Exploration-assessment retention boundary

Selection-specific retention: a top-ranked portfolio item or convergence
recommendation is **not** a `decision` claim. A genuinely adopted direction
requires an actual actor, authority, typed original target and scope in its
governing source. Reuse [portable convergent-selection guidance](../../strategic-repository-analysis/references/convergent-direction-selection-v1.md)
for that interpretation. Prefer selective `domain_concept` and `source`
references for the ontology; do not invent executable `selects` predicates
or bulk-promote historical inquiry preferences.

When the target repository uses the [portable assessment reference](../../strategic-repository-analysis/references/possibility-assessment-v1.md), a coverage judgment, similarity group or provisional inquiry ranking remains a source-grounded **interpretation**, not a new `opportunity`, `decision` or authorization record merely because it was written. Preserve the full dated report and original expression IDs. Selectively retain a checked `source` record or declared `domain_concept` definition when future retrieval needs it; use supported `references` with attributed evidence. An unchecked relation attribute is not an executable ontology predicate. Promote an independently meaningful future only through the existing ProductPossibility curation and authority rules below.

## Product possibility records

A retained product possibility (a potential future of the product; conceptual model in `docs/semantic-architecture/product-possibility-ontology.md` of the Sensemaking Skills repository) uses existing kinds and predicates:

- an `opportunity` claim with a stable `poss:<slug>` id and `attributes.concept: ProductPossibility`; dimensions (alignment, ambition, horizon, realization) and an append-only `disposition_history` live in attributes. Speculative or synthesized possibilities are `hypothetical` with `authority_kind: hypothesis`;
- the realized ability is a separate `capability` claim linked by `implemented_by`; mechanically observed implementation evidence is an `observation` claim (`observed`, authority `code` or `document`) the capability `references`;
- `requires_capability` only for a genuine prerequisite; `contradicts` for a conflict with a non-goal or decision; `derived_from` for origin; a shared premise is one `hypothesis` claim that each possibility `references`;
- relations without a matching predicate (`extends`, `complements`, `alternativeTo`, weaker enabling) use `references` with `attributes.conceptual_relation`, and every relation records `attributes.establishment` (`inferred`, `ratified`, `hypothesized`);
- cite the record of origin as evidence; cite a curated library only where it is that origin. Evidence matches by file, so extra citations add re-inspection noise;
- construction paths and evidence prerequisites are not possibilities: keep paths in their analyses and prerequisites as `hypothesis` claims;
- classify before retaining: an engineering alternative (implementation approach, repair, refactor or declined responsibility) is not a possibility. It stays in the report or decision history, or becomes an `alternative` claim linked to the reviewed `decision` that declined it. An architecture option is an `arch:` record (next section). A declined responsibility yields a `poss:` record only when the product future it points to is stated apart from the task.

A possibility record is memory, not a backlog item or authorization.

## Prospective reasoning records

Retained architecture options and consequences (conceptual model in `docs/semantic-architecture/prospective-reasoning-ontology.md` of the Sensemaking Skills repository) also use existing kinds:

- an architecture option is an `alternative` claim with an `arch:` id, `hypothetical`, with its target structure, reused capabilities, requirements, comparison and any provisional preference in attributes. A preference is never a `decision` claim;
- a consequence is a `hypothesis` claim with a `conseq:` id, its category, assumptions, mechanism and what would change the decision in attributes; observed premises are `observation` claims it `references`;
- an option `requires_capability` an existing capability it reuses; a proposed change to an existing contract or component is `references` with `conceptual_relation: proposesChangeTo`, never `affected_by_change`;
- `proposesToRealize`, `mayProduce`, `mayEnable`, `alternativeTo` and `challenges` use `references` with `attributes.conceptual_relation`; a possibility produced by a consequence is `derived_from` it;
- construction paths stay in their analyses; cite them as `<analysis path>#PATH-n` in attributes.

Retain only options and consequences that would change a later decision. Once an option is built, anchor it so file-level `context-for` reaches it (reconciliation reference, prospective records bullet). The comparison itself (option structures, transitions, lenses, the provisional preference and its feedback) belongs in an `architectural_synthesis` artifact ([template](architectural-synthesis-template.md)); records cite it as `analysis_ref`.

**After construction, assess the prediction; never rewrite it.** An observed
effect of a built change is a new `observation` claim that `references` the
`conseq:` hypothesis and carries `consequence_ref`, `assessment_status`
(`OBSERVED_CONSISTENT`, `OBSERVED_CONTRADICTED`, `PARTIALLY_OBSERVED`,
`NOT_OBSERVED`, `NOT_YET_OBSERVABLE`, `SUPERSEDED`), `observed_effect` (also
stated literally in the claim statement), `assessed_at_revision`,
`counterevidence`, `claim_ceiling` and `scope`. The prediction, its wording and
any earlier assessment stay unchanged. Anchor the assessment to the component
whose guidance or code produced the effect so `context-for` returns it in
`history`; otherwise its cited files make it a citation candidate. A status is
an attributed observation of consistency, not a decision, a causal effect, a
benefit or a failure, and `NOT_OBSERVED` is not refutation. `knowledge-audit`
reports which predictions have no assessment and which are worth re-inspecting
because their cited bytes changed.

## Exploratory records and fragments

Preserve questions, partial frames, candidate expressions and attributed
judgments in their readable record of origin, including meaningful unknowns
and original identities. Retaining that record does not curate every fragment.

- When finding the record later would help, use a `source` claim about the
  document and its scope. An `observed` document claim describes inspected
  contents; it does not certify the hypotheses within them.
- Use `domain_concept` claims for reusable definitions, with document
  authority and `declared` status. A definition of an exploration role is
  not an instance of that role. Plain `references` can connect a source
  record to the definitions it uses.
- Retain a sufficiently coherent future, structural option or conditional
  effect through the existing `poss:`, `arch:` or `conseq:` conventions
  above when later reasoning warrants it. A fragment can remain unclassified.

Keep the full narrative and source provenance. Apply the target repository's
own retention authority and source paths; framework definitions, cases and
knowledge packs do not become the target's facts. Existing session receipts
may point to authorized retained records through repository-relative
`artifact_refs`; this introduces no receipt field or executable artifact kind.
Specific conceptual meanings stored in attributes still require semantic
review rather than mechanical certification.

## Existing CLI

```bash
sensemaking-skills semantic knowledge-orient --repo . --repository owner/repo --target-ref "$REF" --json
sensemaking-skills semantic knowledge-build --repo . --repository owner/repo --target-ref "$REF" --db /outside/index.sqlite --include-repository-structure --json
sensemaking-skills semantic knowledge-query --db /outside/index.sqlite --repository owner/repo --target-ref "$REF" --operation explain --subject cap:book-reentry --json
sensemaking-skills semantic knowledge-audit --db /outside/index.sqlite --repo . --repository owner/repo --indexed-ref "$OLD_SHA" --current-ref "$REF" --json
```

None of `knowledge-build`, `knowledge-orient`, `knowledge-check-rules` and exact-source `knowledge-audit` reads dirty bytes; each reads a clean committed revision, from the active checkout when it is clean or from a temporary worktree with `--temporary-checkout`. The database path must stay outside target checkout; the generated SQLite file is not a reviewed semantic source. Query results describe declared edges and indexed source, not a validated complete graph.

## Continuous semantic documentation profile
Authored schema v2 accepts the validated `attributes.continuity_v1` profile.
The [execution contract](continuity.md) specifies its fields and producers.
Owner intent uses goal/constraint/non_goal/decision/hypothesis kinds with
explicit role and epistemic standing. Repository state uses lifecycle_state
with typed dimension, stage and standing. Forward stages use decision or
alternative kinds with typed stage, standing, causal consumption,
`alternative_to` and `reconsider_when` fields. Forward-stage alternatives may
carry `previous_state` to supersede an earlier alternative of the same stage.
Fresh-context substantive review findings are developmental states at stage
`review` consuming the reviewed active record; they are not owner ratification.
Existing references, transitions_to, supersedes and derived_from encode
consumption and evolution; forward_stage consumption adds derived_from causal
edges. Pinned Git excerpts must match source bytes; owner attribution is not
authentication.
Historical sources use durable commit pins. Immutable `.sensemaking/evidence/`
files use `file:<path>` pins with `content_sha256` verified against the target
committed tree, so PR evidence survives squash-merge and shallow clones.
The current context and pending queue are projected by knowledge-query
continuity-context, not separately authored. Forward stage records are
projected by semantic forward-render with --check validation.
