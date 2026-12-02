# Auteur Genre Packs Guide

## What is a Genre Pack?

A **Genre Pack** is a versioned, product-level package of reusable genre knowledge. It provides audience promises, emotional targets, narrative engine families, scene functions, conflict families, boundary rules, failure modes, evaluation rules, and subgenre profiles.

## Core Architectural Distinction

> **A Genre Pack supplies versioned genre knowledge used to recommend and evaluate a story direction. Layer 1 records the commitments the author actually accepts.**

* **Pack Knowledge**: Reusable, immutable definitions shipped in versioned files (e.g. `erotic_fiction` v0.1.0).
* **Recommendation**: A derived, read-only candidate artifact (`GenreRecommendation`). Recommending causes **zero mutation** on project state.
* **Accepted Story Identity**: Layer 1 commitments recorded in `StoryIdentity.genre_profile` after explicit author acceptance or override.
* **Compiled Structure**: Downstream Layer 2 arcs and realization built strictly from accepted Layer 1 commitments.

## Preserving Opinionated Mode

1. **Auteur Recommends Strongly**: Given premise inputs, the engine analyzes subgenre profiles and recommends **one primary profile**.
2. **Explanation of Rejected Alternatives**: Every rejected profile includes clear rationale for why it was weaker and what premise changes would make it stronger.
3. **Author Retains Explicit Authority**: Recommendations are not acceptances.
4. **Explicit Acceptance Boundary**: Only accepted commitments compile downstream.

## Versioning & Provenance

* Every Genre Pack is assigned a semantic version (e.g. `0.1.0`) and a deterministic content hash (SHA-256).
* When an author accepts a recommendation, `StoryIdentity.genre_profile` records `primary_pack_id`, `primary_pack_version`, and `pack_content_hash`.
* If a built-in pack is later updated on disk, existing accepted projects remain pinned to their accepted version/hash, ensuring stability.

## Recommendation Persistence & Project Isolation

* **Authoritative Location**: Project-local storage at `.auteur/genre_recommendations/<rec_id>.json` is primary and authoritative.
* **Process-Restart Durability**: Recommendations are written atomically (`_atomic_write_json`) to prevent partial/corrupted files during interrupted writes.
* **Cross-Project Isolation**: Recommendations are strictly scoped to their project directory when project context is specified. Loading a recommendation from another project root is rejected to prevent cross-project leaks.
* **Project Relocation**: Because recommendation artifacts reside inside `.auteur/genre_recommendations/` within the project root directory, moving or renaming a project preserves inspectability.

## Pack Applicability & Honest Abstention

Auteur evaluates pack applicability separately from internal subgenre profile ranking:

* **Pack Domain Applicability**: Before ranking subgenre profiles inside a pack, Auteur evaluates whether the premise contains core domain signals for that pack.
* **Honest Abstention**: If a premise lacks domain signals for installed genre packs (e.g. a non-erotic sci-fi murder mystery tested against the `erotic_fiction` pack), Auteur abstains and returns a `GenreRecommendationAdvisory` (`status: "no_applicable_pack"`).
* **Zero Mutation**: Abstention causes zero state mutation, persists no candidate recommendation files, and provides clear guidance to alternative paths like `auteur story-discovery` or offline `auteur identity init`.

## Studio creative knowledge — development vertical slice (2026-12-01)

The author has requested a genre-grounded creative development frontier. The goal is reusable artistic knowledge used by the existing active agent, not additional canonical story state or a second generation pipeline. A pack is **not** a story-specific Studio genre contract. The latter is a contextual proposal about the functions of genres in this story. Ontology defines concepts and relationships; legacy genre contracts govern their existing structure/diagnostic flows; the builder and genre pipeline retain their established responsibilities. No replacement or migration is implied.

The initial creative library is Fantasy, Mystery, Horror, Romance and Superhero Fiction, all provisional craft knowledge at version 0.1.0. The old recommendation/acceptance route remains available for its existing domain. Do not fabricate deterministic recommendations or coerce new pack ids into an unrelated accepted Identity genre. Pack applicability and artistic merit are contextual judgments for the host agent, not keyword scores.

