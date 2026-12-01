# Genre-Grounded Creative Intelligence — vertical slice evaluation

Date: 2026-12-01. Canonical base: b2f71016e04d11a37a8559008c8d56e59538cc24. Code and creative-study head: 71166c781f4f79a68b4d06ea78cdaa7dcf30c98d. Status: implemented draft; component evidence only. Full repository qualification and artistic comparison are pending.

## Decisions and scope

The requested six responsibilities are addressed in a bounded increment: reconciliation in the genre-packs guide; five versioned advisory creative packs; explicit selection in Story Vision; source-bound Architecture/discovery/inquiry/Realization integration; multi-pack composition guidance and a contextual creative study; a progressive-disclosure read-only Studio panel. We reuse existing pack schema/registry, Architecture design context and contextual genre interactions. No new semantic layer, store, accepted genre classifier, parallel generator or canonical mutation. Selection is explicit (one line, up to three packs, no selection by default). The existing single-domain recommendation/acceptance path is not generalized. Existing no-selection request shapes and guidance are intended to remain unchanged.

See [CREATIVE-STUDY.md](CREATIVE-STUDY.md) for three authored comparisons. The pack entries are provisional craft knowledge; the examples are not independent baselines or evaluations of model behavior.

## Executed component checks

Local GitHub DNS resolution prevented a full checkout. The GitHub connector supported exact-file reads, commits and refs but not execution of the complete repository. No paid execution resource or additional credentials were used.

A deliberately reduced local source slice was reconstructed with exact Git blob verification for these files:

- All five YAML resources (fantasy 39df4e4aafbf691bcdca215395b1b50cee7b3740; mystery 19f3350c74c2e7ba53ac5fcc190d8d4ccd8aca7e; horror 1fef6eaf2920a25d08381c8caf840d1a1b04d987; romance 9b6de102aaa2412a97041703bda0f8a8ccbe1fe0; superhero c8d7d1e562591d6fbd324e7e1f6f2d034d591ae0).
- Pack models 8888a970e1115f68a7107d03bc4d591c497a8673, loader 68c9387736f29a104b7b6be5db856bc33d38d794, hashing ddae5b104c88d29b42a4b2bd12ca36d067e5ed8b, registry d8c2e6e3559fcd30d927ef8986b51268ed430452, Studio genre-context module da6d34b8fbe9fe3205966b0540e6699f9cd77095.
- Python test d4f0d5ce4c32bc5b5bc10584c9878abdce5f04d7 and Node test 35965136a54026602fba1b300ad9ef1bd1eb1687.

The reduced slice uses empty package initializers and source excerpts for otherwise transitively dependent legacy modules, not full production imports. Excerpt checksums (FNV-1a over characters): validate_pack_schema 473d7ea1; reconciliation early guard 1c705b2b; evaluate_pack_applicability and recommendation prefix 330ec42e. Only the exercised portions are present; the unrelated legacy paths are not implemented in the reduced slice.

