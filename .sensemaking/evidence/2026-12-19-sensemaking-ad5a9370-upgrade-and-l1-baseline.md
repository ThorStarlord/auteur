# Sensemaking ad5a9370 upgrade, pack compaction and hosted-L1 baseline repair (2026-12-19)

Target base: `96b8ec46211d5d658fde9af37175cbb7550d2c9c` (main after PR #865).
Tool source: `ThorStarlord/sensemaking-skills` at `ad5a93701cb3da3af221153f67e586275006d396`, installed from a fresh read-only clone; the tool repository was not modified.

## Skill/CLI alignment

The shared user Skills root refused `setup-skills --update` (13 divergent, unrecorded copies). Following the tool's own guidance, Skills were installed project-scope into `.claude/skills` with `setup-skills --target claude --scope project`. `skill-compat --scope project` reports `COMPATIBLE: using-sensemaking ... installed from ad5a93701cb3da3af221153f67e586275006d396`; installed Markdown has 0 broken relative links.

## Pack compaction

`semantic continuity-compact` removed only copied `relations[].evidence_refs` lists:

- `forward-stages.json`: 486,544 -> 241,731 bytes; 38 claims, 346 relations unchanged.
- `adaptive-selections.json`: 123,941 -> 57,810 bytes; 7 claims, 80 relations unchanged.

All claim ids, pins and `verify_pins` are unchanged. The existing seven renders were unchanged at the compacted head; `docs/owner-decision-brief.md` was added via `semantic owner-brief-render`.

## Hosted-L1 baseline repair (test maintenance only)

- Three beginner test modules imported `playwright.sync_api` at module import; hosted L1 collection failed (run 50458844975). They now use `pytest.importorskip`; browser tests still run where Playwright is installed, and the non-browser test in `test_beginner_studio_server_load_reliability.py` runs without it.
- `test_beginner_premise_to_chapter2_simulation.py` and `test_beginner_synthetic_walkthrough_claims.py` were stale: P15 (`4ef3305d`) deliberately made the derived Blueprint an explicit `seed-blueprint` step before Chapter work, with its own tests asserting it. The tests now perform that step and assert it is the single primary action before the original outline assertions. Not a product defect.

## Fresh-context substantive review

An independent fresh-context reviewer verdict: reviewed; no High or Medium findings. Low: the brief's "two failing Series tests" sentence refers to the earlier Series pair, not these Beginner tests; importorskip makes missing Playwright a skip rather than a failure (intended trade-off).
