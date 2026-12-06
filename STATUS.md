# Auteur — Current Repository Status

**Last reconciled:** 2026-12-06 (M0/P1 closed; C9/P6 Books 3-5 exercised; C11 Studio and Series journeys; M6 remains open)
**Agent-first Narrative Architecture implementation baseline:** [PR #510](https://github.com/ThorStarlord/auteur/pull/510) — implemented and verified for its authorized scope; not release-qualified.
**Main reviewed for this reconciliation:** `52a90e6ccb6a72b77f4338d49a82d148241f2212` (PR #696 merge; current development baseline, not release qualification)
**Product-use evidence baseline:** `4122321fe09d1959278fdd087fc29f85e2f3a9d2` (PR #436 merge)
**Latest published release:** `v0.37.1` (`pyproject.toml` `1.0.0` is not publication evidence)

Short operational handoff only; history belongs in Git, PRs, issues, qualification, and evidence records. Read [MISSION.md](MISSION.md), [docs/narrative-architecture.md](docs/narrative-architecture.md), and [docs/product-evolution-roadmap.md](docs/product-evolution-roadmap.md).

## 2026-12-05 Product convergence — operational checkpoint

The owner endorsed the integrated narrative atelier as the intended development destination, with the bounded [1.0 Support Scope](docs/1.0-scope.md) as an intermediate milestone. The [Integrated Product Construction and Convergence Roadmap](docs/product/auteur-product-convergence-roadmap.md) maps the existing Mission/PRD to twelve bounded functional completion obligations, cumulative product states and a coordinated execution program. It is a development planning contract, not a change to the Mission, 1.0 release promise, architecture, existing acceptance owners or current qualification status.

**M0 — Integrated baseline:** [#687](https://github.com/ThorStarlord/auteur/pull/687) merged as `efdbaa69855d75816a5c2fe10d183291db8d94fa`, making the owner-endorsed convergence roadmap canonical. [#686](https://github.com/ThorStarlord/auteur/pull/686) merged as `2f5d5330adeccf91435fc475cf48653c45375443`, retaining specialist knowledge and direct-authored fiction. [#685](https://github.com/ThorStarlord/auteur/pull/685), whose exact head was `c028a85e34926c56b7e4b1b43f4313f3d863f807`, merged as `f47bad246c6598d7466b07f023a6583b265ce171`; #684 was included as an exact ancestor. This is an integrated development baseline, not release qualification.

**Native execution:** [#673](https://github.com/ThorStarlord/auteur/issues/673) is closed after source-identified native execution. The selected Project/Chapter/author-context/Bard slice passed 81 tests; Architecture/Genre/Realization/composition passed 160; Node passed 18; served-browser checks passed 3. This closes P1's named integration responsibility, not full application qualification.

**M1/P2 — Core path exercised in one bounded case; milestone remains open:** a disposable Mystery short story went from an explicitly accepted Identity and compiled Blueprint through a manually authored, accepted Chapter outline and three accepted Scene Realizations, three accepted prose candidates, accepted Chapter and Book expressions, a title revision reconciled and accepted through the Book owner, completion, and local HTML/EPUB publication. The whole-story diagnosis had no errors but returned five warnings and one information finding. The exact path, hashes, owner results, and limits are retained in [M1 source-to-Book evidence](docs/qualification-evidence/m1-core-journey-20261205/source-book-journey.json). This is one agent-authored case, not the complete V1.0 support envelope or M1 completion.

Fresh-process re-entry on `410b195af46328509fa42070a38a1fc426963d92` exposed two product defects: workflow recommendation code treated typed impact findings as dictionaries, and impact analysis looked for accepted Scenes at an obsolete path. Both owning layers are repaired in [#690](https://github.com/ThorStarlord/auteur/pull/690), merged as `ff1e745bbb26055548065b39a805cc4d454bb836`; the focused impact, workflow, Chapter/Book, reconciliation, and publication suites passed. `workflow next` and `status` now return successfully without false Scene-removal findings. Workflow still surfaces four decisions without simulation scenarios; no synthetic records were created. No full L3 regression, installed-wheel qualification, human UX qualification, or release qualification was run.

**C1/C11 - Agent/CLI entry:** the invalid `auteur init` recovery suggestion is fixed. [#688](https://github.com/ThorStarlord/auteur/pull/688) merged as `7fed4160b74181da39c69e136705f09e4717fd32`; `workflow next --json` adds structured `action_details` while preserving the existing string-valued `action`.


**C3 - Bounded source composition:** [#689](https://github.com/ThorStarlord/auteur/pull/689) merged as `71a2b3efdc59ba1f6de9ebdc44dd89c35cbe3594`. A disposable Story Vision selected Fantasy Pack `0.2.0`; the actual Architecture request captured its source hash. The active agent separately consulted the progression-fantasy reference sections on Capability and Mastery, disclosing that this source is not automatically included in the packet. An actual Architecture inquiry compared situated craft progression with a public tournament route and labeled the latter no-fit under the stated intent. The Architecture remains working and the inquiry is noncanonical. Three focused source-composition/owner suites passed (36 tests). [Captured request, response and source evidence](docs/qualification-evidence/p4-creative-context-20261205/source-composition-session.json). This exercises one bounded composition and no-fit case; it does not establish human usability, independent model creativity, or C3 across the full support envelope.

**C2 - Bounded deterministic Discovery repair:** the fallback had discarded its supplied premise. It now carries that premise into each direction summary and candidate Identity while retaining the existing author-choice boundary. The actual default Beginner HTTP path was exercised with the Lysa/wind-chart premise: candidate actions differ, no canonical reference appears before selection, and the accepted story direction still does not write `story_identity.yaml`. Seven focused Discovery tests and the targeted default-server/acceptance test passed at code commit `7cb2d4dadb9142512453d8a390f1c57eb4bec3c3`; Ruff passed on the changed files. This establishes one source-bound deterministic path, not C2 across the support envelope, human UX, or broad independent creative quality; the curated action templates remain bounded.

**C9/P6 — source-qualified Series journey exercised; obligation remains open:** On a disposable copy of the accepted M1 Book, the actual Series owners accepted a Series Direction, Book 1 Direction, and outcome sourced to Book Expression `book_01:accepted_v002` with its exact acceptance ID and content hash. The Series Book number is an explicit author-declared association because the Book owner stores a project-local ID and has no Series-number crosswalk; the interface displays both identifiers before outcome acceptance. Accepted history informed Book 2 intent, Map and Focus; an explicit noncanonical choice led to an accepted distinct Book 2 Direction, *When the Beacon Goes Dark*. Fresh-process Series review was fresh, clear, and warning-free. This is bounded agent product use, not C9/M5 qualification: Book 2 has no Structure, Chapters, prose, or Book Expression, and the selected Book 2 intent left Tavi's prior reading-practice fact dormant. Exact owners, references, hashes, and limits are retained in [P6 Series journey evidence](docs/qualification-evidence/p6-series-journey-20261205/series-book-journey.json). The implementation pins the exact current accepted Book Expression and reports when that source later becomes historical; focused Series tests and Ruff passed on the isolated candidate.

**C11/P3 - Series continuation handoff advanced; obligation remains open:** candidate branch `codex/c11-series-continuation-20261205` adds the accepted Series Direction and latest accepted Book Direction to `auteur status`, and `auteur workflow next` prioritizes the existing Series continuity review when explicit later-Book planning intent exists. On the disposable Book 1/Book 2 project, both source-executed commands exposed *The Harbor Marks* / Book 2, and the suggested `auteur series review ... --book 2` command ran through the existing owner and returned current continuity with no warnings. The focused workflow/status/continuation matrix and Ruff passed; the wider targeted Series productization slice passed with two unchanged formatter assertions excluded. Those exact formatter assertion failures were reproduced on pre-change main `676c535b`; they expect a `PROVENANCE` heading and the phrase “No narrative authority has changed,” while the current formatter uses different wording. No formatter behavior was changed here. This bounded handoff makes Book 2 review reachable; it does not connect that review to Working Book construction, establish the full browser/host-agent journey, complete C11, or qualify M6. M1 and C9/M5 also remain open.

**C9/P6 - Initial Book 3 construction checkpoint:** From the accepted Book 3 Direction, the first disposable Book project accepted a Story Identity, applied author-selected Structure, validated a five-scene outline, and registered a noncanonical scene candidate. That initial project used a Python intermediary and did not yet accept prose. It is retained as historical provenance in [the first Book 3 project snapshot](docs/qualification-evidence/p6-book3-continuity-20261205/book3-project/); the native continuation below supersedes its execution limitation and incomplete-state claim.

The first journey exposed three bounded product defects and their owning repairs: proposal selection.custom_data was specified but not applied to planned revisions; the revision executor skipped distinct operations sharing one target; and realization target IDs changed on each resolution, hiding registered candidates on resume. The workflow Cartographer command also omitted its required output. Focused tests cover these repairs. The native CLI handoff below resolves the Python-intermediary gap; the current remaining gap is binding the accepted Book 3 pointer into Series continuity. C9/M5 and M6 remain open.

**C9/P6 - Native Book 3 construction reaches an accepted compact Book; Series handoff remains open:** The source-bound Identity candidate was validated, compiled, and accepted in a separate disposable Book project. The simulated author supplied the Book-specific theme through the proposal and revision owners; the five-scene outline validated. Five human-authored Scene prose expressions and the Chapter Expression were accepted through existing owners. The Book manuscript was accepted, exported locally, then recomposed from accepted Chapter and Book sources; its exact comparison had three matches and zero residuals. The author rejected a speculative title-shortening candidate, accepted the exact Book reconciliation through the existing owner, and completed the reconciliation. Exact artifacts are retained in [P6 Book 3 evidence](docs/qualification-evidence/p6-book3-continuity-20261205/journey.json) and [the native project snapshot](docs/qualification-evidence/p6-book3-continuity-20261205/book3-native-project/book_03/). This does not bind Book 3 into Series history, prove cross-Book effects, or complete C9/M5/M6; six lifecycle decisions remain open without simulation scenarios.

**C11/P3 - agent-first Story Vision journey, handoff repaired and exercised once:** the Architecture and Story Realization panels now show the owner's own bridge commands and a copyable message for the coding agent, instead of a raw envelope ([#694](https://github.com/ThorStarlord/auteur/pull/694) merged as `40b64e19`; [#695](https://github.com/ThorStarlord/auteur/pull/695) merged as `e0c2bb4c`). On a disposable Story Vision project in the served Studio, the path ran through the existing request/response owner: the coding agent produced candidates with `complete-file`, the Architecture revision was stored as a review and applied only in Studio, projections refreshed, and a fresh process resumed the state. The Story Realization handoff message rendered in the served page; a realization candidate was not taken through Studio's apply path in this pass. This was one agent-run exercise with candidates written by the coding agent in this session, not a human walkthrough. The settled contract keeps manual graph construction optional. M6 and C11 remain open.

**Open after that checkpoint:** a human walkthrough of the served Studio path and a Story Realization candidate taken through Check result and Apply in Studio remained unverified. The cp1252 output issue identified there is repaired in the later entry below; the human walkthrough remains a separate usability evidence question.

**P5/M4 ? bounded finite Book completed; milestone remains open:** On a disposable project, *The Spare Key* reached two accepted Chapter Expressions, a revised and accepted Book Expression, explicit Book acceptance and completion, local HTML/EPUB export, and fresh-process orientation. The retained project, exact accepted sources, export hashes, and acceptance records are in [P5 literary Book evidence](docs/qualification-evidence/p5-literary-book-journey-20261205/journey.json). The focused Book/Chapter/post-draft/context/status slice passed. This is one bounded agent-authored case, not M1/M4 qualification, human usability, or M6.

**C9/P6 ? accepted history and Book Direction reach a resumable Working Book; obligation remains open:** The actual Working Book owner captures the Series owner's saved prior-Book context with exact accepted refs, hashes, selected facts, dispositions and why-now explanations; it refuses to prepare, complete or apply against missing or stale context. Requests also carry the exact accepted Book Direction and its Series Direction dependency as read-only source context. Studio exposes this packet and its currentness beside the Book. The Series workflow identifies when the explicit repeated context must be refreshed, prepares one unique eligible canvas, and leaves multiple canvases to author selection. Evidence and limits are in [P6 Book 3 continuity evidence](docs/qualification-evidence/p6-book3-continuity-20261205/journey.json).

**C9/P6 ? explicit Series choice handoff completed:** A source-bound option on the existing resolved Series decision is now available to the Working Book owner through `auteur series working-book prepare ... --series-decision <proposal-id>`. On the disposable Book 3 project, the real CLI handed proposal `book-3-next-decision-4236317f8d484ee581e7b100d1475860` / option `ren-renews-by-choice` to the owner. The reviewed candidate reproduced the current Working Book with zero content changes; the owner recorded the choice in revision 2, preserved all 31 elements, kept four author decisions open, and resumed fresh. All 128 protected accepted-state files matched their prior hashes. This integrates explicit decision context without creating new story content or changing canon. At that checkpoint it had not yet completed Book 3 Identity, Structure, and realization; the later Book journey is reported below. C9/M5 and M6 remain open.

**C11/P3 ? agent-first Studio and Series journeys exercised:** The served Studio carried a meaningful Story Vision through working Architecture revision and into the existing Realization owner, with fresh-process recovery and no accepted Story Identity. Separately, the Series workflow reached the Working Book owner through status, refresh, prepare and resume. Exact evidence for the Story Vision journey is in [C11 Studio journey evidence](docs/qualification-evidence/c11-studio-story-vision-journey-20261205/journey.json); Series handoff evidence is included in the [P6 record](docs/qualification-evidence/p6-book3-continuity-20261205/journey.json). These are bounded agent-run uses, not human usability evidence or C11/M2 completion.

**Validation for the current integrated candidate:** The Book orientation, Chapter generation, post-draft, author-context, status/publication and served Studio Book projection checks passed in focused slices. The changed Working Book, continuation, workflow, productization and Global Map slice passed; two unchanged formatter expectation mismatches were excluded after prior observation. Ruff and `git diff --check` passed. The disposable Series CLI executed context refresh and Working Book prepare/resume with exit 0. No full L3 regression, human UX qualification, release qualification, or M6 claim is made. The final focused Series/expression/workflow and Structure/convergence regression groups passed on the current source state; Ruff and `git diff --check` passed. No L3 suite or release qualification was run. The expanded authoring/Chapter group found one unchanged Story Discovery message assertion failure; it reproduced on clean `origin/main` `52a90e6ccb6a72b77f4338d49a82d148241f2212` and is a known baseline failure outside this candidate. The Series/Working Book construction group passed. Ruff on changed Python files, `node --check` for the Studio JavaScript, and `git diff --check` passed. No L3 suite or release qualification was run.

**C9/P6 - retained Book 3 result connected in a fresh Series replay:** A fresh disposable Series accepted its Direction and Book 3 Direction through the Series owner, accepted a generated Book Identity candidate through the Identity owner in a copy of the retained Book project, and imported the actual reconciliation-accepted pointer for project-local Book `book_01`, revision 2. The import created receipt `book-expression-source-b51ba84b0ba4a05038e255c62c1accfa`; the Book 3 outcome owner accepted three consequences grounded in *The Open Shift* and pinned that receipt. A new Series service instance entered Book 4 planning with those three accepted Book 3 facts as explicit relevance references; the actual `series review --book 4` command resumed that intent and reported no continuity warnings. The original retained Book 3 project stayed byte-for-byte unchanged across 90 files; the import made no changes to its disposable copy after the Identity owner acceptance. For this replay only, Book 1 and Book 2 Direction/outcome facts were reconstructed from retained continuity summaries through the existing owners; they are not the original accepted artifacts. Exact receipt, hashes, owner results, Book 4 context, and limits are in [the P6 Book 3 continuity evidence](docs/qualification-evidence/p6-book3-continuity-20261205/journey.json). The focused import/CLI and neighboring Series slice passed 116 tests; Ruff and `git diff --check` passed. This advances cross-Book use but does not establish M5/C9 or M6, and no full L3 suite or release qualification was run.

**C9/P6 - Books 4 and 5 completed through the Series and Book owners; obligation materially advanced:** In a disposable Series replay, accepted Book 3 history informed Book 4's distinct post-repair schedule-copy mystery. Book 4 Direction and Identity were accepted; the author-selected whole-story Structure was applied and diagnosed with 0 errors, 13 warnings, and 1 information finding. Four Scene Expressions and one Chapter were accepted. The Book reconciliation owner applied the simulated author's title decision from *After the Repair* to *The Open Square*, recomposed an exact match with zero residuals, accepted Book revision 2 (`book_01:accepted_v002`, acceptance `book_acceptance_60300253085cc9312da2d3ceb171a8aa`, content hash `sha256:861f894959a59b1610e27c17532c126d442b2f9be4108f9cae33744ef7892441`), completed reconciliation, and local HTML export succeeded. The Series imported receipt `book-expression-source-531861e1914b4c78dfaecb73fae300e3`; its accepted Book 4 outcome records that schedule marks were copied rather than volunteered and future intervals need a fresh ask.

Book 5, *Before the Strip Turns*, was planned from explicit Book 3 and Book 4 fact references. A fresh `series review --book 5` was clear, fresh, and warning-free. Its accepted Direction centers a public count whose date window no longer matches the displayed strip; the accepted Identity gives Inez, Ren, and Nessa distinct trajectories. The author-selected Structure proposal was applied in place and diagnosed with 0 errors and 15 advisory warnings. Three Chapter outlines, six Scene Realizations, six Scene Expressions, three Chapter Expressions, and the Book Expression were accepted through their existing owners. The author marked a manuscript and chose the Book-owned title *A Count for This Week*; Book recomposition matched exactly with zero residuals, the Book was accepted at revision 2 (`book_01:accepted_v002`, acceptance `book_acceptance_6e6bc0c68704c178205a694db879224b`, content hash `sha256:b951670c61ef4533bb768d1489774c7b602a272928189ab202fb586275ba9f8a`), completion recorded, and local HTML export succeeded. The Series imported receipt `book-expression-source-26c9dd05e669f7161d6cde0bd9de1173`; its accepted outcome records the one-week offer ending Sunday, an explicit decline of the next interval, and a later invitation remaining open. The original retained Book 3 project stayed unchanged across 90 files. All Book 4, Book 5, and Series owner artifacts are retained in [the Book 4 and Book 5 snapshot](docs/qualification-evidence/p6-book4-book5-series-20261206/), with exact IDs, hashes, fresh-context evidence, and limits in the [P6 journey record](docs/qualification-evidence/p6-book3-continuity-20261205/journey.json).

The Book 5 construction also exposed a real CLI boundary defect: `structure apply --in-place` did not pass its parsed flag into either existing apply handler. The focused regression failed on both selected and recorded-decision routes before the fix. Both now target the source Blueprint. The Structure workflow fixture passed (7 tests), Ruff passed for the changed files, and `git diff --check` passed. This is focused CLI-to-Structure evidence, not a full-suite result.

This advances C9/P6 with a substantive later-Book chain grounded in accepted history, exact Series receipts, explicit owner decisions, fresh planning review, and locally exported accepted Books. C9/M5 remains open: Books 1 and 2 in this disposable replay were reconstructed only from retained summaries, and no Series-level consolidation/conclusion choice was exercised. C1-C12 are not reconciled on one exact integrated supported baseline; M6, human usability, and release qualification remain open.

**Windows Studio bridge output repair completed:** a fresh Python 3.14.3 process on Windows reproduced the `cp1252` `UnicodeEncodeError` when `studio_architecture resume` emitted an emoji in Story Vision with `PYTHONUTF8` unset. The Architecture, Inquiry, and Working Book JSON output paths now use ASCII-safe JSON escaping, while parsed text remains identical; the Architecture handoff and documented bridge commands no longer require `PYTHONUTF8=1`. The new subprocess regression and the focused Architecture, Inquiry, and Working Book CLI suites passed. Ruff and `git diff --check` passed on the changed boundaries; the Inquiry module's existing E701/E702 style findings were excluded from its Ruff run. The test process exited 0; Windows pytest printed an atexit temp-pointer cleanup PermissionError after the green run. Exact reproduction, repair, and claim limit are in the [P6 journey record](docs/qualification-evidence/p6-book3-continuity-20261205/journey.json). No full L3, served-browser, human usability, or release qualification was run.

**Next selected responsibility - complete the existing C11/P3 Studio Realization handoff:** on a disposable project, take one actual agent-produced Realization candidate through Studio's Check result and Apply path, then reopen it in a fresh process and confirm the owner state and next action. Repair only a reproduced handoff or persistence defect; this agent-run path does not establish human usability.

## 2026-11-13 Working Book Architecture — targeted strategic reconciliation

**Targeted evidence checkpoint:** [PR #561](https://github.com/ThorStarlord/auteur/pull/561) merged as `14c290ea`; this section is **not** a full repository-status, release, or F2/X3 frontier reconciliation. [Strategic synthesis](docs/research/2026-11-13-working-book-architecture-strategic-reconciliation.md).

**Integrated capability:** [PR #556](https://github.com/ThorStarlord/auteur/pull/556) delivered reviewed Studio working application; [#558](https://github.com/ThorStarlord/auteur/pull/558) delivered noncanonical Book develop/persist/resume; [#559](https://github.com/ThorStarlord/auteur/pull/559) separated attribution, epistemic status and commitment authority; [#560](https://github.com/ThorStarlord/auteur/pull/560) delivered reviewed Book revision, apply, withdrawal and recovery. [#557](https://github.com/ThorStarlord/auteur/pull/557) was closed, unmerged, as a superseded design. These are integrated production mechanisms, **not** qualifications of literary quality or independent agent creativity.

**Evidence limit:** The Book 24 counterfactual in #560 showed bounded change and unchanged accepted state but incomplete mechanical semantic-dependency coverage; its independent reviewer and fresh-context answerer did not finish. [PR #561's recorded qualification](docs/qualification-evidence/working-book-fresh-agent-qualification-20261113/README.md) produced no Book candidate from either fresh participant; the reason is not established and no Auteur product defect was demonstrated by that attempt. Fresh-agent creative construction and superior author value remain **unqualified**.

**Strategic posture:** Pause automatic continuation from the latest execution/qualification obstacle. The owner-endorsed long-form Narrative Architecture goal remains unchanged; compare creative-reasoning depth and integrated author experience before selecting another consequential build or experiment. No new implementation, runtime preflight, ontology change, accepted-fiction change, or mandatory gate is selected by this status note.

## 2026-11-06 Creative intention continuity and narrative realization (experimental)

Assessment: [docs/research/2026-11-06-creative-intention-continuity-assessment.md](docs/research/2026-11-06-creative-intention-continuity-assessment.md); evidence: [docs/qualification-evidence/creative-intention-continuity-20261106/](docs/qualification-evidence/creative-intention-continuity-20261106/).

Built on the existing owners: adoption lineage across the revision chain; author-directed continuing intentions on the working canvas (provisional/active/superseded/withdrawn) with provenance, disclosed in architecture and Mentor packets and recovered by resume; intentions bind in-flight requests but do not invalidate the applied architecture; explore no longer requires pairwise-distinct axes and rejects identical descriptions; browser inquiry state refreshes on baseline change and shows superseded lineage; Mentor disclosure is bounded and relevance-first; typed Realization anchors carry emotional/relational meaning; pending-review inquiries can examine an un-applied revision without applying it.

**Evidence ceiling:** 182 focused Python tests and 863 beginner-wide tests passed (1 skipped) on the final code; Studio Node 181/183 with 2 failures reproduced at HEAD `0d7e06e3` as a known Quick Draft baseline. The connected journey used a fixture-admitted architecture, coordinator-authored creative answers and simulated author decisions, plus three fresh-context critics (divergence, scene grounding, recovery). **Not established:** human author usefulness, independent full-journey generation, intention-management UI, supersession pointers between intentions, and release/default qualification. The deterministic divergence rule cannot detect semantic renamings; the critic remains necessary.

## 2026-11-06 Connected Creative Thread — bounded creative-deliberation continuity (experimental)

Authentic exercise and evaluation: [docs/research/2026-11-06-connected-creative-thread-evaluation.md](docs/research/2026-11-06-connected-creative-thread-evaluation.md); evidence: [docs/qualification-evidence/creative-deliberation-20261106/](docs/qualification-evidence/creative-deliberation-20261106/).

Implemented in existing owners: inquiries carry the same-baseline prior exchanges and stable alternative IDs; explore requires two or more alternatives with distinct declared `divergence_axis`; an inquiry alternative can be explicitly adopted into the existing holistic revision with fail-closed provenance; fresh resume recovers the deliberation lineage and adopted alternative; Mentor follow-ups carry fresh prior advice; the inquiry has a host-agent CLI bridge.

**Evidence ceiling:** 106 focused Python and 181 Studio Node tests (179 pass; the 2 failures reproduce at HEAD as a known baseline). The beginner-studio Python set passed 829 with 1 skip. Served Chromium journey tests use a labelled fixture answer. Long creative generation through the subagent channel failed in this environment, so creative responses are same-agent coordinator output, plus one blind fresh-context critique. **Not established:** human author usefulness, independent full-journey execution, realization of emotional or relational focus (still node-only), narrative-impact explanation of a pending revision, and any release or default qualification. Disclosure of only the first ten canvas items to the Mentor is a verified limitation pending an owner decision.

## 2026-11-05 Hybrid Narrative Architecture Revision Review — experimental development integration

**Implementation PR:** [#514](https://github.com/ThorStarlord/auteur/pull/514) — opt-in experimental review, **not a default interface or qualified release**. The author selected a hybrid design and delegated the experimental implementation decision; no author-effectiveness study was available to justify default promotion.

New read-only review surfaces are a readable semantic-difference summary, synchronized Before/After working ArchitectureCandidate v2 graph snapshots, and focused per-entity/relationship differences. Compare typed stable identities with exact per-version source references and full recorded field changes; no invented causality, new ontology, persistence owner, or story acceptance. The existing `review_ready` and `apply_architecture_review` lifecycle, text review and explicit whole-working-revision Apply action remain authoritative.

**Evidence:** 28 Node tests passed against the local new-module mirror, plus one real Chromium inline-DOM interaction test. Python package/lifecycle test is committed and syntax-compiled but **not executed**; the full Auteur checkout, served Studio browser journey, host-agent execution and human author study were unavailable. No GitHub Actions status was returned for the feature-branch head at the time of the review. Release/default qualification remains **open**. A self-review corrected an inaccurate synthetic-fixture label in the live view (test RED then GREEN).

## 2026-11-04 Agent-First, Ontology-Grounded Narrative Architecture

The approved 2026-11-03 design and plan are implemented in the existing Studio Architecture owners:

- new requests carry bounded, source-referenced ontology definitions and relationship directions from `OntologyLoader`, including an installed genre only when the Vision or accepted Identity explicitly names it;
- author-source freshness (`source_sha256`) is separate from derived guidance freshness (`design_guidance_sha256`), with an explicit `guidance_changed` status and historical packet compatibility;
- the existing request contract now requires a complete first proposal without an interview and holistic revision across materially affected systems;
- revision review shows changed meanings, preserved author-declared emotions and accepted constraints, and the candidate's own stated rationale without inventing causality;
- a text-first readable architecture view precedes the optional graph, and the existing graph/Full Architecture surfaces remain;
- `project_architecture_resume` plus a `resume` CLI action recover the working Vision, architecture, status, request SHA, exact ontology guidance, accepted Identity when present, source visibility and provisional concepts without conversation memory;
- provisional project concepts are recorded as `CanvasStore` working notes in a `provisional-concepts` group, reusable across sessions without entering the shared ontology or staling author-source freshness.

**Verification:** 73 changed-code focused tests, 620 beginner-wide tests (1 skipped), 126 Node Studio tests excluding one known baseline failure, and a real Chromium desktop/mobile/pending/graph check passed. The full Python suite collected 5,701: 5,684 passed, 15 failed, 2 skipped, 0 errors; all 15 failure IDs reproduced identically on the `origin/main @ 74539efe` baseline and are not regressions. Exact receipts and the evidence ceiling are in [the execution evidence](docs/reviews/2026-11-03-agent-first-architecture-evidence.md).

**Evidence ceiling:** the host-agent requests were answered inline by the same coding agent, not an independent second model; fresh-process resume was verified, but independent-agent continuation and human author comprehension/quality remain unobserved. This is not release qualification. F2/X3 status and the next-product-selection posture do not change.

## 2026-11-04 Agent-Interactive Narrative Graph — prototype evaluation

**Prototype PR:** [#512](https://github.com/ThorStarlord/auteur/pull/512) — isolated evaluation only; not production integration.

An isolated prototype compared the current Studio with two source-bound interaction variants:

- **B1 — Question-First Semantic Inspector:** select a real candidate anchor, inspect exact `kind/ID`/sourceRef, inspect recorded relations, see explicit “No recorded relation”, and prepare an editable `prepared_not_executed` agent-instruction draft.
- **B2 — Component-Aware Intent Workbench:** the same source model plus grouped emotional, causal, structural, genre and thematic components for up to three anchors.
- The dense synthetic fixture (60 nodes, 65 links, 10 genre contracts, 8 phases) is visibly labeled synthetic and is used only for bounded-focus stress.

**Evidence:** 22 pure model tests, 9 DOM/view tests, 36 combined with the existing architecture-reader regressions, and 3 real Chromium served-browser tests passed. The current Studio baseline was exercised in Chromium with the same recorded rich candidate: readable reader, 18-node graph, inspector with recorded relationship prose and emotional facets, and a real `studio_architecture` revision request. The Studio reader/inspector did not expose exact candidate sourceRefs; its request carried the instruction and previous candidate but no selected-anchor field. B1/B2 added exact sourceRefs, pair-level missing-relation honesty, and an anchor-bound draft; B2 added component density but no demonstrated consequential advantage over B1. No DOM action called `fetch`, wrote `localStorage`, used `innerHTML`, or mutated story state.

**Decision:** **B1 is the smallest credible direction; NO PRODUCTION INTEGRATION NOW; INSUFFICIENT EVIDENCE FOR AN AUTHOR-EFFECTIVENESS CLAIM.** The current Studio remains stronger for actually executing a revision. A future production integration requires a separate approved design, server-validated anchor IDs at prepare time, reuse of the existing host-agent workflow, and a real author study. Full matrix and limits: [prototype assessment](docs/research/2026-11-04-agent-interactive-graph-prototype-assessment.md).

This prototype changed only `docs/prototypes/agent-interactive-graph/`, `docs/research/`, and one browser test; no production Studio JS/CSS/HTML, server route, schema, CanvasStore or ontology file changed.

## 2026-10-25 Studio integration — explicit owner-directed development exception

Seven pull requests were merged into `main` in this integration round:
[#485](https://github.com/ThorStarlord/auteur/pull/485) (unranked UI possibility landscape),
[#486](https://github.com/ThorStarlord/auteur/pull/486) (strategic UI comparison and isolated synthetic stress report),
[#488](https://github.com/ThorStarlord/auteur/pull/488) (repository-wide creative futures and noncanonical S1/S2 probe records),
[#484](https://github.com/ThorStarlord/auteur/pull/484) (Realization reference coverage for selected Architecture focus),
[#487](https://github.com/ThorStarlord/auteur/pull/487) (editable scene intent, explicit premise copy, safe provenance and stale-source warnings),
[#489](https://github.com/ThorStarlord/auteur/pull/489) (prompt instructions for substantive causal development of selected focus), and
[#490](https://github.com/ThorStarlord/auteur/pull/490) (Quick Draft source-input freshness warning and superseded-response guard).
PR #486 was integrated after its base #485; the other code changes remained in existing Studio/Realization owners.

**Evidence boundary / owner exception:** The owner explicitly requested immediate integration without waiting for unit or evidence tests. The code-bearing merges **did not run exact-head required L1/L2, repository checkout-based Browser integration, provider quality, or release qualification** in this session. This is a recorded owner-directed exception to the normal [merge evidence policy](docs/engineering/release-qualification.md), **not** a passing or waived-as-passing test result. Earlier 13-assertion source-derived Python stress, 3/4-case Node excerpts and 9-checkpoint Chromium fixtures remain **isolated synthetic evidence**, not proof of the merged full application. The new #489/#490 contract tests were committed but **not executed**.

**Effect:** The selected graph-first, coding-agent-first **Connected Creative Thread** direction remains unchanged. These integrations add bounded working-author controls and a stronger noncanonical request contract. They do **not** complete the F2 small-Book or X3 persistent Book frontier, human usability testing, an end-to-end provider execution, release readiness, or automatic story acceptance. Continue normal development without presenting these as qualified claims; triage any observed defects at the smallest existing owner.

**Additional 2026-10-25 connected-author continuation:** [PR #492](https://github.com/ThorStarlord/auteur/pull/492) protects an existing working scene from silent replacement when the author copies generated Quick Draft prose: nonempty different text requires explicit confirmation; overlength candidates and unavailable persistence are refused. [PR #493](https://github.com/ThorStarlord/auteur/pull/493) exposes the existing pending host-agent request's project-relative file and SHA-256 as collapsed, read-only details in both Studio and Beginner. Neither change launches an agent, accepts story canon, or adds a state owner. Both **merged by explicit owner instruction without waiting for unit/evidence tests**; their source-reading regression tests are **committed but were not executed**, and the complete served Browser/CanvasStore/host-agent journey remains **unverified**. The current product direction remains Connected Creative Thread; release and F2/X3 qualification status do not change.

**Additional exploration-roadmap construction — 2026-10-25:** [PR #495](https://github.com/ThorStarlord/auteur/pull/495) merged the S2 **honest source-excerpt** improvement in existing Studio Architecture/Realization agent-context owners. The exact main after that merge was `182b18fc9f05130608a351b5e19a6c57cb513f9b`. Working-prose excerpts now carry bounded-source length/omission/freshness information and legacy request compatibility. **The code's focused regression tests are committed but were not executed.** This does not establish live host-agent manuscript analysis, full-text understanding, human preference, F2/X3 progress or release qualification. S3's selective Quick Draft discovery path already exists; no new discovery queue was constructed. See [the exploration frontier's returned evidence](docs/research/auteur-repository-idea-frontier-2026-10-25.md#5a-exploration-return--bounded-s2-construction-2026-10-25).

## 2026-10-27 S2 manuscript-first execution boundary

**Retained development capability:** [PR #498](https://github.com/ThorStarlord/auteur/pull/498) merged a small local `scripts/probe_s2_manuscript_host_agent.py` operator that stages frozen ferry manuscript P1–P4 as noncanonical `CanvasStore` scenes, produces real Architecture **request preparation code**, exposes a separate 25-item/truncated-excerpt stress fixture, delays correction C1 until a completed first candidate, and provides explicit working-only review, Realization preparation and source-integrity audit commands. Four focused **mechanical** Python tests and [exact operator instructions](docs/plans/2026-10-26-s2-authentic-manuscript-agent-construction-plan.md) were committed. The script itself does **not** invoke any coding agent and the focused tests were **not executed**.

**P0 blocker:** The GitHub connector could inspect/write the repository, but the current execution container had no full Auteur checkout; `git ls-remote https://github.com/ThorStarlord/auteur.git HEAD` failed at DNS (`Could not resolve host: github.com`). Previously available files under `/mnt/data` were isolated UI/Node fixtures, **not** the real repository. No full-source Python invocation or scratch Canvas request was executed in this session.

**Precise responsibility state:** P1 **source committed / runtime unverified**; P2 **blocked before an actual staged request and independent coding-agent output**; P3/P4 **implementation paths available but not executed**; P5 **no observed production defect, no conditional repair justified**; P6 **state/evidence reconciled**. No original manuscript, accepted Story Identity, Structure, Chapter, or relation record was mutated by this session's repository operations. **This does not establish an authentic literary response, an accepted story, F2/X3 qualification or release readiness.**

**Next concrete action when a runnable checkout and active coding agent share the same filesystem:** stage fixture A using the [documented command](docs/plans/2026-10-26-s2-authentic-manuscript-agent-construction-plan.md), capture and answer the *exact* generated `HostAgentRequest`, validate with existing `complete-file`, introduce C1 only afterward, and record both real source-grounded responses. The agent should address an observed first material failure at the smallest current owner; it should **not** invent an S2 subsystem merely because this environmental dependency is unresolved. The owner instructed immediate merging without waiting for unit/evidence runs; missing runs are not passes.

**2026-10-28 S2 source-integrity continuation:** [PR #500](https://github.com/ThorStarlord/auteur/pull/500) merged the promised *delayed frozen C1 file* into the existing scratch fixture driver, with exact correction-text/hash checks before a working review or manuscript-mode Realization is prepared. It rejects a changed correction fixture hash **before mutating** the scratch canvas, and it makes a missing/tampered correction file visible in `audit`. The driver now has **six committed focused mechanical tests**, but the active environment still has **no complete runnable Auteur checkout**, and these tests were **not executed**. The exact S2 request/coding-agent/correction/Realization journey remains **BLOCKED before live execution**; do not describe source inspection or a fake mechanical candidate as a completed model run. No accepted story, release, broader product strategy, or F2/X3 qualification changed.

## Current Frontier: F2 + X3

Issue #318 remains open. The latest full six-Chapter execution used a
fixture-complete disposable reconstruction from source `ef5ae8c7910fe7b3db38f6e2af87d1f45ed6182c`.
It does not recover the unavailable original workspace or replace the
historical Windows execution below. The full report and independent Browser
review are in [qualification evidence](docs/qualification-evidence/glass-archive-fixture-complete-20261015.md)
and [the X3 Browser review](docs/qualification-evidence/glass-archive-x3-browser-review-20261015.md).

- **F2 narrative behavior:** bounded simulated-author pass for this six-Chapter
  reconstruction. It does not establish human creative judgment or general
  story quality.
- **X3 persistence:** API/file-level pass. Six accepted final prose files
  matched the recorded SHA-256 values after a fresh process load.
- **X3 Browser experience:** the graph-first Book re-entry and Chapter
  navigation repair is integrated by PR #439 (`bb9c102d6cc4e9473ca7cffc5253ed72361ef37a`).
  The exact candidate passed focused Browser checks and Stage B Chromium
  21/21; a baseline-identical publication-preflight test failure was preserved
  on `main@be212c7`, a fresh Chromium run against
  a disposable copy of the complete six-Chapter fixture verified Chapter 6
  re-entry, Chapter 2 accepted manuscript review (8,269 characters), the
  `Plan Chapter 3` continuation action, browser Back, and ordinary Studio
  re-entry. All 89 story files retained their hashes and no page errors
  occurred. This is bounded automated behavior evidence; broader Browser
  experience and human UX remain unqualified. Later docs-only merges #437
  and #469 do not upgrade this Browser evidence or change product code.
- **Human UX:** not tested. No comfort, preference, usability, or production
  readiness claim follows from automated Browser interaction or simulated
  author decisions.

PR #439 is integrated on current `main`; no release or human UX qualification
is claimed. The current-main product-use evidence and the earlier exact
candidate test results are recorded separately in the updated Browser review.

## Historical Windows execution — 2026-10-14

Issue #318 remains open. The controlled six-Chapter **The Glass Archive** journey began against the exact merged baseline above. The Windows persistence defect was repaired and passed a clean Chapter 1 retry; the controlled run stopped at Chapter 2 after repeated under-target chapter prose.

- The first Chapter completion wrote LF candidate text as CRLF, so its persisted bytes did not match the completion receipt hash. Acceptance then encountered the same translation in `final.md`.
- `Project.write_draft` and `Project.write_final` now preserve LF bytes; byte-level regression assertions were added. Focused chapter-generation, acceptance, and project persistence tests pass (34 tests).
- On a clean fixture, Chapter 1 (946 words) completed and was explicitly accepted. Draft and final bytes matched; reopening showed Chapter 2, recent accepted facts, and the next action. The earlier interrupted fixture had duplicate Bible events from retrying its CRLF acceptance failure; those records were confined to that disposable project.
- The generated Chapter 2 outline was corrected before drafting so Sister Beatrice and Saint Orra were absent from the initial plan, as the frozen fixture requires. Chapter 2 then surfaced Beatrice, Saint Orra and historical ledger evidence in a 965-word Working candidate. Both Chapter outputs were below the requested 1,066-word minimum. Chapter 2 remains unaccepted; the run stopped at this recurring under-target output. F2 and X3 are blocked/incomplete, not passed. No production story was used.

The repair is committed as `c17771db218565625915fd9d90b6cb9f2fd5a396` on top of merge SHA `4122321`. At this code SHA, Node passed 64/64, focused mentorship Python passed 28, `-k studio` exited successfully (163 tests), and Stage B passed 16/16. The full Python run collected 5,617: 5,599 passed, 16 failed, 2 skipped; all 16 failure IDs were reproduced with the same assertions on exact merge baseline. This is engineering regression evidence, not completion of the F2/X3 book journey. Continue from a clean fixture at Chapter 1, then proceed only while the controlled checkpoint succeeds.

## Quick Draft (#310)

Four core host-agent Quick Draft scenarios were run (mystery, character-driven, speculative, intentionally vague), plus the requested Sister Beatrice / convent follow-up. All generated responses remained Working drafts (`accepted: false`). The follow-up selected only Sister Beatrice and the convent for a noncanonical handoff; other detected discoveries were excluded. The complete requests, responses, outputs, hashes, and measured word counts are in [post-#436 product-use evidence](docs/qualification-evidence/4122321-post436-product-use.json).

Observed issue: a Browser session displayed `awaiting_host_agent`, disabled its editor, and did not expose the request prompt/hash in the page. No natural notification to the active coding-agent environment was observed; this run required task context and local request inspection. The API accepted a response, but the page did not update during the observed wait; reopening the session displayed the saved draft. This does not establish a general host bridge or successful unattended fulfillment.

Model identity and reliable per-request latency were unavailable, so they are recorded as unavailable. The four scenarios are agent-generated dogfood evidence, not human author feedback. Two outputs were below the prompt’s approximate 1,400-word target (1,030 and 1,076 words); the other two were 1,147 and 1,129 words.

## Current-main Beginner Narrative-Architecture Coherence

`CURRENT_MAIN_BEGINNER_COHERENCE_RECONCILIATION`: the Beginner path reuses the accepted whole-story Structure to derive Chapter and scene plans. Scene plans mark the **Structure → Realization** boundary; outline and Chapter plans remain derived proposals until the author explicitly accepts them. L3 verification and human qualification remain separate evidence gates. This handoff records agent product use only; no human author walkthrough occurred in this run.
## PR #436 integration and qualification evidence

PR #436 is merged. Its exact source qualification was recorded at `97354ee6ea293df6c6b15783406e6c1d560403bf`; the integration commit is `4122321fe09d1959278fdd087fc29f85e2f3a9d2`.

Recorded exact-source checks: Node 64/64; focused Python 28; `-k studio` 163; Stage B browser check 16/16; focused unfolding 11/11. The serial full Python suite had 5,591 passed, 24 failed, 2 skipped; all 24 failures matched the exact-main baseline and no candidate-only failure was recorded. GitHub Actions had no runs. These results do not qualify the subsequent Windows persistence repair.

A fresh mentorship response was also sampled through CanvasStore: one response passed the strict backend contract and offered three distinct options while preserving supplied constraints. It remains one agent sample, not a human study or product-readiness finding.

## Claim ceiling and next execution

The original Windows run remains a valid partial product-use record; it stopped at the under-length Chapter 2 and did not run Chapters 3–6. The later reconstructed run adds separate, bounded F2 simulated-author, X3 persistence, and automated Browser results. Human UX remains untested; the Browser review records the remaining density and interaction questions.

1. Keep the Chapter-generation length deviation visible; the reconstruction preserved the original Chapter 1 deviation and explicitly revised the under-length Chapter 5 candidate.
2. Do not repeat the Chapter 2 generation probe solely to revisit word-count adherence: the reconstructed run produced a fresh 1,412-word Chapter 2 and continued the six-Chapter journey under explicit simulated-author decisions.
3. **Agent-first Studio progress:** on 2026-10-20, the existing disposable
   Tidal Archive working architecture was revised through the real host-agent
   handoff using the ontology-grounded request context. The source project keeps
   the request, response, staged review, and applied working candidate. This
   exercises revision of an existing candidate; it does not qualify a fresh
   premise-to-architecture journey, human creative quality, or production
   readiness. Do not repeat Tidal Archive's initial generation or this revision
   solely for qualification. Continue only where a concrete product gap remains.
4. **Separate human-evidence lane:** the graph-first Book re-entry walkthrough
   is prepared in
   `docs/product-validation/auteur-graph-first-book-reentry-human-walkthrough.md`
   but has not been performed. It remains useful for genuine comprehension and
   usability questions, not a mandatory gate before reversible agent-first
   construction. Automated Browser checks cannot establish author preference
   or creative quality.
5. Keep pending discoveries separate from accepted story and route any canonical
   author decision through existing acceptance/reconciliation owners. Manual
   node editing remains optional; generating or revising working architecture
   is not canonical acceptance.

F3/X4 remains unselected. This narrower Studio interaction responsibility does
not select that frontier, authorize a new host bridge or test framework, or
imply release readiness.

## Governance / External Gates

- **#338:** human protected commit — replace the absolute 500-line/12-file rejection rule and consolidate AGENTS/CLAUDE guidance.
- **#272:** GitHub admin — require PR-only `main`, no mandatory hosted Actions.
- **#295 / #218:** separate qualification lanes; neither blocks current F2 product-use evidence.

## Simplification Rule

```text
accepted story
+ Working candidate
+ source freshness
+ explicit promotion
```

Preserve authorial authority and auditable provenance; reduce machinery that mainly administers the repository.
