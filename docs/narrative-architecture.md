# Auteur Narrative Architecture

This is the canonical architecture specification for Auteur. It supersedes
active documentation that presents scopes, genre phases, or workflow concerns
as semantic layers. Historical ADRs and archived plans retain their original
terminology as historical context.

## Semantic layers

| Layer | Core question | Knowledge type | Owns | Does not own |
|---|---|---|---|---|
| 0. Ontology | What narrative concepts exist? | Concepts | Concepts, relationships, vocabularies, domain rules | Authorial commitments, plot plans, prose |
| 1. Identity | What commitments define this narrative? | Commitments | Genre, subgenre, medium, scope, scale, target experience, emotional core, theme, core engine | Detailed sequencing, realized events, wording |
| 2. Structure | How is the narrative planned and organized? | Plans | Threads, arcs, beats, chapter plans, setup/payoff intentions, thematic progression | Realized events, moment-to-moment states, prose |
| 3. Realization | What concrete events and state changes occur? | Events and state changes | Scenes, event order, knowledge, location, inventory, relationship and character deltas | Sentence-level language and style |
| 4. Expression | How are those events rendered as language and prose? | Language | Voice, diction, POV, dialogue, imagery, pacing, sentence form, prose revision | Canonical plot commitments and event facts |

These layers describe kinds of knowledge. They are not a requirement that every
project produce one artifact for every layer.

### L0 canonical collections (opt-in, schema 0.1)

A collection contains reusable meanings (concepts), qualified assertions
(claims), arrangements or operations (configurations), and applied selections
(profiles). A key identifies one record within a family. Typed references are
case-sensitive. A sense link grants no inheritance. A profile membership
describes relevance only. Adopting a creative end belongs to Identity.

For example, Vale revising his estimate of Iven can resolve underestimation
only for the relevant observer, subject, dimension and context. Recognition
can invite wish fulfillment and create a dramatic situation simultaneously.
A narrative engine needs a basis for continuing development within its scope.
No structural check establishes actual audience response or author intent.

Use `auteur.narrative_ontology.schema.canonical.parse_collection(text)` for
duplicate-safe YAML and structural validation. Call `validate_links()` on
a self-contained collection to check references, slots and claim bindings.
For multiple files, use the explicit index below. Prose conditions and transition
descriptors are data only. Export the structural contract with
`Collection.model_json_schema()`. Semantic checks and duplicate input keys
require the Python reader. Serialize with
`model_dump(mode="json", by_alias=True, exclude_unset=True)` to preserve
authored fields, including the transformation key `from`.

The five-concept example lives in
`tests/auteur/narrative_ontology/fixtures/l0_reference.yaml`. It is outside
default discovery and installed resources. Existing catalogs, validators,
Studio projections and genre pack selection remain independent.

### Canonical collection index

Use an explicit set of UTF-8 files. Discovery lists immediate YAML files only.
Each load creates an independent snapshot. Core references must resolve before
optional files are added. Selected optional files may reference one another.
Collection IDs and typed record IDs must be unique across the selection.
Source paths, versions, origins and file digests accompany resolved records.
The caller selects files directly. No global registry or automatic pack activation
is involved.

```python
from auteur.narrative_ontology.knowledge import discover, load

index = load(discover(core_directory), optional=selected_files)
claim = index.resolve("claim:correction")
candidates = index.terms("recognition")
senses = index.senses("concept:Recognition")
```

Machine lookup uses exact typed keys. Term search folds case and whitespace
and returns all direct matches with their reasons. Related or ambiguous terms
provide search evidence only. Sense lookup follows one declared step in
authored order. Incoming and outgoing links represent direct declarations.
Changing a returned record cannot modify the snapshot. A failed load leaves
previous snapshots available to their callers.

### L0 relationship review

After loading, call `auteur.narrative_ontology.knowledge.semantics.validate(index)`.
It returns ordered diagnostics keyed by claim reference. An empty tuple means
the supported checks found no issue. Loading and exact relation queries are
unchanged. Use `VOCABULARY` for definitions and endpoint families. Each entry
reads from subject to object. No inverse, inheritance or transitive conclusions
are generated.

