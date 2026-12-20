# Generative Resource Intelligence v1

**Standing:** optional intellectual resource, developed 2026-12-08 under the owner's delegated inquiry into Generative Resource Development. This is a candidate integrated competency and an authored operative instrument, not a separate Skill identity, mandatory workflow, package registry, execution capability, established agent mastery, or revised product thesis. Use when a consequential opportunity turns on developing or transferring the means of future accomplishment. Direct use of an appropriate existing resource or bespoke construction remains sufficient when the problem is already understood.

## 1. The intellectual accomplishment

**Generative Resource Intelligence (GRI)** is the capacity to recognize, conceive, judge, compose, adapt and develop resources that expand the possibilities of future worthwhile productive activity.

Its distinctive object is not the resource in isolation but the *productive relation between a resource, a receiving activity, a beneficiary, a competent subject and their conditions*. A resource is a potential means; an affordance is a concrete possibility of accomplishment in a particular relation. The same library may enable one design, distort another, and inspire a third without being used as a dependency. A successful product can generate a valuable insight about what should not become a shared resource.

Distinguish three questions:

- **Resource use:** can this available means contribute to the present accomplishment?
- **Resource construction:** what independently useful means should exist that does not yet exist, and how could it be developed?
- **Resource development:** how could producing, using and criticizing means today enlarge or transform future worthwhile activity?

GRI is not synonymous with resource retrieval, software reuse, dependency management, generative programming or generic innovation. It can use all these means without being reducible to them. It concerns qualitative expansion of productive possibilities, not maximizing reuse or inventory.

The conceptual foundation is Generative Resource Development (GRD), the activity/trajectory; a Generative Software Ecosystem (GSE) is one possible domain-specific realization. Neither requires GRI to be a separate subsystem. Knowledge made available in this text is distinct from the subject's developed ability to exercise it.

## 2. Constitutive intellectual relations

Existing powers contribute when their results change one another's work, not when every named Skill is invoked.

| Intellectual contribution | Transformation of the common object |
| --- | --- |
| Understanding and domain expertise | Reconstruct the resource's actual mechanism, beneficiary accomplishment, use conditions and failure semantics; identify its meaningful units rather than names. |
| Strategic imagination and divergent exploration | Discover absent resources and new productive possibilities; vary the recipient, purpose, mechanism or organization, including non-reuse. |
| Conceptual and generative design | Distinguish mechanism, interface, local meaning and evidence; construct new transferable forms or a previously unformulated resource. |
| Architectural synthesis | Arrange the independent and product-specific means so that the intended activity remains realizable; preserve necessary ownership and substitution boundaries. |
| Reflective, comparative and critical judgment | Decide which form of transfer is valuable, feasible and warranted; challenge false invariants and total cost. |
| Developmental reasoning and reflective learning | Trace how use and counterevidence change later opportunities and attributable competence; retain conditional lessons under authority rather than turn success into universal policy. |

An agent recognizing a common name has not understood a common mechanism. An agent selecting a package has not necessarily created a resource. An agent using a new resource successfully has not necessarily developed transferable competence. The integrated accomplishment is a better situated resource decision or a newly useful means of accomplishing work, with the contribution and limitations legible.

## 3. Operative instrument: transfer the productive invariant, reconstruct the receiver

Use these mutually correcting operations selectively. They describe meaningful intellectual transformations, not a mandatory checklist or a new record schema.

**Reconstruct a concrete accomplishment and its means.** Start with a genuine source and intended receiving activity. Walk the actual operation from inputs through transformations to output and beneficiary consequence. Identify what the receiver actually consumes. Trace at least one consequential boundary: e.g. a successful manifest lookup supports finding a source contract to inspect; it does not establish execution. Ask what would stop the accomplishment if the apparent resource were absent.

