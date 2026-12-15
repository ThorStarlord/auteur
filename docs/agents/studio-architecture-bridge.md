# Studio architecture bridge: the working-revision lifecycle

This page is for coding agents that continue a Narrative Architecture through the Studio command-line bridge. It describes the commands as they are, the order to use them, what each refusal means, and what applying a revision does and does not do.

Run every command with the repository's `src` on the path:

    PYTHONPATH=<repo>/src python -m auteur.beginner.studio_architecture --project <project> --canvas <canvas> <action> [options]

## The lifecycle

    resume -> prepare -> complete-file -> show / resume (inspect) -> apply-review -> resume

1. **Recover the working state.** `resume` prints a read-only packet: the story vision, the working candidate (`architecture`), its `architecture_status`, the open questions, the provisional concepts, the author's intentions, any pending review (`pending_review`), and the adoption lineage. Read it before anything else.
2. **Prepare a request.** `prepare` opens a host-agent request. With no instruction it asks for a new architecture. With `--instruction "<text>"` it asks for a revision of the current candidate. It prints the request, including its `request_sha256`, and the instructions the writer must follow.
3. **Submit a candidate.** `complete-file --candidate <file.json>` validates a candidate you wrote against the pending request, using the schema described below.
   - A request **without** an instruction is applied at once. Its candidate becomes the working architecture.
   - A **revision** request is stored as a *reviewed revision awaiting application*. It does not change the working architecture yet. The result has `status: review_ready` and a `review` object with `request_sha256`, the changed components, and the preserved identifiers.
4. **Inspect the review.** `show` or `resume` reports the pending review. Read `review.changes` and `review.preserved` before you apply anything. Confirm that unrelated elements are preserved.
5. **Apply exactly the reviewed request.** `apply-review --request-sha256 <review request_sha256>` applies that revision to the working architecture. The identifier is required. The command never applies the latest request by default. Applying is a separate step from submitting, and `complete-file` never applies a revision by itself.
6. **Recover after applying.** `resume` in a new process returns the applied architecture. Its `pending_review` is `null`, and its `candidate_request_sha256` is the applied request.

## `apply-review`

    apply-review --request-sha256 <64 lowercase hex characters>

It prints one JSON object. The object carries an `application` block:

| `application.result` | Exit code | Meaning |
|---|---|---|
| `applied` | 0 | The reviewed revision is now the working architecture. The rest of the object is the architecture's current projection. |
| `already_applied` | 0 | That request is already the working architecture. Nothing changed. |
| `rejected` | 1 | Nothing changed. `application.error` says why (below). |

Use of an argument that is not supplied is a usage error (exit code 2).

### Why a revision is refused

| `application.error` begins with | Meaning | What to do |
|---|---|---|
| `request_sha256 must be a 64-character` | The identifier is malformed. | Copy the identifier from `complete-file`'s `review.request_sha256`. |
| `no architecture request has this identity` | No request with this identifier exists in this canvas. | Check the canvas and the identifier. |
| `architecture revision has not been completed` | The request was prepared, but no candidate has been submitted for it. | Submit a candidate with `complete-file`, then apply. |
| `a newer architecture request superseded this review` | A later `prepare` has replaced this request. This applies even when the older review was already applied. | Review the newer request, or prepare a new revision on the current state. |
| `the baseline architecture changed; review again` | The working architecture changed after this review was prepared. | Prepare and review a new revision against the current state. |
| `working context changed: story vision, intentions or design context changed; review again` | The story vision, an author intention, or the design context changed after the review. | Prepare and review again. Do not edit the review's candidate to get past this. |
| `there is no current working architecture to revise` | There is no baseline to revise. | Prepare and complete a new architecture first. |

## What applying does and does not do

Applying a reviewed revision writes the working architecture only. It does not accept Story Identity, canonical Structure, Realization or Expression, or shared ontology. It does not change an author intention, promote a provisional concept, select a finale alternative, or convert an `agent_proposed` element into `author_declared`. The applied material keeps its working, noncanonical status.

Working application is therefore a different act from authorial acceptance. An author accepts canon through the author's own actions. The bridge has no command that accepts canon, and `apply-review` does not stand in for one.

## The candidate contract

A candidate is schema version 2 JSON. Its limits are part of the contract, and `complete-file` checks them:

- `summary` up to 3000 characters. `nodes` up to 80, each with a category, a summary of up to 2000 characters, and a `scope`. `links` up to 180, each with a `function` of up to 120 characters. `phases` up to 32, each with a `narrative_function` of up to 1000 characters. `open_questions` up to 16 strings.
- There is no Book node. A Book's function is expressed in a phase narrative, a node summary, or an open question.
- Emotion targets carry a `provenance`: `author_declared` or `agent_proposed`. See *Provenance labels* below.

## Provenance labels

`author_declared` means the author's own visible text names the emotion. The label is a source-origin claim. It is not author acceptance: the intended effect, eliciting condition and aesthetic strategy of a target remain the agent's elaboration until the author reviews them.

The bridge enforces the label mechanically, at `complete-file`:

- A target may be `author_declared` only when every significant word of its `id` (three letters or more, not a function word) appears in the author-visible text of that request: the Story Vision and the non-concept working items the packet shows. Agent working notes, the previous candidate and the revision instruction do not count as author text.
- A revision may keep an author claim that the baseline already carried, changed or unchanged, without that proof. This preserves historical claims.
- Anything else labelled `author_declared` is rejected with `author_declared emotion target '<id>' is not named in the author's source text shown in this request`. Nothing is persisted. The same request stays open for a corrected response.
- Use `agent_proposed` for every other target. Labelling an interpretation as `agent_proposed` is always admissible.

The review reports every author-origin change under `preserved.author_declared_emotion_changes`, with a `status` of `new_author_claim`, `promoted_to_author_declared`, `changed`, `label_removed` or `removed`. Unchanged claims appear under `preserved.author_declared_emotion_targets`. A review never reports an author claim as preserved when it changed.

Grounding is lexical. It establishes that the author's words name the emotion; it does not establish that the author endorsed the agent's elaboration, and it cannot tell whether a working item was typed by the author or by an earlier agent. Those limits are deliberate and are recorded in the provenance evidence.

## Scope of the authoring restrictions

The host-agent writer is told, and the validator enforces, a boundary for architecture-only proposals:

- **Category.** Schema version 2 architecture proposals must not use the `character` or `relationship` categories. The validator rejects them with `architecture-only proposals cannot instantiate characters or relationships`. The schema's category type is shared with other operations, so it lists more categories than this proposal may use. Character and relationship instances belong to other operations.
- **Names.** The writer must not invent names of characters, places, factions, events, plot acts or scenes. It may refer to proper nouns the author supplied. In a **revision**, it may also reuse proper nouns that already appear in the current working architecture. It must never add new ones.
- **Generic illustration.** Generic archetypes may illustrate a structural function. They must not be elaborated into story facts.

These restrictions keep an architecture-only proposal to mechanisms, so that invented story facts cannot enter the working state by way of a structural revision.

## Recording provisional concepts and intentions

- `record-concept --concept <file.json>` records one provisional concept. Its `status` must be `provisional`. It is working material, not shared ontology.
- `keep-intention --title <text> --directive-file <file>` records an author-directed intention. Use it only for a directive the author has given. Do not invent intentions. `set-intention-status` is an author action.
- `intentions` lists the author's intentions and their status.

## Architecture inquiry (read-only)

