# Change Context v1

**Status:** optional agent-facing consumer over the existing `context-for`
query. It adds committed Python source relationships to authored repository
context. It does not produce an impact verdict, a change plan or authorization.

## When to use

Use it before a consequential change to a Python file when:

- the file is unfamiliar or cross-cutting;
- authored ownership or rules are sparse;
- the agent needs to know which tracked modules import the file;
- the agent needs to see whether tests directly reference it;
- the defined surface is not yet known.

Skip it for a trivial local edit where direct inspection already settles the
question. It is not a mandatory pre-edit stage.

## Command

```bash
sensemaking-skills semantic workspace-query --repo . --ref HEAD \
  --operation context-for src/sensemaking_skills/<module>.py \
  --include-source-relationships --json
```

The flag is opt-in and currently accepts exactly one tracked `.py` path. It
reads a clean temporary checkout of the exact committed revision, not
uncommitted bytes. Add `--symbol <name>` to inspect one top-level function or
class in that file:

```bash
sensemaking-skills semantic workspace-query --repo . --ref HEAD \
  --operation context-for src/sensemaking_skills/<module>.py \
  --include-source-relationships --symbol <name> --json
```

## Prospective behavioral contract review

When the alternative is an explicit patch, use
`semantic patch-rehearsal --repo . --ref BASE --patch-file PATCH --source-path FILE.py --source-symbol NAME --json`.
Read `candidate_behavior` for paired guard and same-file call evidence
qualified by exact BASE and overlay digests. The optional `--decision-focus ID` includes the retained BASE decision and
its bounded observation routes in the existing full-patch `review`;
inspect its separate working-source overlap for reinspection prompts.
The ordinary nested source
review still reads committed BASE on both sides; it is not a candidate
cross-file consumer scan. Read the separate
`candidate_behavior.changed_file_guard_consumer_context` for direct
import/keyword syntax in other actual changed Python files, qualified by
each side's digest. Inspect unmatched and unmodified consumers and choose
verification obligations separately; the changed-file view does not resolve
package re-exports, binding or transitive effects. An unavailable or absent
side is not an empty inventory, and neither syntax nor application proves
safe behavior.