**Explicit selection, not classification.** In the Story Vision, an author may add one line such as:

```text
Genre packs: fantasy, mystery
```

This requests advisory creative lenses, not acceptance of a genre, profile, trope or narrative event. No line, or `Genre packs: none`, means no pack context. Up to three distinct installed creative pack ids can be used together. An optional `@0.1.0` suffix names the available version explicitly. Unsupported ids/versions, duplicate declarations and duplicate selections are reported; preparation refuses an invalid selection. Do not infer a selection from a genre word in prose, a provisional agent note or an older Identity. Remove the line to release the lenses. The exact selected version and content hash travel with a bounded packet; changes to the selected knowledge are derived guidance changes, not author-source changes.

**Production boundary.** Reuse the pack loader, schema and registry. Studio adds a derived `genre_pack_context` only for an explicit selection; existing no-selection packet shape remains unchanged. Architecture develop/revise, discovery and inquiry already share the design-context owner. Realization can read the exact pack context captured by its Architecture baseline; it remains provisional and must not silently refresh it from a new pack version. Neither recommendation acceptance, legacy compilation nor canonical layers change. Do not make a new "genre layer", schema for each genre or automatic multi-agent controller.

**Creative composition.** The host agent compares the concrete conditions, reader experiences, mechanisms, scene functions, failures and revision strategies of the selected packs. It should decide which affordances serve the author's purpose, which should remain independent, and how they reinforce, enable, constrain, contrast, create tension or converge in the existing contextual genre contracts. Do not insert a genre or trope merely because a pack mentions it. Divergence, critique and deliberate subversion remain legitimate. Compare a working proposal with alternatives; do not translate pack defaults into story facts or promises about actual reader responses. Existing author authority wins.

**Presentation.** Extend the current Architecture tools with a compact expandable, read-only genre knowledge section. Show the current selection, the exact context supplied to the applied or pending Architecture, version/source identity, reader promises, mechanisms and costs. Label a preview or historical packet as such; it is not the generated Architecture. Start here rather than add a new dashboard or overhaul the graph. All displayed content is text, not executable markup.

**Qualification.** Check pack identities and internal references, explicit selection/abstention/invalid selections, multi-pack ordering and source hashes, unchanged no-selection paths, request capture/currentness, downstream Realization and presentation. Compare contextual creative constructions using the same Story Vision with and without relevant craft knowledge. Same-agent examples are demonstrations, not evidence of superior artistic quality. Full owner/browser qualification and independent artistic judgment remain distinct. Keep this increment as a reviewable draft until the named changed boundaries are exercised.

A captured packet establishes what knowledge was supplied, not that the host agent applied every mechanism. The [contextual comparative study](../qualification-evidence/genre-grounded-creative-intelligence-20261201/CREATIVE-STUDY.md) illustrates how these packs can guide distinct, revisable creative proposals. The [evaluation record](../qualification-evidence/genre-grounded-creative-intelligence-20261201/EVALUATION.md) separates executable evidence from those illustrations.

### Contextual contribution inspection (continuation)

Selected-pack Architecture requests invite optional, bounded node-level `genre_contributions`: a captured pack id, section and item id, role (adapt, contrast, subvert or decline), contextual application and artistic tradeoff. This is a proposed account of a decision, not proof of its merit, accepted genre, or a new story layer. Declining a mechanism is distinct from using it. References are checked against the captured request, not a current registry; omissions are legitimate. The original no-selection response contract remains in place. Historical and previously prepared responses keep their original shape; empty contributions are omitted from candidate serialization. If a pack is released, the new request does not invite its attribution, but historical versions preserve it. Existing stable-node review detects changed attributions. Inspect the applied node or directly anchored facet to see its proposed contributions and exact captured source; do not substitute preview or pending knowledge. No automatic revision or canon mutation is added.

Full Architecture also presents recorded node attributions in a read-only decision section, separate from its existing applicability-based genre morphology. The revision review compares old and proposed attributions (including changed captured source hashes) before Apply, without mixing pending and applied sources. An attribution disappearing from a new proposal does not erase its historical record or imply the mechanism was removed.

### Multidimensional Narrative Engine Composition (continuation)

