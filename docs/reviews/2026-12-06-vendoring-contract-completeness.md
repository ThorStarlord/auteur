# Auteur × Sensemaking — vendoring contract completeness (2026-12-06)

> Follow-up: the handoff identity adoption and registry/artifact changes are
> recorded separately in
> [selective modernization — handoff](2026-12-06-selective-modernization-handoff.md).
> This note remains the evidence for the contract-completeness package at
> `87e5ef76`.

## Decision

Complete the existing curated-vendoring contract so it is complete at file
level for the declared curated surface and self-verifying offline. Do not move
the pin, sync vendored content, or import Sensemaking machinery. This is the
next intentional update after the 2026-08-15 canonical baseline; the baseline
itself is unchanged. Completeness is scoped to the declared `content`
inventory; inherited Sensemaking-derived files outside it (notably root
`CONTRIBUTING.md`) are not covered and remain an owner governance decision.

## What changed

- `skills/VENDORED.yaml` schema 2: `verifier`, `source.comparison`, a complete
  `content` inventory (75 paths, each with a relation and normalized
  `sha256`), a revalidation trigger for retained deviations, and
  `auteur_owned_paths` for `scripts/probe-repo.py` (which was previously
  described in `retained_legacy_deviations` without being governed by the
  contract).
- `scripts/verify_vendored_contract.py`: declared-path presence and digest
  matching, per-skill file-set equality, excluded-path absence,
  duplicate-YAML-key rejection, verifier-path existence, and retained
  disposition consistency.
- `tests/test_vendored_contract.py`: focused failure-path coverage, including
  a CRLF/BOM normalization case.
- The manifest now names the real verifier (`scripts/verify_vendored_contract.py`)
  and the verifier checks that path exists; the previous hyphen reference
  named a file that was never invoked.

No vendored skill/script content changed. No pin move, no dependency,
packaging, or protected-file change.

## Dated comparison evidence

Method: per-path normalized content comparison (strip one UTF-8 BOM,
CRLF → LF) of each declared path against `<pin>:<path>` in
`ThorStarlord/sensemaking-skills`. `origin/main` at comparison time was
`6a0a5c688d8fca34c8fcbc94d85e3308e09d3bea` (commit dated 2026-12-05, fetched
for this comparison on 2026-12-06), 3,681 commits ahead of pin `1458f921…`. Pin version is 0.2.2; upstream head version
is 1.0.0rc5.dev0. The earlier "2,538 commits behind" figure matched the stale
checkout `9ae5338b`, not fetched `origin/main`.

| Category | Declared | identical_to_pin | differs_from_pin | absent_from_pin |
|---|---:|---:|---:|---:|
| skills | 51 | 17 | 13 | 21 |
| scripts | 22 | 6 | 10 | 6 |
| framework docs | 2 | 0 | 2 | 0 |
| total | 75 | 23 | 25 | 27 |

The earlier 9/19/11 figure covered only the original 39 declared paths; it is
a subset of these full-inventory figures.

`relation` is the measured content relation to the anchor. It is **not** a
disposition, approval, freshness claim, or support claim. `absent_from_pin`
mostly reflects pre-pin identity renames rather than post-pin removal:
`workflow-orchestrator` → `workflow-planner` landed 2026-05-19
(`051b915a`), and `prompt-handoff` → `handoff` landed 2026-05-21
(`d77ccef5`); neither old identity exists at the pin or at current main.

Digest normalization is mandatory because Auteur runs Windows and Linux CI: a
raw-byte digest would fail on checkout line endings. `content_sha256` strips
one BOM and converts CRLF to LF, and the CRLF/BOM equivalence case is tested.

## Why record drift, not reconcile it

Auteur's copies are an older, smaller local fork: the local
`_validator_utils.py` exposes 8 of the pin's 16 helpers, and the vendored
validators lack post-pin contract changes — `validate-artifact.py` gained
`--json` and the unified error envelope on 2026-09-08 (`16628a96`);
`validate-brief.py` gained `--probe-report`/`PROBE_REPORT_NOT_FOUND` on
2026-08-31 (`b79bb295`). A sync would change live gate behavior, so it remains
a separate owner-authorized migration.

