# Living Story Studio — Graph-First Beginner Experience

**Date:** 2026-10-09
**Status:** owner-selected product/interaction direction; construction is incremental and evidence-gated
**Scope:** local-first Beginner browser only
**Source baseline:** main at 85374e705115ec4884b8e0c85f3f69b6fe1c342a
**Authority:** UX/projection contract; not a new narrative layer, automatic acceptance mode, or release authorization.

## 1. Outcome and thesis

The first Auteur surface is a spatial story canvas. An author can record an idea, character, setting, scene, question, or fragment without committing to a premise or knowing the internal semantic layers. Nodes and links represent *working author material* unless bound to exact accepted sources. The canvas helps authoring; it never owns canonical story meaning.

A writer can reach prose directly from a scene. Graph-based explanations then make relationships, continuity, and change consequences visible when useful. A focused editor remains preferable to miniature prose nodes.

**Product decision update (2026-10-10):** Graph-first Studio is the **selected target default**, superseding the previous blanket opt-in-until-comparative-value policy. After essential real-browser/local safety checks, promote Studio as a reversible **development default**, then qualify early-user beta separately. A broad release remains a distinct decision. The previous Beginner Browser and CLI remain supported as fallbacks. See [Staged Default and Fair-Baseline Decision](../product-validation/living-story-studio/2026-10-10-staged-default-product-decision.md).

## 2. Owner-selected interaction decisions

| Decision | Selected behavior |
| --- | --- |
| Primary navigation | Interactive canvas from the first session |
| First action | Free-form note, character, place, scene, or optional premise |
| Default node | Unstructured note; semantic typing is optional |
| Working edges | Author-drawn associations remain working; Relations view includes them alongside separately marked source-bound, read-only relations |
| Layout | Presentation-only positions and viewport; never semantic authority |
| AI/projection nodes | Source-bound and explicitly provisional or accepted |
| Writing | Docked scene/manuscript editor alongside canvas, optional distraction-free full-width mode; source-bound Quick Draft handoff stays explicit |
| Story views | Create first; Relationships and Consequences when value demonstrated |
| Scaling | Focusable working groups, group-based arrangement, real visible-bounds Fit and bounded placement; do not claim an infinite canvas |
| Interaction | Pointer plus keyboard/assistive-technology alternatives |
| Backend | Current local HTTP API and existing narrative owners |
| Rollout | Selected target default; promote to reversible development default after essential safety qualification; retain fallback; beta/broad gates remain distinct |

## 3. Author mental model

1. Capture anything without naming or categorizing it.
2. Place and connect it to other ideas.
3. Inspect relevant narrative relationships without filling in missing facts.
4. Write directly from a scene node.
5. Review what prose discovered and deliberately choose what is worth keeping.
6. See accepted history and consequences without operating backend lifecycles.
7. Return after days or weeks to recognizable focus, manuscript and next action.

The UI must not demand a graph before first prose or translate a drag gesture into authorial commitment.

### Discovery-first interaction refinements (2026-10-10)