Selected Genre Packs now invite optional engine composition records. For a genre-independent project, add `Architecture focus: engine composition` as its own line in Story Vision; a revision of an already composed candidate retains the capability without requiring another declaration. The plain contract remains unchanged otherwise. Existing prepared requests retain their own response contracts. All records are proposals under the same working Architecture authority: engine_design on an engine node records purpose, activation, state change, continuation and cost; engine_composition on an existing link records a proposed relationship between two engine nodes; phase development records a dimension and exact engine references with movement and conditions. Finite closure, productive independence and uncertain renewal are legitimate. Never infer a causal dependency from an association or require a particular engine count or genre hierarchy. The new optional fields are omitted when empty. No new canonical layer or acceptance action.

The existing review and inquiry owners can inspect the explicit fields and the consequence inventory carries bounded, source-identified excerpts plus direct composition context. A shared phase or independence link is not proof of impact; the agent reasons conditionally from the exact candidates and permitted citations. Changed associations are examined on both sides, including removed links, without recursive traversal or promoting adjacent nodes to Working Book evidence seeds.

The optional composition section in Full Architecture, node/facet and phase inspection presents the recorded engine anatomy, explicit relationships and dimension movements; navigation uses existing graph node and phase identities, bound to the applied response. An adjacent engine is shown because a recorded link connects it, not because a causal effect is established. Pending revisions show before/after records with their own response identities; no pending source is substituted into the applied view.

### Composition lessons from the integrated specimens

The [authored integrated cases](../qualification-evidence/genre-grounded-creative-intelligence-20261201/INTEGRATED-CASES.json) motivate three provisional, reusable craft practices, not demonstrated product efficacy or universally correct literary rules:

- **Selective coupling:** an encounter can enable one discriminating observation while other encounters retain independent value. State the condition and local scope rather than globally subordinating an engine.
- **Counterfactual invariants:** if the author requests a presentation-only change, preserve fictional events and governing conditions. Reconsider reader access, aesthetic strategies, genre interplay and experiential development without manufacturing causal change.
- **Plural payoff:** a shared logistical cost or outcome need not make distinct artistic purposes share a resolution. Preserve independent achievement, relational agency and locally complete experiences where they matter.

These practices refine the composition guidance; they do not modify the already-versioned pack resources or add an acceptance gate.

### Opt-in deeper creative resources (v0.2.0)

The five new versions extend existing craft fields with mechanism variations, differentiated profiles, functional trope and scale-sensitive revision guidance, informed by [original contrasting constructions](../qualification-evidence/genre-grounded-creative-intelligence-20261201/GENRE-DEEPENING.md). Fantasy is intentionally the deepest initial resource. These are provisional artistic hypotheses, not comprehensive genre taxonomies or observed literary efficacy.

Select `Genre packs: fantasy@0.2.0, mystery@0.2.0`, or mix explicit versions with unversioned IDs. Unversioned selection still uses v0.1.0 while the integrated baseline is unqualified; older resources and historical request captures remain intact. Up to three distinct packs and 60,000 bytes are allowed; invalid or oversized selections fail rather than clip content. No change to profile acceptance authority. New resource versions do not create new canonical story layers or automatic genre inference.


### Whole-architecture exploration and generative alternatives

An author may explicitly choose **Explore whole architecture** in the existing creative inquiry panel of a ready v2 working Architecture. This selects a source-bound, read-only whole scope with an explicitly empty anchor list (not a missing selection, synthetic node, Discovery invocation or revision). Choose **Explore distinct designs** to discover governing alternatives, or **Compare whole-story designs** to weigh earlier alternatives or a design you describe. Both include the author's actual Story Vision, full working candidate, current design context and selected versioned lenses. The requested scope is recorded as whole_architecture. A question and explicit Ask remain necessary; no model runs on selection. The last three completed same-baseline whole-architecture exchanges are eligible for the prompt, so more recent focused graph inquiries cannot displace them. This is not the entire conversation history. Focused Explore and Compare retain their existing cardinality requirements. Empty anchors are not admitted for other current-graph operations, nor with Book, discovery or consequence origins.