The initial vocabulary covers resolves, invites, enables, contributes_to,
intensifies, undermines, preserves, exhausts, realizes and specializes.
The spellings preserve and undermine are recognized for review. The source
retains its original spelling. Unknown relations, incompatible endpoints,
invalid specialization assertions and missing engine structure on positive
realizations are errors in this vocabulary. Only necessary, unconditional
concept specialization participates in cycle checks. Other feedback is allowed.

Review findings flag opportunities to clarify qualifications or conflicting
claims in matching contexts. For example, a recognition can resolve a mistaken
estimate if the relevant observer updates the same assessment. Missing evidence
about the update warrants review. A declaration that a configuration invites
wish fulfillment cannot establish a reader's response. These checks neither
select a creative aim nor decide applicability to a story.

### Canonical knowledge retrieval

Build a query from a loaded snapshot. Exact references come from the index.
Use `index.terms` and `index.senses` to inspect alternatives before selecting
a sense. No query chooses a sense or evaluates a story.

```python
from auteur.narrative_ontology.knowledge.query import Query

query = Query(index)
corrections = query.relationships(subject="concept:EpistemicRecognition",
                                  relation="resolves", target="concept:Underestimation")
effects = query.relationships(subject="concept:DramaticSituation",
                              target="concept:WishFulfillment")
engines = query.realizations("concept:NarrativeEngine")
revision = query.entry("concept:Recognition", purpose="assessment", depth=2, budget=12)
```

Relationship filters intersect. Results retain the authored claim, endpoints,
optional mechanism, provenance and semantic diagnostics. Search accepts registered
aliases and returns the canonical predicate alongside the original spelling.
Claims with semantic errors remain available through the raw index and entry
browser. A possible, conditional or negative claim never establishes an outcome.
Realizations return configurations with direct declarations or affirmative
realization claims, keeping both forms of evidence distinct.

Entry retrieval follows declared references in both directions. Purpose selects
first-hop neighbors (all, relationships, construction, assessment or profiles).
Later hops provide linked context. The root is free. The budget counts unique
neighbors. Each result includes a deterministic shortest path with link direction.
Separate flags indicate omitted neighbors due to depth or budget. Paths describe
how to find material and carry no inference or creative authority.

### Canonical consumer projections (version 0.1)

Use explicit concept references from a loaded snapshot. The projections
package has no automatic registration with Studio, CLI or legacy loaders.

```python
from auteur.narrative_ontology.projections import Views

views = Views(index)
revision = views.concept("concept:Recognition", "revision", budget=12)
payload = revision.to_dict()
```

| Purpose | Material selected |
| --- | --- |
| understanding | Authored concept, declared senses in order and descriptive claims |
| construction | Realizations, mechanisms, operations, structures and qualified affordances |
| composition | Directed relationships, configuration uses and profile memberships |
| evaluation | Assessment questions, hypotheses, applicability and configuration limits |
| revision | Assessments, their candidates, related transformations and effects |

A section lists exact references into the returned record table. The root
concept is always included. The budget counts unique additional records in
section order. Truncation is explicit. References inside authored records
can point outside the projection and remain resolvable against the snapshot.
Serialization preserves authored fields, diagnostics and source identity.
Paths are omitted from consumer JSON to keep local filesystem details private.

A configuration about a concept need not realize it. Likewise, a related
transformation need not be an assessment candidate. A diagnostic hypothesis
remains a possibility for examination. Selecting a view makes no project
decision. Consumers can request another view from the same snapshot.

### Legacy migration rehearsal

Run `rehearse(Path("data/ontology"), revision=source_commit)` from
`auteur.narrative_ontology.loader.migration` against an explicit directory.
The caller supplies the revision label. File digests identify actual inputs.
The adapter reads immediate YAML resources without writing to the checkout.
Use `result.archive()` for a portable ZIP, then `result.verify(zip_bytes)`
to compare captured inputs, report and draft against the in-memory baseline.
Repeat the rehearsal on current files to detect drift since capture.