**Construct a preservation/variation contrast.** Keep the meaningful accomplishment or relation invariant and vary the context in a way that changes use: purpose, domain semantics, environment, authority, representation or actors. Then construct a countercase in which the apparent invariant fails. Name the assumption that matters and a discriminating observation. A claimed transferable mechanism is conditional on that distinction, not on repeated vocabulary.

**Choose the object of transfer, or originate one.** Ask whether the useful contribution lives in executable code, a narrow algorithm, an interface contract, a configurable construction mechanism, an exemplar, an explanatory distinction, a domain method, or a conditional lesson. These are different productive objects. Extracting the wrong one can lose the benefit while increasing coupling. Discover a new means when no existing object carries the useful relation: for example, a compact reference design that separates declaration witness from runtime observation instead of a generic dependency engine. Conversely, ordinary direct reading or the established tool may be superior.

**Reconstruct the receiving relation.** Work through the actual intended consumer: inputs, semantics, compatibility, provenance, failure/absence cases, ownership, independent verification, and what it can now accomplish. Compare reuse, adaptation, composition, new resource, external substitute and direct construction as relevant. Do not demand exhaustive alternatives for a trivial choice. If the receiver cannot appropriate the resource, more documentation or packaging is not necessarily the remedy; determine whether the missing condition is understanding, access, mechanism, governance or a different end.

**Develop through consequential work.** Where authorized and warranted, make the selected means actually available and usable in its appropriate form. Prefer a small independently valuable construction over speculative platform scaffolding. Return from later use with conditions, changed questions, costs and adverse cases; revise or retire the resource if necessary. Generalization may be worthwhile before a second user when justified independently, but a claim of multi-context value needs corresponding evidence.

A useful receiving expression, when it materially aids later work, can be a *transfer specimen*: describe the original productive relation and source; the actual receiver and desired result; the candidate invariant and local variations; the separating countercase; the chosen form of transfer or reason not to transfer; and the evidence ceiling. It can be a paragraph, example, design, code change or source-linked note. Do not create a mandatory form, repository artifact, score, new lifecycle state or automatic extraction trigger.

## 4. Actual source workpiece: a resource is not necessarily a whole component

This example is self-contained. It was constructed in the Sensemaking repository from the inspected source blobs below and an earlier documented authentic beneficiary case. The historical runtime/CLI verification belongs to the cited case, not to the present conceptual exercise. No new executable change or target-repository mutation was made.

### 4.1 A successful relation worth decomposing

A monorepo developer wants to know which package contracts to inspect before changing a Gateway. The prior DeepSeek Harness case had two candidate routes from a coordination UI through different intermediate packages to the Gateway. The declarations were dev/peer roles; reading the actual UI and services distinguished type-only imports, injected services and an authenticated Gateway invocation. A graph route was useful for directing investigation, not for proving runtime calls or impact.

The actual Sensemaking implementation supplies two separable kinds of means:

- `source_access.py` provides `committed_file_entries` for exact nominated committed paths, and `read_committed_blob` for bounded literal object bytes verified against Git identity. The caller selects literal-object behavior for tree lookup, checks regular-file membership and supplies a byte bound. The helper does not parse package semantics or establish runtime behavior.
- `package_routes.py` composes those means with package-specific parsing and unique in-scope names, matches only bare `workspace:*`, `workspace:^`, `workspace:~` declarations, retains all declaration-field roles and finds a bounded directed candidate witness. Missing/ambiguous targets and unsupported declarations are not silently turned into complete graph knowledge. `semantic_cli.py` selects the package-specific single-ref route only for two package.json endpoints; Python routes retain their own handling.

The first resource already has meaningful independent mechanical reuse; the second is a situated composition. The newly exposed transferable object is not simply a package-route algorithm. It is a *bounded, role-preserving evidence witness* as an intellectual design instrument: acquire evidence with appropriate identity guarantees; interpret a named relation within its actual scope and semantics; retain the witness and missing conditions; let the receiver examine the operative contract rather than substitute a stronger conclusion.

### 4.2 Construct the changed-context receiving design

