# Adaptive stage selection

Repository: **ThorStarlord/auteur**

Generated from exact indexed typed continuity records. Do not edit this view.
The agent interprets these inputs under the Adaptive Stage-Selection contract;
this view selects no disposition, scores no readiness and routes no work.
Original authority prevails; source attribution is not independent authentication,
and no record, selection or projection grants action authority or implementation.
Missing records mean not assessed, not absent.

Record IDs, original pinned source revisions and content-addressed evidence identify this view's inputs;
the rendering does not include its own enclosing commit ID.

## Current adaptive selections

### auteur-series-authority-disclosure

- Record: `adaptive:2793b5fa324d2003211fdc9d`
- Disposition: **execute**; target: **construction**; standing: **selected**
- Statement: Execute the bounded Auteur product repair selected by the current Forward roadmap: restore explicit provenance disclosure and the 'No narrative authority has changed' assurance in the advanced-author Series Focus and Continuity Review CLI outputs, while retaining the current author-readable wording, and add focused regression coverage. This is a real product-code repair in the existing Series formatter owner, not a docs-only or meta-continuity change. It is selected because the two Series productization tests fail on main and the MISSION and owner intent make author authority and provenance central.
- Alternative: none
- Consumes: stage:405461eb55e0e8a7ae9d98c5, devstate:b0bc2e539fd6cda3cc6928fc, stage:f372bac8b207c80be816752a, devstate:a83b0dbcbab7397d2baea22d, stage:e0ca8de64ae433d8c5fd416a, devstate:1297f12130ae8cb9e60a3a4b, stage:c7427633137087210f82702f, devstate:4cbf1ee5d147ed8cd063b00e, devstate:abbdcf8a66bde946475e2450, devstate:52d5d74cf9bc556abf8ecce6, intent:ca3dd1f5df4ede1bc96deddc, intent:89ff5eb70128fa5fe0f32cf7, intent:dc31397c10e1b17adeb51d6c, intent:da2a63dfee29ed2b367258ce, intent:9e7f37a6ff7dd69d4d178120, intent:c9c3016d1810acaaed2619a9
- Reconsider when: The owner explicitly rejects the explicit provenance/authority disclosure contract, or the Series CLI formatters are replaced by another author-facing surface before construction.
- Previous: none
- Pinned sources:
  - `tests/test_series_productization.py` line 171, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "PROVENANCE" in output
  - `tests/test_series_productization.py` line 221, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `0a6838a142cf1fb3206058d9dec3f2f72af30a3e787a2347640b32cae98fee4c`)
    — assert "No narrative authority has changed." in default\_output
  - `src/auteur/series/vertical_slice_formatters.py` line 387, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `02c41bc6bd08c642870af79ad84da128125b3d545ea4adc963158854fab544b0`)
    — lines.extend(\["", "SOURCE HISTORY"\])
  - `src/auteur/series/vertical_slice_formatters.py` line 530, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `02c41bc6bd08c642870af79ad84da128125b3d545ea4adc963158854fab544b0`)
    — "No accepted story material has changed."
  - `MISSION.md` line 18, revision `1aea7da2f2af6c3115f53f356480c927f0a47ade`
    (SHA-256: `09743d4f7b99371af92fa7809bdda9d8725f5417aae526e788783c7dba09bddb`)
    — keeps canonical story state under the author's control.

## Selection inputs

### Active Forward stages

