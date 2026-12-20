# Development Strategy Reasoning — worked cases (v1)

These are decision instruments, not fixed process profiles or benchmark results. Examples marked illustrative are not observations. Adapt to source and authority. See [method](adaptive-development-strategy-v1.md).

## 1. Stable goal, uncertain solution

**Illustrative:** a narrative editor must create, edit and reopen a story, but its interaction design is uncertain and a production data migration is irreversible.

| Route | Next concrete outcome | Benefit and risk |
| --- | --- | --- |
| Comprehensive design first | Domain model, data contract, interaction specification | Protects migration; may overspecify UI before use. |
| Discovery slice | Create/edit/save/reopen on disposable data | Reveals actual interaction/schema requirements; does not verify migration. |
| Composed approach | Protect migration contract; exercise reversible slice and refine interaction | Preserves outcome and learns cheaply if data can be isolated. |

If isolation is impossible, reconsider. If the desired outcome is uncertain, inquire into authors' needs instead of optimizing the assumed workflow. Do not claim story quality or release readiness from save/reopen. Beginner-facing explanation: "I'll make a small version that lets you create and reopen a story, while keeping existing data safe. Then we can adjust the editor based on how it works."

## 2. Same expertise, different consequence

**Illustrative:** a live payments service needs invariant-preserving ledger migration; a small single-user game needs a movement loop. The former needs grounded contracts, reconciliation, rollback/appropriate protected-transition review; the latter can prototype and replace a reversible implementation. Neither Agile nor Waterfall decides security/evidence requirements. A game that later adds purchases or shared persistence changes its constraints; re-warrant the approach.

## 3. Real observed counterexample: Sensemaking, 2026-12-05