Catalog keys, names and definitions carry over literally. Category, parent
links, relationship objects and validation rules await semantic review.
Required flags do not become narrative necessities. The wish map contributes
advisory profiles only when all fitting tropes match catalog IDs exactly.
The reward supplies organizing interest. Escalation and risk need review.
Templates and recipes stay with their workflows. Unrecognized fields remain
visible in the report. A disposition on a structured field covers its entire
subtree, preserved in the source bytes.

The archive contains a partial, structurally linked draft. Passing verification
checks preservation only. No release, promotion or consumer switch follows.
The separate test overlay associates five reference concepts with selected
legacy material for exploration. These authored associations imply neither
identity nor mandatory construction rules.

### Semantic migration pilot

Pass the result of `rehearse` to
`auteur.narrative_ontology.loader.semantic_migration.reconstruct`.
Load the returned draft in place of the rehearsal draft, alongside the
reference collection and optional example profiles. Both drafts use the
same legacy keys. Existing loaders continue to consume the original files.

The pilot separates a Fact from a change in someone's awareness, a Clue from
the Beat that presents it, and Revelation from its possible consequences.
Setup prepares an expectation, Promise gives it scope and Payoff delivers
against it. Setup's one-to-one and Payoff's many-to-many declarations remain
source conventions. EngineMode records a chosen pattern of progression.
It does not establish that a working narrative engine exists.

The report traces authored definitions, categories, parent links, relationships
and rules to interpretations. Descriptive links retain roles for which the
relation vocabulary has no exact predicate. Incoming links from outside the
pilot remain contextual descriptions. Their source concepts are otherwise
unchanged. Rule scope lists name alternatives. Assessment prompts are advisory,
including the workflow reminder to review dependencies after a Fact changes.
Original messages, cardinalities and requirement flags remain in the archive.
Changed pilot records or incident edges require a fresh review. No automatic
inheritance, validation enforcement or consumer cutover occurs.

### Reviewing relationship adequacy

Use `refine(reconstruct(rehearse(directory, revision=commit)))` from
`loader.relationship_migration` for the optional 0.3 draft. Choose one draft
per snapshot. The 0.2 adapter and legacy readers keep their existing outputs.
The vocabulary adds six directed predicates between concepts. Each expects
an explicit domain and conditions. No inverse, temporal or causal closure is
computed.

| Predicate | Question answered |
| --- | --- |
| bears_on | Which inquiry could this evidence inform, even misleadingly? |
| received_by | Who could encounter or receive the material? |
| presented_in | Which unit or medium could present the content? |
| updates_access_to | Which proposition does a change in awareness or concealment concern? |
| updates_awareness_of | Whose epistemic state could change? |
| guides_progression_of | Which development does the selected mode guide? |

The two epistemic questions distinguish a proposition from an observer.
Configurations group compatible roles. Matching a pair does not establish
that a third role was filled in a story. Delivery order concerns presentation
when that practice is selected. A delayed payoff can span multiple entries.
No claim infers that Vale revised his estimate merely because Mira found a clue.

`assess(previous, candidate)` compares canonical collections. It checks the
reviewed direction, role bindings and qualifiers, accounts for the original
statement and compares all untouched content. The migration report records
each decision, including retained descriptions. A passing result covers
these preservation checks. Author priorities, audience effects and actual
project applicability still need evidence outside L0.

### Applied knowledge acceptance scenario

Run `python tests/auteur/narrative_ontology/apparatus.py` from an installed
checkout to print the JSON report. The test harness rebuilds the 0.3 migration
in a temporary directory. Neither the case nor its application logic ships
with L0. No project or author decisions are written.