- **Create / Connect / Write** stay on the primary toolbar. Source IDs, import/export, Book and impact tooling remain available behind More tools rather than occupying the initial creation surface.
- **Relationships** includes author-created connections and connected working items; source-derived relationship nodes stay visibly dashed/read-only. Source evidence is available only when an existing workspace is explicitly loaded. Working edges never become accepted relationships through canvas edits.
- **Continuity** restores the last working selection, available view, group, editor mode and prose caret from browser-local *presentation preferences*; positions and zoom remain durable CanvasStore fields. Manuscript text is never stored only in browser preferences.
- **Return to Writing (2026-11-19, #603):** while a scene editor is open, selecting another canvas item (including another scene), changing the working group or choosing a *Connected on your canvas* item in the editor header is a temporary inspection. It captures and autosaves the scene through the existing working-document path, then pauses exactly one writing task as a browser-local presentation preference. The pause records scene id, selection range, scroll, Focus-writing mode and a prose-free text fingerprint. A **Return to Writing** control beside the workspace tabs reopens that scene at that position. If the text changed meanwhile, the cursor goes to the end and the author is told. Opening a scene editor explicitly starts a new writing task, and **Return to canvas** still ends writing without offering a return. The paused origin never stores prose, story authority, task history or source links.
- **Investigate Architecture, then Return to Writing (2026-11-19, #604):** *Explore architecture* in the editor header or the Narrative Architecture tab pauses the same single writing task. The author then reads the existing source-scoped explanations and follows their documented relationships. **Previous context** still walks only Architecture's own local trail. **Return to Writing** leaves that trail and the Architecture selection intact for a later visit and goes straight back to the paused scene, restoring its selection, scroll and Focus-writing mode. Which explanation is relevant is the author's choice: scenes carry no structured Architecture provenance, and none is inferred from their text. If the working architecture changes during the investigation, the trail is cleared with an explicit notice and the overview is shown. No same-key entry from the new source is presented as the explanation being read. The paused scene is unaffected.
- **Authoring continuity when things fail (2026-11-19, #605):** the journey keeps the same persistence and pause contract, hardened where failures were observed.
  - **Saving:** only a save confirmed by `CanvasStore` is reported as saved. Leaving the page stays guarded while edits exist only in the page. After a rejected save, the return bar itself says the latest changes are *not saved*, at every width.
  - **Re-entry:** the browser-local focus record remembers which architecture response an open explanation came from. After a reload into a changed source, the overview is shown with a notice instead of a same-key, similarly titled entry. A selection recorded without a source reopens at the overview. A paused scene that was removed elsewhere is announced on re-entry, pointing to *Restore removed idea*; no origin outlives its scene.
  - **What is browser-local:** the paused-writing offer, its position, and the explanation selection live in this browser's focus record. A fresh browser session re-enters only the durable working document. Multi-session or cross-device task resumption, unresolved-attempt retention (UX-Q49) and any task history are out of scope.
  - **Read-only views:** Book overview, story evidence and impact previews pause writing rather than dropping it.
  - **Layout and repeated clicks:** full-width writing (≤900px, Focus writing) starts at the viewport top, so scrolled page controls never show above it or take clicks. Only the continuation of a double-clicked Return to Writing (same spot, within the double-click interval) is absorbed, so it cannot press *Return to canvas* or blur the restored prose.
  - **Undo:** native undo history survives a pause and return in Chromium. When the text changed while paused, the old history is discarded, so it cannot reintroduce stale prose. Both are covered by the browser regression `test_native_undo_survives_a_pause_but_never_restores_text_changed_meanwhile`.
- **Writing** uses a docked scene editor, an optional wide focus mode, and an explicit one-click copy of existing scene notes into editable generation intent. A premise remains required for an actual Quick Draft request; it is not invented from unspecified material.
- **Working Realization -> Quick Draft continuity (2026-10-25 bounded repair):** copying a concrete *scene* proposal into the editable canvas prepopulates only its proposed scene-intent field, using the original concrete description rather than appended source-reference prose. The unaccepted origin remains visible in working notes, and the generic notes-to-intent action refuses to copy an intact provenance footer into the model prompt rather than silently stripping author text. Copying an author's existing Story Vision verbatim into the editable premise field requires another explicit action, does not overwrite a nonempty premise, and refuses silent truncation. The generic notes-to-intent action likewise refuses to clip scene notes beyond the 4,000-character limit. A vision may be atmosphere rather than premise; the author must review/edit the text and explicitly request generation. **If a concrete Realization source is already marked stale, copying it as a working idea remains allowed, but both the copy feedback and the copied working note must explicitly preserve the stale-source warning instead of implying the proposal is current. The note's original provenance footer remains intact so it cannot silently become generation intent.** No implicit host-agent call, accepted-story promotion, or new persistence owner is introduced.
- **Linked Quick Draft input freshness:** a linked Quick Draft session remains a historical working result for the exact submitted premise and scene intent. If the author subsequently edits these inputs, Studio must warn that a displayed draft belongs to the earlier request rather than silently presenting it as a response to the new text. Use the existing Quick Draft scaffold inputs; do not add a new session/input store. When a newer request replaces the linked session, ignore late refresh responses for the older session; copying earlier prose remains an explicit author choice, never an automatic acceptance.
- **Copying generated prose back into a scene:** Quick Draft prose remains an optional, noncanonical candidate. Its explicit copy action must **never silently replace nonempty, different working scene prose**; ask the author to confirm the destructive replacement, and leave the working editor and saved item untouched when declined. An empty scene may accept the copy directly. Refuse candidates exceeding the existing working-scene length limit rather than relying on a failed persistence write. Reuse the existing confirmation pattern; no new canonical or version-store owner.
- **Pending host-agent request visibility:** A staged Quick Draft is not an automatically executed coding-agent session. While it is awaiting a host response, Studio and the Beginner page should expose an optional, read-only technical handoff detail derived **only** from the existing Quick Draft scaffold: the project-relative `host_agent_request.json` location and its exact SHA-256 fingerprint. The generated prose editor remains disabled until a valid completion arrives. Once the response is ready, the pending detail must disappear; do not turn this into another backend, mutable request owner, or secret-bearing browser endpoint.
- **Manuscript-first working source honesty (S2 exploration):** Architecture and Realization host-agent requests may refer to working prose already supplied on the canvas. The bounded request uses at most the first 24 non-Vision items, the first 1,000 characters of each, and a limited working-connection set; never present an excerpt or omitted items as the full manuscript. New requests should carry explicit source-format/version, each included item's full character count and excerpt flag, and omitted-item/connection counts. A fingerprint of unseen text may be carried for **freshness only**, not as readable narrative evidence. Agent interpretations must cite the visible working item ID and distinguish observation from hypothesis; missing passages are UNKNOWN, not invented or silently canonized. Existing in-flight requests and saved candidates must continue to validate against their original source-projection format when the author content has not changed. This adds no new narrative ontology, parser, or accepted-story owner.
- **Spatial work** uses visible-content Fit and group focus/rearrangement. Default insertion remains inside the accepted position bounds; bounded prototype limits are explicit and not a mandate to build new graph infrastructure.
- **Claim ceiling** remains a candidate UX implementation; source inspection or simulated interactions do not prove browser reliability, accessibility or felt author value. A disposable scratch project is appropriate for exploratory inspection, not valuable manuscript storage.

## 4. Distinguish five concepts

- **Working item:** author-created note, prose fragment, scene intent, or proposed entity. Durable but noncanonical.
- **Working connection:** an author-drawn link; unlabeled means association only. A label is not proof.
- **Derived element:** reconstruction from existing accepted/provisional sources, carrying its source id, revision/freshness, and authority status.
- **Visual layout:** positions, collapsed groups, zoom and focus. It cannot change story meaning.
- **Accepted story state:** exclusively owned by the existing Story Direction, Identity, Structure, Realization, Expression, relationship and Book/Series workflows.

A visual selection, connection creation, node move, inferred type, or generated suggestion never accepts a narrative change. Never introduce a Studio-specific is_canon flag as an authority alternative.

## 5. First-session contract

- Initial UI is a canvas with a friendly 'What story do you want to tell?' prompt and 'Add anything' affordance.
- No-premise entry is real. A standalone working canvas may exist before a Beginner SessionEnvelope (which currently requires a premise).
- First interaction may be free-form note, typed note, character, setting, scene, or story idea.
- If a premise is entered, a small initial constellation may be proposed: roughly three to six evidence-backed items; missing facts remain missing.
- The author may write first or shape first; these converge on the same existing owners.
- 'Write this scene' launches the current Quick Draft or chapter workflow with an explicit provisional premise and first-scene intent as needed.
- Pending host-agent requests, failure and recovery must retain exact source/response identity and must not imply prose has arrived.

## 6. Canvas actions and authority

| Interaction | Allowed effect |
| --- | --- |
| Create/edit/delete working note | Update working canvas with recoverability |
| Create/remove working connection | Update working canvas, not canonical relations |
| Drag/pan/zoom/group/filter | Presentation change only |
| Inspect existing relation | Read projection with explicit source, meaning and uncertainty |
| Inspect historical Chapter/Book | Read current source-backed orientation |
| Propose accepted meaning change | Invoke existing owning proposal/revision flow |
| Accept meaning change | Existing explicit author acceptance boundary only |
| Preview downstream change | Read derived impact; never mutate affected history |

No hidden auto-accept and no shadow state.

## 7. Data and persistence admission

First demonstrate the real no-premise/reopen task and inspect whether existing stores can express it. SessionEnvelope requires a nonempty premise; avoid stuffing arbitrary notes into it or inventing a fake premise to bypass that requirement.

If evidence confirms the gap, admit the smallest **noncanonical working-document** store in the Beginner product boundary, not a new semantic layer:

- Stable canvas id, document revision and schema version.
- Author-entered working item id/title/body/optional presentation kind/origin/source.
- Working connection id/source/target/author description.
- Independent layout positions/viewport/focus.
- Optional linkage to a real Beginner workspace.
- No duplication of source-backed accepted story payloads as truth.

Writes must be atomic, version-checked, idempotent on replay, local-only, path-safe, and recoverable. One browser tab must not silently overwrite a newer edit in another tab. Store meaningful content durably, not exclusively in browser localStorage. Derived graph nodes remain rebuildable.

A failure to establish this need is a stop condition, not an excuse to add a speculative persistence subsystem.

## 8. Composition and ownership boundaries

- Browser: plain-language interaction and display.
- Beginner product: noncanonical working session/orchestration and derived projections only.
- Story Lenses: interpreted narrative orientation, not independent canon.
- Relations: existing relations.yaml / change application for canonical relationship state.
- Impact: read-only dependency and consequence projection.
- Expression: existing exact-draft review and Chapter/Book acceptance.
- Quick Draft: existing host-agent-first backend-neutral generation and recovery.
- Series Map/Focus: derived, source-revision-bound history; never parallel canonical storage.

The graph does not calculate story truth from screen coordinates or edge color.

## 9. Implementation stages (separate semantic PRs)

**P0 — UX and isolated canvas:** document authority contract; opt-in Browser Studio; pan, zoom, keyboard traversal, note creation/editing and simple connections; do not mutate existing story services.

**P1 — Working durability:** qualify no-premise persistence requirement, implement bounded local store and API; idempotency, version conflicts, atomic writes, and recovery.

**P2 — Prose:** scene selection, scene intent and expanded editor; reuse Quick Draft/host-agent states, exact source binding and selected discoveries; preserve navigation state.

**P3 — Existing story projections:** Story Lenses, character relationships, source evidence, relevance focus; show unestablished and stale honestly.

**P4 — Consequence preview:** source-backed selective impact projections, separate prospective intent from revision to accepted history; use existing authority owner for change.

**P5 — Book scale:** Chapter/plot grouping, time-aware relations, focused subgraphs, Book orientation and meaningful next action.

**P6 — Staged adoption:** allow immediate disposable first-look sandbox feedback before safety-verified routine use; distinguish product-owner-selected direction, essential safety-verified development default, everyday-qualified beta default, and separately authorized broad release. Evaluate comparative author value when it could change the decision, but do not treat a population preference study as mandatory for reversible development adoption. Preserve fallback and explicit authority boundaries.

A completion claim for an earlier stage does not authorize speculative construction of all later stages.

## 10. Minimum prototype acceptance scenarios

1. On the first session, add a free note without a premise or mandatory node type.
2. Rename and move a note: only the note changes semantic content; moving it changes layout only.
3. Connect two notes: no canonical relationship appears.
4. Open a working scene: reach editable prose without accepting Story Identity first.
5. Reload/reopen: recover text, connections and spatial orientation without losing prior work.
6. A second tab edits old version: report conflict, preserve newer content.
7. Derived relationship: explain source/meaning and mark stale when source changes.
8. Accept selected creative discovery: run the owning existing workflow; unselected suggestions stay noncanonical.
9. Change an accepted Chapter event: preview impact without changing dependent accepted Chapter bytes.
10. Reopen a six-Chapter Book: identify current chapter, accepted changes, pending updates and one useful next action.
11. Keyboard-only user can create, locate, connect, edit and inspect elements.
12. Existing Beginner Browser/CLI golden paths remain functional.
13. A fresh Story Vision without manually built nodes produces a connected
    working architecture via an actual host coding agent. One ordinary-language
    revision updates affected graph/phase/inspector projections, preserves
    unaffected elements, and survives reopening without accepting canon.

## 11. Discovery, qualification and claim ceiling

### First-look sandbox launch

From a checkout containing the **Studio draft branch** (not current `main`), with Auteur installed as described in the [README](../../README.md), open Studio against a disposable directory. For Windows PowerShell:

```powershell
$scratch = Join-Path $env:TEMP "auteur-studio-ux-scratch"
New-Item -ItemType Directory -Force -Path $scratch | Out-Null
python -m auteur.beginner.server --project $scratch --port 8765
```

Open **http://127.0.0.1:8765/studio.html**. No default-interface flag, host-agent provider or completed #360 qualification is required to *look at* an isolated sandbox prototype. This command is a launch recipe, **not an executed startup claim**. Use the disposable project only; do not rely on it for important prose before trusted-use checks.

Try adding and moving a note, connecting two characters, writing a scene, and navigating back. Prioritize direct author observations over another simulated test harness; record what actually felt confusing or useful and iterate quickly.

### Evidence thresholds

**Discovery:** a runnable/clickable sandbox plus direct author feedback is sufficient to decide what layout or interaction to change next. Lightweight checks may resolve a concrete startup or destructive-isolation issue; no formal test package, qualification issue, or frozen hash is mandatory just to inspect the UI.

**Stabilization / trusted writing:** to claim reliable persistence or promote the development default, execute the changed real Browser → HTTP/API → existing owner → persistent result path, including recovery and narrative-authority safety. Static assertions and simulated DOM behavior do not establish that stronger claim.



Use local-first tests by default; do not assume GitHub Actions credits. Distinguish code inspection, test evidence, runtime provider behavior and human preference.

The active F2/X3 controlled six-Chapter evidence mission (#318), host-agent Quick Draft dogfood (#310), and protected owner-only governance work (#338) retain their separate authorities. A graph prototype must not claim to close, bypass or preempt those gates.

**Promotion law (revised 2026-10-10):** selected product direction != executable safety PASS != development default != early-user beta != broadly qualified release. Safety checks are mandatory for author work; universal UX superiority is not a prerequisite for a reversible development default.

## 12. Stop and escalation boundaries

Stop or narrow scope if meaningful node edits cannot be persisted safely, if Studio introduces independent canonical authority, if a provider/environment cannot fulfill the existing Quick Draft handoff, if a new data model is not warranted, or if a real author task is made worse by mandatory node manipulation.

Choose the lowest owning repair before adding complexity. Preserve a usable current Browser fallback through reversible development/beta adoption; decide retirement later against observed benefits, accessibility and migration evidence. Do not treat the old UI as the presumed mature UX standard.


## 10. Story Vision and agent-generated whole-story architecture (owner-selected 2026-10-11)

**Purpose:** The primary authored input is a flexible story vision, not a manually constructed graph. Authors may start from target reader experience, aesthetic framing, tropes, genre progression, structural identity, a premise, or free prose. All fields except some meaningful authored text remain optional. Do not fabricate a premise to satisfy the separate DiscoveryBrief contract.

**P1 — Vision:** A single working Story Vision item in the existing noncanonical CanvasStore is durable, editable, and recoverable. The vision entry does not create Story Identity, a Story Lens command, or a second semantic layer.

**P2/P3 — Active coding agent and projections:** A backend-neutral host-agent request/response handoff uses exact request identity, source-state fingerprint, and version-aware completion. Proposals are candidate-only; their nodes/relations are validated and projected as noncanonical architecture evidence. Author edits stay in working state. No model-provider credential is necessary for the handoff, and a browser alone does not pretend it can invoke an absent host agent.

**P4 — Genre trajectory:** Separate the global governing genre/promise (Identity), local genre emphasis and overlapping narrative phases (Structure candidates), intended reader emotion (TargetExperience), and aesthetic modulation. A local genre interval is not automatically a new global genre commitment. Preserve unknown length, transitions, and parallel phases.

**P5 — Long horizon:** Use focused derived views across scope and phase rather than inserting every story element into the 200-item working canvas. A derived graph never becomes a universal ontology or canonical store; Source Identity/Structure/Realization/Series owners remain authoritative.

**P6 — Revision:** The agent may propose a targeted architecture revision, explain material differences and affected relationships, and retain earlier proposals. Revising working architecture does not change accepted story meaning; upstream changes must pass explicit existing owner actions. Stale requests cannot apply to current working material.

### Default agent-first creative interaction (reconfirmed 2026-10-20)

One meaningful initial Story Vision, premise, or free-form creative brief is
sufficient author input to request a rich, coherent *working* whole-story
narrative architecture. The capable active coding agent—not an author assembling
nodes—develops relevant emotional intentions, genre contracts and interactions,
trope functions, narrative engines, structural patterns and connected
relationships. "Full" means useful coverage of supported narrative mechanisms,
not mandatory completion of every facet, invented facts, concrete cast/plot,
or universal story-quality certification. Keep uncertain or unsupported elements
explicit. The distinct Story Realization agent handles proposed concrete
characters, locations and events when that work is requested.

A natural-language creative revision should be interpreted by the agent into
source-bound changes to affected working components, relationships and phases.
Preserve unaffected IDs and meaning, explain material differences, and use the
existing staged working-review contract. Studio then refreshes its graph,
inspector, facets and timeline from the changed proposals. Ordinary story
feedback must not require frontend source edits or manually visiting every
affected panel. Contextual presentation focus may adapt predictably to the
author's task while preserving explicit focus/layout controls. Direct editing
of working nodes, connections and layout remains **optional**, never a
prerequisite for comprehensive agent generation or revision.

**Qualification boundary:** Existing contract, HTTP, static-candidate and
graph-projection tests establish components, not a complete actual-host-agent
interaction. Use a fresh disposable Story Vision with no prebuilt graph; have
the active coding agent fulfill the real request, inspect the connected Studio
graph, issue one natural-language revision, verify affected and unaffected
components and visible graph updates, and reopen without data loss or canonical
mutation. Preserve exact request/response identities and report any missing
integration. Human walkthroughs establish subjective comprehension and value
separately; their absence does not block reversible construction of this
selected interaction.

**Acceptance sequence:** author-editable no-premise vision → exact host-agent request and validated response → readable connected candidate graph → temporal genre/reader timeline → scope focus → bounded revision with impact preview. Test the concrete Browser/HTTP/store/host-agent boundaries before trust, not a new omnibus UX gate. No automatic acceptance, auto-publication, new provider configuration, or broad release.


### Host coding-agent handoff — operational recipe

The Browser is local and vendor-neutral. It **does not possess a callable parent-agent SDK**;
the Develop Architecture action prepares a request, not an automatic model call.
Run it inside a coding-agent environment that can read the local project, fulfill
the prompt, and submit an exact response. Current paths:

1. In Studio save Story Vision (no premise required), then click **Develop architecture with coding agent**.
2. The agent fetches GET /api/beginner/studio/canvases/{canvas-id}/architecture
   on the local Auteur server or reads the request under
   .auteur/beginner/studio/canvases/{canvas-id}/architecture/requests/.
3. The agent answers the request's system and user prompt with raw JSON
   matching the typed ArchitectureCandidate contract, without inventing author intent.
4. Host code wraps that exact JSON using build_host_agent_response from
   auteur.host_agent, passing HostAgentRequest(**status["request"]).
5. Submit the complete response object with POST to
   /api/beginner/studio/canvases/{canvas-id}/architecture/host-agent-response.
   The Browser can also accept pasted HostAgentResponse JSON as a fallback.
6. Click **Check agent result**. The proposed graph and genre timeline remain
   noncanonical; Copy as editable working idea preserves manual author freedom.
7. To revise, enter an instruction and request a revision. The response is **staged**,
   with node/link/phase difference preview. Click **Apply to working architecture**
   only if the proposal is desired. It never accepts Identity/Structure.
8. If source content changed, stale-response and stale-review checks block applying;
   inspect the retained request evidence and prepare a fresh request.

The agent should prefer a small readable architecture over 80 decorative nodes,
retain stable IDs on revision, and use Book/arc/chapter scopes and focused
neighborhoods rather than packing an entire long-running series onto one screen.

**Generation-context repair (2026-10-20):** The request now includes bounded
source-referenced principles from the existing Ontology, Phase F causal-composition
guidance, rich TargetExperience decision and PRD. It supplies the existing
architecture-preference enum vocabulary and, when present, a source-bound accepted
`story_identity.yaml` projection. Missing preferences stay unknown: vocabulary
choices are not declarations, and proposed values are not canon. Request fingerprints
include this design context, so changed accepted Identity makes pending responses
stale. Older pre-context requests retain their original fingerprint treatment.
This is a context-delivery repair, not a schema-v3/ontology/automatic-acceptance
change or an assertion of improved story quality.

Resolve story-mechanics questions as explicit, revisable defaults when the
Story Vision supports them. Keep `open_questions` for authorial choices and
uncertainties that cannot responsibly be inferred; they are invitations, not a
questionnaire or a gate on developing the proposal.
This is an operational handoff contract, **not** a claim of live-provider,
real-browser, or human-usability qualification.


For a local coding-agent operator, the simplest completion path is the built-in
CLI bridge. The canvas id appears in the Studio URL after the canvas is opened:

~~~powershell
python -m auteur.beginner.studio_architecture --project $scratch --canvas $canvasId show
# Host coding agent reads the printed system/user request, reasons, and writes raw candidate JSON.
python -m auteur.beginner.studio_architecture --project $scratch --canvas $canvasId complete-file --candidate .\candidate.json
~~~

The CLI validates and records the generated proposal through the exact same
host-agent response path as the Browser. A revision remains staged for explicit
working apply. Do not mistake a prepared request or synthetic candidate for
a live coding-agent invocation or independent creative-quality evidence.

## 13. Emotion-first architecture and distinct Story Realization (2026-10-11)

**Owner-selected correction:** Studio's *Narrative Architecture* action designs the machinery
of a story, **not** named characters, locations, factions or a proposed sequence of
specific plot events. Concrete material belongs in a separate author-facing *Story
Realization* workspace. A working proposal may mention user-supplied concrete terms,
but must not invent more of them to fill an architecture graph.

For this product iteration choose six **basic-emotion labels** as the working vocabulary:
`joy`, `sadness`, `fear`, `anger`, `disgust`, and `surprise`.
An optional complex emotion references two or more of those labels together
with a contextual interpretation. These are **narrative design approximations**,
not scientifically proved emotional equations, neural readouts or fixed percentages.
Do not force a complex-emotion annotation on every genre or scene. This chosen
model remains replaceable if actual authoring evidence warrants it.

The **genre contract** of this particular story links specific reader-directed
emotional targets, possible eliciting conditions, aesthetic strategies, trope
functions, renewable engine, structural pattern and payoff expectations.
Typed **genre interactions** explain reinforcement, enablement, constraints,
contrast, tension and convergence. A genre label alone is not integration.
The **composition timeline** references genre contracts and specifies active
mechanisms and targeted basic emotions in each interval. It supports genuine
pivots, overlaps, recurrence, unknown boundaries and stable global roles.

The **Narrative Architecture** tab projects these mechanisms and emotions,
with no invented concrete plot. The **Story Realization** tab develops actual
characters, locations, factions, events, plots, scenes and prose as working
proposals, traceably linked to relevant architecture. Neither tab creates a
canonical story owner. Unexpected concrete discoveries can generate an upstream
architecture revision proposal; they never silently mutate Identity or Structure.

**Delivery:** architecture-only agent contract → emotion/genre schema → inspector
and composition timeline → distinct connected tabs → realization agent handoff
→ bidirectional sourced revision. Keep current v1 candidate proposals readable,
and validate any new v2 candidate with stable IDs and strict links. Prioritize a
usable author interaction over process multiplication; preserve narrow real
Python/HTTP and Browser qualification ceilings before trusted use.


### Distinct linked realization — operator handoff and review

Use **Narrative Architecture** for emotions, genre mechanics, tropes, structural
grammar and inter-genre interactions; use **Story Realization** for concrete
characters, locations, factions, plot arcs, events and scenes. The architecture
agent must not invent concrete story elements to pad a graph. A realization
element must reference at least one existing architecture component. Realization
feedback is **an upstream proposal**, not authority to revise the architecture.

Studio's Realization tab prepares a `studio_realization` host-agent request
with exact source identity and optional selected architecture focus. Focused
requests must develop every selected component through at least one concrete
element referencing that component; other relevant architecture references
remain allowed. An empty focus permits whole-story proposals. The coding
agent should also describe how each focused concept actually causes, constrains,
enables or changes concrete story action: merely adding the expected ID is not
meaningful creative development. If the source leaves that meaning open, keep
the implementation provisional and explain the uncertainty instead of
inventing an accepted story fact. The validator enforces reference coverage;
these additional instructions guide interpretation, not a guarantee of
narrative quality or acceptance. The active local coding agent can read it,
create a RealizationCandidate, bind it to the exact persisted request with
`build_host_agent_response`, and submit the resulting HostAgentResponse envelope
through the neutral CLI without any provider API configured:

```powershell
python -m auteur.beginner.studio_realization --project $scratch --canvas $canvasId show
# The coding agent writes a HostAgentResponse envelope with the exact request identity.
python -m auteur.beginner.studio_realization --project $scratch --canvas $canvasId complete-file --response .\host-agent-response.json
```

The author can inspect source-linked proposals, copy them to editable working
notes, or choose **Propose architecture refinement**. An agent revision is
staged as a deterministic diff, then explicitly applied **only to working
architecture or working realization**. Basic emotions, genre contracts and
genre interactions appear in the architecture difference preview, and
stale realization is still inspectable but not treated as current.
No Studio operation here mutates canonical Identity, Structure, Realization,
Expression, character relationships, or Book/Series history.


## 14. Narrative Architecture information hierarchy and high-density UX (2026-10-11)

**Owner-selected UX correction, not yet implemented:** The architecture graph is the
primary **work surface / visual focal point**. A compact, editable Story Vision
provides context; a restrained facet navigator provides orientation; the
inspector explains the selected component and its *meaningful relationships*.
Do not conflate a marketing-style hero banner with the author's working graph.

**Both content and relationships matter.** Emotions (the selected six basic
emotions and optional complex compositions), Genres (contextual contracts),
Tropes (their narrative functions) and Structure (renewable mechanisms and
patterns) must each be independently explorable **and** connected by
source-supported, understandable relationship labels. They are projections
of the current candidate architecture, not four canonical stores.

**Visual hierarchy:** Keep the graph dominant; do not require the reader to
interpret every emotional paragraph, node, edge, toolbar and phase at once.
Use category-level color tokens consistently across navigator/graph/inspector
and timeline, with visible labels and accessible noncolor distinctions for
proposal status, links and selection. An author can focus, expand relations,
and return to the whole picture without losing context.

**Temporal information:** A phase references a reusable genre contract.
Show the interval's genre roles, targeted emotions, trope/structural
activation and locally meaningful differences; keep complete contract
explanations in the inspector. Do not repeat multi-paragraph genre essays
in every timeline card, invent fixed durations or confuse genre pivots with
temporary prominence.

**Immediate concrete defects to address:** CSS hidden-state visibility of
simultaneous Architecture/Realization toolbars, an Architecture inspector
showing a hidden Story Vision editing selection, and excessive vertical
space preceding the graph. Keep the two authoring workspaces separate.

**Implementation plan:** [Narrative Architecture information hierarchy,
semantic colors, focused graph and compact timeline](2026-10-11-narrative-architecture-information-ux-plan.md).
The plan orders UX-0 through UX-5 from concrete coherence repairs to
facet navigation, visual encoding, temporal compression and cross-view
continuity. It does not assert that these changes are already shipped,
qualified or merged.


### Generative Architecture reading and experimentation (integrated qualification continuation, 2026-12-01)

Within the existing Full Architecture mode, the optional composition reading section starts from recorded reader-experience nodes and their directly recorded engine links, then presents engine anatomy, relationships and phase development. Missing links stay missing; do not infer a desired effect from genre selection or proximity. This is a reading path through the existing working proposal, not another Architecture projection owner or a required author interview.

Explicit Explore and Compare actions on these records open the existing coding-agent panel with source-qualified anchors and an operation the current graph owner offers. They prepare **no** request until the author presses the existing submit control. Use exact applied response and canvas identity; stale or superseded working context refuses the handoff. Do not silently retarget an unsent author question or carry unrelated Book/discovery/consequence context to the new selection. Existing inquiry alternatives, holistic revision, review and application remain the only paths to their respective effects. Pending comparison records are read-only. Full mode, focused inspection and the agent-first Story Vision workflow remain available. This bounded presentation continuation does not change schemas, default workspace, canonical ownership, or rollout qualification.

Actual served interaction and literary usefulness remain open qualification questions. A matched-brief probe should separate the ordinary Architecture contract, composition-only guidance, and selected-genre-plus-composition guidance, with separate disposable projects and exact host request/response receipts. Compare artistic value and tradeoffs, not counts of fields; distinguish construction validity, creative quality and author preference.

## 15. Progressive Literary Formalization (owner-selected 2026-12-15)

Progressive Literary Formalization lets an author develop exploratory Studio work into sustained Project, Identity, Structure, Chapter, Scene, Realization, Expression, Book and Series work without reconstructing its source or prematurely accepting its meaning.

### Selected author experience: guided Project formation

Three product shapes were considered:

- **Explicit transfer/export:** keeps the source visible, but asks authors to reconstruct scope, source choices and earlier decisions in the next workspace. This leaves the central continuity problem with the author.
- **Guided Project formation:** begins from the existing Studio-to-Beginner Vision handoff, then lets the author choose scope and source material, inspect a source-bound working Project proposal, resolve representational gaps through the existing composition and promotion owners, and enter the existing native lifecycle. This preserves the separation between exploration and accepted narrative state while reducing manual reconstruction.
- **One continuous workspace/store:** can make transitions visually seamless, but risks collapsing CanvasStore and Project authorities or introducing a second canon. It is broader than this product gap requires.

Use guided Project formation. Keep CanvasStore as the exploratory source and existing Project/Beginner state as the structured working destination. Do not merge these stores or create a parallel narrative owner.

### Author and authority sequence

1. From a Studio Canvas, explicitly continue the work into a Project. Existing behavior may prefill the editable premise with Story Vision; that text remains a working interpretation and can be revised.
2. Choose the intended undertaking and scope (Universe, Series, Book, Chapter or Scene) and select the source items/manuscript passages to carry. Show their current titles, content, exact source identities and unresolved/unsupported material before creation. Never assume every Canvas item is relevant. When the Canvas has a current applied Studio Architecture, let the author inspect and optionally carry that exact candidate as working context beside the source items.
3. Create a recoverable, noncanonical Project working session with a source manifest bound to Canvas ID, revision/content hash, selected item IDs/content hashes, proposal origins and, where supplied, manuscript identity/hash. If selected, preserve the applied Architecture candidate with its exact request identity and digest in the same immutable snapshot. Preserve source text or the selected excerpts needed to resume; report omissions rather than silently dropping them.
4. Use the existing Beginner composition, review, mapping and promotion path to propose Story Identity. Keep mapped decisions, conflicts, unmapped remainders and unresolved interpretations inspectable. Apply revisions as working decisions.
5. Develop a proposed whole-story Structure from selected source and the chosen scope. For *The Observatory of Salt and Bells*, the manuscript's Standing and Continuity section explicitly calls it a five-chapter undertaking and the literary text has sections I-V. This supports a one-to-one five-Chapter **proposal**. It does not establish accepted native Structure, Chapter plans, Scene boundaries or Expression history.
6. Accept Story Identity and whole-story Structure separately through their existing owners. Only then seed the derived Blueprint through its existing owner. Continue into current Chapter, Scene Realization, Expression, Book and Series owners.
7. Resume in a fresh process from the Project's saved source manifest, working decisions and accepted owner refs. The manifest is an immutable snapshot: Studio edits made after Project formation do not silently alter or stale the Project's copy. To use later Studio work, form a separately reviewable Project snapshot; compare it with the earlier Project and retain both. In-place refresh and snapshot lineage are not currently supported.

### Source, freshness and limits

- A handoff creates working state only. Creating a Project, copying prose, proposing an Identity/Structure, or selecting a source does not accept narrative meaning.
- Do not rewrite Studio material when constructing Project state. Keep source and working revisions distinguishable; accept only via existing owners and author actions.
- Bind in-flight Project-formation and Chapter proposals to the selected source snapshot and intended scope. Refuse a Studio source revision or selected Architecture request change between inspection and Project formation, and refuse a response if the Project's saved manifest changes before persistence. A later Studio revision is a distinct source candidate; it does not retroactively change an already formed Project snapshot.
- The chosen scope is recorded as working intent in the source manifest and Chapter request. It does not yet configure a native Project, Book, Series, Universe or Scene owner. Do not describe the label as completed native scope formalization.
- Keep source selection bounded and visible. Carry selected evidence needed for the next creative decision, not every artifact in the repository or every earlier conversation.
- Preserve source text and proposal origins even where Identity/Structure cannot represent them. The composition remainder/tension mechanisms remain the review surface; unsupported material stays explicit.
- Existing Creative Vision to Beginner workspace handoff carries the Vision as editable premise text and can preserve selected Canvas items and intended scope in an immutable source manifest. The optional applied-Architecture context is a separate working snapshot: it does not accept or seed native Identity or Structure, and the existing Beginner recomputed interpretation remains its own owner. Working prose and revision history are not yet part of this bounded handoff.
- For a Project with a selected literary source, the explicit Discovery action can use the configured Story Discovery provider to prepare a source-grounded Identity direction. It presents four separate reading categories: explicit meaning, supported interpretation, uncertain inference and proposed development. Each claim must cite one selected source item with an exact quotation. The selected source, author Vision, active working composition and reading inform one unselected Identity candidate. The author reviews this reading before choosing the direction; the existing Identity composition/review/promotion path remains the only Identity acceptance owner. A source-aware provider failure leaves the source intact and does not substitute generic directions. Projects without selected manuscript sources keep the existing generative Discovery route.
- Source-grounded Discovery is bound to the immutable Project manifest digest. Selection, Story Direction acceptance and Identity acceptance recheck both that digest and each verbatim source citation. Edits to the original Canvas do not silently mutate a formed Project snapshot; a later Canvas revision is a distinct candidate and currently requires a separate Project. No real-author usability study is claimed.
- A source-division alignment preview is available for a single selected Book manuscript with explicit I-V headings. It maps those exact source divisions one-to-one to working Chapter slots and carries the source-manifest and section digests. It does not infer Chapter functions, create Scene boundaries, or accept native Structure. A source-grounded functional five-Chapter Outline is assembled from the reviewed per-division reading only after accepted whole-story Structure; it remains an editable working Outline and keeps the generic source-free path unchanged. Do not accept the retained Observatory's Identity/Structure as historical canon. The chosen scope also remains working intent in the source manifest and Chapter request, not native Project/Book/Series configuration.
- For the bounded five-division manuscript path, source reading may also retain per-division working literary interpretations in the existing Discovery reading: chapter function, distinct character purposes and pressures, consequential setup/payoff, reader effect, uncertainties, and any newly proposed development. Claims remain tied to exact source passages and visibly distinguish established text, interpretation, uncertainty, and proposal. After the existing whole-story Structure is explicitly accepted, the existing Outline owner may assemble those readings into an editable, source-bound five-Chapter proposal. Preserve the five source divisions while allowing author revision, rejection, or transformation. Bind the proposal to exact source/section digests and accepted Identity/Structure revisions; stale inputs refuse acceptance and require a fresh proposal. Keep source-free generic Outline behavior unchanged, and never use that fallback for a source-selected manuscript whose needed reading is absent or invalid. This is a working Outline, not accepted Structure, Scene plan, or canon; do not infer Scene boundaries from Chapters. Existing Outline acceptance remains explicit and required before Chapter planning.
- For source-bound Chapter-N planning, the author-selected Beginner workspace supplies the exact matching division and its accepted working Outline entry to the existing Chapter-N planning request. Do not send unrelated divisions. The request and proposal are bound to that workspace, selected source manifest/section digest, Outline entry and accepted Identity/Structure inputs; changed source or Outline invalidates completion and acceptance. Native accepted prior Chapter/Expression context remains required and distinct from working manuscript source. On author acceptance, the existing Chapter owner retains this provenance; its Scene projection carries the same bounded source context into subsequent realization. A Chapter plan remains a working native proposal until its explicit Chapter acceptance, and source-free native planning continues unchanged.
- This capability adds no semantic layer, canonical store, acceptance owner or release authority. The existing five layers and five scopes remain canonical.

### Source-grounded Discovery through the host agent (selected 2026-12-16)

The existing source-aware Story Discovery recommender remains the owner of source reading and working Identity directions. When no configured provider can execute its source-aware path, a connected host agent may fulfill the same bounded recommendation contract through an exact persisted request/response handoff. The handoff binds the current Project source manifest (including any carried Studio working Architecture context), Beginner architecture analysis, working composition, Discovery basis and expected session version. A carried Studio candidate is interpretive context, not source-established meaning or accepted native state. Completion validates request/candidate identity, source-manifest identity, verbatim source evidence and the returned working Identity shape, then rechecks current basis and source freshness before the existing application owner stores the recommendation.

The result remains a derived reading and an unselected Identity direction. The author still reviews the reading and selects a direction through the existing Discovery/Identity workflow; host-agent completion does not accept Identity or Structure. Invalid, stale, incomplete, or unavailable responses leave the source snapshot intact and do not fall back to generic source-free Discovery. The configured-provider route and source-free generative Discovery remain unchanged. This is an execution path for the existing Discovery contract, not another narrative owner or provider integration.

### Source-grounded Outline development from exploratory material (selected 2026-12-16)

A source with recognized explicit Chapter divisions continues through the existing exact division-reading and Outline assembly path. When a selected Book source consists of exploratory scenes or fragments without a supported Chapter organization, do not coerce those fragments into Chapters or fall back to a generic Outline. After accepted Story Identity and whole-story Structure, let the existing Outline owner prepare an optional host-agent request grounded in the exact source manifest, current accepted inputs, source reading, and author intention. The response may propose new working Chapter divisions as creative development; each Chapter must cite exact selected-source evidence and distinguish that evidence from interpretation and proposed development.

Persist the result as the existing editable `OutlineProposal`, bound to source and accepted-input fingerprints. Retain the proposal rationale, materially different structural readings, and tradeoffs with the working proposal so the author can deliberate, revise, reject, or explicitly accept through existing Outline controls. A rejected or stale response never advances Chapter planning. Source-free Outline behavior and the existing five-division manuscript path remain unchanged. Chapter and Scene boundaries are proposed only when the author wants them; the handoff does not accept Structure, create canon, or invent source history.

### Chapter continuation after a distant reversal

When a returning motif brings an old outcome into Chapter context, keep its
historical value and show the latest accepted update for each selected field,
in Bible event order. For example, a lighthouse scene may recall a key issued
twenty Chapters earlier. If the key was surrendered later, the writer needs
both the original scene and the surrender, even when the surrender shares no
words with the new plan. Include only the relevant deltas from extra events,
with their exact event references and a selection reason. A current or future
Chapter, suggested update, or similar field name cannot override accepted state.
This projection neither infers synonyms nor resolves disagreements in prose.

### Reviewing continuation before replacing a Chapter plan

Use the same Chapter context on first open and after every plan action. Show
the latest accepted value for each selected field with its exact source, and
let the author unfold earlier selected values in Bible order. Explain the
selection and disclose omissions. Keep suggestions and unresolved notices
outside the accepted record. The view reads the existing author context only.

When earlier evidence changes, keep the old plan readable beside the working
replacement. Keep the staged handoff accessible while the author waits. Use
the accepted outline alone for current scenes, and require explicit acceptance
of the replacement through the existing owner before offering a draft.