When alternative architectures are useful, compare what changes in governing generation, ownership of consequential agency, scale/runway, desired experience, closure and costs. Do not merely relabel the same engine, force a hybrid, or replace a declared purpose without authority. Alternatives are compact working hypotheses, not additional ArchitectureCandidates or canonical commitments. One may be developed using the existing exact inquiry/hypothesis selection, ordinary revision request and review/apply boundary; the original working candidate stays in place until explicit Apply. A whole-architecture alternative is not rebound to whatever graph node happens to be selected later; the exact saved request/response, baseline and intention freshness are checked again when preparing revision. A comparison may produce a distinctive new construction or legitimately leave the existing alternatives separate. The author need not adopt any of them. Provisional concrete exploration can use the existing Realization inquiry-reference route; it does not make a selected alternative the applied Architecture. The author can retain independent local experiences even when governing mechanisms change. See the [developed comparative constructions](../qualification-evidence/genre-grounded-creative-intelligence-20261201/GENRE-DEEPENING.md). These are authored examples, not independently generated product evidence.


### Provisional comparative scene realization

For an artistic uncertainty that is difficult to judge in the abstract, develop actual scenes before committing to a governing design. The existing Realization owner can take one completed inquiry alternative as before. For comparative prototypes, an active coding agent can explicitly select two or three alternatives from the **same completed current whole-architecture inquiry** (repeat `--inquiry-ref <request-sha256>#<hypothesis-id>`, or pass the list as `inquiry_refs` to the existing Python/HTTP prepare boundary). More than three, mixed inquiry origins and multi-selection of focused inquiries are refused. The selected sibling records must resolve against the current baseline and original response; an unrelated current graph selection must not silently replace them.

Use the existing creative goal to identify what concrete uncertainty matters: for example, compare a scene where discovering the shared moment enables a return with one where the discovery opens a meaningful refusal. The host receives the original working vision, applied architecture, captured versioned Genre Packs, and exact alternative descriptions. In the existing contextual realization contract, each selected alternative must have a separately attributed scene; no scene may cite two competing inquiry alternatives. Common elements can remain shared. Branch-specific scene descriptions are optional working prototypes, not successive episodes, complete manuscripts, canonical Expression or observed audience effects. Describe the particular action, response and cost, then compare their artistic possibilities in the summary. A revision can target one branch while retaining the other; use the normal review/apply boundary and pinned-context freshness checks. The author can keep both as experiments or return to architecture through existing feedback; neither is automatically adopted. This increment supports the coding-agent CLI and existing API, not a new Studio comparison picker or manuscript editor. See the [authored scene study](../qualification-evidence/genre-grounded-creative-intelligence-20261201/GENRE-DEEPENING.md).

### Generative creative intelligence — bounded V2 research

The [first V2 construction study](../qualification-evidence/genre-grounded-creative-intelligence-20261201/CREATIVE-INTELLIGENCE-V2.md) explores understanding latent genre possibilities, comparing and transforming trope mechanisms, contextual criticism and reusable learning through actual literary construction. It is an independently retained research increment on top of the V1 candidate, not evidence that V1 qualification passed.

Where artistically consequential, distinguish a trope's intended experience from its plot function. A different mechanism may preserve one while losing the other: do not assume a functional substitute is artistically equivalent. An unselected genre may be a provisional creative possibility, never claimed as captured pack knowledge or silently selected. In concrete development, show how the proposed construction changes feasible actions, lived experiences or meaningful conditions; a stated outcome is not itself an earned experience. Reflect on what a particular construction teaches, but retain provisional status until applicability, limits and counterexamples warrant generalization. No automatic learning writes, new genre schema, or mandatory composition process.

### General Story Design Packs and constraint-reasoning research

Genre Packs are one domain of reusable creative knowledge, not the entire product direction. The existing Story Design Pack subsystem on main already supports the genre, character, theme and setting kinds, with Superhero, Anti-Hero, Hard Determinism and Corporate Superhuman Metropolis resources. Its typed envelope, rule strengths, composition and Story Discovery/Tutor path remain distinct from the newer versioned advisory Genre Pack capture in Studio. Reuse these owners; do not silently equate the two similarly named Superhero resources, migrate accepted commitments or create a third competing registry. Other proposed pack kinds are research possibilities, not existing types or requirements.