Suppose a developer now asks, "Can replacing a dependency change an actual coordination-service invocation?" This is a changed hypothetical question about the prior authentic system, not a new observed failure or a request to change DSH.

| Candidate transfer | Concrete receiving consequence | Disposition in this workpiece |
| --- | --- | --- |
| Reuse the literal Git access helper | Exact source identity for nominated committed files can remain useful under its stated Git/SHA-1 and file preconditions. | Reuse where those preconditions apply; no need for a new shared library. |
| Generalize package-route into a universal graph resolver | A shorter or alternate path is obtained, but it cannot distinguish a type import, dependency declaration, injected service and authenticated call. | Reject as sufficient for the question; a new common graph abstraction is not warranted by similar traversal. |
| Transfer the role-preserving witness design | Construct separate inquiries for declared dependency, actual import/binding and service invocation. Each result exposes its own evidence and unknowns. A route can nominate candidate files for direct inspection. | Retain as the reusable intellectual instrument. |
| Inspect actual contracts directly | In the bounded case, trace the UI construction and its injected services and then the invoked Gateway operation. If enough, do not build a new tool. | Credible simplest realization of the changed inquiry. |

The new intermediate workpiece is the following concrete **receiver-oriented witness contrast**. It changes the proposed next inquiry from "find a route to Gateway" to "establish which of the following obligations is at issue":

| Relation to establish | Suitable witness | Unjustified inference to avoid |
| --- | --- | --- |
| Manifest declares a candidate dependency | Exact committed declaration plus matched scoped target identity and field | Runtime call exists |
| Client receives a service or type | Direct source of the import, constructor/binding and relevant interface | Service is actually invoked on the selected path |
| A particular action invokes Gateway | Actual handler/control-flow source and applicable permission/transport contract | Deployment executes successfully |
| Invocation works under intended conditions | A suitable authorized runtime exercise or direct observation of that contract | All alternate contexts are safe |

These are different evidential objects, not steps every question needs. The changed design preserves the useful relation from the prior case (witness helps a recipient find operative evidence) while giving the receiver a new usable set of discriminators. No actual runtime claim is made. For a query about declared dependencies alone, the original package-route is sufficient and the larger design is unnecessary. If a future receiving inquiry actually depends on package-manager resolution, lockfiles and resolution semantics must be understood; the declaration matcher cannot be promoted by renaming it.

### 4.3 Contrast with a non-package use: receiving Skill provenance

In the documented December 1 wheel-only case, a build witness made nominated Skill member tree identities inspectable. A matching member witness did not establish native host loading, actual use or intellectual improvement. An unrelated package drift could invalidate the admissibility of the captured member witness despite unchanged nominated bytes.

The productive invariant survives *at the level of the intellectual instrument*: establish the appropriate source/representation identity, name the specific relation supported, inspect the receiver's operative condition, and refuse a stronger claim. The concrete package-field matcher and graph traversal do not transfer to this case. Here the receiver needs a provenance/installation/host-loading distinction, not a dependency route. The earlier empirical cases supplied different actual mechanisms; this comparison develops a shared design discriminator without claiming comparative agent benefit or universal software reuse.

A further generative use becomes available: when designing a new evidence-bearing tool, first choose its recipient's consequential question, construct the smallest truthful witness and a contrasting receiver condition in which that witness cannot justify the stronger conclusion. This can generate a new design before a failure occurs. It does not require a shared witness schema, an automatic semantic engine or another CLI command. The present instrument itself is an independently reusable cognitive resource.

**Inspected source and retained evidence (optional repository context; not needed to use the portable instrument):**

