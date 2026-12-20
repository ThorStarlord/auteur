# Semantic CLI operations and decision-time context (moved verbatim from the controller)

This reference holds the optional CLI and decision-time guidance that the controller's section 2 used to carry inline. It is conditional: load it when you are about to choose or run a semantic CLI operation, or when a decision needs product context. It is not a mandatory query, stage or lookup, and it grants no authority.

**Decision-time product context (when material).** For an open-ended
repository-wide responsibility, the existing optional
`semantic workspace-query --operation product-outline --include-candidates --json`
can expose reviewed product goals, proposed futures and source-linked
goal-to-implementation routes
*before* selecting work. When returning to one known objective, optionally add
`--subject EXACT_GOAL_ID` to product-outline to retain its focused standing,
broader goals and other explicit references before limits. Inspect those
references in their original roles: a linked milestone, transition hypothesis
or observation is not an achieved goal, dependency or outstanding obligation.
Use ordinary `explain` or source reading when sufficient. Focused omission
counts concern only the nominated goal's projection, not global coverage.
When candidate relationships, realization states or
authored assumptions could change the comparison, add
`--operation possibility-ecology --subject <goal-or-opportunity-id>`; it projects
only authored dimensions and one-hop relations, not a ranking or selection.
When that ecology yields a genuinely new recombination or gap the agent decides
to retain, the optional `semantic possibility record` producer can materialize
the authored synthesis as an unreviewed hypothetical candidate; it does not
generate, rank or select. See `references/possibility-synthesis-v1.md`.
When a consequential choice may be bounded by assumptions, the optional
`semantic possibility contrast` projects agent-authored held/negated scenarios
over the visible candidate ecology and exposes affected, unassessed and
shared-assumption groups; it does not generate, rank or select. See
`references/assumption-aware-prospective-reasoning-v1.md`.
Inspect original sources and actual code; absent routes remain `NOT_ASSESSED`,
not evidence of a missing capability. Use ordinary source
inspection if the CLI is unavailable. This is not a mandatory query, a strategic
ranking mechanism or a step for narrow repairs. See
`references/ontology-first-entry-v1.md` section 2.

**Cross-package architectural inquiry (when material).** For a JS/TS monorepo,
`semantic source-route --repo <checkout> --ref <sha> --from-path <package.json> --to-path <package.json> --manifest-path <intermediate-package.json> --json`
can trace one declared candidate route through explicitly nominated manifests.
Repeat the nomination for additional packages; `--avoid-edge` can investigate
another witness. Distinguish development, peer, optional and ordinary dependency
roles from actual imports, service injection, workspace resolution and execution.
Use original consuming source and actual package contracts to decide what must
change; neither a witness nor its absence settles runtime coupling. This is an
optional source inquiry, not a whole-workspace dependency resolver.

**Local versus shared Godot intervention (when material).** For a change to a
shared script, scene or resource, the existing `semantic scene-resource-uses`
compares explicit `--scene-path` nominations (1..8). On versions supporting
`--scene-scope`, nominate a literal committed directory instead (up to 64
`.tscn` leaf paths, all represented or refuse an oversized scope), e.g.
`semantic scene-resource-uses --repo <checkout> --ref <sha> --scene-scope game --resource-path game/scripts/fixed_isometric_camera.gd --node-property offset --node-property target_path --json`.
`--node-property` retains named single-line authored expressions on the
focused node, not effective values. The named-property observations keep
recognized focus nodes even when none of the nominated expressions are
recognized; use the assessment and witness lines to distinguish one or
multiple recognized expressions, no recognized expression and unsupported
expression. Inspect actual consuming code to distinguish local configuration,
shared implementation and runtime behavior. Scanner issues and unassessed
scenes are not negative matches. No recognized authored expression is not
proof of absence or an established default. Check `--help` for installed-version support; use
direct source inquiry for unsupported versions or formats. No requirement to
use this command for unrelated decisions.