An inquiry asks about the working Architecture without changing it. The author prepares one in the Studio's coding-agent panel, or you prepare one yourself:

    PYTHONPATH=<repo>/src python -m auteur.beginner.studio_architecture_inquiry --project <project> --canvas <canvas> <action>

- `show` prints the pending inquiry: its request while it waits for an answer, or its validated result.
- `prepare --op explore|explain|challenge|compare|connect_to_ask --anchor node:<id> [--anchor ...] --text-file <question.txt>` prepares an inquiry. Add `--book <n> --element <id>` to bring one working Book element as evidence (see below).
- `prepare --op explore|compare --whole-architecture --text-file <question.txt>` explicitly investigates the whole current Architecture. Do not also supply anchors or Book evidence. The packet includes the original Story Vision and up to three same-baseline whole-architecture exchanges; use exact request/hypothesis identities. A comparison need not return new hypotheses or trigger a revision. A whole-design alternative can be used in the ordinary selected-alternative revision path, subject to exact-source and intention freshness checks.
- `complete-file --response-file <answer.json>` submits your answer: one JSON object following the request's system instructions. An `explore` answer needs at least two alternatives with distinct titles, distinct descriptions and a `divergence_axis`. Submitting stores the answer; it never changes the Architecture, a Book or the canvas.

An answer is refused, and kept as `stale_response.json`, when the Architecture, its source or its design guidance changed after the request was prepared.

#### Purpose-grounded exploration and comparison

Use the exact author question to select the variation worth investigating, not a mandatory causal intervention. A causal alternative changes a fictional event, choice or operating condition; a presentation alternative may keep those events fixed while changing focal access, revelation order, pacing, emphasis or imagery. Identify shared conditions and the difference in intended experience; combine causal and presentational changes only when their interaction matters. A cosmetic rewrite without an artistic consequence is not a substantive alternative. The existing divergence axis is a descriptive aid, not a technique selector, and multiple alternatives can vary the same axis. The response schema and deterministic distinct-title, distinct-description, axis, citation and freshness guards are unchanged.

Use compare for a purpose-relative judgment about selected elements or alternatives identified from the supplied inquiry thread. Weigh the relevant causal, relational, epistemic, emotional, thematic or aesthetic merits and tradeoffs; an alternative can serve one purpose better than another. Keep intended effects distinct from observed reader response. Use challenge when a weak premise, artistic cost or mismatch between the inquiry and the actual creative problem warrants it. A finding can suggest a different next investigation without automatically invoking another operation. These are host-agent instructions for existing explicit operations, not a method router, a new narrative layer, or a claim of validated artistic judgment. Previously persisted requests and answers keep their original instructions and identity.

#### Generative creative judgment

A constructive comparison may generate a new hypothesis rather than merely choose an existing one. Explain the conditions responsible for each merit, determine whether those conditions can coexist, and when warranted construct a distinct possibility specifying what it preserves, transforms or loses, its new costs and how it would work. If the desirable conditions are incompatible, retain the alternatives and the reason for their tension; no mandatory hybrid, score or new procedure. A comparison can legitimately return no hypotheses. A later challenge can examine the compatibility and newly exposed costs, rather than assuming the composition is better because it combines earlier material.

Current-baseline explore, compare and challenge requests use the existing bounded recent thread (at most three completed inquiries) with up to the response model's 5,000-character analysis and 1,400-character hypothesis descriptions; up to eight uncertainty entries remain excerpted at 300 characters each. The owner marks shortened fields in `excerpted_fields` where applicable. The compact history projection, explain/connect requests and pending-review thread keep the old excerpt limits. Identify contributing prior hypotheses by request SHA and hypothesis ID in the analysis, not by title or an assumed global h1. Such attribution is advisory, not an additional validated dependency or proof of an artistic effect. Do not infer omitted history or promote historical Book observations to current evidence.

A new comparison hypothesis is still a noncanonical inquiry alternative. It may be explicitly selected via the existing architecture revision owner when the author asks to develop it; preparation does not adopt it and review/apply remain separate. A presentation-only proposal need not change Architecture. No automatic invocation, new operation, schema, or source owner is introduced. The scope of this increment is the instruction and richer existing request context; it does not establish autonomous invention, independent judgment or an observed reader response.

#### Creative value formation without transferring authority

An inquiry reads the existing canvas owner's author-directed `creative_intentions` projection, including active, provisional, superseded and withdrawn statuses and disclosed directive excerpts. The request binds the full intention fingerprint even if the list is empty. A changed intention invalidates pending inquiry advice; completed advice becomes historical in the latest projection but remains in history. It does not invalidate the applied Architecture. Prior exchanges in a new request indicate whether their intention snapshot is current, changed or not recorded (legacy). This label does not establish literary validity. The compact displayed history is unchanged; previously stored packets retain their exact identity and are not retroactively assigned a snapshot.

When constructive work reveals a new artistic merit, use the existing inquiry analysis to distinguish the original author purpose, the merit of the specific construction, a proposed refined purpose, its relationship to continuing intentions and the concrete conditions or costs that make it worth pursuing. Keep proposed purposes advisory; hypotheses remain substantive creative possibilities rather than author directives. The author may retain a proposal through the existing explicit `keep-intention` action with the directive they authorize, or decline it. Do not record an agent-proposed purpose as an active or provisional author intention merely because an inquiry found it promising. A selected narrative alternative, an intention and canonical acceptance remain distinct. Use the actual request and hypothesis identifiers for proposal lineage when applicable, not fabricated source references. No additional purpose store or automatic authorial decision is introduced.

### Book evidence in an inquiry

When the author asks about a working Book element ("Consider for the Architecture" in the Atelier), the request carries it in `book_evidence`, apart from the author's question:
- `book`: the Book's number, title, working revision, request and content identity, and whether it was written against the current Architecture;
- `element`: the element's own words, its attribution and epistemic status, and its standing;
- `cited_architecture_concepts`: each Architecture concept the element records a reference to, by node id, with its status (`unchanged`, `changed`, `removed`, `unrecorded`). A concept the element only names in its wording is not recorded.

Treat the evidence as a noncanonical Book-level working proposal. It is not an author-declared Architecture fact, an author intention, an accepted commitment or a verified relationship. Keep apart what the Book records, what you interpret, and what remains the author's decision. Saying that the observation should stay local to the Book is a legitimate answer.

The inquiry owner checks the evidence under its canvas lock:
- the Book must still be the revision the author read, and the element unchanged;
- every anchor must be a current Architecture concept the element records. A concept the Architecture no longer has can be read as historical evidence, but it cannot anchor.

If the Book or the element changes before you answer, your answer is refused and kept as stale. If it changes after you answer, the answer stays, and the Studio labels its Book evidence historical.

If the author then develops one of your alternatives into an Architecture revision (`selected_creative_alternative`), the revision request carries the same Book evidence. `status_at_revision` says whether it is still the Book's current record (`current`) or historical (`changed`, `unreadable`). An applied Architecture revision never changes the Book. A Book that cites a changed concept becomes out of date, and the Atelier's cross-Book impact view reports it.

## Accepted Book Direction to Identity candidate

An accepted Series Book Direction can seed a separate Book project without
copying or replacing the Series project Identity:

    auteur series identity-candidate <series-project> --book <n> --output <candidate.yaml>

The command requires the Book Direction to be current against the accepted
Series Direction. It writes a noncanonical `StoryIdentity` candidate and a
neighboring `<candidate.yaml>.source.json` record with the exact Book and
Series artifact revisions and hashes. It does not create a project, compile a
Blueprint, or accept Identity. Continue through the existing owners:

    auteur identity validate <candidate.yaml>
    auteur identity compile <candidate.yaml> --output <blueprint.yaml>
    auteur init <book-project> --from <blueprint.yaml>
    auteur identity accept-candidate <candidate.yaml> --output <book-project>/story_identity.yaml