- **product-definition** `stage:c7427633137087210f82702f`: Auteur serves creators undertaking sustained long-form and long-series narrative development. It is a local-first, author-agent narrative compiler: deterministic code owns schemas, project files, validation, persistence, provenance and retry rails; the active coding agent is the preferred generation backend, with optional provider adapters for standalone use. Creative beginners use guided authoring with progressive disclosure; advanced authors retain full inspectable control through the Python CLI and YAML/JSON/Markdown artifacts. The current owner-authorized direction is an integrated local narrative atelier extending the original toolkit; the whole-story structure engine remains primary and chapter drafting follows. Auteur is not an auto-accepting author, cloud or multi-author service, auto-publishing platform, native desktop GUI, payment or subscription service, or scraper/importer of third-party story content.
- **product-design** `stage:e0ca8de64ae433d8c5fd416a`: The intended experience is a single, inspectable creative loop over Auteur's existing narrative owners. A creator can begin from a Story Vision or rough idea, work through Story Lenses and a provisional Narrative Architecture, move into prose from a scene in the local Browser Studio or use the Python CLI and YAML/JSON/Markdown artifacts, inspect source-backed explanations and provenance, and return to the same writing task without losing the working document or confusing working material with accepted story. Accepted identity, plans and prose become canonical only through explicit author actions with provenance and no hidden mutation. The experience also holds for changed cases: a read-only preview or failed save that must not silently change the active writing task; a changed or unavailable source; a pending owner decision; a rejected or returned creative choice; a fresh browser session that re-enters the durable working document; and advanced-author Series Focus/Continuity Review read-only views that must explicitly disclose provenance and that no narrative authority has changed.
- **product-architecture** `stage:f372bac8b207c80be816752a`: Auteur's canonical architecture is a five-layer narrative compiler (Ontology, Identity, Structure, Realization, Expression) across optional Universe/Series/Book/Chapter/Scene scopes, with validation, orchestration, editing, versioning, diagnostics, import/export and provenance as cross-cutting systems. Author-declared identity contracts and plans become canonical only through explicit acceptance; compiled graphs, reports and working material are derived/noncanonical. The local Python CLI and Browser Studio call the same narrative owners; a backend-neutral host-agent boundary supplies creative generation, with optional provider adapters. Series Focus and Continuity Review are derived read-only views produced by the Series productization layer; the identified authority/provenance gap is owned by \`src/auteur/series/vertical\_slice\_formatters.py\`, which already receives the report provenance and can render the expected disclosure without a new store, semantic layer or orchestration runtime.
- **development-roadmap** `stage:405461eb55e0e8a7ae9d98c5`: The next bounded product step is to repair the Series author-facing authority and provenance disclosure in the existing Series Focus and Continuity Review CLI formatters: explicitly include the provenance heading and term and the unchanged-narrative-authority assurance expected by the Series productization tests, while preserving the plain-language wording introduced for author readability. Then run the focused Series productization tests and the relevant Auteur checks. After that, reassess the next step from actual evidence: continue the owner-selected Unified Author UI follow-ons only as bounded, owner or ticket-authorized work, or address another concrete author-facing seam. Do not implement the full Unified Author UI design at once, do not add a new semantic layer, store or runtime, and do not weaken author authority, provenance or no-auto-accept. The broader M6/M7 convergence, human usability, creative value and release qualification remain open.

### Current developmental states

- `devstate:b0bc2e539fd6cda3cc6928fc` — capability/reviewed at review: The Auteur Forward development roadmap is established for the next bounded step: repair the Series author-facing provenance and narrative-authority disclosure, verify the focused Series tests, then reassess the next UI or Series seam from evidence; the broader Unified Author UI follow-ons remain owner or ticket-gated.
- `devstate:abbdcf8a66bde946475e2450` — evidence/reviewed at review: Auteur's 14 current owner-intent records and MISSION.md were cross-checked against the current CLI, Browser Studio, five-layer narrative architecture and owner-authorized product-convergence direction at main 1aea7da2. The current product extends the mission's narrative toolkit and browser visualization into an integrated local authoring atelier without contradicting the recorded out-of-scope boundaries or the structure-first and author-authority invariants. No genuine MISSION/actual-behavior contradiction was found; Stage 1 is retained as the starting input and no Owner Confirmation item is raised.
- `devstate:a83b0dbcbab7397d2baea22d` — architecture/reviewed at review: The current implementation aligns with the canonical architecture for the inspected authoring and Series surfaces: five-layer/scoped owners, explicit acceptance, local CLI and Browser Studio, host-agent generation boundary, and the Series Focus/Continuity Review formatter all exist. The observed provenance/authority disclosure gap is localized to the presentation formatter; the report already carries provenance and no new semantic layer, store or runtime is needed. The two failing Series productization tests are evidence of a localized contract mismatch, not a missing architectural layer. Human usability, the full unified-author-UI target and release qualification remain unassessed.
- `devstate:4cbf1ee5d147ed8cd063b00e` — capability/reviewed at review: The Auteur product definition is established for this Forward pass: a local-first, author-agent narrative compiler with guided beginner authoring, expert CLI/artifact control, whole-story structure first, explicit author authority and provenance, and no auto-accept, cloud collaboration, auto-publishing, native desktop GUI, payments or third-party story import. The current owner-authorized direction extends the toolkit into an integrated local atelier without changing the mission invariants.
- `devstate:1297f12130ae8cb9e60a3a4b` — adequacy/reviewed at review: The design is adequate for the current bounded authoring path and for the next product repair: the five-layer narrative architecture, explicit acceptance owners, local CLI, Browser Studio, and the Explore→Write→Investigate→Return Studio slice exist and have focused browser coverage. It is not yet fully realized across every author-facing Series output: the Series Focus and Continuity Review CLI formatters currently emit 'SOURCE HISTORY' and 'No accepted story material has changed.' while the Series contract tests expect the explicit provenance heading and 'No narrative authority has changed.'; two tests fail on main. The design is not adequate evidence for full unified-author-UI completion, Investigation Notebooks, Relationship Navigator, multi-task navigation, human usability or creative effectiveness.
- `devstate:52d5d74cf9bc556abf8ecce6` — capability/verified at verification: Auteur's typed owner intent was built, queried, and projected in a clean checkout at the recorded revision; the current owner-intent queue is empty.