**Source-reported historical observation, not rerun here:** [consolidation sections 10–11 at main@3affa53f](https://github.com/ThorStarlord/sensemaking-skills/blob/3affa53f3642825e963834542e585dfa7bb446e3/docs/normal-use/2026-12-05-realization-consolidation.md) records #1302's proposed cross-device publish repair. A same-directory rename failed in the affected cache location and succeeded under temporary storage; the proposed change failed on the intended host and was closed. #1305 corrected the misleading refusal, and an alternative index directory worked. The general filesystem cause remains unknown. A second case in the same record: a comparison of actual outline outputs refuted the hypothesis that the limit hid per-goal implementation routes. #1306 supplied a missing remedy rather than raising the default or introducing paging.

The lesson is conditional: cheap decisive observation of a causal premise can outrank a dependent build. For a straightforward reversible source correction that observation is unnecessary; an intrinsically useful reversible build can dominate when cheaper inquiry cannot resolve the uncertainty. The index-directory alternative also exposes a different constructive mechanism: preserve atomic publication and staged verification while substituting an admissible location where the needed rename succeeds, rather than assume the default location must be repaired. This is conditional on permissions, storage semantics and the actual beneficiary outcome; the default-cache limitation remains unresolved. The prospective condition-substitution contrast in ADSR generalizes the operative relationship, not the local filesystem diagnosis. This is not a statistical method comparison.

## 4. Situated strategy in two real receiving projects

[Source-grounded receiving designs at pinned revisions](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-05-situated-development-strategy-reentry.md) apply the existing repertoire to Auteur's working Realization review/apply journey and DeepSeek Harness's owner-facing mobile experience. Both favor useful receiving slices over speculative new architecture; they differ in the protected boundary (authorial acceptance versus caller/access/execution) and actual evidence required. The designs include source traces, rival routes, bounded implementation proposals, acceptance and reconsideration. They are real source-based intellectual results, not executed external implementations or independent cognitive qualification. Read only when the analogy changes the current decision; target-specific policies remain local.

## 5. Receiving practice

Use the method on a real authorized product task, not necessarily another campaign. Recover current source/target/authority. Compare two materially different routes when a choice matters. Name the evidence that favors the route, produce a worthwhile design, build, correction or justified no-change, and verify as appropriate. On later return check whether prior conditions and lesson still apply; accept, adapt or reject. Countercases: feature list mistaken for product outcome; supposedly reversible action changes persisted data; feedback measures a proxy; project-specific workaround treated as a universal law. The framework's [initial workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-05-adaptive-development-strategy.md) is provenance, not required input.


## 6. Actual contract reconstruction and developmental ordering (2026-12-06)

The [source-grounded inquiry and filled instruments](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/research/developmental-tensions-and-intellectual-instruments.md) develop the following producer operations from actual software decisions. Use only when relevant; these are optional applications of the existing outcome-and-boundary trace and DTR.

**Dependency workpiece:** for a proposed product transition, identify the next activity that uses its result, the actual required behavioral or authority relation, the present evidence, and a counterexample in which the increment succeeds without that relation. Compare a permitted alternative that creates the same result and any commitments (interfaces, persisted state, consumers) it introduces. Retain a useful independent increment without calling it a completed vertical. Actual example: the hosted source packets were byte-exact but explicitly did not establish analysis or native Skill loading; another delivery subsystem is not the missing transition. Auteur and DeepSeek Harness have distinct receiving identity/acceptance and network/access boundaries. Neither target was executed here.

**Contract workpiece:** when a decision depends on a bounded query or API, read selection/projection, delivery bounds and the receiving meaning from original source. Derive a counterexample separating these scopes. In the actual product-outline, independently bounded categories can yield more selected IDs than the flat envelope permits; all selected IDs can fit while semantic coverage is still unassessed. At limit 50 the reported historical candidate-enabled run selected 131 claims/171 relations, omitting 81/121; at 250 it selected 142/183, omitting zero. The flag coverage_complete is intentionally always false. Current source and docs agree. Retain the #1313 recovery note and do not introduce paging or alter coverage meaning without actual demand and a coherent consumer/identity contract. If a real consumer needs more records at the maximum, examine source retrieval versus a snapshot-bound continuation design. A different domain may require a different semantic ceiling.

The present exercise is source-grounded, same-context intellectual construction with a real retained no-runtime-change decision; past executions were not rerun. Later use must reconstruct the new contract, not reproduce a recommendation. A direct source-reading route remains a serious alternative.


## 7. Productive synthesis: reuse, selective independence and evidence-preserving evolution

The [developed shared workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/research/developmental-tensions-and-intellectual-instruments.md#6-develop-instruments-a-and-b-together-an-architecture-workpiece-that-generates-the-next-discriminator)
extends sections 3 and 6. In historical #1140/#1141, extraction of six shared
workspace identity helpers preserved compatibility of selected actual payloads,
but the initial runtime-load prediction failed. Trace the actual independent
consumer: an eager Campaign import caused unrelated source-route acquisition.
Deferring only that consumer's import preserved real use and enabled scoped
source-route separation (historical run 46571725694; not rerun). Do not impose a
global lazy-import rule, merge distinct Git contracts or claim timing.

**Changed source case, actually inspected:** at 9c2f9219, committed and prospective
source review keep local _MAX_LIMIT=250 literals; the guard-scenario extractor
reads only local simple integer assignments and literal comparisons. For a
simple guard comparing limit with 1 and that local bound, source-derived hints
include 0, 1, 2, 249, 250, 251; importing only the bound loses the latter three
under the stated rule. Historical source-sensitive comparison previously
observed this kind of loss despite scoped fixed-target compatibility. The
extractor also has its own 50 display cap and 250 request bound: equal names or
values do not prove shared policy. Retain the current evidence-bearing
representation. If a genuine shared-policy requirement emerges, compare local
representation and exact-source static binding resolution under the preserved
runtime and source-evidence contracts; no unverified runtime inference or
mandatory extra lane. A change intentionally varying target context requires a
different comparison. These are current source-derived contrasts and a
prospective alternative, not fresh runtime executions.

For the next actual architectural choice, preserve the intended relation,
derive which question a previously adequate observation leaves open, and use
that difference to construct the smallest viable changed arrangement. The
existing fixed-target and source-context comparison lessons are the specific
repertoire; direct reasoning is a serious alternative. This is a developed use
of the existing dependency and contract workpieces, not a compulsory sequence,
new approval gate or evidence of comparative effectiveness.

## 8. Developmental object substitution in Harness (2026-12-08)

**Source-grounded strategic review, not a fresh runtime execution.** The [exact comparison](https://github.com/ThorStarlord/deepseek-harness/compare/320b6435321465b99e5b06e3858083d12adf038f...af5dd9365581b8b8e544001850935969198c351f) adds a 424-line browser test and changes TypeScript configuration; production coordination mechanisms are unchanged in that range. The [test](https://github.com/ThorStarlord/deepseek-harness/blob/af5dd9365581b8b8e544001850935969198c351f/apps/web/tests/activity-review-correction.e2e.ts#L237-L421) exercises actual transport, native tool execution, owner confirmation and filesystem verification with scripted adapters. Its report-sharing identity assertion can pass with an empty-string fallback; its corrective prerequisite uses a captured fixture variable; and the report action is force-clicked. The reported pass is useful but was not independently rerun. [PR #80](https://github.com/ThorStarlord/deepseek-harness/pull/80) remains the evidence record; deterministic replay does not establish live-provider competency or owner acceptance.

**Intended object:** a personal Superagent that organizes genuine multi-repository development within delegated authority. **Changed object:** knowledge of an integrated coordination journey. The former benefits from the latter, but the same successful scenario could coexist with a product that still requires the owner to locate reports, relay evidence, and arrange routine follow-up, or a live coordinator that cannot derive appropriate next work. This is the separating case: correct transport and scripted execution do not constitute situated supervisory intelligence. It is not evidence that the current architecture necessarily fails or that owner confirmation should be removed.

Compare three feasible next responsibilities: (a) strengthen the deterministic scenario, including exact attribution and current-turn evidence; (b) exercise a bounded genuine development objective with an authorized live provider and existing product mechanisms; (c) improve a demonstrated interaction or continuity limitation. Retain inexpensive consequential verification repairs. When safe and available, genuine utilization can reveal which product improvements create the most value; construct those and return to the original work where practical. A missing provider, protected authority or unsafe isolation can block that route; focused verification or independent useful construction may then be the better next action. Do not plant a defect merely to elicit correction. Do not require live trials when a deterministic check is the appropriate evidence for the actual change.

The reusable discrimination is between a legitimate enabling increment and substitution of its object for the governing outcome. Candidate manifestations include verification displacing product development, simulation mistaken for intellectual realization, local advancement with strategic stagnation, and displacement of administrative burden. Owner authority is distinct from administration; the former remains protected even if routine coordination can be delegated. This adds a worked application of the existing outcome-and-boundary trace and value-producing action preference, not new canonical vocabulary, a new Skill or evidence that the proposed strategy has been exercised or is generally superior.