Mira spends six hours on the apparatus. Iven turns a brass ring and leaves.
A trace can let Vale reconstruct the repair. The case distinguishes the
repair, trace, inquiry, recipient, estimate, disclosure, presentation order
and desired experience. A trace alone establishes neither attribution nor
audience response. The ordered levels are fixture assumptions, not a general
competence scale. The comparison uses the declared equality and transition
paths in CorrectiveDiscovery. Missing evidence leaves the relevant question
open. Removing a prior estimate is a separate case.

The report separates reusable claims and their sources from story evidence
and book-level priorities. The harness tests selected interpretations of
conditions explicitly. It cannot execute arbitrary prose. A closed inquiry
can coexist with other sources of development. Alternatives expose effects
on freedom and workload. Only explicitly selected ends receive assessments.
The comparison never selects an ending or assigns a governing engine.

#### Adequacy findings for the apparatus

| Construction question | What the pilot supports | Evidence still supplied by the case |
| --- | --- | --- |
| Did Vale correct an estimate? | Role equality and ordinal comparison distinguish a remaining gap, accuracy and overshoot. | Attribution, a live prior estimate and a comparable standard. |
| Can private discovery reward the reader? | Two conditional claims distinguish private appreciation and loss of public vindication. | Desired credit, legibility, alternative information paths and any actual audience response. |
| Can the inquiry end while the book continues? | Continuation criteria identify independent opportunities for mastery and responsibility. | Whether another question matters, a fresh task exists or workload can shift. |
| Does the pressure help or hurt? | Contrast and displacement can both be relevant when voluntary help consumes the day. | The value at stake, the voluntariness of the choice and the time it costs. |
| Which outcome serves the author? | Revision checks expose missing evidence about teaching, consent and coverage. | Accepted ends, actual costs, decisions and their relative priority. |

The pilot supports retrieving conditional advice and checking one defined
ordinal transition. It does not establish a general method for turning prose
conditions into decisions, discovering unmentioned information paths or
ranking creative ends. The assessment of shared teaching assumes Iven
volunteers. Its feasibility alone cannot settle whether an ending works.

## Scope axis

| Scope | Responsibility | Status | Examples |
|---|---|---|---|
| Universe | Shared world constraints and lore | Optional | World rules, chronology, factions |
| Series | Cross-book continuity and progression | Optional | Book arcs, recurring relationships, setup/payoff |
| Book | One complete narrative contract and structure | Canonical for a standalone book; may begin as a minimal identity | Story identity, blueprint, book plan |
| Chapter | A bounded contribution to a book | Optional | Chapter function, scene grouping, state changes |
| Scene | A concrete local realization | Optional until needed | Location, action, knowledge, outcome |

Scopes are containers across which semantic layers may be applied. They are not
additional semantic layers. Not every scope/layer cell requires an artifact.

## Cross-cutting systems

Validation, orchestration, editing, versioning, diagnostics, import/export, and
provenance operate across the semantic layers. There is no permanent Layer 2.5.
Structure composition and outline coordination are Structure work coordinated by
the orchestration system.

## Pre-Identity creative search

Creative search that asks **what story should be developed at all** sits before
accepted Identity rather than forming another semantic layer.

Story Opportunity Discovery may produce working preferences, influence
decompositions, critique interpretations, candidate premises, differentiators,
and opportunity comparisons. Those outputs are advisory / noncanonical and do
not become Identity merely because they are persisted or agent-generated.

The boundary is:

    Story Opportunity Discovery
    -> working opportunity / premise / Discovery Brief
    -> optional Premise Fitness
    -> Story Discovery
    -> candidate Story Identity
    -> explicit acceptance
    -> canonical Identity

Premise Fitness is also pre-Identity and noncanonical. It evaluates whether a
working premise is fit for the intended genre, experience, scope, complexity,
and posture; it does not create a new semantic layer or universal quality rank.

See [Story Opportunity Discovery](story-opportunity-discovery.md) and
[Premise Fitness](premise-fitness.md).

## Canonical and derived artifacts

