# Contributing to Auteur

Auteur is an opinionated narrative-engineering toolkit. This guide covers the
repository's development process. It is not a product manual and not a
substitute for the governing documents.

## Read first

- `MISSION.md` — product scope, out-of-scope-forever, hard invariants.
- `AGENTS.md` — agent behavior, delegation envelope, owner-reserved decisions.
- `FACTORY_RULES.md` — protected files, auto-merge gates, caps, escalation.
- `docs/narrative-architecture.md` — the sole authority for layers, scopes and
  ownership.
- `CONTEXT.md` and `docs/adr/` — current domain context and accepted decisions.

When an instruction here conflicts with a governing document, the governing
document wins.

## Issues and triage

Issues and PRDs live as GitHub issues in `ThorStarlord/auteur`; use the `gh` CLI
from inside the repository. See `docs/agents/issue-tracker.md`.

Use the five canonical triage labels documented in
`docs/agents/triage-labels.md`: `needs-triage`, `needs-info`,
`ready-for-agent`, `ready-for-human`, `wontfix`. Do not invent a parallel
triage vocabulary.

## Proposing a change

- State the product responsibility or defect the change owns, and the evidence
  that it is warranted. Repository size, file length or upstream commit
  distance alone is not justification for a refactor or distribution sync.
- Keep user-authorial choices explicit. Do not silently fill or rewrite the
  story spine or treat generated material as accepted canon.
- Capture approved conceptual decisions in `docs/` before implementing schema,
  analyzer, CLI, or pipeline behavior.

## Validation budget

Follow `docs/engineering/release-qualification.md`.

- **L1 focused validation** is the default and may run freely.
- **L2 targeted integration** requires a named changed boundary or risk.
- **L3 full regression** requires an explicit milestone, stabilization,
  recovery, cross-cutting-risk, or release-candidate trigger.
- Release qualification is a separate exact-SHA event for an explicitly frozen
  candidate. Ordinary development does not create one.

Record exact commands and results. Do not promote “focused tests pass” into
“qualified”, “merge-ready”, or “release-ready”. Classify inherited failures
against the baseline; never report a known baseline failure as passing.

## PRs, review and merging

- Submit a PR with a clear description, the evidence run, and the limits of
  that evidence.
- Human review is required for changes that exceed the auto-merge gates, touch
  a protected file, or need an owner-reserved decision. `FACTORY_RULES.md` §3
  and §5–§6 define the gates, escalation, and the 500-line/12-file cap. Do not
  split a change to evade the cap.
- Never force a stale branch across independently merged work. Re-read current
  `main` and open PRs before merge; reconcile a bounded change onto
  contemporary `main`. Consume overlapping work rather than duplicating it.
- No secrets, credentials, `.env` files, or new external data transmission.

## Validators and vendored skills

- Validator changes need a focused positive case and at least one negative
  fixture proving the failure path. Keep stable error codes and deterministic
  behavior; do not weaken, skip, or delete a test to make it pass.
- The vendored Sensemaking subset is governed by `skills/VENDORED.yaml` and
  `scripts/verify_vendored_contract.py`. Every declared file carries a relation
  to the comparison pin and a normalized SHA-256. Adding or changing vendored
  content is an explicit contract edit, not a sync.
- The vendored `skill-registry.yaml` is an inherited catalog. Only an id marked
  `resolution: vendored` is present and verified by this repository; other ids
  require host installation. It is not the authority for Auteur's supported
  skill set.
- Do not import upstream execution machinery that Auteur does not vendor, and do
  not move the comparison pin as part of an unrelated change.

## Lint reality

`python scripts/check.py` runs the historical full `ruff check src tests` scope.
Current `main` carries inherited Ruff violations in that scope, so the default
command is not a green focused gate. CI selects changed `src/` and `tests/`
Python paths and runs:

```powershell
python scripts/check.py --skip-pytest --ruff-paths <changed-python-paths>
```

Do not suppress the inherited baseline or mass-fix unrelated files. Keep the
changed files clean and say what was and was not run.

## Attribution

This guide replaces the earlier Sensemaking-derived `CONTRIBUTING.md` that was
inherited with the vendored skills distribution at comparison pin
`1458f9210c79336175878b8527ed7ecba1e0b6a3`. The inheritance is recorded in
`skills/VENDORED.yaml`; the earlier file's “Full Fog Path” workflow instructions
are not Auteur's process. Rules retained from that origin — skill frontmatter,
contract evidence, negative fixtures, and boundary discipline — apply only
through the Auteur-owned documents above.