If the accepted Book Direction is stale, review it against the current Series
Direction before preparing a candidate. The command refuses to overwrite an
existing candidate or source record.

## Accepted Book Expression from a separate Book project

When a Book is developed in its own project, import its current reconciliation-
accepted Book pointer into the owning Series project before proposing a Series
outcome:

    auteur series import-book-expression-source <series-project> --book <n> --book-project <book-project> --identity-candidate <candidate.yaml>

The command is read-only against the Book project. It verifies that the
candidate's source record matches the current accepted Series and Book
Directions, that the Book project's accepted Story Identity is that candidate,
and that its Book acceptance pointer, immutable revision, and acceptance record
agree. It writes a Series-owned immutable reference receipt keyed to the
explicit Series Book number. The receipt records exact acceptance identifiers
and hashes; an accepted Series outcome pins the receipt ID and Book revision.
The import does not copy the manuscript, mutate the Book project, or accept a
Series outcome.

After import, the existing outcome path can attach that Book source:

    auteur series journey propose-outcome <series-project> --input <candidate.json> --use-current-book-expression
    auteur series journey accept-outcome <series-project> <candidate-id>

For that Book number, `--use-current-book-expression` reads the Series project's
imported reference receipt. The outcome remains noncanonical until the existing
Series acceptance owner is used. The Series Book number is explicit and remains
distinct from the Book project's local Book ID. Re-import a later accepted Book
revision when the author chooses to advance the Series source; existing accepted
outcomes stay pinned to their recorded Book revision.
If either accepted Direction advances, the imported reference becomes
historical for new Series outcomes until a current Identity candidate and Book
Expression source are imported again.

## Working Book architecture (develop and resume)

A Working Book Architecture holds one Book's detailed function. It references the canvas's working Series architecture and never writes it, accepted Identity, or accepted Book Direction. Its records live under `architecture/books/<n>/` in the canvas. This section covers develop and resume. Reviewed revision, withdrawal and apply follow the separate section below.

    PYTHONPATH=<repo>/src python -m auteur.series.working_book_architecture --project <project> --canvas <canvas> <action> --book <n> [--candidate FILE]