The owner has restored a two-part priority: (1) small bounded reasoning-under-constraints studies using Genre Packs and then existing non-genre packs; (2) advance heterogeneous composition where findings justify concrete improvements. A pack supplies situated craft hypotheses and conditional constraints; only author commitments control the story. Separate constraint fidelity, interpretation, divergent possibilities, composition, adaptive revision and artistic value. Do not confuse resource growth or same-agent examples with causal improvements in reasoning. The [direct pilot](../qualification-evidence/genre-grounded-creative-intelligence-20261201/CONSTRAINT-REASONING-PILOT.md) retains actual first and resource-informed creative answers plus a thematic transfer. It is exploratory and sequential, not a fresh matched experiment. Preserve #673 and the existing preregistered pack-effect experiment. Do not expand V2 by default while the reasoning question remains unresolved.

### Relationship Pack research increment

The owner has explicitly narrowed the claim to direct creative development and demonstration in the available workspace. A fresh-session comparison remains a useful research question, not a prerequisite for every reversible pack development step. The first additional family is `relationship`, implemented in the existing Story Design Pack envelope (not the separate Studio Genre Pack loader). `reciprocal_expertise@0.1.0` addresses negotiated interdependence, reciprocal learning, changed dependency, and particular rivalry. It treats relationship development as distinct from individual character arcs and neither mandates independence nor symmetrical power. This is an explicit opt-in pack for the existing `auteur design pack` and Story Discovery context path; no default selection, automatic story commitment or separate relationship engine. See the [cross-domain construction study](../qualification-evidence/genre-grounded-creative-intelligence-20261201/RELATIONSHIP-PACK-STUDY.md). The prior fresh-session and V1 application qualification claims remain deferred, not satisfied by the study.

### Experience Pack research increment

The first Experience Pack, `competence_delight@0.1.0`, is implemented in the existing Story Design Pack envelope as an explicit `experience` kind. It addresses calibrated perception, practiced execution, expanded repertoire, discriminating restraint, and particular excellence. An intended reader experience is not identical to a genre, a character attribute, an event, or a guaranteed reader response. Compare ways of presenting the same action as well as different mechanisms; preserve independent pleasures, author purpose and established conditions. It composes with selected Story Design Packs using their existing advisory rule semantics and is not silently selected by genre or emotion labels. See the [direct printmaking construction](../qualification-evidence/genre-grounded-creative-intelligence-20261201/EXPERIENCE-PACK-STUDY.md). The separate Studio Genre Pack loader and accepted Identity authority remain unchanged. This is direct craft research and source development, not independent evidence of reader experience or improved model performance.

### Composing intended experiences

A second Experience Pack, `emotional_ambivalence@0.1.0`, distinguishes dual consequence, co-present values, divided appraisal, retrospective reframing, and plural closure. Select it explicitly, alone or with `competence_delight` and other Story Design Packs. Multiple resources of the same kind can coexist; kind is not a mutually exclusive choice. Distinguish causal costs from independent losses, appreciation of skill from endorsement, and concrete closure from emotional consensus. Do not require every success to become bittersweet or every ending ambiguous. See the [direct ambivalence construction](../qualification-evidence/genre-grounded-creative-intelligence-20261201/EMOTIONAL-AMBIVALENCE-STUDY.md). This adds a resource, not another schema, authority owner, or proven model effect.


### Reader Anticipation

The existing general Story Design Pack registry adds `reader_anticipation@0.1.0` as a third Experience Pack. It distinguishes reader knowledge from character knowledge, and anticipatory pleasure from danger or predetermined outcomes. Its five conditional techniques cover shared discovery, informed anticipation, asymmetric awareness, developing reader repertoire and revised expectation. Explicitly select it when disclosure or changing reader understanding matters. The [Tutor worked construction](../product/creative-writing-tutor.md#reader-anticipation-change-the-experience-without-changing-the-event) compares three disclosure arrangements of one fictional reunion. Direct creative knowledge development, not a new Studio Genre Pack, canon, or independently demonstrated reader/model effect.
