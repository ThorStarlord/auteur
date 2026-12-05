# Post-Draft Beginner Continuation — Targeted Integration Record

**Reconstruction base:** `main @ d7966dc3250970d0c5f435af162263cea93eeb78`  
**Reason for reconstruction:** historical PR #245 was 268 commits behind current
`main` and could not be merged safely. The bounded capability was rebuilt
additively on the contemporary Beginner Workspace contracts.

## Implemented boundary

- artifact-derived post-draft review projection;
- matching validation evidence and bounded plan-alignment projection;
- stale-upstream detection from draft metadata;
- noncanonical retry/editing handoff;
- explicit acceptance delegation to the existing chapter owner;
- durable acceptance receipt with crash/replay reconciliation;
- accepted chapter outcome and next-chapter context projections;
- contextual Chapter N -> N+1 planning;
- explicit Structure-vs-accepted-state divergence reporting;
- chapter-owned scene-plan projection;
- local JSON endpoints and browser actions.

## Authority boundary

The Beginner layer does not directly create `final.md` or mutate
`bible.json`. Acceptance is delegated to the existing chapter acceptance
handler. Derived planning, review, revision handoff, and browser state do not
become canon merely because they are deterministic or persisted.

## Validation intent

This package is an ordinary development integration. Its required evidence is:

1. exact-head L1 for the new/changed focused tests and repository verification;
2. named L2 coverage for review -> revision handoff -> explicit acceptance ->
   replay reconciliation -> accepted outcome/context -> Chapter N+1 planning;
3. no L3 or release-qualification claim unless separately triggered.

A missing or incomplete L3 run must be recorded as incomplete/deferred evidence,
not as a failure and not as a pass.

## Optional longitudinal artistic context — development candidate, 2026-12-04