- `src/sensemaking_skills/semantic_architecture/source_access.py`, blob `f4ce7d921a2863d8dba2a28f1a59eeecd663f573`, functions named above; `package_routes.py`, blob `2e0d385486327813c9a33371901f18b9d90e3267`, `build_package_route`; `src/sensemaking_skills/semantic_cli.py`, blob `97b6da8bf5475e0d009cab3e7bf71dc325afb0d8`, source-route dispatch. Inspected via the repository connector on 2026-12-08, no execution here.
- [Actual package architectural reasoning](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-substantive-package-architectural-reasoning.md) records the original DSH manifests, direct source investigation and earlier bounded verification.
- [Actual companion build provenance](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-01-companion-build-provenance.md) records the contrasting original verified wheel-only work.
- [Generative Resource Development](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/generative-resource-development.md) gives the governing candidate concept and distinguishes the ecosystem alternatives.

### 4.4 Situated executable resource development: preserve the receiver's governance

The [portable archive construction workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-situated-generative-resource-development.md) moves beyond the earlier intellectual contrast: two actual product adapters consume an identical, independently useful ZIP writer while preserving different source selection, archive layout, compression and metadata contracts. Astrofinancial integrated it after observed full-target packaging and matrix checks; Auteur's bounded exercise reproduced and corrected a source-boundary failure, with complete original target integration still open.

A newly exposed receiving condition is **governance compatibility**. Even an exact, licensed, locally exercised resource can conflict with an incoming provenance/content contract. Trace the actual owning surface and pending change that constrains it, rather than flattening compatibility to an API check. Preserve the useful candidate independently; explicitly reconcile the receiving contract before adoption; keep other product work moving when it does not depend on that integration. A current local success is not permission to invalidate a future approved digest or bypass a protection. Do not impose universal registry, vendoring or version-management machinery.

### 4.5 Domain-bearing generative options

The [narrative obligations workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-domain-specialized-generative-resource-development.md) constructs a reusable domain-specific source resource from two actual Auteur consumers. The productive invariant is not graph traversal or identifier matching alone. It is a declared narrative obligation connecting an originating setup, a future expected development, and meaningful timing/identity conditions. Its analysis yields coordinate-eligible Book placements and eligible recorded payoff candidates; the validator and reasoning critic retain distinct responsibilities.

When developing a domain-bearing resource, construct alternatives under the actual domain contract, not merely common technical operations. A Book-level eligible payoff is not evidence of scene order, accepted canon or artistic adequacy; a useful option preserves the recipient's authority to choose, reinterpret or reject it. Distinguish a count of supplied objects from the actual meaningful coordinate (here the planned Book horizon). The core and isolated consumer bodies were exercised; full Auteur integration and cross-product use remain unassessed. Do not assume a universal narrative engine or transfer this resource to educational mastery merely because both involve progression.

### 4.6 Generative domain architectures: vary meaningful relations

The [Atlas encounter composition workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-generative-domain-architecture.md) composes actual enemy-role resources across authored encounter slots, producing three concrete alternatives under different tactical contracts. The preserved roster and slot identities are constraints, not measures of equal difficulty. The different geography and route topology change what the arrangements mean. The author supplies intended experience and reviews possible configurations; the executable mechanism provides bounded enumeration, not an artistic or gameplay judgment.

Distinguish authoring-time generation (criticizable candidate designs), runtime generation (actual varying beneficiary situations), and development-time generation (constructing or extending different product arrangements). Specify which relations can vary, what accomplishment conditions must survive, and what receiving realization can expose a superficially valid but unproductive whole. The authoring resource and exact catalog were exercised; Godot, gameplay and whole-product generation were not. Do not mistake more combinations for better products, or activate dormant runtime architecture to demonstrate resource reuse. Direct authoring remains sufficient for a known one-off.

### 4.7 Generative product families: preserve means, vary activity

The [RPG product-family workpiece](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-generative-product-families.md) develops four product conceptions and constructs two distinct finite game loops over an actually shared adapted travel/protection/provisions resource. Guardians organizes travel around tactical encounters, retaliation and companion interventions; Lantern Roads changes route danger and service access through investment and aid. Clearing combat cannot substitute for connectivity, supported communities and physical return. Both use the common mechanism, but only restoration needs repaired-path reachability and its own progress semantics.