When the desired improvement is a runtime property (for example import/load
independence, reachability, initialization timing or deferred activation),
compose the scoped source review with the claim-specific observations in
[Evidence and Closure, section 1a](evidence-and-closure-v1.md#1a-design-evidence-from-the-consequential-claim).
Check where the mechanism could already have activated, not just the focal
call. Compare actual consumer behavior under matched inputs separately from
whether the proposed structural change achieved the runtime property. A
candidate guard/call projection is not a substitute for that observation.
Skip the additional lane when runtime behavior is immaterial to the choice.

## Verification plan

When the change question is which existing pytest candidates to inspect or run,
compose the same evidence into one bounded plan:

```bash
sensemaking-skills semantic verification-plan --repo . --ref HEAD \
  --path src/sensemaking_skills/<module>.py --symbol <name> --json
```

The plan merges test targets from `context.verification_refs`,
`symbol_context.test_candidates`, and the separate one-hop package re-export
test candidates into deduplicated `pytest_candidates`
(`tests/test_x.py` or `tests/test_x.py::test_name`), suggests a non-executed
pytest invocation whose function targets are not subsumed by a file candidate,
keeps guard scenarios as non-executable `scenario_candidates`, lists authored
records that did not map to a test file, and states explicit gaps. It does not
run or generate tests, map a guard scenario to an existing test, or establish
coverage, pass status, test analysis, semantic truth or authorization. Authored
verification records remain file-level unless the record itself names a test
node; a candidate target is not proof that pytest collects it, that it exercises
the symbol or that it passes.

When the decision concerns **which test bodies to inspect**, rather than an
invocation, add `--inspection-focus --json`. The focused view separates
returned direct and one-hop package re-export test nodes from other authored
test nodes and broader file candidates, retaining all candidate provenance,
guard scenarios, gaps, and scope disclosures. A focal node may still merit
inspection when its invocation is subsumed by a whole-file candidate. Do not
infer coverage, sufficient inspection, or that broader verification can be
omitted. An empty or bounded focal group does not clear a verification
obligation. Use the ordinary plan when invocation candidates are needed.

When a change may alter an architectural relationship that CI itself
observes, use `--include-workflow-expectations` if available on the
existing verification plan. The literal committed run-block view
requires both filename and symbol text in a recognized step, preserves
assertion-shaped lines in the same step, and accepts up to four explicit
`--workflow-term` context nominations. Read the actual step: co-occurrence
does not show that an assertion applies to the symbol. Do not equate a
fixed-target output comparison with preserved expectations on an evolving
self-repository target. If a legitimate architectural change alters an
implementation-specific assertion, preserve the underlying verification
responsibility and review the changed witness; do not merely remove the
check. Manual source reading remains a valid alternative.

## Committed-change review

When reviewing an actual change rather than planning one, reuse the same
source evidence alongside the existing BASE product and architecture packet:

```bash
sensemaking-skills semantic workspace-review-context --repo . \
  --base-ref BASE --ref HEAD --source-path src/sensemaking_skills/<module>.py \
  --source-symbol <name> --json
```

The focal path must be among the selected review paths; use `--path` for
explicit scope or increase `--max-paths` if it was omitted. The optional
symbol may be omitted. `source_relationship_comparison` pairs exact committed
BASE/TARGET snapshots and reports bounded identity membership (`base_only`,
`target_only`, `both`) for modules, importer/test files, top-level symbols
and, when available, symbol reference files and test candidates. When a symbol
is selected, `symbol_behavior_comparison` also pairs its reported behavioral
surface and lists changed fields such as `signature`, `raises`, `assertions`,
`decorators`, `docstring_sha256` and `source_sha256`. Read the separate
`symbol_guard_comparison` for differing visible guard-condition groups and
their source occurrences. Group membership compares syntax and multiplicity,
not corresponding sites or semantic equivalence. Use
`symbol_guard_consumer_context` to locate explicit keyword syntax at visible
direct or one-hop package-interface call occurrences for the changed guard's
mentioned parameters. Read the caller and guard source before deciding what
the argument means or what verification is needed; this is neither value flow
nor runtime impact. A missing match is NOT ASSESSED. Read each side's original
evidence before judging consequences. `VISIBLE_ONLY` means a list was
incomplete; differences do not establish actual additions or removals. `both`
means observed at both revisions, not unchanged behavior. A `signature` or
`source_sha256` difference is a behavioral-surface signal, not proof of a
semantic behavior change. Absent/non-regular entries and unavailable symbol
contexts are not compared as empty inventories. Authored intent remains
BASE-only. No worktree source bytes, runtime dependency, coverage, change
safety or semantic impact is inferred.

When the engineering review materially depends on a retained Git-authored decision, add `--decision-focus ID` to the existing review command. Inspect the exact BASE decision, direct authored neighbors, bounded observation routes and scoped source overlap together. Follow original evidence and conditions before reaffirming or reopening the decision; multiple routes to one observation do not establish independent support. This is optional evidence preparation, not another review stage or a selection mechanism.

When choosing between two concrete text interventions under the same retained decision and possibility, the optional `semantic patch-rehearsal-contrast` composes independently verified BASE-pinned rehearsals. Inspect actual source and reference differences, including the independently assessed claim sets when nominated. Do not equate matching path sets or reference statuses with equivalent interventions; retain the simpler direct source comparison if it suffices.

## What the output adds

The existing `context` section remains the authored view: ownership,
architecture rules, contracts, constraints, decisions, history, verification
and knowledge gaps. The top-level `source_relationships` section adds:

| Field | Meaning |
| --- | --- |
| `target` | Path, exact revision and SHA-256 of the committed target bytes. |
| `direct_imports` | Import statements in the target, with a `TRACKED` or `EXTERNAL_OR_UNRESOLVED` resolution and a repository path when tracked. |
| `direct_importers` | Non-test Python files that import the target, with line and imported names. The line is the first match; `evidence_refs` lists all matching lines. |
| `test_references` | Test files under `tests/` that import the target or literally mention its path/module. `test_reference_scope` is `FILE_LEVEL`. |
| `top_level_symbols` | Top-level functions and classes, with line, `leading_underscore` and `in_module_all` markers. |
| `leading_underscore_imports` | Names beginning with `_` imported from the target by another file, with importer, line and test/non-test marker. This is a name convention, not proof of privacy. |
| `target_parse_error` | A target syntax/decoding error. The query still returns authored context with `PARTIAL` coverage and empty target-derived imports/symbols. |
| `parse_failures` | Other files that could not be parsed; coverage becomes `PARTIAL`. |
| `coverage_status` | `COMPLETE_FOR_PYTHON_AST` or `PARTIAL`. |
| `truncated` | Whether a list or category exceeded the limit. |
| `symbol_context` | Optional direct references and test candidates for one requested top-level symbol; `null` if not requested or the target could not be parsed. |
| `limits` | Explicit source and claim boundaries. |

`counts` reports totals; the lists are bounded by `--limit` (default 50).

When `--symbol` is provided and the target parses, `symbol_context` contains:

| Field | Meaning |
| --- | --- |
| `definitions` | Top-level definitions with that name in the target file. Each carries a `behavior` surface. |
| `behavior` | Source-level signature, decorators, docstring summary/hash, direct raise/assert statements, exact definition source hash, line range and truncation. |
| `verification_scenarios` | Candidate scenarios derived from direct `raise`/`assert` guards: condition, expected exception/assertion, heuristic input hints, evidence and truncation. |
| `direct_references` | Direct syntactic name/attribute references outside test files, with path, line, kind and target-file flag. CALL rows may include bounded `call_site` keyword expressions, lexical container and source digest. Package-interface CALL rows retain the same syntax separately. |
| `test_candidates` | Test functions or `Test*` methods whose own body directly mentions the symbol, with reference lines. |
| `counts` | Definitions, direct references, test candidates, parse failures, behavior truncation and verification scenarios. |
| `star_import_observed` | Whether a scanned file star-imported the target module. |
| `test_candidate_scope` | `TEST_FUNCTION_LEVEL`. |
| `truncated` | Whether a symbol list exceeded the limit; also propagates to the enclosing source and workspace response. |

If `target_parse_error` is present, a null `symbol_context` means the
requested symbol was not assessed, not that it was absent.
`definitions` is not a stable-API list. `direct_references` is not a runtime
call graph. File-wide alias matching does not resolve lexical scope or rebinding. `test_candidates` is not coverage: a test may exercise the symbol
through a fixture, helper, parameterization or another module without a direct
mention. `behavior` is a source-level reading aid, not a semantic contract:
signature normalization is not type-checking, a docstring is not a complete
guarantee, direct raises/asserts do not cover nested or indirect behavior, and a
source hash changes for any body text edit.

## How to use it in a change

1. Read the authored context first. A missing owner or rule is
   `NOT_ASSESSED`, not evidence that no obligation exists.
2. Inspect each `direct_importer`. A syntactic importer can be a caller, a
   re-export, a test helper or dead code; read it. Check
   `leading_underscore_imports` separately: a name beginning with `_` can still
   be imported across modules, so it is not safe to rename merely because the
   name looks private.
3. Read `test_references` as file-level references, not coverage. An empty list
   means no direct test import or path mention at this revision, not that no
   test exercises the behavior through the CLI or another module.
4. Use `top_level_symbols` to see the defined surface. `leading_underscore` is a
   name convention; `in_module_all` reflects a literal module `__all__` and is
   `null` when there is none or it is dynamic. Neither establishes exported or
   stable API.
5. When changing one symbol and `symbol_context` is available, inspect
   `symbol_context.direct_references` for code that must be updated and
   `test_candidates` for tests that directly mention it. Read
   `symbol_context.verification_scenarios` for direct guard conditions and
   expected exceptions. Conditions preserve enclosing if/elif/else branch
   polarity and include the failed assertion predicate. They are bounded
   syntactic predicates, not full execution paths; suggested inputs are
   heuristic hints, not tests.
   Confirm helper/fixture and re-export paths separately.
6. Compare the code-level view with the authored verification and rules, then
   choose the actual verification. The view never authorizes the change.

## Limits

- Python AST import syntax and top-level definitions only.
- Dynamic imports, `importlib` targets, reflection, monkeypatching, runtime
  dispatch and call order are not assessed.
- Test references are file-level syntactic mentions, not coverage or pass status.
- Re-exports through a package `__init__.py` are not resolved to the defining
  module; an importer of the package may be missing from the target's direct
  importers.
- Symbol references are direct names/attributes. Dotted import chains without
  an alias, star imports, dynamic dispatch, inheritance and runtime calls are
  not assessed. Test helpers, fixtures and indirect parameterized coverage are
  not mapped to test candidates.
- `direct_references` and `test_candidates` are syntactic evidence, not proof of
  execution, coverage, impact or change safety.
- `behavior` and `symbol_behavior_comparison` are source-level surfaces. A
  signature, decorator, docstring, raise/assert or source-hash difference is
  not automatically a semantic behavior change, and an unchanged surface is not
  proof of unchanged runtime behavior.
- `verification_scenarios` covers direct `raise`/`assert` guards only; helper
  validation, decorators, nested functions, local state and runtime behavior are
  not assessed. Suggested inputs are heuristic boundary hints, not proven
  counterexamples or executable tests.
- A target syntax or decoding error is reported as `target_parse_error` and
  `PARTIAL`; target-derived imports/symbols are empty, while the authored
  context remains available.
- Only tracked Python files at the exact revision are inspected; symlink
  sources are refused, and non-Python references and untracked bytes are not represented.
- A missing relationship is `NOT_ASSESSED`, not absence.
- Source relationships do not establish architectural correctness, semantic
  impact or release readiness.

## Evidence ceiling

The consumer establishes that specific tracked Python files contain import
syntax, path mentions or direct guard conditions at the selected revision. It
does not establish runtime dependency, reachability, test coverage, test
correctness, change safety or improved agent decisions.
