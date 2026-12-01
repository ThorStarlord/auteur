# Book-development opportunity discovery — implementation evidence

Date: 2026-11-30. Construction baseline: `8cfbfa18fa2b35fdeb089fbb922d39928ad3c2b2`.
Scope: reversible source candidate; not qualified product behavior. Independent of draft PR #662.

## Decision and implementation

Retain the existing discovery owner, persistence, explicit invocation and author-controlled decisions. Add a version-2 optional Book-focused response contract (zero to three existing questions; a cited focused Book development is mandatory), selected from existing Working Book projections with bounded collection quotas and excerpts. Do not infer new question identities, causal relations or author acceptance. The original version-1 question survey remains the default. A focused record's identity, artifact-view digest and projected standing are frozen; changing/unavailable context cannot be silently rebound. The Book-focused result is advisory-only, including when it mentions existing questions; use existing inquiry/development paths with explicit author action. The existing question-centered transfer contract is not widened.

The system instruction asks for a useful next investigation and permits a no-op. This is guidance to a reasoning agent, not an implemented adaptive methodology router or background proactive agent. See design section L in [narrative opportunity discovery](../../design/2026-11-26-narrative-opportunity-discovery.md). The [contextual study](CONTEXTUAL-STUDY.md), integrated by #663, gives an independently retainable same-context creative example, not a product response.

## Evidence actually obtained

| Check | Result | Boundary |
|---|---|---|
| Isolated context helper | 7 checks passed | Exact new Python helper blob, stub Working Book projection owners |
| Presentation helper regression tests | 7 passed, 0 failed | Exact JavaScript helper and test blobs, Node test runner |
| Python helper compilation | Passed | Exact helper source |
| Source review | Completed in this context | Review of contract, projections, owner checks, API and folio wiring; not independent review |
| New owner-level test suite | Written, not executed | Real Auteur checkout and dependencies required |
| New served-browser test | Written, not executed | Real server, persisted records and Playwright required |
| Actual agent discovery and artistic evaluation | Not executed | No independent or autonomous-discovery claim |

Local environment: Python 3.13.5, Pydantic 2.13.5, Node 22.16.0. Files read through GitHub connector, copied into isolated probe directory, checked with `git hash-object` before running. No repository checkout available. GitHub network retrieval had failed in the preceding work; no available workflow dispatch was established. These are not full-checkout results.

At source commit `b9701d630ab29ce040637bec3d1ea1e9139bb0cf`:

- `src/auteur/beginner/studio_architecture_discovery_development.py` blob `a14d77ce79ecdfafab702e1558c6429f9af674f8`: `python -m py_compile`, then a small isolated probe with stub owner projections. Seven checks covered invalid Book identity, selected source authority and identity, selected choice inclusion, omission bounds, unassociated element and clipping, changed identity/artifact, unavailable Book. The helper was not modified by the subsequent folio/test refinement.
- `src/auteur/beginner/browser/studio_atelier_discovery.js` blob `277004e30998d3a146d21855e0b0fe26653d4ccc` and `tests/test_studio_atelier_discovery.mjs` blob `b4edee0d09a360c19ab738a95d1348c04de69687`: `node --test tests/test_studio_atelier_discovery.mjs` from the isolated file tree, seven passing tests. The later folio refinement did not change these files.

The later commit `712267302d07ebaea1a26fe9cfaf62da01fcac47` makes invalid textual Book numbers distinguishable from an omitted focus, surfaces omission counts in the folio, and adds the served questionless advisory journey. Those changes have source review only. The full candidate is not qualified by the earlier narrow checks.

## Required next qualification

Run the smallest warranted exact-head owner/regression slice including `tests/test_book_development_opportunity_discovery.py`, the existing discovery and source-currentness tests, and the new served test in `tests/test_beginner_studio_discovery_browser.py`. Exercise the real Book owner, response identity, stale response preservation, historical readback, empty outcome, v1 behavior and the version-2 presentation/transfer refusal. Resolve failures before code merge under the existing [qualification policy](../../engineering/release-qualification.md). The isolated helper and presentation checks do not waive that policy.

A future authentic creative study should ask the agent to examine Book 8 without supplying the specific refusal scene from #663. Judge evidence coverage and novel useful opportunities; compare cautiously with the contextual example. Neither author adoption nor reader-valued precision is established. Full Series execution, independent critique, L3 and release qualification are deliberately not prerequisites for retaining this source candidate or conducting independent research.
