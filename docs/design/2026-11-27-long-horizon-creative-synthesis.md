# Long-horizon creative synthesis: trajectories, relations and culminations (design, 2026-11-27)

Status: design for the initial construction increment on `feat/long-horizon-synthesis`, from `main@077edc09` (after PR #652).
Advisory. A synthesis changes no Working Architecture, no Working Book, no Identity, Structure, Realization or Expression record,
applies nothing, and is not canon. It invokes no agent and no critic by itself.

Governing sources: `MISSION.md` (hard invariants, author authority), `docs/design/2026-10-09-living-story-studio.md` (agent-first
contract, noncanonical working material, explicit owner actions), `docs/design/2026-11-27-evidence-grounded-reconsideration.md`
(the consequence lineage this builds on).

## 1. The responsibility

An author selects one to three existing creative developments (persistent questions, or Architecture mechanisms: a node or a link),
writes what they want to understand in ordinary language, and may name a possible culmination. Auteur prepares one bounded request
built from the owners of each source. A fresh agent returns one structured synthesis. The owner validates it and stores it beside
the request. The synthesis reads as a trajectory first: stages across Books, how each becomes available, how it changes what came
before, and what remains open. Portfolio relations (reinforcing, independent, complicating, incompatible, necessary or helpful
preparation) and culmination conditions (necessary preparation versus optional enrichment, and what earlier Books keep as their own
experience) appear inside the same judgement. They are not three engines.

## 2. Ownership: what each component owns

| Responsibility | Owner (existing or new) | Decision |
|---|---|---|
| Source evidence: Working Architecture (nodes, links, phases) | `studio_architecture.py` (`_candidate`, `project_architecture`) | Reuse. Read now; the candidate fingerprint is recorded. |
| Narrative identity of a question | `studio_architecture_question_projection.py` (`project_architecture_questions`) | Reuse. Questions are identities; standing is read there. |
| Cross-Book evidence | `series/working_book_architecture.py` (`book_numbers`, `book_elements`) | Reuse. Elements cite nodes (`series_refs`) and questions (`question_refs`); coverage counts are exact and read now. |
| Selected creative alternative and its instruction | Revision request provenance (`studio_architecture.py`, `requests/<sha>/request.json`) | Reuse. The request keeps the full record; the consequence packet only clipped it. Recovery is validated by lineage (section 6). |
| Accepted or qualified judgements about a consequence claim | `studio_architecture_reconsideration.py` | Reuse as handoff source (section 7). It stays the owner of reconsiderations. |
| Proposed developmental judgement (trajectory, relations, culmination) | **`studio_architecture_synthesis.py` (new)** | New owner of one judgement type. It has request, response, result and refusal records, a latest pointer, and standing, all in the consequence lineage. |
| Standing (current, superseded, stale) | Synthesis owner, from a recomputed evidence fingerprint | New, in the same pattern as consequence standing. |
| Authorial acceptance | None in this increment | A synthesis is never applied. Any later change to the Architecture goes through the existing revision and apply owners. |
| Narrative canon and commitments | Existing owners only | Not touched. |

## 3. Options considered

- **(a) Extend the existing inquiry owner.** Rejected for the first increment. Inquiry anchors name Architecture nodes, links, questions or one Book element. It has no trajectory contract, no stage or relation vocabulary, and its prior exchanges carry text without binding to evidence. Widening it would blur an answer-to-a-question with a judgement over time.
- **(b) Compose consequence analysis and reconsideration.** Rejected. Both examine a pending revision's change. A synthesis looks forward from developments that already exist, with no pending revision.
- **(c) A bounded synthesis owner that consumes the owners above.** Selected. It reuses the consequence lineage for storage, refusal, freshness and the host-agent contract. It adds one judgement type and nothing else.
- **(d) A derived projection over existing records.** Rejected. A trajectory is an agent judgement. Presenting it as a projection would present a judgement as a record.
- **(e) A dedicated persistent trajectory store.** Rejected. The request, response and result already persist beside the owner's lineage. A second store would duplicate lifecycle and standing.
- **(f) Three engines (trajectory, portfolio, culmination).** Rejected by the mission. One contract carries all three, and the trajectory is its spine.

## 4. Developments and admission

The author selects one to three developments from the current Architecture: a persistent question, a mechanism node, a mechanism
link, or the selected creative alternative of a pending revision. Each selection is read by the owner, which records its identity
and text. A development that no longer exists in the current Architecture is refused by name.

Admission is explicit. The request carries four evidence sets, which are kept distinct:

- **historically available:** evidence the owner read for this request, identified but not necessarily shown;
- **supplied:** evidence whose content is in this request (a development's own text, its Working Book element excerpts, its
  coverage record, the links among the selected developments, the author's vision and accepted constraints, and any handoffs);
- **recovered:** exact source wording recovered by an owner-qualified path (the full selected alternative, the full revision
  instruction, the full mechanism record);
- **cited by the agent:** what the answer names. A citation resolves only to supplied or recovered evidence. A citation to
  something that existed but was not supplied is refused with that reason.

An identifier's existence is not proof that its content was available. The reconsideration owner had admitted every packet
identifier, not the claim's supplied identifiers, and section 6 repairs that.

The coverage record also states, for each cited element, whether its identical text appears in another Book (an exact text
comparison, not a judgement). The Spring Ledger study holds such repeats (Book 25 carries Book 24's elements word for word), and the
owner states the fact so a reading does not mistake a repeated record for a new development.

Bounds: at most three developments; at most twelve Working Book element excerpts per development, each excerpt at most 400
characters and labelled when truncated; exact counts of readable elements, considered elements and citing elements regardless of
listing bounds; at most two handoffs; at most four criticisms. Recovered records are capped at 8,000 characters and labelled when
longer, so a full selected alternative is not truncated in practice.

## 5. The synthesis contract (`SynthesisAnswer`, schema version 1)

- `trajectory`: two to six stages. Each stage has `book` (an existing Book number, or null), `horizon` (`existing_book` or
  `proposed_book`), `development` (what happens, conditional when proposed), `becomes_available` (the earlier condition that makes
  it possible, cited), `changes` (what it changes in what earlier developments mean or make possible), `basis` (`recorded`,
  `inferred` or `proposed`) and `evidence`. Stages are ordered by developmental dependency. A stage's book number is a placement,
  not a claim of chronology, unless the record states it.
- `relations`: zero to eight. Each has `kind` (`prerequisite` (necessary), `preparation` (helpful), `enables`, `complicates`,
  `reinforces`, `independent`, `incompatible`), `between` (developments `d1` to `d3` or stages `s1` to `s6`), `dependence`
  (`causal`, `thematic`, `sequential_only` or `none`), `reason` and `evidence`.
- `culmination`: present when the author named a culmination; optional otherwise. Holds `statement`, `necessary` (preconditions),
  `enrichment` (optional strengthening), and `standalone_value` (what the earlier Books keep as their own experience if the
  culmination never arrives).
- `alternative_paths`: one to three. Each has `ordering` (what occurs earlier, later or differently), `effect` (what changes for the
  reader and the developments), `viability` (`viable`, `weakened`, `closed` or `unresolved`) and `evidence`.
- `opportunities`: zero to three. Each names two or three developments whose interaction yields something neither gives alone.
- `reader_experience`: what makes the trajectory compelling as an experience.
- `open_decisions` and `uncertainty`: what should remain open, and what the record does not establish.
- `criticism_assessments`: zero to four, each assessing a criticism the request supplied by its owner identifier (verdict and reason),
  as in reconsideration.
- `changes_from_prior`: zero to four. Used only by a follow-up request; it states what changed in the judgement and why.

The owner validates cited identifiers, stage and development references, the requirement of evidence for `recorded`, `inferred`
and for the necessary relations, the existence of each Book number, criticism identities, and the presence of a culmination when
the author named one. A refused answer is kept beside its refusal and never becomes the synthesis.

The distinctions in the mission (necessary preparation versus helpful preparation, causal dependence versus thematic resonance,
developmental sequence versus chronological adjacency, emergence versus repetition, earned culmination versus predetermined
fulfilment, productive tension versus destructive interference, possibility versus commitment) are represented only where a field
carries them: `kind` (necessary and helpful, and tension and interference), `dependence` (causal and thematic), `basis` (recorded,
inferred, proposed), `viability`, and `standalone_value` (possibility that does not depend on culmination). Whether those fields
improve the reasoning is tested by the exercises (section 10), not assumed.

## 6. Repairs to the reconsideration owner (`studio_architecture_reconsideration.py`)

**6.1 Provenance-bound recovery of the selected creative alternative and its instruction.** The consequence packet clips the
selected alternative to 600 characters and the revision instruction to 1,200. A reconsideration of a reach claim recovers both in
full from the revision request the analysis names (`review_request_sha256`). Lineage is validated before a record is recovered:
the revision request must exist and have the revision role; its `selected_creative_alternative` must carry the same
`inquiry_request_sha256` and `hypothesis_id` that the packet item carries; the full text must begin with the packet's clipped text
(ignoring its ellipsis); and the instruction's full text must match the packet item's `sha256`. Recovery that fails any check is not
admitted and the reconsideration names the failure. The recovered record keeps the author's question, the description (what changes,
how it operates, who faces the choice, what it costs, what the reader must weigh) and the considered mechanisms, so the creative
significance is available to the agent.

**6.2 Evidence admission.** `allowed_evidence` previously included every packet identifier. It now equals the identifiers whose
content this request supplies (the claim's own evidence) plus the recovered records. Packet identifiers outside the claim are listed
as `historically_available`, with no content. A citation to one is refused with the reason "its content is not supplied to this
reconsideration". A citation to an identifier the request never named keeps the existing refusal.

**6.3 Standing.** `_row` called `_standing(..., latest=True)` unconditionally. An analysis that is no longer the latest, while the
same proposal is still live, therefore read as current. A shared helper `analysis_standing(store, request_sha)` in the consequence
owner now derives latestness from `latest_request.json`, the same way its history rows do. The reconsideration reads that helper.
Historical reconsiderations keep their provenance: their standing is `historical`, with the analysis's own standing carried.

**6.4 Handoff.** `reconsideration_handoff(store, reconsideration_request_sha256)` returns a read-only bundle for a `ready`
reconsideration: analysis identity and result bytes sha, claim identity and sha, reconsideration request identity, disposition,
revised judgement, evidence with each record's owner, version and freshness, remaining uncertainty, downstream items, criticism
verdicts, current or historical standing, and refused-attempt count. The bundle is advisory and cannot be used as canon.

## 7. The lifecycle of a synthesis

- **Prepare** (`prepare_architecture_synthesis(store, question, developments, culmination?, handoffs?, criticism?, prior?)`): explicit
  only; reads owners, writes the request (`architecture/synthesis/requests/<sha>/request.json`) and updates the latest pointer; no
  record changes. The request sha is deterministic (no nonce), so an exact replay is possible.
- **Complete** (`complete_architecture_synthesis(store, payload)`): refuses when the request is absent, the role is wrong, or the
  stored response differs. Refused answers are kept under `refused/` with the owner's refusal. A valid answer is stored as
  `response.json` and `result.json`.
- **Project** (`project_architecture_synthesis(store)`): the latest synthesis with its standing, and the earlier syntheses.
  Standing is `current` when it is the latest synthesis of the same developments and the evidence fingerprint recomputed now equals
  the stored one. `superseded` means a later synthesis of the same developments exists; a synthesis of other developments does not
  supersede it. `stale` means the evidence has changed since preparation, or a development is gone. The fingerprint covers the whole
  source each record was read from, not only the excerpt the packet supplies: a change beyond an excerpt still makes the standing
  stale. A stale or superseded synthesis remains readable with its provenance.
- **Follow-up.** A follow-up request names the prior synthesis, may add criticism and handoffs, and carries the prior judgement as
  text only ("earlier judgement, not evidence; cite nothing from it"). Its answer states `changes_from_prior`. The follow-up is the
  continued creative investigation; it is the only route by which criticism changes a judgement.

## 8. Served journey

In the Architecture surface, beneath the consequence panel, a "Synthesis" section. Progressive disclosure, with the same control
vocabulary as consequence and reconsideration:

1. Choose up to three developments from the current questions and mechanisms, and write the question in ordinary language.
2. Optionally name a culmination, and optionally use an accepted reconsideration as a handoff.
3. "Prepare synthesis" shows the request as awaiting a coding agent, with the fingerprint.
4. The completed synthesis reads as a trajectory first (stage cards with book, horizon and basis), then relations, culmination,
   alternatives, opportunities, open decisions and uncertainty. Evidence sits in disclosure with identifiers, freshness and owner.
5. Criticism is entered beneath a synthesis, and "Continue from this" prepares a follow-up. Its result states what changed.

No step applies anything. The page never presents a judgement as a record.

## 9. Verification plan

- Owner tests: the repairs (6.1 to 6.4), each with a regression test; synthesis prepare and complete round trip; deterministic
  request; refusals for unknown developments, unsupplied citations, unsupported `recorded` stages, unknown Book numbers and
  criticism identities; a refused answer kept beside its refusal; the result bytes unchanged; standing current, superseded and stale.
- Served: the section appears; preparation shows the awaiting state; a completed synthesis renders stage cards at 1440 px and
  390 px with no overflow and no page error; unsent text survives a re-render.
- Named boundaries for L2: the consequence and reconsideration owners (their repairs change standing and admission), and the
  served Architecture page.

## 10. Exercises and evaluation

Exercises use the seeded Spring Ledger study (`scripts/consequence_exercise.py seed`), which holds Books 24 and 25 with 182 Working
Book elements, persistent questions, and a candidate Architecture. Each exercise prepares through the owner, and a fresh agent's
unedited answer is completed through the owner. Nothing is applied.

- **A, developmental trajectory:** the Special Draw Right and the lineage crews (`th_maintenance` with `inst_lineage_crews`), across
  Books 24 and 25 and a proposed next Book.
- **B, interdependent developments:** two questions (`q-right-revocable` and `q-compact-settlement`), with at least one interference and one new opportunity.
- **C, earned culmination:** the finale choice (`q-finale-mechanism`), with the author's named culmination, distinguishing
  necessary from enriching preparation.
- **D, reflective synthesis:** a follow-up of Exercise A, with an author criticism and an accepted reconsideration from PR #652 as a handoff.
- **E, integrated journey:** the served page, with the authentic answers pasted for their exact request fingerprints.

An ordinary-inquiry comparison (the existing inquiry owner, same developments) accompanies Exercise A. Independent critics
evaluate creative substance, not contract compliance. The evaluation records originals, failures, criticisms and revisions.

## 11. Limits accepted for this increment

- The author chooses developments explicitly from the current Architecture. Choosing them from natural language is not built here.
- Stages beyond the existing Books are proposals. The Working Book holds two Books in the seeded study; the synthesis does not
  invent Book content.
- One synthesis judgement type; no persistent trajectory graph; no applied or accepted trajectory.
- Human author evaluation is not claimed. Agent answers are a small sample; their quality is evaluated, not generalised.

## 12. Increment 2: claim-basis verification and reflective follow-through (2026-11-27)

Status: decision recorded before the contracts in this section are implemented on `feat/claim-basis-verification` from `main@752817c9` (after PR #653). Advisory, as sections 1 to 11.

### 12.1 The problem it addresses

The v2 quotation contract established textual grounding: a quote is verbatim in the cited item. The v2 critics still found, in about a third of
the Exercise B and C claims, that the quoted words did not carry the interpretation attached to them: present tense read as
achieved, a conditional read as an event, agent-proposed text labelled as record, and a relation that outran its premise. Textual
grounding is therefore necessary and insufficient. The responsibilities are distinguished as follows.

| Responsibility | Governing question | Owner after this increment |
|---|---|---|
| Referential grounding | Does the referenced evidence exist, and was it supplied? | Synthesis and reconsideration admission (sections 4 and 6.2). Unchanged. |
| Textual grounding | Do the quoted words appear in the cited evidence? | `_grounded` in the synthesis owner. Unchanged. |
| Semantic grounding | Does the cited evidence support the interpretation? | **New: claim-basis verification** (this section). |
| Relational grounding | Does the evidence warrant the relation between two claims? | The same verification, for a relation claim. |
| Developmental grounding | Does the evidence warrant a dependency between stages? | The same verification, for a stage or a necessary condition. Dependents are derived by the owner (12.5). |
| Creative judgment | Is the possibility worthwhile? | Not verified. The verifier reports what remains creatively open (`creative_room`) and never ranks creative value. |

These are intellectual distinctions. Only semantic grounding earns a new owner; the others are already served by an existing owner or
are deliberately left to the author and to creative critics.

### 12.2 Approaches considered

- **A. Independent verification after synthesis.** Selected as the core. A fresh agent judges one claim against the exact evidence the
  original agent was given. It is a judgement about a judgement, so it is a new owner, `studio_architecture_verification.py`.
- **B. Evidence interpretation before synthesis.** Investigated, not built. It would store an interpretation of each source before the
  synthesis reads it. That is a new persistence subsystem and it would fix a reading before the author's question is in view. The
  measured failures did not come from missing interpretations: quotes were present and the misreadings were in what the quotes were
  attached to. Revisit only if Exercise A shows the verifier cannot judge meaning from the packet alone.
- **C. Reflective correction after criticism.** Selected as follow-through, with no new correction owner. A verification judgement may
  enter a follow-up synthesis as one criticism, carrying the verification's identity. The follow-up's existing criticism assessment and
  `changes_from_prior` perform the correction, and the prior synthesis is kept.
- **D. Selective or adaptive composition.** Partly adopted. Verification is requested per claim, and the owner names the claims others
  depend on (12.5), by a rule over the record's own references. No importance score, no adaptive engine, no ranking of claims.

### 12.3 Ownership and storage

`studio_architecture_verification.py` (new) owns the claim verification lifecycle: prepare, complete, project. It reads one completed
synthesis by its request identity and its stored result. It writes only under `architecture/synthesis/verifications/`. It never writes
the synthesis request, response, result or pointer, and it never applies anything.

Request, response, result and refused records follow the consequence lineage (`requests/<sha>/`, `refused/`, a latest pointer per
claim). Standing is computed, not stored: `current` when the evidence
fingerprint recomputed now equals the one at preparation; `stale` when the evidence the synthesis read has changed. A claim has one
request for a given synthesis: its identity is its inputs, with no sequence, so a claim is checked once for that synthesis. A changed
synthesis is re-synthesized, and its checks are read as stale. (An earlier draft of this section named a `superseded` standing for
verifications; it was unreachable and is removed.) A verification's standing is therefore `current` or `stale`: `stale` applies
when the evidence the synthesis read has changed.

### 12.4 The verification contract (`ClaimVerification`, schema version 1)

The claim is named by reference: `s1` to `s6` (a stage), `r1` to `r8` (a relation), `a1` to `a3` (an alternative path), `o1` to `o3`
(an opportunity), `n1` to `n4` (a necessary culmination condition), `e1` to `e4` (an enrichment condition).

The verifier receives the complete evidence the original synthesis was given, with the exact stored text of each item, its owner,
freshness and epistemic status or attribution where the record has one. It receives the claim's wording and the basis the synthesis
gave it. It returns:

- `evidence_register`: what the cited evidence actually establishes about the premise: `established`, `inferred_from_established`,
  `agent_proposed`, `author_stated`, `not_established` or `mixed`.
- `judgment`, one of eleven values: `supported`, `defensible_inference`, `creative_speculation`, `overreaching`,
  `temporal_misreading`, `modal_misreading`, `attribution_error`, `standing_confusion`, `unsupported_relation`, `contradicted`,
  `insufficient_evidence`. The set is bounded for this increment; exercises decide whether it needs another value.
- `affects`: `creative_possibility`, `asserted_condition` or `load_bearing_premise`.
- `reasoning` (at most 600 characters), `evidence` (identifiers from the packet), and `quote` (verbatim words from a cited item).
- `alternative_reading` (what the evidence does support, when the judgement is not `supported`) and `would_settle` (what evidence would
  settle an `insufficient_evidence` judgement).
- `creative_room`: what remains creatively possible and which parts must be treated as proposals rather than record. It is always
  required. A verification that narrows possibility without saying so is a defect of the verifier.

The verifier does not receive the synthesis's reasoning, reader experience or other judgements: only the question, the claim's wording,
the claims that use it, the developments, and the evidence the synthesis read. This keeps the verifier from defending the synthesis.

The instruction states every owner-enforced limit, generated from the same constants as the schema. The first authentic run showed why:
one answer (Exercise C, claim s1) was refused because `creative_room` ran to 401 characters against a 400-character bound that the
instruction did not state. The refusal is kept; the instruction was corrected; the same claim was re-prepared under the corrected
instruction and accepted on its first attempt. Every other verification in this increment was prepared under the earlier instruction,
which stated no limits and produced no other length refusal. This is recorded as a difference between requests, not hidden.

Owner checks: the claim exists in the synthesis; every cited identifier was in the packet; a quote comes from a cited item and is
verbatim in it; an
interpretive judgement cites evidence; a misreading, overreach, contradiction, unsupported relation or standing confusion gives an
alternative reading; `insufficient_evidence` names what would settle it; a stage the synthesis labelled `recorded` cannot be judged
`supported` on evidence the verifier itself marks `agent_proposed` or `not_established`. The last rule checks the verifier's
consistency, not its meaning. A refused verification is kept beside its refusal and does not become the verification.

### 12.5 Load-bearing claims, derived from the record's own references

A claim is load-bearing when another claim uses it: it is the `between` reference of a relation of kind `prerequisite`, `enables` or
`complicates`, or of an opportunity. The owner lists those dependents by reference. It reports a count of dependents, not a score, and
it does not rank claims by importance. The served page offers "Check this claim" on every claim and marks the load-bearing ones
"others depend on it". The exercises test whether selective checking of these claims finds more problems per verification than checking
an arbitrary subset.

### 12.6 Owner-derived changes from prior

A follow-up's `changes_from_prior` is the agent's account and is not the sole account. The owner derives a comparison between the
prior and the follow-up answers, at read time, from the stored results:

- Stages are matched one to one by the similarity of their development text. A pair with identical text is unchanged; a pair with
  similar but different text is `reworded`. An item in the same slot of the other answer that keeps at least 30 percent of its words
  is matched as `revised`: the owner reports the slot, and does not decide whether it is the same judgement. Without this rule, a
  corrected stage (Exercise F: two stages) was reported as an unrelated removal and an addition, which overstated the change. An
  unmatched prior stage is `removed` and an unmatched new stage is `added`. Matched pairs
  are compared for placement (book, horizon), basis, the evidence set, `becomes_available` and `changes`.
- Relations are compared after mapping each stage reference to the matched stage, by kind, dependence and the mapped pair. A relation
  whose stage was removed is reported as withdrawn with that stage.
- Alternative paths are matched by ordering text and compared for viability. Opportunities are matched by text. The culmination is
  compared by statement and its conditions. Open decisions and uncertainty are compared as exact strings.

What the comparison cannot establish is stated, not hidden: a `reworded` stage may be the same judgement in different words or a
changed judgement; the owner reports the similarity pair, and the author decides. The agent's list is shown beside the derived list,
with both counts. Immaterial wording changes are listed as `reworded` without an explanation being required of the agent.

### 12.7 Follow-through into a synthesis

A follow-up synthesis may name completed verifications of claims in the prior synthesis (`verifications`). Each becomes one criticism.
The text names the claim by its own wording, states the verifier's judgement and reasoning, and is labelled as a verifier's judgement,
not as evidence. It does not carry the verifier's evidence identifiers: a follow-up numbers its evidence afresh (a culmination absent
from the follow-up shifts every later identifier), so an earlier identifier could point at a different item. A verification is carried
only while the evidence it judged is unchanged; a stale check is refused by the owner and dropped from the page's carried list. The
owner records the verification identity beside the criticism, so the follow-up's criticism assessment can be traced to its source. The
total criticism bound of four still applies.

### 12.8 Limits accepted for this increment

- The verifier is a fresh agent; it is not an independent human judgement, and agreement with critics is not proof of correctness.
- The verification vocabulary is bounded and was chosen before exercises. Its adequacy is tested, not assumed.
- Natural-language development selection is not built. It is deferred. The findings are: the author's developments are selectable from
  the current questions and mechanisms, but a sentence such as "how might the revocable-rights conflict interact with the Mill Compact"
  needs a retrieval step that maps words to developments and reports its ambiguity. That step would be an agent judgement, and a
  reversible author selection would be needed before anything is prepared. It is a separate responsibility and is recorded for later.
- The load-bearing rule is a record-derived rule, not a score. On the three exercised syntheses it did not concentrate problems:
  Exercise B had no load-bearing claim at all, because its relations reference developments rather than stages; in Exercises A and C most
  problems were in relations and alternatives, which the rule does not select (evaluation record, sections 4 and 6).
- No author disagreement is recorded as a structured judgement. An author's disagreement enters as criticism of a follow-up, and that is
  the only route by which it changes a later judgement.

## 13. Increment 3: parallel configurations and reflection on a portfolio (2026-11-28)

Status: decision recorded on `feat/creative-portfolio-culmination` from `main@8b707652` (after PR #655). Advisory, as sections 1 to 12.
The increment's evidence is `docs/qualification-evidence/creative-portfolio-20261128/`.

### 13.1 Standing is per configuration, not per developments

A named culmination makes its own configuration of the same developments (`configuration_sha256`, present only when a culmination is named).
A synthesis is the latest judgement of its configuration. Without a culmination, the configuration is the developments alone, as before.

Consequence: two culminations of the same developments are parallel investigations; neither supersedes the other, and an unanswered
alternative stays answerable on the page. A follow-up supersedes what it follows only within the same configuration.

Considered and rejected: keeping standing per developments (it hid an unanswered sibling alternative and labelled it superseded);
keying standing by question (rewording a question would then escape the supersession of its own follow-up).

Requests prepared before this change keep their standing, because their pointer is the developments key and that is what they used.

### 13.2 Two instruction repairs at the owners that enforce the rules

- The consequence analysis's current instruction (version 3) now states the mechanism counterevidence rule the owner enforces. Version 2
  already stated it; version 2 is unchanged.
- The architecture instruction now states that an interpretation's `affects` takes node identifiers only. The rule was enforced and
  not stated; a fresh agent's answer naming phase identifiers was refused whole.

Both repairs change the identity of new requests and leave every stored request, response and result as it was. Consequence: a
replay of the earlier Spring Ledger seed no longer reproduces the PR #655 request identities, so the served reconsideration handoff is
exercised by a fresh chain rather than by replay.

### 13.3 Reflection on a portfolio

A follow-up carries criticism and carried verifications (section 12.7). In this increment the criticism of a portfolio changed the
judgement it had reached: a category confusion (an author's design question treated as an in-world motive), an overstated causal
relation, and an internal contradiction about whether two developments are coupled were each withdrawn or restated, and a proposal
that the record does not state was added as a proposal. The owner derived the comparison from the stored answers; the agent's own
`changes_from_prior` was checked against it by a fresh grounding critic, which found residual overreaches in labelling (recorded in
the evidence record, section 10).

Identity note (from the independent review of this increment): a culmination request prepared before this change keeps its stored
identity and standing; an identical culmination request prepared after the change has a new identity, because it now carries
`configuration_sha256`. Requests without a culmination are unaffected. A follow-up that adds or changes a culmination is a new
configuration and does not supersede the synthesis it follows; a follow-up that keeps the same culmination does.

## 14. Prospective Book placement and culmination provenance (decision recorded 2026-11-28, Series-scale increment)

Status: decided for the Series-scale increment on `feat/series-scale-development` from `main@b11318e9` (after PR #656). Advisory, as sections 1 to 13. The owner-reserved semantics were authorised by the mission owner (prospective noncanonical placement across a declared horizon; bounded culmination provenance).

### 14.1 Investigated representations and the choice

- The Series planning contract `SeriesIdentity` (ADR 012, `series_identity.yaml`) already has `book_count` and numbered `BookPlan`s, but it is the author's declared plan. Auteur writes no acceptance record for it and keeps no noncanonical proposals in it. It is not the place for a proposed placement.
- The Working Book owner (`series/working_book_architecture.py`) holds one Book's detailed function under `architecture/books/<n>/`. It is per Book, and it is not where a Series-wide judgement about where a development falls should live.
- The synthesis owner already holds exactly the judgement needed: a trajectory of stages, each with a `horizon` (`existing_book` or `proposed_book`) and a `book` field. Its `book` field names an existing Working Book, and it refuses a Book number on a proposed stage. That refusal protects the invariant that an existing Book reference is never a proposal. It is kept.
- Choice: add a separate `placement` field to a trajectory stage, and leave `book` as the recorded reference to an existing Working Book. Placement kinds: `book` (Book n, existing or not yet written), `range` (first to last), `after` (a relative position after an earlier stage of the same trajectory, no number) and `open` (deliberately undecided). A proposal about an existing Book therefore stays `proposed_book` with a placement, and is never `existing_book`.
- Declared horizon: an input to preparation, `horizon_books` (1 to 60), stored in the request inputs only when the author gives it. It is the Series horizon the author declares (for the Wandering Islands, the Story Vision's twelve Books). No `series_identity.yaml` is read, so the synthesis never infers a horizon from a plan it does not own. When no horizon is declared, numbers are limited to 1 to 60 and no horizon claim is made.

### 14.2 Rules (owner-enforced)

- A proposed stage states a placement in a new answer. Stored answers from before this change have no `placement` and still validate and read as they were.
- An existing-Book stage carries no placement.
- A `book` placement or a range end must not exceed the declared horizon. A range runs forward. An `after` placement names an earlier stage of the same trajectory.
- A placement creates no Book, no Working Book, no content and no acceptance. Tests check that the Book set is unchanged.

### 14.3 Culmination provenance

- Three dimensions, kept apart. **Origin** is what the author recorded when preparing a named culmination: `author`, `auteur_proposed`, `collaborative`, or `not_recorded`. It is recorded only when the author gives it, and it is refused without a culmination. It is never inferred from the form in which the culmination was entered, and historical configurations say `not_recorded`.
- **Investigative standing** is derived: `under_investigation` for a prepared culmination, or `changed_in_follow_up` when a follow-up gives a different culmination from the one it follows. Withdrawal has no recording action in this increment, so no withdrawn state exists.
- **Authority** is always `not_adopted`. No narrative owner in the synthesis path adopts a Series ending. A Series ending is adopted only in the author's Series plan, which this owner does not write. No acceptance system was added.
- Origin does not create a new configuration. `configuration_sha256` keys standing by developments and culmination text, so the same culmination with two origins is one configuration with two requests.

### 14.4 Instruction repairs and identities

- Review repair (2026-11-28): an existing_book stage with basis `proposed` is refused, because a proposal about an existing Book is a proposed_book stage with a placement; an existing Book number above a declared horizon is refused. The instruction states both rules.
- Identity consequence (stated, not avoided): the request fingerprint covers the system text, the output contract and the user packet, and the instruction and contract changed. An identical synthesis re-prepared after this change is therefore a new request, and it supersedes the earlier answer in the owner's standing. The earlier answer stays stored and reads as superseded; nothing is rebound.
- The synthesis instruction now states the placement rules, the kinds of question (author's design question, in-world question, narrative mystery, reader knowledge, proposed future investigation) and the culmination origin rule.
- Every synthesis request prepared after this change has a new identity, because the instruction text and the packet (`prospective_placements`, `culmination_origin`) are part of the request. Requests prepared before are not rebound: their stored request, answer and standing are unchanged.
- Test fixtures that complete a proposed stage now state `{"kind": "open"}`. This is a test change, not a rule relaxation.

### 14.5 Not decided here (recorded as open)

- Whether a proposed placement should later be reconciled with a Series plan's `BookPlan` numbers. Only the author can do that, through the Series plan.
- Whether the served page should carry the declared horizon and origin controls. This increment adds them only as far as the owner requires; see the served-journey record.
- Whether the Series-level judgement should be reconciled with a Book's own placement records. Not decided; the Book carries the proposal it was developed from and no more.

### 14.6 Series-to-Book handoff (gap found during construction, implemented 2026-11-28)

- Gap: the Working Book develop request (`series/working_book_architecture.py`) carried the Series architecture, the Book's own source and the Story Vision, but no synthesis judgement. A prospective placement made in a synthesis therefore could not reach the Book that it placed. The only route was to copy the placement into the Book's source by hand, which the owner would then treat as author source.
- Decision: `book_prepare(..., proposals=(synthesis request sha, ...))` carries completed syntheses into a **develop** request as `series_proposals`, with `authority: noncanonical_series_proposal`. Each trajectory stage is listed with its placement and its id `<sha>#s<n>`. A culmination is listed with its recorded origin and `authority: not_adopted`. A carried synthesis must be completed; an unknown or uncompleted one is refused. Revisions do not take proposals in this increment.
- A Book element cites a stage with a new reference kind `series_proposal`. The owner accepts the citation only if the id is one the packet lists. Inherited claims grounded only in such a reference are reported as `series_synthesis_proposal`, never as `author_source`.
- Identity (review repair): proposals are sorted before the packet is built, so their order does not change a request. Each proposal reports `standing: current | superseded` from its synthesis's latest pointer; a superseded synthesis may still inform a Book, labelled as superseded.
- Identity: a develop request without proposals keeps its packet and settings. A develop request with proposals, and every Book develop request after this change, has a new identity because the output contract gains the new reference kind. Stored Book requests and records are unchanged.
- Freshness: a Book records the synthesis requests it was developed from (`series_proposals` in its record). The synthesis results are immutable once completed, so the carried proposals do not stale by themselves. A later synthesis does not change an earlier Book's record.

### 14.7 A finding from construction: the Series architecture and Book source

- Any new author working item (not a creative intention) changes the Series architecture's author-source fingerprint, so the architecture becomes stale. The Book develop route needs a Book source record, so an author who adds Book source after the architecture must re-prepare the architecture, and every synthesis evidenced by it becomes stale. This is the owner's intended behaviour, and it is recorded here rather than worked around.
- The study placed its Book source records as creative-intention items (`intention_status: provisional`, group `book-N`). Intention items are excluded from the architecture's author-source fingerprint, so the architecture stayed current. The Book develop packet still reads them as its source. This is a provenance weakness: the owner treats a placeholder recorded as an intention as the Book's source, and the packet does not distinguish a placeholder from author writing. Recorded as an open gap; the study's placeholders say they are not author material.
- The Series synthesis instruction named `schema_version (1)` while its contract requires `2`. Two of the three fresh agents reported the conflict and followed the contract (`schema_version` 2), and all three completed on first pass. The instruction is corrected in this increment (not in the stored requests, which keep their earlier wording).

## 15. Cross-scale creative inheritance (decision recorded 2026-11-28, second Series-scale increment)

### 15.1 Findings this increment answers

- The Series construction's counter-gift token (d-CTG) reached no Book. The develop packet carried syntheses (placements and culmination statements), not the creative content of the construction. The creative substance was lost at the Series-to-Book boundary.
- Books were developed in parallel, so no Book inherited an accepted earlier Book's record. Book 3 cannot be developed from Book 2 without a route for the accepted Book 2 record to reach it.
- A Working Book revision drops its proposal lineage. `book_apply_review` rebuilds `current.json` from the review and keeps neither `series_proposals` nor `source_items` of the develop request, so an applied revision loses the citations its elements made to Series proposals. The revision request also refuses proposals.
- A study placeholder is typed as author-directed: `CanvasItem.intention_status` is "author-directed", so the Book packet and the Series architecture both present a construction placeholder as author material.
- The develop instruction names no `series_proposal` reference and states none of the four owner rules that refused the first-pass answers (author decisions are `derived` and `unresolved`; a conditional element cites its assumption or decision; every listed unresolved item is `unresolved`; a typed edge targets a Book element or Series node, never a Series question).

### 15.2 Decisions (owner-level, inside the delegation envelope)

**D1. Creative proposal set.** A Series-level construction is recorded as a `CreativeProposalSet` owned by the Series architecture (`series/creative_proposals.py`). Each proposal is one source-qualified creative proposal: an id, a short label, its statement, its artistic purpose, a placement (the synthesis placement union, reused), dependencies on other proposals in the same set, relationships, alternatives, future significance and unresolved assumptions. Each proposal records a `source` (the construction section it came from, and its label: `proposed`, `recorded`, `author-fixed` or `inferred`). The set's authority is `noncanonical_creative_proposal`. Proposals are stored as one immutable file per set, identified by the sha256 of its canonical JSON. A proposal is cited as `<set sha>#<proposal id>`.
- Why not a synthesis: a synthesis is a judgement about placement and culmination; it has no field for artistic purpose, relationships or alternatives, and widening it would change the verdict schema that completed syntheses are stored under.
- Why not Series architecture nodes: that would change the Series candidate's identity and stale every Book that was developed against it.
- A Book develop names the proposal references it needs. The owner carries only those into the packet, so a Book does not receive the whole construction.

**D2. Prior Book inheritance.** A develop request may name predecessor Books. Each one's accepted working record (`current.json` artifact) enters the packet as `prior_books`, labelled `accepted_noncanonical_working_record` and `not_realized_prose`, with the revision number and content sha256 of the record. A reference is `prior_book_element` with id `book-<n>#<element id>`. The owner refuses a completion whose predecessor has changed since the request was prepared (the develop request records each predecessor's content sha256).

**D3. Placeholder provenance.** `CanvasItem` gains `source_authority: "operator_placeholder" | None`, serialized only when set, so every existing digest is unchanged. A placeholder:
- is presented as `authority: operator_construction_placeholder`, never `author_directed_working_intention` and never author source;
- is grounded as `operator_construction_placeholder` in the inherited-provenance projection, so a claim grounded only in it is not reported as `author_source`;
- is excluded from the Series architecture's governing and intention sources, so adding a placeholder does not stale unrelated Series understanding;
- may satisfy a Book's source requirement only when it is declared (`source_authority` on the item), and the packet says so.
A change to a placeholder still changes the Book's own source fingerprint, so a Book stays honest about what it was built on.

**D4. Develop instruction version 2.** `_BOOK_SYSTEM` is versioned. The version-1 text is kept as `_BOOK_SYSTEM_V1`, and new develop requests record `develop_instruction: 2` in their settings. Stored requests keep the text they were built with and are not rebound. Version 2 states the four owner rules, the `series_proposal`, `creative_proposal` and `prior_book_element` reference kinds, and the placeholder rule.

**D5. Lineage through revision.** A revision packet carries the baseline's `series_proposals`, `creative_proposals` and `prior_books`, and its completion accepts the references they list. `book_apply_review` carries these keys and `source_items` forward, so an applied revision keeps them. A derived lineage projection, stored in the review and not in the artifact digest, classifies each proposal the baseline cited as `continued` (still cited), `released` (no element cites it now) or `introduced`. The owner cannot tell an accidental release from a deliberate replacement; it records `released` and leaves the judgement to the author's review.

### 15.3 Identity and compatibility

- Stored requests, responses and records are not rebound. A develop request without the new settings keeps its identity. A new develop request has a new identity because its system text changes.
- The new reference kinds extend the output contract. Historical responses still validate under their stored contract.
- The Series architecture's identity does not change: creative proposals are not Series nodes.

### 15.4 Not decided here (recorded as open)

- Whether a creative proposal ever becomes an author-adopted commitment. The owner keeps proposals noncanonical; adoption is an author action that this increment does not add.
- Deliberate replacement as distinct from accidental release. The owner reports `released`; a stated reason in the instruction is the only current evidence of intent.
- Relevance selection. The caller names the proposal references a Book needs; an automatic selector is not built.

### 15.5 Independent review: findings repaired and findings recorded (2026-11-28)

An independent implementation review of commit `abf788ff` reported one blocker, two majors and twelve minors. The repairs in `0024ac61` are:

- Blocker: the Studio mentor disclosed a placeholder as author working material and listed it as an author-directed intention. The mentor now excludes placeholders from working disclosure and intentions, and refuses a placeholder as focus. Design D3's label `operator_construction_placeholder` is now emitted on the Book packet. It is added to the packet only, so the source fingerprint and existing Books are unchanged.
- Major: a predecessor that changed between a revision's completion and its application was not rechecked at apply. Apply now refuses it.
- Major: the placeholder wiring in the Book read path had no test. A develop test now covers it.
- Minor: a typed edge may target only a Book element or a Series node (the instruction's rule). A carried proposal or predecessor record is refused as a dependency target.
- Minor: the stored set body is verified against its digest on read.
- Minor: setting a placeholder's intention status is refused before any write (it previously wrote, then failed).

Recorded, not repaired in this increment (each is a limit, not a violation of the decisions above):

- Revision identity: `_BOOK_REVISION_SYSTEM` changed in place, so every new revision and withdraw request has a new identity. Stored requests are unaffected. Only the develop instruction is versioned (D4). A later revision instruction should carry its own version.
- Lineage location: D5 says the projection is stored in the review; it is stored in the revision's lineage entry in `current.json`, and it covers all three carried kinds rather than creative proposals alone.
- Predecessor currentness: `_freshness` compares only the Series and source fingerprints, so an accepted Book citing a superseded predecessor reports `ready`. Completion and apply refuse a changed predecessor, but acceptance does not track it afterwards.
- Provenance is not transitive: a claim grounded in a predecessor element is reported as `prior_book_record` even when that element was grounded only in a placeholder.
- Dependency cycles between creative proposals are accepted. The design does not forbid them.
- Rollback boundary: a canvas item carrying `source_authority` cannot be loaded by code from before this increment (the model forbids extra fields), and a Book citing `creative_proposal` or `prior_book_element` is refused by that code. Rolling back past this increment requires removing those records first.
- Some Series-level and Studio tests are wording assertions that fail identically on `origin/main`; they are not caused by this increment.


## 16. Contextual Story Realization (owner authorization 2026-11-30)

The contextual Wandering Islands completion (PR #661) gives new noncanonical scenes and Book 9–12 proposals, not owner-executed records. The product boundary remains: the Studio Story Realization candidate can cite architectural nodes and anchors but cannot explicitly cite the character proposals or accepted working Book elements that give the scene its substance.

### 16.1 Decisions

- Extend the existing Studio Story Realization preparation owner with optional `creative_refs` (immutable creative proposal set refs) and `book_element_refs` (selected `book-N#element` refs). Limit the combined selection to twelve distinct entries. Resolve selected proposals through the creative owner and selected elements through the Working Book owner; do not transfer whole Books or arbitrary client-supplied text. Book rows retain record request/content hashes, revision, original element attribution, epistemic status and direct reference identities. These are supplemental context, never author source or realized facts. Direct ref identities do not establish transitive author authority.
- A context request uses a separate version-2 candidate contract with optional `context_refs` on elements. References are qualified by `creative_proposal:` or `book_element:`; they must resolve against the exact supplied context and every selected source must be cited somewhere. Mechanical citation coverage is not a judgment of creative significance. Preserve the existing nonempty `architecture_refs` invariant and architectural focus validation. Keep existing v1 candidate models, default no-context requests and historical serialized candidates unchanged.
- Reuse existing preparation, completion, review application, projection and immutable origin lookup. Persist the supplemental packet in the source snapshot and a named digest component in freshness format 3. Re-resolve selections for freshness only; missing, changed or corrupted context makes the result stale, not silently re-bound. Validate output against the original contextual packet. A revision without a new selection retains its prior selection; if its retained record has changed, require explicit re-selection rather than silently moving its basis. An explicit empty list drops that source group. A revision of a v2 candidate stays v2 even if both groups are cleared.
- Add the two selection inputs to the existing HTTP preparation endpoint and CLI. Keep old callers compatible; this increment does not add a full graphical picker. Expose the pinned context in the read projection and immutable origin lookup for v2 only. No canonical Identity, Structure, Realization, Expression or relationship write is introduced.
- For Working Books, add an informational `inheritance_currentness` projection for records that carry predecessor hashes. A changed predecessor calls for reconsideration, not automatic invalidation or a claim that every dependent element changed. Keep the historical ready/stale status and record untouched. No new transitive dependency engine.
- Version Book develop instruction 3 and revision instruction 2 to state the actual inherited derived-source rule, distinguish placeholder/proposal/predecessor provenance from author source, and resolve the conflicting interpretation instruction. Keep both previous develop texts and the preceding revision text. Existing stored requests and responses retain their identity; new requests explicitly record the instruction version. This is an instruction repair, not a rewrite of historical responses or an expansion of deterministic semantic authority.

### 16.2 Evidence boundary

The creative probes in PR #661 remain advisory. They may guide fresh owner requests, but cannot be retroactively described as Studio responses or independently generated alternatives. New focused regression tests cover the owner boundaries; the source-connected workspace cannot execute the repository or dispatch its manually triggered validation workflow. Keep a draft until actual exact-head validation and review are available. Runtime and human creative qualification remain outstanding.


### 16.3 Selected inquiry alternative as realization context (bounded continuation)

PR #665's Spring Ledger construction identifies the missing handoff: the existing question-centered discovery, deliberation and working revision path preserves its identities, but first realization cannot receive the selected alternative and its earlier creative purpose as a source. A free-text revision instruction requires an existing realization. Do not invent one.

Extend the same version-2 supplementary context with an optional, explicit, single inquiry alternative selected as request-sha256#hypothesis-id. The existing inquiry owner reads its completed request, response and result and checks identity, current Architecture baseline, current direct Book evidence and consistency of the saved answer. A pending-review inquiry or superseded baseline is refused. The selected alternative is noncanonical; its analysis and observations are attributed claims. Carry its resolved intent, uncertainties and any original discovery, consequence, Book or question-history packet as read, without promising transitive currentness or re-resolving historical questions by title. Pin the result and response views. A new request preserves the existing Architecture focus and citation requirements, including exact inquiry_alternative: qualification. The selected inquiry is counted within the existing twelve-source limit. One is enough for this first handoff; comparison of multiple inquiry selections, direct questionless discovery transfer and an initial arbitrary text field are not introduced here.

Use a separate instruction suffix only for inquiry-context requests; preserve the previous v1 and v2 no-inquiry instructions and packet shape exactly. Retain the selected inquiry in revisions unless explicitly cleared or replaced. A stale inquiry cannot be silently refreshed: release the selection or choose a new current inquiry. Historical realization proposals remain readable from their pinned requests. Re-resolve the named inquiry for completion/review freshness as part of the existing creative-context component. The recorded discovery origin is historical as read by the inquiry; a new decision about the discovery is not treated as author adoption of its old inquiry answer.

The actual Spring Ledger example in #665 uses an inquiry from an earlier Architecture revision. Its saved h2 cannot be submitted directly as a current selection: a fresh investigation on current questions is necessary. The new contract does not retroactively promote the contextual scene sketches to owner results. This is an extension of the existing draft #662, not a third independent unqualified branch. It does not depend on #664 and does not add a new store, runtime controller, graphical picker, authority path or automatic application. No merge or full owner qualification until the existing required execution gates are met.


### 16.4 Explicit creative aim in first realization and revision (bounded composition increment)

The integrated creative-development studies (#665–669) exercise a distinction between an artistic purpose and the mechanism or method selected to investigate it. Source review of the existing preparation owner establishes an operational constraint: a nonblank revision instruction is refused before the first candidate exists. The selected inquiry handoff in 16.3 carries an existing inquiry's purpose, but requires a prior inquiry even when the author has already stated an artistic aim. Do not invent a previous realization, force a question/alternative, or impersonate a source owner. This increment supplies the previously deferred initial-text boundary as an **explicit optional creative goal**, not an arbitrary supplementary evidence field.

- Add keyword-only `creative_goal` to the existing realization prepare owner, the existing HTTP payload and CLI (`--creative-goal`). Nonblank text up to 4,000 characters is preserved exactly; `None`/omission retains a goal only for a revision of the current candidate. An explicit empty string clears it; a new independent development without a goal does not inherit a previous candidate's aim. Other types and whitespace-only strings are refused before writing a request.
- Keep `instruction` the revision order and its existing guards unchanged. The goal is a user-supplied inquiry or aim, not narrative source, canonical fact, context ref, or acceptance. Store it in the existing immutable request user payload only when nonempty; its exact wording participates in request identity. No new dependency, state owner, schema version, required field or change to the existing source SHA is necessary. Requests with no goal retain their existing user payload, instruction, settings and response schema. Historical requests are read, not rewritten.
- Append guidance only when a goal is present. Preserve existing instruction constants. Make causal and presentation variations distinguishable, ask the active agent to integrate only relevant dimensions and retain unresolved purpose/authority conflicts as proposals. Never equate this instruction with evidence of artistic performance. Retained Book/inquiry/creative context still obeys the existing pinning and citation rules.
- The current projection and immutable proposal-origin read expose the goal when present. A pending revision review exposes its proposed goal, including explicit release (null) when the baseline had one. Applying the existing review changes the working request identity; it does not alter Architecture or canonical Realization. No graphical picker or automatic invocation is introduced. The initial goal may be used without supplementary sources under v1, or alongside the existing v2 context. No new transfer authority follows.
- Target focused tests for first-time v1 goal, old no-goal identity, invalid input, v2 retained/replaced/released purpose through actual review, and equivalent HTTP/CLI requests. Qualify the exact draft before merge. The three contextual specimens are not test responses or independent artistic evidence.


#### 16.4.1 Author-facing artistic aim in the existing Realization controls

Expose the already-defined optional goal in Studio's existing Story Realization tools; this is a text entry, not a graphical source picker or a new creative workflow. The same explicit develop/revise actions send the optional `creative_goal` through the existing prepare endpoint. A blank input omits the field (no aim for independent development, retain the current aim on revision); a nonempty input sends the exact entered text without trimming. A separate explicit release checkbox applies only to revision and sends the empty string. Refuse a simultaneous replacement and release before preparing. Show the current aim from the owning projection, and the proposed retained/replaced/released aim from the review before application, without making it a narrative fact. Clear staged controls after successful preparation only if the author has not changed them during the request; clear the controls and readouts when loading another canvas. Keep the original no-goal payload, explicit request/apply actions, focus, source pinning and noncanonical status. The HTTP owner remains the validation authority. The new served regression covers initial aim, default retention, replacement, release, and a contradictory selection. This is a source construction on the existing draft; browser/runtime qualification is still required.


## 17. Accepted Book Expression sources in Series continuity (bounded C9/P6 increment, 2026-12-05)

### 17.1 Observed gap

The Series Vertical Slice currently pins a continuity realization to its accepted Book Direction. It has no typed link to the exact accepted Book Expression owned by Book Reconciliation. A later-Book context can therefore use Series facts that were re-entered from prose, but cannot prove which accepted Book revision supplied them or detect a changed acceptance pointer.

### 17.2 Owner-preserving decision

- Keep `BookAcceptanceStore` authoritative for the accepted Book expression and `SeriesVerticalSliceService` authoritative for explicit acceptance of Series continuity facts. The Series owner may cite the Book source; it must not accept, rewrite, or supersede it.
- Add an optional typed source reference to a Series Realization candidate and its accepted bundle. It identifies the Series book number, Book ID, accepted revision, expression ID, Book acceptance ID, and accepted content hash.
- `BookAcceptanceStore` exposes a project-local Book ID, not a Series Book-number mapping. The Series Book number in this reference is therefore an explicit author-declared association from the candidate, not an inferred or independently verified cross-project mapping. Before acceptance, CLI output must show both the declared Series number and the exact project-local Book ID, expression ID, acceptance ID, and content hash.
- When that reference is present, the Series owner validates it against the current accepted Book pointer and immutable accepted revision before proposal and again before acceptance. Store the exact source reference with the accepted realization. On later inspection, verify that the pinned revision still exists and report whether it is still the current Book acceptance or has become historical; never substitute a newer Book acceptance silently.
- Keep legacy Series realization candidates without an accepted Book source compatible. They remain Series-owned evidence and are not upgraded to Book-expression provenance.
- Expose the pinned accepted Book identity and currentness through the existing accepted-facts detail view. No automatic fact extraction, relevance selection, Book acceptance, Identity mutation, Book 2 Direction, or prose acceptance follows from this reference or a Focus decision.