**Prospective authored configuration (when material).** After committed
scene-resource-uses identifies relevant scenes, compose a bounded question
with actual detached patch candidates. On versions supporting the options,
`semantic patch-rehearsal --patch-file <patch> --ref <sha> --scene-focus <scene.tscn> --scene-resource <resource> --scene-node-property <property> --json`
or `semantic patch-rehearsal-contrast --patch-a <a.patch> --patch-b <b.patch> --ref <sha>`
with the same scene nominations compares literal BASE and verified overlay
observations. Nominate 1..8 existing committed scenes, one literal resource,
1..5 property names, and `--scene-project-root` for a nested project.
The project marker must be an unchanged regular committed entry.
Each candidate scene is bound to patch bytes or byte-verified unchanged
BASE; unsupported scans remain NOT_ASSESSED, unavailable identity refuses.
The paired view checks common BASE operands and retains candidate-local
evidence. No automatic scope discovery in rehearsal; no resolved resource
membership, effective defaults, script evaluation, runtime equivalence or
selection. A shared script change can preserve every authored scene value.
Read the actual consuming code and actual changed paths to reason about
intervention scope. For a small decision, direct comparison remains valid.
For a nominated existing .gd resource, supported versions also return
`base_script_defaults` and `candidate_script_defaults`: plain scalar export
defaults alongside explicit scene expressions on directly script-bound
typed nodes. Compare source layers rather than assume a shared-default
edit changes local authored values. A missing scene expression does not
prove that the default survives runtime assignment. Inspect actual
consuming/initializing code, inherited configuration and relevant runtime
evidence separately. The paired view checks the common literal script BASE.

**Prospective product conceptions (when material).** The optional
`--design-claim <exact-id>` (repeat 1..8) on `semantic patch-rehearsal`
and `semantic patch-rehearsal-contrast` exposes the actual candidate-local
authored records and incident relations inside one explicitly nominated,
mechanically preflighted co-design pack per candidate. It supports new
or updated single packs; joint pack sets and code-only candidates are
outside this initial focused mode. Existing `knowledge-intervention-draft`
can construct a knowledge-only patch. For example:

```bash
sensemaking-skills semantic patch-rehearsal-contrast --ref <sha> \
  --patch-a a.patch --knowledge-proposal-a .sensemaking/knowledge/design.json \
  --patch-b b.patch --knowledge-proposal-b .sensemaking/knowledge/design.json \
  --design-claim alt:development-experience \
  --design-claim goal:provisional-development-judgment --json
```

Use actual agent-authored candidate packs and exact BASE. The two sides
retain their own patch/pack identity, preflight, requested record status,
normalized content and direct incident relation counts/omissions.
NOT_IN_SELECTED_PACK may still have incident relations; it is not
global absence. Invalid/unavailable preflight leaves records and
counts NOT_ASSESSED. Same ID does not establish equivalent conception.
No candidate is indexed or accepted. Read the actual intended experience,
conditions and alternatives to make the semantic judgment. Use direct
source comparison where adequate; do not create a pack merely to compare
two simple ideas.

**Committed review of retained possibilities (when material).** During a
committed review, `semantic workspace-review-context --include-candidates`
evaluates explicit `file:`, `claim:` and `symbol:` references inside authored
`revisit_when` conditions and reports `FIRED`, `NO_MATCH` or `NOT_ASSESSED`.
Free text without those references remains `NOT_ASSESSED`. A fired reference
is a reconsideration prompt, not a staleness verdict, selection or
authorization.

**Prospective decision rehearsal (when selecting a possibility).** Before
retaining or building a possibility because it is coherent, easy to justify or
well connected, the optional `references/prospective-decision-rehearsal-v1.md`
procedure tests whether it would change a real beneficiary decision. It
requires a real episode and current decision, a candidate decision, an expected
observation, a failure condition and the added cost; `NO_DELTA` is a successful
outcome. It composes `product-outline`, `possibility-ecology`, `method context`
and the existing hypothesis/experiment/method-trial carriers. It creates no new
record, planner or mandatory stage. A narrow, already-grounded task does not
need it.