Bounded upstream delta (evidence for "record, not reconcile", not gate input):
artifact ids 38 → 61 (+23, 0 removed); the observed changed common field sets
are `repository_sensemaking_brief` (`recommended_workflow_id`
required → recommended, 2026-09-04 `f38e5e05`) and
`workflow_orchestration_plan` (8 recommended machine fields added, including
installation availability and execution status); skill-registry ids 44 → 69
(+25, 0 removed) against fetched `origin/main` (the earlier +13 figure
matched the stale checkout). This is a spot-check over the three
section/machine-field lists, not a complete contract diff.

## Discoverability limit

The vendored `workflow-orchestrator/references/skill-registry.yaml` declares
39 skill ids, all with `requires_installed_skill: true`. 27 are not vendored;
3 vendored skills are not registered (`data-access-layer-auditor`,
`setup-sensemaking-skills`, `workflow-orchestrator`); `handoff` and
`prompt-handoff` both map to the `prompt_handoff` artifact, and `handoff` is
not vendored. The flag is not read by any Auteur code (`validate-repo.py`
checks `availability.type` only), so the registry is an inherited catalog, not
an installability proof or Auteur's supported-skill authority. This contract
governs the file's content but does not rewrite it; the
workflow-orchestrator/handoff migration stays deferred.

## Why Auteur owns this verifier

No integrated Sensemaking capability verifies a curated vendoring contract
end-to-end: `repo-sensemaker`'s drift probe does not prove pin, completeness,
or provenance, and `repository-semantic-steward` only makes claims traceable.
The pattern is nevertheless upstream's own distribution discipline — per-path
digests with BOM/CRLF normalization plus completeness — documented in
upstream `docs/product-management/upstream-provenance.md`, with
`INSTALLATION.md` install records binding digest, version, and source. Auteur
implements the ledger locally rather than importing Sensemaking ADRs, STATUS,
release tiers, or support claims.

## Claim-versus-evidence

| Claim | Status | Evidence |
|---|---|---|
| Contract covers the declared curated surface | VERIFIED | 75 content paths; per-skill file-set equality; real tree clean |
| Every Sensemaking-derived file is covered | NOT CLAIMED | Root `CONTRIBUTING.md` is inherited and outside the contract; governance is owner-reserved |
| Recorded digest matches local content | VERIFIED | normalized sha256; CRLF/BOM test |
| Excluded machinery stays absent | VERIFIED | 4 exclusions; real tree clean |
| Retained dispositions are coherent | VERIFIED | absent components have legacy entries; `probe-repo.py` is Auteur-owned outside the contract |
| Pin is a comparison anchor | VERIFIED | recorded SHA, dated head/behind/version, 23/25/27 relations |
| Upstream equivalence or freshness | NOT CLAIMED | CI is offline; relation is dated evidence |
| Semantic equivalence of validators | NOT CLAIMED | local fork; post-pin CLI changes absent |
| Registry installability | NOT CLAIMED | 27 ids uninstalled; flag unread |
| Local content unchanged since recording | LIMIT OF DIGESTS | digests prove local content only; they cannot prove upstream equivalence |

## Validation

- `python -m pytest tests/test_vendored_contract.py tests/test_check_script.py -q`
- `python scripts/verify_vendored_contract.py` → `VENDORED CONTRACT: OK (75 declared files: 27 absent_from_pin, 25 differs_from_pin, 23 identical_to_pin; excluded absent)`
- `python scripts/check.py --skip-pytest --ruff-paths tests/test_vendored_contract.py`

The verifier is offline; moving the pin or changing an upstream identity
requires re-running the recorded comparison method and re-checking every
retained deviation (see the manifest's revalidation trigger).