### Deferred or rejected alternatives

- `stage:3291b949671a9dfe51015f82` — product-design/rejected: Make Auteur a generic chat/document writing assistant where model suggestions can become working story material without explicit accepted-state ownership, provenance boundaries or author acceptance.
  - Targets: stage:e0ca8de64ae433d8c5fd416a
  - Reconsider when: The owner retires the narrative-authority, provenance and no-auto-accept invariants and selects a generic writing-assistant product.
- `stage:a60d32580a65d56a896dd4fe` — product-design/deferred: Make the Python CLI and YAML/JSON/Markdown artifacts the default authoring path, with the Browser Studio as an optional aid rather than the selected target default.
  - Targets: stage:e0ca8de64ae433d8c5fd416a
  - Reconsider when: The owner reverses the selected Studio default after human evidence, or a target environment cannot support the local browser Studio and still needs authoring.
- `stage:9ddd89c0bf93bb44067af50b` — product-architecture/rejected: Replace the five-layer/scoped author-owned architecture with a single generalized narrative graph/store and generalized retrieval or orchestration layer.
  - Targets: stage:f372bac8b207c80be816752a
  - Reconsider when: Repeated cross-layer operations cannot be expressed through existing owners without duplicated contracts or lost provenance, and the owner authorizes a new semantic or runtime layer.
- `stage:9bc615784a7db2f43f783266` — product-architecture/deferred: Create a shared author-facing provenance/authority presentation layer for Series and Book CLI outputs rather than repairing individual formatters.
  - Targets: stage:f372bac8b207c80be816752a
  - Reconsider when: Two or more author-facing CLI families exhibit the same provenance/authority disclosure defect, or multiple outputs must share one disclosure contract.
- `stage:db1bf2c2c4955f85f6495878` — development-roadmap/rejected: Resolve the two failing Series assertions only by changing the tests to the current author-readable wording, leaving the product output unchanged.
  - Targets: stage:405461eb55e0e8a7ae9d98c5
  - Reconsider when: The owner explicitly confirms that the current author-readable wording supersedes the explicit provenance/authority disclosure contract.
- `stage:805e472d91bc3557941b9884` — development-roadmap/deferred: Prioritize a further owner-selected Unified Author UI follow-on, for example investigation notebooks or relationship navigation, before repairing the Series authority and provenance disclosure.
  - Targets: stage:405461eb55e0e8a7ae9d98c5
  - Reconsider when: The owner or an authorized ticket selects a specific UI follow-on as the next priority, or independent evidence shows the Series disclosure contract is not a product requirement.

### Pending owner questions

No indexed pending owner question.

## Historical adaptive selections

No indexed adaptive selections in this section.