**Pre-change source context (when material).** Before changing an unfamiliar or
cross-cutting Python file, the optional `semantic workspace-query --operation
context-for <path> --include-source-relationships --json` adds committed Python
importers, test references and top-level symbols beside the authored ownership,
rules, decisions and verification. Add `--symbol <name>` for direct references,
test functions that mention one top-level symbol, a source-level behavioral
surface (signature, decorators, docstring summary, direct raises/asserts and
definition hash) and guard-derived verification scenario candidates. Scenario
hints are not executable tests or coverage. It reads an exact
committed revision and is syntactic only: importers are not runtime callers,
test candidates are not coverage, and absent entries are `NOT_ASSESSED`. For a
compact pytest candidate set, `semantic verification-plan --repo . --ref HEAD
--path <file> --symbol <name>` merges authored file-level verification records
and direct test functions into deduplicated `pytest_target` candidates and a
suggested non-executed invocation, keeps guard scenarios non-executable, and
states explicit gaps; it does not run or generate tests or establish coverage,
pass status or authorization. See `references/change-context-v1.md`.

When the change is a rename, `semantic refactor-rename --repo . --path <file>
--symbol <old> --to <new> [--patch-out <file>]` previews a verified unified
patch for one top-level function or class: direct imports, unaliased name
references, module-alias attributes and literal `__all__` entries are rewritten
and the patch is applied in a disposable checkout. It fails closed on star
imports, rebinding, dynamic strings/calls and name collisions; `READY` is not
runtime completeness.

This is not a mandatory pre-edit stage or a change authorization.

**Decision-time method precedent (when procedural).** When the choice turns on
an intellectual procedure, or a retained lesson could change the decision, the
existing optional `semantic method context --question "<current decision>"
--repo . --ref HEAD --json` returns authored method candidates with their
scope, conditions, claim ceiling, counterevidence and original outcome. The
same method section can be requested alongside `product-outline` with
`--method-question "<current decision>"` when comparing proposed futures.
On a source version supporting `--index-dir` for direct method context,
select the same private out-of-checkout cache with that option or a
session-level `SENSEMAKING_INDEX_DIR` value; confirm the actual path and
revision in `workspace_index`. On older versions check command help and
use an available indexed or direct-source route instead. Its
`applicability_to_present_task` is `NOT_ESTABLISHED`; inspect the original
sources, current authority and contrary evidence before applying, adapting or
rejecting a candidate. Where the method choice has an observable expected
result, the optional `semantic method trial` workflow can preserve the
predecision commitment and a later result; it does not select the method or
prove causation. See `references/method-trial-v1.md`. A miss is `NOT_ASSESSED`. This is not a mandatory
lookup, a method ranking or a selection mechanism.

**Consequence-informed reconsideration.** When revisiting an earlier option or
provisional preference, the existing `knowledge-audit` `consequence_standing`
section links predictions and assessments to the authored source option and its
preference. Its `decision_links` are evidence, not a reconsideration verdict:
inspect the original option, prediction, analysis and current conditions, then
reaffirm, revise, reopen, investigate or stop. A partial link reports only its
returned consequences; read its member counts before treating it as complete. A
missing assessment is `NOT_ASSESSED`, not refutation. Each assessment keeps its
authored status in `assessment_history`; current standing excludes one only
through a same-prediction `supersedes` relation (or an authored `SUPERSEDED`
status for compatibility), so a historical status is never rewritten to obtain
a current projection. The link's `reviews` expose earlier attributed decision
reviews for the same option. When the review yields a durable judgment, the
optional `semantic decision record` materializes it as a new decision claim
linked to the option, predictions, active assessments and any method precedent;
the option and preference remain unchanged. See
`references/decision-review-v1.md`.