Author-declared identity contracts and plans are canonical when explicitly
accepted by the author. Compiled bibles, graphs, reports, diagnostics, session
state, and other projections are derived and must not silently replace the
source contract. Draft prose is an Expression artifact; editing is a
cross-cutting workflow whose findings may require review of Expression,
Realization, Structure, or Identity.

## Progressive disclosure

### Short story

`Story Identity → lightweight Structure → Scenes → Prose`

Book Identity and enough Structure to preserve the author’s commitments are
required. Universe, Series, detailed chapter artifacts, and full state tracking
are optional and may be added later.

### Standalone novel

`Story Identity → Book/Chapter Structure → Scene Realization → Expression`

Book Identity is required. Some form of Structure is recommended and may be
lightweight, inferred, or expanded later. Scene Realization and Expression are
added when the author proceeds toward drafting. Universe and Series scopes
remain optional.

### Series

`Universe or Series Identity → Book Identities → Cross-book Structure → Book Realization → Expression`

Series Identity and Book Identities are required. Universe Identity is optional.
Continuity plans, compiled bibles, and detailed realization state can be added
progressively.

## Supplemental canonical contracts

This document defines the five-layer × scope architecture. Focused contracts
define important boundaries without creating additional semantic layers:

1. [Realization State Contract](realization-state-contract.md) — concrete scene
   events/state, exact knowledge continuity, temporal/state ownership, and the
   Realization → Expression boundary.
2. [Emotional Trajectory Contract](emotional-trajectory-contract.md) — separates
   reader promise, structural emotional progression, character felt state, and
   emotional rendering without a rigid state machine.
3. [Character and Relationship Architecture](character-and-relationship-architecture.md)
   — distinguishes character commitments/plans, concrete state, canonical
   `relations.yaml`, Series continuity, and derived relationship projections.
4. [Theme and Motif Contract](theme-and-motif-contract.md) — distinguishes
   thematic commitment, progression, realized evidence, rendering, and motifs.
5. [Revision and Staleness Contract](revision-staleness-contract.md) — defines
   downstream freshness behavior after upstream changes.
6. [Expression Boundary](expression-boundary.md) — defines language-level
   freedom versus canonical realized event/state facts.

Historical plans, ADRs, and research records retain their original terminology
as evidence. Where an older example conflicts with a current canonical contract,
the canonical architecture + focused contract + current schema take precedence.

## Current implementation mapping

| Concern | Current implementation | Canonical placement |
|---|---|---|
| Concepts | `narrative_ontology` and ontology CLI | Ontology |
| World and series contracts | `universe`, `series`, `book` | Identity and Structure at their scopes |
| Story identity and discovery | `identity`, genre pipelines, Genre Builder, Story Discovery | Identity |
| Blueprint and diagnostics | `narrative_blueprint`, `structure`, Cartographer | Structure |
| Composition coordination | `narrative_orchestration` | Structure, coordinated by Orchestration |
| Events and state | `narrative_realization`, Bible/state, canonical relation state + derived projections | Realization |
| Drafting and prose critics | `pipeline`, Bard, `critic` | Expression and cross-cutting Validation |
| Editing | `editing` | Cross-cutting, producing Expression-facing reports |
| Import/export and graph projections | `roundtrip`, serializers, graph/report artifacts | Cross-cutting |

## Two-dimensional view

```text
                         SEMANTIC AXIS

  Ontology ─────▶ Identity ─────▶ Structure ─────▶ Realization ─────▶ Expression
  Concepts       Commitments      Plans             Events/state       Language

                         SCOPE AXIS

  Universe ─────────────────────────────────────────────────────────────────────
  Series   ─────────────────────────────────────────────────────────────────────
  Book     ─────────────────────────────────────────────────────────────────────
  Chapter ─────────────────────────────────────────────────────────────────────
  Scene    ─────────────────────────────────────────────────────────────────────

  CROSS-CUTTING: Validation · Orchestration · Editing · Versioning · Diagnostics
                 Import/Export · Provenance
```