The [paired-manuscript research](https://github.com/ThorStarlord/auteur/blob/bb7c43ed502e931065cfd9b271097319160e6d30/docs/creative-knowledge/progression-fantasy/artistic-realization-and-revision.md) identified the value of a particular earlier passage in a later payoff. The actual baseline `author_context.py` Git blob `8f71261e99a83559bb8add49739d6bf36baa1856` was recovered byte-for-byte and executed with Python 3.13.5: for a Chapter 7 outline about recognition/dread, the original composer selected Chapters 6 and 5, indexed but omitted the Chapter 1 expression containing the distinctive earlier sound, and had two unused slots. This is a reproduced context-delivery limitation under a constructed fixture, not an observed reader or model failure. The four Chapter owner/Bard modules and existing two context/owner test files have identical blobs on main `b2f71016e04d11a37a8559008c8d56e59538cc24` and integrated candidate #674 `1c437b2480a848d9261d7b10b5816f2069009875`.

Selected bounded change: add two optional request parameters to the existing `compose_author_context`, `build_contextual_chapter_plan` and `prepare_chapter_generation` route. Do not add a retrieval service, motif registry, prose ontology, new Pack, global style mandate or canonical artifact.

- `selected_expression_refs`: exact project-relative refs from the existing accepted prior Chapter Expression evidence index. At most four distinct refs, in explicit selection order; they take precedence within the existing four-Chapter cap. Remaining slots use the existing recency/lexical ranking. A selected ref must resolve uniquely to readable accepted prior prose in the current project. Missing, future/current, duplicate, ambiguous or otherwise unqualified selections fail closed. Never use these strings as arbitrary filesystem paths. The composer resolves them only against the already supplied accepted-expression records.
- `artistic_goal`: optional nonblank request-specific direction (at most 2,000 characters). It belongs to the existing planning-context bucket, not accepted events, state, genre, authorial commitment, or a new critic finding. The Bard receives contextual guidance to realize the requested experience without silently changing established facts, POV, outline or contract. No automatic assessment of quality.
- With neither option supplied, the existing packet, ordering, prompt, receipt shape and behavior stay unchanged. The selected prose is full existing Chapter text, not a semantic summary or new excerpt format; the existing cap is a chapter-count cap, not a token/byte limit.
- Host-agent preparation records nondefault selections and aim in its existing receipt. The rendered request includes selected text and intent, so the existing source fingerprint changes if a selected source or aim changes. Completion reconstructs the selection from that same receipt and rejects stale or unavailable source before writing Working prose. Reusing a command with changed inputs must not silently replace its request; a new command is required. Old receipts lacking the optional fields still use the old default path. Completed response replay retains its existing behavior.
- An active agent can inspect `plan.context["author_context"]["evidence_index"]["accepted_expression_refs"]` and prepare the existing owner with selected refs, e.g. `prepare_chapter_generation(root, 7, command_id="recognition", selected_expression_refs=["chapters/01/final.md"], artistic_goal="Let recognition of the earlier sound generate tenderness and dread without resolving its cause.")`. This is an opt-in Python owner surface, not new browser/CLI wiring. The same planning context can be supplied to the existing Bard rewrite renderer with a prior draft and critic findings; no separate native revision owner is introduced.

The product commitment is delivery of known prior prose and a selected artistic aim through existing provenance/freshness boundaries. It is not automatic discovery of the best literary callback, artistic superiority, independent generation, or release readiness. Connected qualification #673 remains separate. Evidence of actual artistic effect requires genuine generation/revision and review using the real owner-prepared request, without leaking prewritten answers into independent contexts.

### Returned evidence and reentry

Candidate source at `025a410800adc6a3db163f7ff3a5809ef404cfb7` (subsequent change to this record only). Python 3.13.5, pytest 9.0.2. The full checkout was re-attempted in this session: `git ls-remote https://github.com/ThorStarlord/auteur.git HEAD` failed with "Could not resolve host: github.com"; no installed Auteur or local checkout. Exact #674 pull-request Actions runs: zero at inspection. No connected agent launch/dispatch surface was available. The existing connected issue #673 remains open.

| Boundary | Actual evidence |
| --- | --- |
| Original composer | Exact baseline blob executed; seven-Chapter synthetic fixture selected 6, 5 and omitted 1 despite an unused slot and an indexed source. |
| Corrected composer | Exact Git blob `951f66f4dddc7c87876d6416c945ee1fc3987d75`, exact repository test blob `e63996c30396b377708a6f9d7c9d630f61a18744`; isolated namespace-package import with no production-function substitutes. **22 passed** (four retained tests, eighteen added cases). First run was 20 passed / two failed: the new parameter was shadowed by the computed selected set, affecting legacy selection metadata and explicit ref reporting. Fixed in `025a410800adc6a3db163f7ff3a5809ef404cfb7`; reran the entire focused file. |
| Default compatibility | Two actual baseline-vs-candidate serialized packet comparisons equal; original module blob `8f71261e99a83559bb8add49739d6bf36baa1856`. |
| Bard renderer | Exact old/new blobs `50a36af817e64a1a2a6deb6f14b51fefe0d909b5` / `54ecc9057e7c140c1de1a0bc0ba6b395944dbabb`; actual formatter module `6b6298b563245dbab4253e6258c96c451ad7a610`. Four old/new default prompt pairs identical (draft/rewrite with default context or no context); two opt-in rendering cases delivered exact prior prose and requested aim with the noncanonical instruction. These six custom comparisons used fixture data objects and type-import shims for absent StoryBible/StoryBlueprint/LLM dependencies; actual rendering/formatters executed, no Project or model invocation. They are not six additional repository pytest cases. |
| Existing owner handoff | Source readback confirms both options forwarded through `build_contextual_chapter_plan`, conditional receipt fields, and reconstruction before completion's existing fingerprint check. Six new actual-owner regression cases in `tests/test_chapter_generation.py`, one Bard rewrite test in `tests/test_bard.py`; **not run** without full checkout. No owner lifecycle or stale-response integration pass claimed. |
| Artistic effect | No generated chapter, independent review or native live journey. The component evidence establishes mechanical delivery of context only, not recognition of opportunities or improved literature. |

Baseline and candidate selected context (same fixture and same outline): default chapters 6, 5; with explicit selection chapters 1, 6, 5. The earlier chapter text was returned unchanged as accepted Expression, and the separately supplied goal retained planning-context authority. No inferred relation, extra cap, altered accepted history/state, or new persistent narrative artifact was needed.

**Next connected action:** use the independent draft feature checkout, verify its exact head, then run the actual repository tests with the normal package and fixtures:

```sh
PYTHONPATH=src python -m pytest -q tests/test_beginner_author_context.py tests/test_beginner_contextual_continuation.py tests/test_chapter_generation.py tests/test_bard.py
```

Run the governing repository/ordinary development checks and the named changed Chapter-owner boundary per AGENTS.md. On a disposable author-owned project, use actual kept chapters and current outline, inspect the source index and prepare the opt-in request through the existing Python owner. Return a genuine host-agent response through the existing completion path; inspect the rendered prior text and goal, the Working draft and exact accepted-source preservation. For a meaningful artistic comparison, keep source and intended events the same and compare default vs selected context with matched fresh generating contexts where practical. Use a new command if the selected source or aim changes; exercise stale refusal with a disposable source. The goal is to learn whether known historical text and explicit artistic direction suffice, not to favor the new route in advance. Distinguish failure of context delivery from failure of literary judgment. The existing broader #673 qualification remains separate; don't mark it complete from this narrow feature or include prior authored answers in generating contexts.

This candidate is reversible, opt-in, based on main independently of the manuscript and Pack drafts. Do not merge or claim product readiness without the actual required evidence and repository authority. No browser selection control, automatic search, passage-granularity retrieval, token budget enlargement, new Pack or default prompt change was selected.

## Agent-native Chapter command bridge — development candidate, 2026-12-05

The previous opt-in Python owner has no direct Chapter generation command in the root CLI, Studio server, or existing module. The combined candidate exposes the existing owner as a small module CLI, following the Studio bridge pattern. No new generation, review, persistence, acceptance or provider owner is created.

From a connected checkout, with its src directory on PYTHONPATH and an actual disposable project with accepted blueprint, Bible, earlier kept chapters and the current outline:

```sh
python -m auteur.beginner.chapter_generation --project PROJECT --chapter 7 inspect
python -m auteur.beginner.chapter_generation --project PROJECT --chapter 7 prepare --command-id recognition --expression-ref chapters/01/final.md --artistic-goal "Make the earlier sound a moment of recognition."
python -m auteur.beginner.chapter_generation --project PROJECT --chapter 7 complete --command-id recognition --response-file RESPONSE.json
```

Inspect returns the actual source index and selection metadata; it does not prepare a request or write prose. Prepare returns paths and identities from the existing owner, including the exact request SHA and fingerprint. Read that request, return a genuine matching host-agent response envelope using the existing response contract, and submit that file. Complete returns the existing Working draft result. It never generates a response envelope for an agent, calls a provider, applies a review, or accepts canon. Repeated refs are passed unchanged to the existing selector; invalid input and stale responses retain existing fail-closed behavior, surfaced as a nonzero exit. Default preparation retains existing context behavior. Use a new command ID for changed context. No root CLI or browser wiring is required for this explicit agent route.

This is a reversible source-level usability increment, not native journey evidence. Three focused real-owner CLI tests are included in tests/test_chapter_generation.py: inspect/prepare/complete with explicit source and aim, invalid source refusal, and stale-response refusal. The current connected environment limitation remains; do not count authored tests as passes. Run the existing Chapter owner test file and relevant L1/L2 in a connected checkout when making a merge claim. Independent reader assessment and a release qualification are not prerequisites for ordinary development.

### Artistic revision of a specific Working draft — development candidate

The Chapter bridge now optionally prepares a rewrite of a particular existing draft, using the same owner and Bard renderer rather than a second revision engine. This is an author-directed literary revision, not a claim of critic rejection. Existing critique-driven Bard callers and default Chapter requests retain their original contract.

```sh
python -m auteur.beginner.chapter_generation --project PROJECT --chapter 7 prepare --command-id recognition-revision --revision-draft-version 1 --expression-ref chapters/01/final.md --artistic-goal "Let the earlier sound produce tenderness without changing the event."
python -m auteur.beginner.chapter_generation --project PROJECT --chapter 7 complete --command-id recognition-revision --response-file RESPONSE.json
```

The explicitly selected positive draft version resolves only to the current Chapter's existing project-local `draft_vN.md`. A nonblank artistic goal is required. The prior draft is supplied as Working, not accepted, prose; its exact relative source, version and byte SHA-256 are included in the request's contextual data. Earlier accepted Expression refs retain their separate authority. No arbitrary input filename, implicit latest-draft substitution, invented critic finding or inferred acceptance is allowed. The existing request fingerprint binds the draft identity/bytes, rendered text and aim. The receipt retains the explicit version; completion reconstructs the original input, so changed or missing draft content or a changed selection refuses an outstanding response. Choosing an older existing version is deliberate and not an implicit claim that it is the latest. A successful complete writes the next Working draft and records the source version in existing draft metadata. The source draft, kept final and accepted Bible/blueprint are not replaced. Completed replay retains the prior owner's idempotency semantics; it does not re-evaluate a finished historical result.

The specialist consultation is still agent-native: use a relevant source section to determine the artistic direction, not to manufacture accepted events or claim that the entire reference was injected into the request. Existing post-draft review, divergence handling and author acceptance remain separate. No new registered Pack, automatic retrieval or publication. The added tests cover actual owner prepare/complete and refusal cases; connected execution remains outstanding, so this is a source-level development increment.

### Chapter directory ownership correction — 2026-12-05

The integrated Chapter owner already resolves an existing unpadded Chapter
directory when its padded counterpart does not exist. However, the original
`Project.chapter_dir` always creates the padded directory. A revision of
`chapters/6/draft_v3.md` can therefore reserve version 1 and write to
`chapters/06/draft_v1.md`; the newly created directory then takes precedence
and hides the original revision source from the owner. This is a concrete
read/write ownership inconsistency, not an artistic-judgment failure.

Reproduced using connector-readback excerpts from integrated
`2fe5a6ec8ab5f607ee111363dd7460743619a23a`: Chapter directory reader (247 characters,
FNV-1a b43b789e), Project directory writer (154 / 5fa4d92a), version/write
methods (901 / d9b3edde), and Working revision-source reader (1,023 /
1f8020a1), executed against disposable files. A minimal Project instance
supplied only its root path; no full package, preparation or completion
lifecycle was executed. The baseline read version 3 from the unpadded path,
reserved version 1, created the padded sibling, and subsequently failed to
resolve the original revision source.

The correction shares the existing non-mutating directory selection rule
between Project and Chapter generation. Existing unpadded directories are
reused only when there is no padded directory; new directories remain padded,
and padded precedence is unchanged if both exist. No relocation, merging,
renumbering of existing drafts, or migration is performed. Version allocation
and exclusive-create behavior remain owned by Project. The new regression
tests cover read-only resolution, legacy writes, padded precedence and
ordinary/artistically directed Chapter completion and replay on an existing
legacy directory. Actual package-level tests remain necessary; this is not
full owner or release qualification.

**Returned focused evidence.** At code-bearing head `56a994707037e2f0f59499a30d7984552b8c594a`,
Project blob `0ce55aed56bd3b51b6ce5c9b4e6c81ce334eabc4` and Chapter
owner blob `49ed9af89a09ee1071b50800c180672f1e2e13ee`, local Python
3.13.5 executed exact connector-readback method excerpts: shared resolver
(305 characters, FNV-1a 58f8da43), Project method (158 / ae597ee3), and
Chapter reader (118 / 631c0782); unchanged version/write and revision
methods matched the baseline lengths and checksums above. Six of six custom
filesystem cases passed: read-only absent path, new padded Chapter, legacy
revision-source/version/write continuity, legacy exclusive-create refusal,
padded precedence with an existing legacy sibling, and two-digit Chapter.
The corrected legacy case allocates version 4 in the original directory,
leaves the original draft and kept prose byte-identical, and still resolves
version 3 afterward. No padded sibling is created. These are executable
method-level checks with a minimal Project root fixture, not a full-blob
verification or normal package pytest pass.

Five new repository pytest cases (three Project cases, two parameterized
ordinary/artistic Chapter owner completion cases) are committed, not run
locally. The current connected checkout prerequisite remains unavailable
(`git ls-remote` DNS failure; Auteur not installed; no exact-head
pull-request Actions run observed before this correction). Before a
code-bearing merge, include `tests/test_project.py` alongside the existing
Chapter owner, context, and Bard suites and run the normal governing
checks. The affected named L2 boundary is read -> prepare -> reserve ->
complete -> replay on both current padded and existing legacy Chapter
paths. Keep the broader #673 work distinct. No artistic effect, connected
generation, independent evaluation, merge, or release follows from this
repair.