Develop the recipient as an activity architecture: its object, consequential decisions, transformed state, feedback relations, failure conditions and worthwhile outcome. Inspect the complete bounded activity, including a case in which mechanically successful reuse would fail the recipient's purpose. Preserve common mechanisms only where meaning survives; avoid shared progress schemas or mode switches when they would collapse product individuality. The two small actual loops and changed-context cases support this discrimination, not production game quality, reuse economics, automatic product generation or independent competence. Two further conceptions need genuinely different mechanisms. Do not turn a family into a mandatory prototype count or package factory.

### 4.8 Product family evolution: make prior accomplishment operative

The [evolved RPG family](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-generative-product-family-evolution.md) develops two longer trajectories over existing resources. Oathforged makes completed service operative as a new technique and demonstrated responsibility operative as a relationship-enabled cooperative action. The Far Lantern distinguishes provisional observation from returned knowledge that changes the next expedition's possible routes. Shared checkpoint replay preserves the legal-action histories without imposing shared progression semantics. The previous restoration-specific travel argument was generalized to the narrower mechanical meaning of crossing safety; recipients own the distinct causes.

A retained record is not yet a productive means. Trace the relationship through which it changes a subsequent recipient's possible actions, and distinguish acquiring, committing, making available, using and benefiting from a resource. Equal numerical outcomes may conceal qualitatively different capabilities: the two tested heroic paths finished at the same vitality but enabled different actions and recorded different histories. Correct a proxy that misses this difference rather than changing the product to satisfy the proxy. The four bounded game loops and failure/continuation cases were exercised; durable version migration, human value, production adoption and comparative economics remain unassessed. No further prototype count, shared engine or formal commitment protocol follows.

### 4.9 Consolidation: make an earlier resource operative in ordinary work

The [consolidated RPG family](https://github.com/ThorStarlord/sensemaking-skills/blob/main/docs/normal-use/2026-12-08-generative-product-family-evolution.md#5-consolidation--exercise-existing-means-in-a-new-receiving-context) reused the byte-identical Astrofinancial archive writer to publish four independent offline game pages. The receiving task was actual distribution, not a requirement to find another shared abstraction. Skill packaging and game packaging preserve different meanings and source-selection contracts; the transferable operation is verified publication of explicitly supplied named bytes. The adapter owns the new assembly and checks, while the core is unchanged.

When a useful existing resource already fits a receiving need, ordinary uptake may advance generative resource development more than constructing another resource. Verify the actual receiving accomplishment and the scope of the reuse; preserve provenance, recipient responsibility and the distinction between candidate execution and canonical adoption. Retain the direct construction rival where it costs less. Consolidation can close a developmental episode without a new intellectual category, framework, package, or prototype. The actual offline ZIP and bounded browser journeys were exercised; ordinary launch, human adoption, reuse economics and agent competence remain unassessed.

## 5. Development and evaluation boundaries

The capability should be developed through actual valuable work where resources and receiving contexts matter, including ordinary use, refusal of transfer, useful new means and unexpected variations. A resource designer may compare actual outcomes and total costs, but must distinguish a successful local artifact from broader applicability, repeated effective exercise, comparative usefulness, and attributable later cognitive improvement. The source-based exercise above establishes an authored discriminator and a situated conceptual contribution, not independent efficacy or executable qualification.

Apply the existing repertoire of generative understanding, divergent exploration, architecture synthesis, reflective judgment and learning; do not require a chain of invocations. A distinct specialist or new executable tool should earn its place through a materially different responsibility or missing mechanical capability. Preserve agent-owned semantic judgment, source provenance, domain semantics, consent/ownership, licensing and supply-chain boundaries. No package extraction, cross-repository write, knowledge admission, installation, release or new product completion condition follows automatically. Stop when direct work, a useful resource or a justified refusal satisfies the actual responsibility.
