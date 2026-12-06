# Selective modernization — handoff identity (2026-12-06)

## Decision

Vendor the modern `handoff` skill from the canonical comparison pin and keep
`prompt-handoff` as an explicit legacy alias. Do not move the pin, sync the
whole distribution, or import the upstream execution scripts. This is the first
selective modernization recorded in `skills/VENDORED.yaml` schema 3.

## Exact upstream source

- Pin: `1458f9210c79336175878b8527ed7ecba1e0b6a3` (`source.revision`).
- `skills/handoff/SKILL.md`: blob `edc97977d65c377b2eae62c259b0b47533cd99ff`.
- `skills/handoff/agents/openai.yaml`: blob `71dbc612b7b2738bdfdb2c41e1d43cf1438f4e16`.
- `skills/handoff/references/prompt-handoff-template.md`: blob `d4e4036d86e633c1d8cb1fd4090e4c7a0f87330e`.

The two support files are content-identical to the pin after BOM/CRLF
normalization. `SKILL.md` is recorded as `differs_from_pin` because of the one
intentional deviation below.

## Intentional deviation

The pin's `## Execution Protocol` section is omitted. It instructs
`scripts/run-ledger.py`, `scripts/create-artifact.py` and
`scripts/validate-and-record.py`, which Auteur does not vendor and must not
duplicate. Auteur's orchestration runtime owns artifact paths; importing those
scripts would create a second path owner and repeat the recorded
path-recompute failure mode. The deviation is machine-recorded in
`modernization.intentional_deviations`, and no upstream script is imported.

## Compatibility contract

- Artifact: `prompt_handoff`; `consumed_by: external_agent`; the canonical
  producer is now `handoff`.
- `prompt-handoff` remains vendored and resolves the same artifact as a
  documented alias. The three workflow steps that still named it were migrated
  to `handoff`; the alias remains for historical artifact compatibility and
  removal is a separate owner decision.
- `skills/workflow-orchestrator/references/skill-registry.yaml` now marks 15
  vendored ids with `resolution: vendored` and states that any id without that
  marker requires host installation and is not verified by this repository.
  `workflow-orchestrator` remains the documented unregistered legacy exception.
- `scripts/validate-repo.py` now requires and checks the three `skills/handoff`
  paths in addition to the retained `prompt-handoff` paths.

## Retained and deferred identities

- Retained: `prompt-handoff` (legacy alias), `triage`, `tdd`,
  `data-access-layer-auditor` (no capability change in this slice).
- Deferred: `workflow-orchestrator` → `workflow-planner`. Auteur keeps the
  vendored `workflow-orchestrator`; upstream's `workflow-planner` remains an
  excluded path, not a vendored replacement. Live references remain, and
  migrating them changes the gate's hardcoded paths, so it is not part of this
  bounded slice.
- Deferred: repo-sensemaker/probe-engine modernization, post-pin
  `change-impact-analysis`, and `validate-artifact --json`.

## Claim-versus-evidence

| Claim | Status | Evidence |
|---|---|---|
| Handoff is vendored from the pin | VERIFIED | three content entries, blob SHAs, manifest digests |
| Deviation is explicit and script-free | VERIFIED | `modernization.intentional_deviations`; no imported script |
| One canonical artifact producer | VERIFIED | artifact contract `produced_by: [handoff]`; alias recorded |
| Registry markers match the checkout | VERIFIED | focused discoverability test; 15 markers |
| Workflows resolve an installed identity | VERIFIED | 13 `skill: handoff` steps, zero `prompt-handoff` |
| Repo validator covers the new skill | VERIFIED | required paths and template headers added |
| Upstream execution semantics preserved | NOT CLAIMED | the Execution Protocol is deliberately omitted |
| Byte-identity with the pin | NOT CLAIMED | `SKILL.md` differs by the recorded omission |

## Validation

```text
python scripts/verify_vendored_contract.py                      # OK, exit 0
python -m pytest tests/test_vendored_contract.py tests/test_skill_registry_discoverability.py tests/test_check_script.py -q   # 45 passed
python scripts/check.py --skip-pytest --ruff-paths tests/test_vendored_contract.py tests/test_skill_registry_discoverability.py   # exit 0
```

`scripts/` is outside the Ruff selection in `.github/workflows/validation.yml`
(CI collects `src/*.py` and `tests/*.py` only). Pointing Ruff at the modified
`scripts/validate-repo.py` reports 23 inherited `W293` findings that are
identical on untouched `origin/main`; they are not introduced here and are not
mass-remediated in this slice.

The verifier remains offline; it validates declared shape, presence, digests and
dispositions, not upstream equivalence.