Python 3.13.5, Pydantic 2.13.5, PyYAML 6.0.3, pytest 9.0.2 (outside the repository's dev pin of pytest <9):

- `PYTHONPATH=src python -m pytest -q tests/test_studio_genre_pack_context.py -k 'not registry_exposes'`: 28 passed, 1 deselected, final run 0.44s. Checked resource hashes using the loader's UTF-8 text representation, schema/reference validity, distinct IDs, no-selection cases, invalid selections, all ten three-pack combinations, version/order and capture distinctions. The original erotic_fiction resource was not transferred. The combined original-and-new registry test is consequently unexecuted.
- Separate probe: new registry entries and advisory recommendation/acceptance refusal for each of the five new packs (six grouped checks passed, with actual guarded source excerpts). No original-path acceptance test.
- All ten three-pack projections fit the 40,000-byte bound (regular JSON encoding, observed 29,502–30,821 bytes). Three case contexts were also generated from the verified pack data, with receipts in the creative study.

Node:
- `node --test tests/test_studio_genre_knowledge.mjs`: 3 passed, 0 failed, final run. The exact renderer excerpt, FNV-1a 5de612f7 (3285 characters) matches the full committed studio.js blob d4b9c5a61ca4d432a9328aea860998e7b81fb374. The test reads an excerpt-only file with a sentinel, and executes the renderer with a mocked DOM. Checked preview/material, text-only rendering, deduplication and historical/pending/invalid state separation. This is not browser layout or full application verification.

## Required next qualification

The new owner-lifecycle tests in tests/test_beginner_studio_genre_pack_integration.py and the served browser test in tests/test_beginner_studio_genre_pack_browser.py are committed, **not executed**. Freshness, request compatibility, integration, browser behavior and actual use by a model are not established by the component tests. In a complete checkout of the draft head, with repository-declared dependencies, run at least:

```sh
python -m pytest -q tests/test_studio_genre_pack_context.py tests/test_beginner_studio_genre_pack_integration.py tests/test_genre_packs_erotic_fiction.py tests/test_cli_genre_packs.py tests/test_beginner_studio_architecture.py tests/test_beginner_studio_ontology_context.py tests/test_beginner_studio_realization.py tests/test_beginner_studio_architecture_inquiry.py tests/test_architecture_discovery.py
node --test tests/test_studio_genre_knowledge.mjs
python -m pytest -q tests/test_beginner_studio_genre_pack_browser.py tests/test_beginner_studio_architecture_to_realization_browser.py
```

Verify the filenames at the actual checkout and run the repository's governing qualification workflow for changed boundaries. Reconcile overlaps with existing unmerged contextual Realization, Book-development and adaptive inquiry drafts #662, #664, #670 before integrated qualification. No prior draft, canonical state, or release gate is bypassed. The initial panel is a source-aware knowledge view, not the final contextual graph/inspector design.

The creative benefit requires a separate matched-brief comparison of independent host-agent outputs, with and without selected genre context, and inspection against the intended artistic purpose. The present study is an illustrative, same-agent construction; neither it nor the passing component checks measures literary merit.

## Continuation: node-level genre contribution inspection

Source baseline: `475595e135223ae1e731b2f1f531279e0548dbef`. This bounded increment adds an opt-in Architecture response subtype, captured-item validation, and read-only node/facet inspection. Existing plain output contract and historical empty serialization are preserved by construction. The attribution is the host agent's proposed rationale, not verified artistic reasoning. Existing working revision/apply remains the owner of candidate changes. New owner and mocked renderer regressions are written; full checkout still fails DNS in this workspace, so no full lifecycle or served-browser pass is claimed. Concurrent drafts #662 and #664 overlap studio.js, #662 also overlaps Realization, and #670 changes inquiry; they remain separate pending integration and qualification. No merge or release authority is exercised.

### Executed bounded checks and follow-up presentation

Code commit `f5f174c8f4fcda0a8a0179210579e947e3b64b01`: Python 3.13/Pydantic 2.13.5 isolated execution of exact source excerpts (FNV-1a contribution model/validator `3a2eefc9`, node models `1cd25d10`) passed 21 behavior checks: valid source, missing/invalid/incorrect-section reference, duplicate, whitespace, enum, per-node and aggregate bounds, and omitted-field/base-node serialization. Node v22 isolated mocked DOM execution of the then-current renderer (FNV-1a `890c69ac`) passed eight assertions for captured identity, mismatch/missing context, no attribution, and text-only display. These are excerpt tests, not full owner or browser runs. The follow-up changes the renderer to include source description, adds Full Architecture and revision presentation, and adds a release/history owner test. The follow-up's new tests must still be run; the earlier renderer result does not qualify the changed source.

Follow-up code/test commit `727e78cd81bf3fed9f4c1ca8252363bfa0c6bd56`: the exact latest combined renderer excerpt (FNV-1a `ea520ef8`, 3931 characters; committed studio.js blob `c272107f8c28ca77e101cad2550d0b2ada9aab90`) ran under Node 22.16.0 with a synthetic DOM. **18 assertions passed**, covering exact captured source, mismatched or missing source, text-only display, full-view section, absent contributions, unchanged revisions, removal/addition, and changed captured hash with identical attribution. The Python excerpt probes were rerun and all 21 passed, with both checksums unchanged. This does not exercise the enclosing browser controller or actual owner persistence. The newly committed integration and Node test cases are not claimed to have run as repository tests. The complete checkout is still blocked by DNS, and no PR workflow run was returned for the first continuation head. Next gate: reconcile all related drafts, run repository L1/L2 and an actual host-agent matched-brief comparison with the opt-in contract; verify Full Architecture and revision presentation in served Studio. Keep the claim at source construction plus exact-excerpt component evidence.