1. **Prepare.** `book-prepare --book <n>` opens a develop request. It needs a current Series working architecture and at least one working item in group `book-<n>` (the Book's source). The request carries the full text of that source, the Story Vision, the creative intentions, and the Series architecture with its open questions indexed and hashed.
2. **Complete.** `book-complete-file --book <n> --candidate <file.json>` validates one schema-v1 JSON object against the pending request and stores it. Every reference must resolve against the Series revision the request was built on. An open-question reference carries the question's index and the SHA-256 of its text. The command never accepts anything.
3. **Resume.** `book-resume --book <n>` is read-only. It returns the freshness status, the Series constraints the Book references, the exports (consequences, possibilities, assumptions with reversals, alternatives by title), the open author decisions, the unresolved items, and the stored artifact.

Refusals:

| Message begins with | Meaning |
|---|---|
| `develop and complete the Series working architecture first` | No current Series architecture. Develop it through the Studio lifecycle first. |
| `record Book <n>'s source` | No working item in group `book-<n>`. |
| `Book <n> already has a working architecture` | Revision is not available in this increment. |
| `the Series architecture or the Book's source changed after this request` | The request is stale. The response is kept as `stale_response.json` as evidence. Prepare again. |
| `provenance '<value>' cannot be written by an agent` | `author_fixed`, `accepted` and `unlabelled` are never valid in an agent's response. |
| `<kind> reference '<id>' does not resolve` | A reference names something absent from the Series revision, the artifact, or the visible source. |

Book elements separate three questions. Write them explicitly:

- `attribution`: what supports the statement. `derived` (cite the source in `refs`; put your own contribution in `interpretation`), `agent_proposed` (your own inference), `unattributed` (the source asserts it without naming a source; do not guess one).
- `epistemic_status`: where the statement stands in the working proposal. `asserted`, `hypothetical` (an alternative not taken), `unresolved` (a genuinely open question or missing information), `conditional` (depends on an assumption or an author decision you cite in `refs`), `rejected`.
- Commitment authority is not written. The read projection derives it: `agent_working`, `not_established`, `undecided`, `author_reserved`, `not_adopted` or `withdrawn`. No Book operation can produce `author_fixed` or `accepted`.

Rules the validator enforces: a source-derived element cites a source reference; an asserted claim may not depend on an author decision (it must be `conditional`); an item listed as unresolved is `unresolved`; an author decision is `derived` from its Series question and stays `unresolved`. An assumption may state no reversal (`reversal` null). That leaves the reversal `unknown`; it does not make the assumption unresolved.

Historical records keep the legacy `provenance` label. Legacy `unresolved` is read as `unknown_legacy` and marked `ambiguous`, never reinterpreted. A legacy element cannot also carry the explicit fields.

Named agents need a `name_source` that is a visible source item or a Series node. Names that appear only in prose are not structured as named agents; record them as an unresolved item instead.

## Working Book revision, withdrawal and apply

A revision changes a named set of a Book's working elements. It never replaces the working Book directly. Every change is reviewed, and applying a review is a separate explicit step. Only the Book's own records under `architecture/books/<n>/` change.

    PYTHONPATH=<repo>/src python -m auteur.series.working_book_architecture --project <project> --canvas <canvas> <action> --book <n> ...

1. **Prepare.** `book-prepare --book <n> --instruction "<text>" --target <element-id> [--target ...]` opens a revision request. Name the elements to change, or pass `--holistic` to permit changes anywhere. The request carries the full text of the targets and of the elements that reference them (explicit book references and typed edges), a manifest of every other element by id and content hash, the full source, the Story Vision and intentions, the assumptions and alternatives, and the Series nodes the scope references. `book-prepare` without `--instruction` still develops only a Book that does not exist yet.
2. **Submit.** `book-complete-file --book <n> --candidate <file.json>` takes the complete revised Book object, not a patch. It validates the object against the Series revision and the baseline the request used, and it stores a reviewed proposal. It never changes the working Book.
3. **Review.** `resume` or the completion result reports the review: `changes.added`, `changes.changed` (each classified `interpretive`, `representation`, `representation_reclassified_from_legacy`, `working_status`, `withdrawal` or `mechanical`), `changes.removed`, `preserved`, `unexpected_changes`, `consequence_candidates`, `dependency_implications`, `series_consequences`, `author_decisions`, `authority_changes` and `unresolved_effects`. Read `unexpected_changes` before anything else.
4. **Apply.** `book-apply-review --book <n> --request-sha256 <reviewed request>` applies only that reviewed request. Applying writes the working Book, advances its revision number, and appends to its lineage. What the Book is then recorded against depends on the revision:
   - a whole-Book (`--holistic`) revision, or any revision of a Book that was current when it was prepared, records the Book against the Series architecture and source the request was prepared on (`"currentness": "current"`);
   - a targeted revision of a Book that was already out of date when it was prepared changes those elements and keeps the Book recorded against its earlier Series architecture, source and concept fingerprints (`"currentness": "kept_baseline"`). The Book stays out of date: only a whole-Book revision can bring it up to date.
5. **Recover.** `book-resume` in a new process returns the applied Book with its revision number, lineage, last applied review, and freshness.

Withdrawal is a working decision: `book-withdraw --book <n> --element <id> --rationale "<text>"` proposes rejecting one working element. It produces a review that you then apply with `book-apply-review`. It refuses the Book's function, author decisions, open questions, rejected items and legacy elements.

Refusals:

| Message begins with | Meaning |
|---|---|
| `a revision needs` or `name the elements` | The scope is not explicit. Name targets, or pass `--holistic`. |
| `unknown target elements` | A target id is not in the working Book. |
| `this request has no completed review` | Apply only after completion has produced a review. |
| `a newer Book request superseded this review` | A later prepare replaced it. Review the newer request. |
| `unexpected changes block application` | The candidate changed an element outside the permitted set. Prepare again with that element as a target, or with `--holistic`. |
| `working context changed` or `the Series architecture or the Book's source changed` | The Series or the source changed. Prepare again. |
| `a new or changed element must use explicit attribution and epistemic_status` | A changed element is still in the legacy form. Restate it explicitly. |
| `series_node reference '<id>' does not resolve` | The Book still cites a concept the working Architecture no longer has. Every reference in the revised Book must resolve, so the revision must include the elements that cite it (or be `--holistic`). |
| `cannot be settled by a working revision` | An open question stays open. A revision cannot settle it. |
| `Series binding is fixed` | An author decision's index and text hash cannot change. |
| `must be conditional on that decision` | A claim that depends on an author decision must be conditional, not asserted. |
| `which is rejected` | A conditional claim rests on a rejected assumption. Revise the dependent first. |

Re-preparing an identical scope creates a new attempt, so a corrected candidate can be submitted after a blocked review.

`book-resume` and the Studio report each Architecture concept a Book cites as `unchanged`, `changed`, `removed` or `unrecorded`, judged by the fingerprint the Book record kept when it was written. For a changed or removed concept they also give the version the Book recorded, but only when a kept record (one of the Book's own requests, or a revision on the working Architecture's applied chain) still holds a node with exactly that fingerprint. A changed reference is a dependency to re-read, not evidence that the Book no longer works, and a Book that records no reference to a concept is not shown to be independent of it.

`book-show --book <n>` is read-only. It prints the owner's projection: the status (`awaiting_host_agent`, `review_ready`, `review_blocked`, `ready`, `stale` or `not_started`), the pending request with its full packet while no response has been submitted, and the review once one exists.

### Requests prepared in the Studio

The opt-in Atelier (`studio.html?atelier`) can prepare a Book revision from a selected concept. It uses the same owner. Its server routes, under `/api/beginner/studio/canvases/<canvas>/books/<n>`, are:

- `GET` and `GET scope?targets=`, which are read-only;
- `POST prepare`, `POST host-agent-response` and `POST apply`. These call `book_prepare`, `book_complete` and `book_apply_review`.

Before calling the owner's prepare, the Studio adds two guards:
- it refuses when the Book is no longer the revision the author read;
- it refuses to replace a waiting request unless the author confirms.

The owner checks both under its canvas lock. The Studio also asks the owner for a whole-Book revision whenever the Book is out of date, because only that brings it up to date. After a working Architecture revision, the Atelier's "Review the working Books" overview lists the Books that cite a changed or removed concept, and "Reconcile Book <n> with the working Architecture" prepares such a whole-Book revision, starting from the recorded evidence in the author's own editable words.

When the author asks you to fulfil such a request:
1. Read it with `book-show`.
2. Submit the complete revised Book with `book-complete-file`, exactly as above.
3. Do not prepare or apply. The author reviews the result in the Studio and applies it there.

What applying does not do: it does not write the Series architecture, accepted Identity or Book Direction, intentions, canvas items or the artifact store, and it does not choose an accepted ending. A mechanical reference in a review is a dependency to inspect. It is not evidence of a narrative contradiction. Series consequences are reported with the Series state unchanged, and the Series changes only through its own revision lifecycle.


## Integrated creative development

Use this agent-directed continuation when a discovery, inquiry, realization or Book development opens a more valuable creative problem than the one currently being worked on. The author may delegate a bounded objective, not canonical acceptance. This is an operating procedure over the existing owners, not a new runtime controller or required sequence. Select the next responsibility from the actual creative uncertainty. Retain the originating artistic purpose even when the investigation changes form.

### Read the actual record, then select the next creative responsibility

Recover the working Architecture, question history, relevant Book or realization record, and pending requests/reviews. Check exact request and element identities, standing and what evidence was actually supplied; do not confuse accepted *working* records with canon. In particular, compare current question wording with the earlier purpose before narrowing a question or moving it into a scene. A persistent identity alone cannot show that its meaning has been preserved.

| Creative uncertainty encountered | Existing action, where warranted |
| --- | --- |
| There may be a worthwhile overlooked possibility | Explicit opportunity discovery; existing incidental suggestions may already suffice. |
| A particular relationship, interpretation or alternative is contested | Read-only inquiry, or question deliberation with history; use the actual discovery origin where available. |
| A proposed working revision has consequential implications | Consequence analysis of the pending review, followed by focused reconsideration if needed. |
| A mechanism or intended reader experience remains abstract | Story Realization of existing Architecture focuses/anchors, or a bounded contextual scene when the owner cannot carry the needed source. |
| A concrete development affects a future Book or culmination | Inspect the actual Working Book and use its owner or Series synthesis; compare alternatives against equivalent evidence. |
| Evidence defeats a prior creative assumption | Preserve the original result, distinguish correction from transformation, and propose a scoped revision or stop. |

These are not mandatory phases, a numeric selection rule or a persisted routing schema. A no-op, useful independence, unresolved author choice, or decision to keep a discovery local is a valid outcome. Do not generate a new question or association solely to fit an operation.

### Transfer using existing owner APIs rather than textual imitation

The browser's discovery-to-deliberation-to-revision path has previously been exercised. The following call shapes are for an active coding agent with an existing CanvasStore on the correct project; they are not claims that the current document executed the calls. For exact arguments inspect the owner source and the request it prepares. Some operations are exposed through the Python owner rather than the CLI flags above.

- In [studio_architecture_discovery.py](../../src/auteur/beginner/studio_architecture_discovery.py), call prepare_architecture_discovery(store, goal=...) and complete_architecture_discovery(store, payload) for an explicitly invited survey. Read project_architecture_discoveries. Recover the exact discovery request and possibility ID before investigation. A version-1 possibility names two or three continuing questions; its recorded wording and transferability matter.
- In [studio_architecture_inquiry.py](../../src/auteur/beginner/studio_architecture_inquiry.py), prepare_architecture_inquiry(store, graph_intent) accepts a from_discovery object containing request_sha256 and possibility_id, in addition to the normal version-1 graph intent. For this transfer use target=current and exactly the possibility's question anchors (kind=question, id=recorded question identity). Use the current candidate request SHA as expected_candidate_request_sha256. The owner validates transfer; a new question invented to satisfy the contract is not a substitute. The operation can be compare, as in the recorded example. Submit through complete_architecture_inquiry and inspect its result.
- In [studio_architecture.py](../../src/auteur/beginner/studio_architecture.py), prepare_architecture(store, instruction=..., selected_alternative={inquiry_request_sha256: ..., hypothesis_id: ...}) carries the actual inquiry alternative. Use a new current inquiry if the baseline is superseded. Selection can be of a framing, not its answer; state that in the instruction. Complete through complete_architecture, inspect the review and question changes including scope, and apply only the exact review through apply_architecture_review with authorization for that working action. Neither alternative selection nor working application accepts canon.
- In [studio_architecture_consequence.py](../../src/auteur/beginner/studio_architecture_consequence.py), prepare_architecture_consequence(store) analyzes a pending architecture revision, not an already-applied revision. Preserve the analysis and its standing. A fresh inquiry can take from_consequence instead of from_discovery when the owner resolves the named alternative and exactly its supplied anchors; do not pass both. [Reconsideration](../../src/auteur/beginner/studio_architecture_reconsideration.py) reexamines a selected claim of a saved analysis.
- In [studio_realization.py](../../src/auteur/beginner/studio_realization.py), prepare_realization(store, focus_ids=[...], anchors=...) creates a first realization with existing Architecture nodes and, when supplied, one to three typed creative anchors. A nonempty instruction revises an existing realization; it is refused if none exists. On the integrated candidate, explicitly select completed inquiry alternatives with inquiry_refs and an optional creative_goal; a raw discovery result is not an inquiry alternative. One source retains the original route. Two or three sources must be siblings from a single completed current whole-architecture inquiry. Do not invent an existing realization, impersonate author text, or put discovery/Book IDs in architecture_refs. For a concrete purpose that is not represented by the prepared packet, retain an explicit separately attributed research brief and report a contextual study rather than silently expanding the packet or claiming exact-request creative evidence. Where a genuine owner-prepared request is sufficient, complete_realization accepts a host-agent response; use architecture_feedback as a proposed change to existing nodes. It never silently revises Architecture. Review and explicit working application remain separate where required.
- In [working_book_architecture.py](../../src/auteur/series/working_book_architecture.py), use book_resume and book_element_evidence to recover a Book and the actual source-qualified element. For an inquiry with book_evidence, use its exact book_request_sha256 and element content_sha256, and only permitted recorded anchors. For new Book development, book_prepare accepts proposals (completed synthesis request identities), creative (set-qualified proposal references), and prior (predecessor Book numbers) through its Python owner. These are develop-only in this baseline; do not silently drop a revision's provenance or treat a research outline as a stored Book.
- Use [studio_architecture_synthesis.py](../../src/auteur/beginner/studio_architecture_synthesis.py) for selected developments, an explicit horizon when warranted, and a named culmination with its actual origin. Prior request, criticism, handoff and verification inputs have their own owner checks. Compare on common evidence, and distinguish a source-qualified claim from the artistic judgment built on it.

Use the actual prepared host-agent request and its response identity at each completion. Preserve unedited initial answers and refusals when conducting a qualification exercise; replay only an answer against its exact request. A stale or missing source is historical evidence, not permission to rebind it. Do not write directly into current.json, request folders, or canonical records to bypass the lifecycle. For ordinary work, use the existing owner's normal persisted records rather than creating a second creative-journey store.

### Reflection and return

After a concrete exploration, explain what the construction made visible, which conditions actually matter, which earlier purpose is preserved or intentionally transformed, and whether an Architecture/Book revision, later synthesis, narrower investigation, or no change is warranted. A scene can challenge an intended effect; it does not prove a reader experienced it. A reference establishes recorded engagement, not causal dependence. If a proposed alteration is useful but unaccepted, leave it explicitly proposed. Use a conditional configuration rather than choosing an author-reserved ending or commitment.

See [the Spring Ledger continuation](../qualification-evidence/integrated-creative-development-20261130/STUDY.md) for the source-grounded worked example. The earlier discovery and working revision were actually executed; the new scene sketches and feedback were contextual construction. The example explicitly identifies an unexecuted owner boundary. It is not a new product qualification. The independently retained contextual Realization and Book-development discovery draft candidates do not become prerequisites for using the existing owners. Do not claim the new contracts are available on main before integration.


### Reflective methodological development

When an ongoing creative construction reveals a different problem than the one used to select its method, change the method rather than merely polish the result. The governing question is not whether a procedure was completed but what meaningful uncertainty now constrains the next act of creation.

For example, the [later Spring Ledger development](../qualification-evidence/integrated-creative-development-20261130/STUDY.md#7-reflective-creative-regulation--the-uncounted-crew-a-later-development) began by exploring the political meaning of a capability record. Concrete action revealed that capability could be mistaken for availability even by a well-intentioned keeper. The next useful move was a controlled narrative substitution (a willing but differently trained apprentice), followed by construction in which some work remains deferred. The discovery changed the method, the proposed scene and the future architectural concern; it did not decide the institution or the finale.

In sustained agent-directed work, keep enough of the originating purpose, actual evidence, first construction and changed premise for a later context to recover why the next move was chosen. Distinguish an artistic defect in the current proposal from a limitation in the investigative procedure or in the supplied context. If a scene is too abstract, construct action; if its apparent solution conceals a cost or assumes a resource, hold the relevant conditions fixed and challenge that dependency; if it reveals a different governing question, recover the earlier purpose before redirecting the work. Where the new finding changes no worthwhile creative decision, continue directly or stop. A comparative method is optional, not a universal phase. Preserve author-reserved choices as open; keep local changes local when wider reconciliation is not warranted.

Use the available owner boundaries where they actually support the work. When runtime or a selected handoff is unavailable, separately attributed contextual construction can continue at a weaker claim ceiling, without creating simulated owner records or declaring qualification. Neither a contextual example nor a synthetic regression response establishes independent product intelligence. Prefer a materially developed scene, choice or trajectory over another operating document when construction can supply the needed understanding.


### Sustaining a creative trajectory

When the author delegates continued creative development across Books, preserve what each construction actually changes before selecting another one. A repeated element or repeated working question is not evidence that the story has advanced; compare the owner-provided coverage (including `same_text_elsewhere` in synthesis), the source version and the recorded development itself. Do not erase valid distinct records just because their prose is identical, and do not count them as separate narrative events without evidence.

For a later development, ask what the earlier action makes possible, what remains costly or open, and whether the new action serves an actor's own aims rather than only the future culmination. Distinguish prerequisites from helpful preparation and thematic enrichment; a successful local exchange may retain its artistic value if the culmination changes or never happens. A proposed Book number or range does not turn contextual material into an existing Working Book. Use the existing synthesis owner's placement, alternative paths, basis and relation fields where the actual packet supports them. If the packet does not carry a contextual premise, preserve it separately instead of inventing a citation or forcing a formal handoff.

The [Road to the Mill continuation](../qualification-evidence/integrated-creative-development-20261130/STUDY.md#8-sustained-creative-development--the-road-to-the-mill) illustrates the productive change of method: a practical inspection reveals complementarity between different skills, reciprocal learning gives a character an independent motive, and a later modest payoff does not depend on the settlement being accepted. This is contextual creative practice, not an additional product capability claim. The synthesis owner already represents the relevant distinctions; prefer exercising those existing capabilities and retaining the actual narrative value before proposing new software.


### Transfer creative responsibilities, not fixed methods

Across different stories or genre emphases, preserve the artistic purpose and change the method according to the kind of uncertainty. Concrete construction can expose a causal dependency, but it can also expose an experiential difference while the underlying fictional event stays identical. When the question is what a reader sees, knows, feels or expects, compare perception order, focal access, pacing or imagery on a common working event before inventing a new plot mechanism. Distinguish an intended effect and contextual craft judgment from observed reader response. Do not turn the comparison into a mandatory method or treat a provisional focalization as an adopted viewpoint.

The [Wandering Islands transfer study](../qualification-evidence/series-scale-inheritance-20261128/increment-2026-11-30-contextual/dramatic-construction.md#d--a-sea-that-the-reader-learns-to-see-differently) illustrates this distinction against the [Spring Ledger study](../qualification-evidence/integrated-creative-development-20261130/STUDY.md): the latter changed the allocation of work to expose a practical condition; the former held a reef encounter fixed and changed access to knowledge, then developed a later experiential echo. An aesthetic or thematic enrichment is not automatically a causal prerequisite. A local scene can retain value if its echo, explanatory payoff or eventual culmination never occurs.

Use the existing Realization focus and typed creative-anchor surfaces for proposed experience-bearing elements; use synthesis to distinguish reader knowledge from in-world inquiry, and preparation/enrichment from necessary dependence. A source-qualified working scene proposal is not canonical Expression or evidence of artistic success. Return an Architecture change only when the construction changes the governing design rather than just its realization. No new schema, automatic methodology selector, or qualification claim follows from this contextual transfer.


When the creative dimensions interact, construct the interaction rather than checking each dimension off independently. In the [compact horror specimen](../qualification-evidence/integrated-creative-development-20261130/the-last-message.md), a lie produces physical harm, that harm reveals information, and the prospect of another harmful test changes what the characters are willing to ask or answer. A concrete choice therefore changes several dimensions together. Distinguish such a changed decision from an alternative rendering of the same event, and preserve the dimensions that need not change. The finite short-story horizon favors convergence rather than added lore or Book machinery. Use the existing genre, emotion, relationship and Realization responsibilities; keep short-form placement local instead of pretending it is a Series synthesis. This is contextual method guidance, not a required checklist, new acceptance contract, or a claim of observed artistic success.


## Matched-brief creative Architecture qualification

Use the local-only [comparison probe](../../scripts/probe_creative_architecture_comparison.py) in an exact clean checkout of the integrated candidate. This qualification aid creates independent, disposable working projects, not a new author-facing workflow. It reads only the fixture brief and revision instruction to stage the requests; **do not give the authored example responses or the comparison manifest to the generating agents**. Give each fresh agent only its own exact request (system, user, and output contract), under comparable model/runtime and generation conditions. Record actual model/runtime identities where known. No automatic provider call is made.

Example on a connected checkout (choose a new directory outside the source tree):

    python scripts/probe_creative_architecture_comparison.py --root <disposable-root> stage --case last-message
    python scripts/probe_creative_architecture_comparison.py --root <disposable-root> collect

Run one case at a time: wandering-islands, last-message, unheld-note. Each stages the same substantive Story Vision under three conditions: plain, composition (focus line), and genre-composition (same focus line plus exact pack selection). The output contract and guidance change together between plain and composition; the comparison cannot separate their contributions. Composition versus genre-composition isolates the additional selected pack context more closely, but is still an exploratory paired comparison, not a statistically controlled claim.

The staging output gives exact request paths and identities. Supply each real host-agent response envelope explicitly:

    python scripts/probe_creative_architecture_comparison.py --root <disposable-root> submit --arm composition --stage initial --response <actual-response.json>

The envelope is the existing HostAgentResponse, bound to the named request, not a raw candidate or a claimed model result inferred from a file. If using the original complete-file CLI instead, its model/runtime metadata may be UNAVAILABLE; retain external truthful execution evidence rather than filling that metadata speculatively. The probe refuses mismatched requests and already-replaced or no-longer-pending stages.

After the initial candidate is recorded for an arm, stage the same selective revision instruction:

    python scripts/probe_creative_architecture_comparison.py --root <disposable-root> stage-revision --arm composition
    python scripts/probe_creative_architecture_comparison.py --root <disposable-root> submit --arm composition --stage revision --response <actual-revision-response.json>

Repeat per arm, then collect. Leave completed revisions pending; no application or canonical adoption is performed by this probe. A partial run reports awaiting responses rather than pretending to have a result. Do not compare projects after the source, checkout, or original applied Architecture changes. Use separate fresh directories for repeats. Preserve the original packets and response records privately as required by the qualification policy.

### Artistic and interaction review

A reviewer should receive the fixed brief, actual returned candidates and actual revised candidates, with treatment labels and model metadata withheld where practicable until initial judgments are recorded. The optional fields themselves can reveal treatment; do not call this fully blinded. Identify a concrete mechanism and its counterexample, rather than scoring field coverage. Inspect:

- **Fidelity:** governing purpose and explicit fictional commitments retained; no invented resolution to a reserved question.
- **Generativity:** meaningful activation, state transformation, varied runway or justified closure, rather than longer lists of tropes.
- **Composition:** operating conditions and actual costs of interdependence, tension and productive independence; no unsupported causal claims.
- **Revision precision:** intended changes and materially related effects, preservation of unrelated meaning and stable identities, presentation-only versus causal changes.
- **Creative contribution:** a concrete artistic opportunity that is genuinely more useful, and a concrete cost or failure; a plain candidate may be preferable.
- **Author experience:** in served Studio, follow an intended experience to recorded mechanisms, explore one field, compare two engines, read the actual response, select a worthwhile alternative, inspect proposed revision and return to the original context. Record navigation confusion, time/effort, and whether the proposed controls help author judgment. Stop on any authority or freshness failure; do not silently change canon.

Keep distinct findings about successful validation, actual model execution, conditional artistic judgment, and observed author experience. Extract narrowly contextual craft learning from the actual reviewed cases, not an automatic winning treatment, quality score, or generic schema expansion. The authored integrated specimens remain comparison material, not replacements for returned evidence.


### Comparative concrete prototyping (integrated Genre Pack candidate)

Use this existing owner route when competing whole-architecture alternatives need to be experienced concretely before choosing a direction. Resolve the completed inquiry SHA and its hypothesis IDs; never use the illustrative record's prose as a returned response or fabricate identities.

```sh
PYTHONPATH=src python -m auteur.beginner.studio_realization --project <project> --canvas <canvas> prepare \
  --inquiry-ref <inquiry-sha>#h1 --inquiry-ref <inquiry-sha>#h2 \
  --creative-goal "Compare concrete scene experiences while preserving the common premise."
```

The shell arguments above are placeholders (quote actual strings). The repeated option explicitly selects sibling alternatives, not a merged design. Read the exact returned host request. Author separate provisional scenes within the existing v2 contextual contract; cite the respective inquiry alternative in each scene's context_refs and the actual applied Architecture node(s) under examination in architecture_refs. The owner rejects a missing branch-scene or a scene that conflates alternatives; these checks establish attribution only, not meaningful prose or artistic distinction. Compare the scenes' particular decisions, experiences and tradeoffs, including where the original brief favors a separate design or a finite endpoint. Submit through the ordinary complete-file or host-agent response route. If more than one source remains selected during revision, retain separate branches; explicitly reselect or clear the inquiry context to change its basis. Use existing working review/apply controls, not automatic acceptance. Initial working proposals may be replaced by a new develop request; the prior response remains source-qualified history. Do not copy alternative scenes as consecutive canonical events or claim finished manuscript construction. Only exercise this route after the relevant source-qualified owner boundaries are available in the connected workspace.

### Artistic realization of an established design

If the design is already suitable but the scene feels procedural, emotionally thin, interchangeable or aesthetically undifferentiated, consult the [paired-manuscript craft reference](../creative-knowledge/progression-fantasy/artistic-realization-and-revision.md) selectively. Recover the actual passage, chosen POV, artistic intention and relevant earlier occurrences or established facts. Decide whether the problem is the governing mechanism, a missing concrete scene, the presentation of an existing event, or unavailable source context. Try a concrete alternative that preserves the intended events and conditions where possible; distinguish a changed artistic presentation from a proposed new event, motive or commitment. Do not make every detail a clue, force ambivalence into a triumphant scene, or treat compression as a universal improvement.

Use existing Realization focus and anchors when the mechanism or intended experience remains abstract. If the event is already concretely established, a prose/Expression revision may be the appropriate responsibility instead; preserve accepted sources and route changed event or structure claims through the existing review boundaries. A Realization JSON sketch, abbreviated working item, or source fingerprint is not a full manuscript. If an owner-prepared request omits a passage needed for a longitudinal payoff, identify the concrete missing source and artistic consequence; do not invent accepted history or report direct contextual construction as native generation. No new mandatory phase or automatic prompt addition.

## Integrated artistic construction â€” agent operating guidance

This is a discretionary use of the existing owners, not a new workflow, ontology, required stage, automatic Pack selector or authority surface. It is available on the combined development candidate, not a claim about canonical main. Begin with the particular artistic accomplishment the author desires; retain the governing Story Vision, accepted facts and explicit authority. The [specialist collection](../creative-knowledge/progression-fantasy/README.md) and [artistic realization reference](../creative-knowledge/progression-fantasy/artistic-realization-and-revision.md) are directly consultable, not automatically embedded in a prepared request.

| Creative need | Existing owner and useful response |
| --- | --- |
| Partially articulated fascination | Recover the Vision and current intentions; use a focused inquiry or contrasting concrete constructions to discover whether mastery, admiration, belonging, ambition or another pleasure matters. Do not infer acceptance. |
| Substantive domain construction | Consult the relevant specialist section and a contrasting example. Use explicit versioned Genre Pack context where relevant and chosen; cite exact sources, explain what they contribute and decline irrelevant guidance. |
| Sustained architecture | Develop or revise the working Architecture and Book through the owners above; distinguish fictional events, the reader's experience, and future possibility. Give independent character lives, institutions and achievements concrete consequences. |
| Artistic uncertainty in a scene | Use current inquiry alternatives and existing Realization focus when appropriate; compare different governing events or different presentations of the same event, not necessarily both. |
| Longitudinal expression | Use the Chapter owner described in [post-draft continuation](../engineering/post-draft-beginner-continuation.md#optional-longitudinal-artistic-context--development-candidate-2026-12-04). Inspect the accepted Expression evidence index; supply only exact prior refs and the specific artistic aim to the opt-in Python prepare route. A reference, summary or fingerprint is not the prose. Keep the original outline, accepted events and authority unless explicitly revising them through their owners. |
| Literary revision | Diagnose the owning boundary: Expression, Realization, Structure or Identity. Develop the actual alternative, preserve the old text, and keep contextual craft judgments separate from independent reader evidence. |
| Continuation | Recover current source and request identities; persist via existing owners and reopen with their resume paths. Record the actual creative friction and what a retained improvement would enable. |

The active coding agent may consult references during ordinary creative collaboration. If knowledge is not in the owner-prepared packet, distinguish that supplemental consultation from exact-packet evidence; do not quietly augment an isolated comparison or fabricate host responses. PR [#675](https://github.com/ThorStarlord/auteur/pull/675) and [#676](https://github.com/ThorStarlord/auteur/pull/676) contain additional pinned experimental knowledge and comparisons; their runtime changes are **not** included in this candidate. Do not advertise their Pack resources as registered here or repeat the generic yield experiment by default. The [research result](https://github.com/ThorStarlord/auteur/blob/a11c8448c4ea9a498e60d2a5f7d277785d5c11d9/docs/research/pack-creative-leverage-20261203/RESULT.md) remains separately attributable and does not establish creative uplift.

### First connected creative commission: The Meridian House

This original commission is a practical development target, not an accepted story or a new compulsory benchmark. A young adult surveyor from a celebrated family of sky-route makers wants to establish a route that earns her a distinction her family has never attained. Her older cousin is already an extraordinary pilot with a career and ambitions of her own; her parent has earned a different kind of greatness through decades of making dangerous crossings ordinary. A new instrument reveals a region once thought unnavigable. The instrument is useful but cannot replace skill, apprenticeship or the cost of the attempt. Construct an artistically distinctive opening Book with actual competing achievements, family affection and rivalry, the pleasure of increasingly exceptional competence, and genuine consequence. A public triumph may be unambiguous; an independent rival's achievements must remain real. Do not force reconciliation, tragedy or a moralized cost. Discover the story rather than treating these constraints as an outline. Later Books should renew the reader's aspirations rather than merely inflate danger.

Use a disposable project and the connected #673 prerequisites; exercise meaningful Story Vision, current Architecture/inquiry, working Book and selected Realization through actual owners. Sustain at least one finite opening narrative movement, an earlier expressive occurrence and its later return through Chapter preparation, completion and reviewed revision where the actual journey permits it. Let the authorial goal guide which passages are selected, not a fabricated motif registry. Keep author decisions explicit; no existing valued project or accepted story may be overwritten. Record which exact operations really executed, source identities, artistic choices, unresolved friction, and separate native outputs from direct-authored supplements. Continue the creative work when useful rather than filling an arbitrary count of candidates or scenes. The direct-authored compact Book I is now complete (see [the specialist index](../creative-knowledge/progression-fantasy/README.md)); its native counterpart remains undispatched and unexecuted. Do not use the completed manuscript to seed a purported fresh independent evaluation.

The existing [connected qualification issue #673](https://github.com/ThorStarlord/auteur/issues/673) tracks outstanding native evidence. Run the relevant checks against the actual selected candidate when accessible; reproduce the separately pinned #674 baseline only when its comparative claim requires it. Neither independent evaluation nor release qualification is a prerequisite for direct creative construction. Required code-bearing merge evidence remains separate. No additional domain registration or infrastructure is selected before a concrete need emerges.

## Integrated artistic construction â€” direct consultation when execution is unavailable

Use existing semantic responsibilities together without inventing application calls. Recover the author's actual creative ambition, distinguish chosen commitments from possibilities, consult the relevant [specialist collection](../creative-knowledge/progression-fantasy/README.md) and construct the smallest worthwhile literary movement that realizes the intention. When a question concerns an earlier expressive occurrence, read the actual earlier text rather than merely its source name; distinguish its literary use from a change to an established event. Develop a contrast only if it clarifies a real artistic uncertainty. Keep rival artistic traditions viable.

The [Meridian House opening](../creative-knowledge/progression-fantasy/the-meridian-house-a-line-of-her-own.md) and [family consultation](../creative-knowledge/progression-fantasy/meridian-house-extraordinary-families.md) demonstrate this direct mode. It is a legitimate retained creative result even when no runtime is accessible. Do not fabricate owner-prepared requests, completed response envelopes, acceptance, UI interactions or independent artistic judgments. If connected execution becomes available, use the actual Architecture, inquiry, Book, Realization and Chapter owners appropriate to the work, record which steps occurred, and preserve accepted source authority. The richer cumulative runtime remains [draft #685](https://github.com/ThorStarlord/auteur/pull/685); its required merge evidence is separate. The specialist reference is agent-readable in this documentation-only candidate and is not automatic request context.

### Direct Chapter generation command (combined development candidate)

When an actual kept Chapter passage is needed for an expressive return, the existing Chapter owner now has an explicit module command. See the [Chapter command bridge](../engineering/post-draft-beginner-continuation.md#agent-native-chapter-command-bridge--development-candidate-2026-12-05). Use inspect to recover the actual accepted Expression index, prepare with exact repeated refs and the selected artistic aim, then complete with the actual matching response envelope. The command does not run a model, approve a draft or mutate accepted facts. When a connected checkout is unavailable, continue direct consultation with its narrower evidence ceiling; never claim that this command ran.

### From specialist consultation to a source-bound revision

For Architecture and Realization, combine the selected author-controlled Vision and versioned Pack declaration (for example `Genre packs: fantasy@0.2.0` on this candidate) with a selective consultation of the [specialist reference](../creative-knowledge/progression-fantasy/reference-v0.1.md). The applied Architecture carries captured Pack knowledge into the existing Realization request; direct reference consultation is additional agent work, not automatic packet content. Let a specific artistic question drive a contextual instruction or inquiry: e.g. does an independent rival's ambition survive the protagonist's triumph? Construct the relevant world, event or presentation; if it changes governing design, use existing Architecture/Book review rather than disguising it as an Expression edit.

For a later Working Chapter, use `prepare --revision-draft-version N --artistic-goal "..."` with explicit prior Expression refs when useful. The [revision contract](../engineering/post-draft-beginner-continuation.md#artistic-revision-of-a-specific-working-draft--development-candidate) binds the actual draft bytes and context; use the same complete command and ordinary author review. The option does not make an earlier draft canonical or invent a critic result. Consult the earlier prose itself and choose the actual desired experience, rather than applying a universal motif or family template. Keep direct-authored fallback work separately attributed if the connected owner cannot execute.

### A coherent authoring session without a new orchestrator

Use the existing commands as a repertoire, not a mandatory six-stage recipe. Start with the live project identity and the current artistic question. For a settled scene, use the nearest relevant owner directly; do not rebuild the Series just to revise one sentence. Every command below refers to the combined development candidate and its existing working-project prerequisites. Set PYTHONPATH to the checkout's src. PROJECT, CANVAS, N and the reference identifiers are placeholders to recover from actual owner projections, not invented fixture IDs.

| Need | Existing module and action | Boundary |
| --- | --- | --- |
| Recover Vision, intentions, Architecture or a pending review | `auteur.beginner.studio_architecture --project PROJECT --canvas CANVAS resume` | Read-only recovery; inspect exact status and identities. |
| Discover the artistic alternatives when the purpose is uncertain | `auteur.beginner.studio_architecture_inquiry --project PROJECT --canvas CANVAS prepare --op explore --whole-architecture --text-file QUESTION.txt`, then `complete-file --response-file ANSWER.json` | Read-only inquiry; select a useful alternative only when warranted. |
| Develop or revise governing Architecture | `auteur.beginner.studio_architecture --project PROJECT --canvas CANVAS prepare` (or `--instruction TEXT` for revision), then `complete-file --candidate CANDIDATE.json` | Initial Working construction is not accepted canon; inspect and explicitly apply a reviewed revision by exact request SHA only with authority. |
| Develop a specific Book against the current Series | `auteur.series.working_book_architecture --project PROJECT --canvas CANVAS book-prepare --book N`, then `book-complete-file --book N --candidate CANDIDATE.json` and `book-resume --book N` | Requires current Series and actual Working Book source. Use existing review/apply path for revisions. |
| Make the experience of a scene concrete | `auteur.beginner.studio_realization --project PROJECT --canvas CANVAS prepare --focus NODE --creative-goal TEXT`, then `complete-file --response HOST_AGENT_RESPONSE.json` | Build the HostAgentResponse envelope from the exact persisted request with `build_host_agent_response`; the owner rejects an envelope bound to a superseded request. Recover actual focus nodes; select completed current inquiry refs or Book refs only through supported paths above. Retain rival alternatives separately. |
| Draft or revise a Chapter | `auteur.beginner.chapter_generation --project PROJECT --chapter N inspect`, then `prepare --command-id ID --expression-ref REF --artistic-goal TEXT` and `complete --command-id ID --response-file RESPONSE.json` | Requires a real project outline, blueprint, Bible and actual accepted Expression refs. Add `--revision-draft-version V` only for an explicit existing Working draft. Submit the actual matching envelope. Review and acceptance remain separate. |

**Use knowledge for the decision, not for coverage.** For the completed Meridian House Book, the question at the end is not which greater hazard Ines should conquer: it is how her acquired professional power changes her experience of ordinary life. Consult [the whole-work source reconciliation](../creative-knowledge/progression-fantasy/meridian-house-extraordinary-families.md#8-completed-compact-book-i--earning-a-place-in-the-world-2026-12-05) for concrete earlier passages and the [artistic realization companion](../creative-knowledge/progression-fantasy/artistic-realization-and-revision.md) for contrasting approaches. A change from freight to passenger service changes fictional conditions and calls for governing construction. The choice to place Ines's father beside her at a window instead of requiring a second contest concerns the experience of that established event. The earlier lamp and first chart can support the later Expression without becoming universal requirements. Use the relevant owner rather than enforcing a phase count.

If the connected package is unavailable, direct construction and source-linked consultation remain useful; no request, response or working-state transition is implied. A completed finite work is a valid endpoint. Resume another creative responsibility only when a genuine next artistic ambition or observed product friction warrants it. Do not extend a Book, add another registered Pack, or build a coordination layer merely because the existing interfaces are numerous.

## Optional literary discovery before shaping

In Home, save the Quick Draft, expand **Explore what the prose makes possible
with your agent**, then **Prepare reading**. The request contains the saved
prose, original draft inputs and question. It does not consult other projects
or establish whether an invention is new across a Series. The ordinary quick
discovery suggestions remain available independently.

Read the displayed request with `auteur.host_agent.load_host_agent_request`.
Use its output contract to write a JSON answer. An empty findings list is valid.
Wrap the JSON text with `build_host_agent_response(request, text)`, save with
`write_host_agent_response(path, response)`, then run

    python -m auteur.beginner.literary_discovery --project <project> --session <session> complete-file --request <request_sha256> --candidate <response.json>

**Check results** compares the saved prose and inputs with each request.
Historical readings remain visible. An exact passage anchors an interpretation
but cannot establish reader response. Prepare again for a second opinion.
Only the author can add a possibility and its tradeoff to the editable shaping
note. Review that note before shaping, especially after a revision. It is
temporary and saving prose does not save it.

### What can somebody now discern?

A way to reason from an accomplishment to its consequences is to give two
observers the same event and different prior knowledge. Change one line to
redistribute that knowledge. See which future action or feeling becomes
available and which disappears. These are working alternatives from readings
of two drafts, with their endings left intact.

* In [Two Futures](https://github.com/ThorStarlord/auteur/pull/714), Sel can
  pick out individual peas before she can pick out a third note. Dara's haste
  may have trained Sel's ear even as it separated them. Or Sel has waited
  until she can no longer hear Dara. Try moving the coats into the experiment.
  “With both coats over her arm Sel tipped the bowl.” The third note now
  needs a small feat of balance. The absent partner has weight in the music.
  Keep the coats earlier to let Sel have a moment entirely to herself.
* In [Nine Yards](https://github.com/ThorStarlord/auteur/pull/719), the
  terrace counts steps. The customer and the launderer know the garment
  carries a dozen crossings. “How many has she got left?” gives the champion
  a new role as the first spectator to fear for Ula. Yet a step may not
  consume a crossing. Keep his order for another pair to let readers discover
  that dread at different times, or share only his appetite to fly.

The transferable discovery is a difference in *when* an audience can make
an inference. Even a reader who misses it on first reading can experience
a different ending on returning to the opening price or the sound of the spill.
