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
