# Auteur

Auteur is a **local-first, author-agent system for sustained long-form and long-series narrative creation**. It helps a creator turn raw creative input into a coherent story direction, preserve accepted narrative state over long horizons, diagnose structural problems, and make consequential creative decisions without silently surrendering story authority to the model.

The intended beginner experience is guided authoring with progressive disclosure. The Python CLI and YAML/JSON/Markdown artifacts remain the transparent engineering and advanced-author surface.

> **Current repository state:** see [STATUS.md](STATUS.md).  
> **Future product/repository directions:** see [docs/product-evolution-roadmap.md](docs/product-evolution-roadmap.md).  
> **Mission and invariants:** see [MISSION.md](MISSION.md).  
> **Canonical architecture:** see [docs/narrative-architecture.md](docs/narrative-architecture.md).  
> **Version/release boundary:** `pyproject.toml` reports `1.0.0` as development/package metadata; the latest published GitHub release remains `v0.37.1`. Package metadata is not publication evidence.

## What Auteur Optimizes For

Auteur's first valuable outcome is not maximum prose volume. It is a story direction the author can understand, inspect, and explicitly accept.

```text
raw idea / premise
  ↓
Story Architecture Overview (composable Story Lenses, derived / not canon)
  ↓
narrative search (multiple plausible story directions)
  ↓
advisory recommendation + trade-offs
  ↓
explicit author choice
  ↓
story_identity.yaml (accepted story engine)
  ↓
blueprint / structure planning
  ↓
deterministic diagnostics + derived decision support
  ↓
explicit author decisions
  ↓
optional outline / drafting / critique / publication workflows
```

For long-running projects, Auteur also externalizes accepted history and current narrative state so future decisions can be made without reconstructing the entire story from scratch.

## Product Model

Auteur increasingly separates the author-facing product from the underlying compiler machinery:

```text
AUTHOR-FACING PRODUCT
  guided authoring
  bounded creative decisions
  explanations / trade-offs / Tutor guidance

NARRATIVE COMPILER
  Ontology → Identity → Structure → Realization → Expression

SUPPORTING INTELLIGENCE
  diagnostics / provenance / impact / planning
  Series continuity / Global Map / Focus
  simulation / portfolio comparison / craft knowledge
```

The supporting systems remain subordinate to author authority. A deterministic result can be useful, reproducible, and well-evidenced without becoming canon.

## Canonical Architecture

Auteur uses five semantic layers:

1. **Ontology** — concepts, relationships, vocabulary, and domain rules.
2. **Identity** — commitments such as genre, medium, target experience, theme, and core story engine.
3. **Structure** — plans: arcs, beats, threads, chapter plans, setup/payoff intentions, thematic progression.
4. **Realization** — events and state changes: scenes, chronology, knowledge, location, inventory, relationships, and character deltas.
5. **Expression** — language: prose, dialogue, voice, diction, imagery, pacing, and revision.

The independent scope axis is:

```text
Universe → Series → Book → Chapter → Scene
```

Scopes are containers across semantic layers, not semantic layers themselves. Validation, orchestration, diagnostics, versioning, editing, maps, Tutor guidance, and other workflow systems are cross-cutting capabilities.

See [docs/narrative-architecture.md](docs/narrative-architecture.md) for the canonical model.

For the premise-first Beginner UI contract, see
[Story Lens First-Screen UX](docs/design/2026-09-24-story-lens-first-screen-ux.md).

For the documentation-only method that sits even earlier—turning tastes,
influences, criticism, and audience evidence into candidate premises—see
[Story Opportunity Discovery](docs/story-opportunity-discovery.md). Candidate
premises can then be examined through
[Premise Fitness](docs/premise-fitness.md), which asks whether an idea is fit
for its intended genre, experience, and narrative horizon rather than assigning
universal story quality. These are design/agent-workflow contracts, not claims
that dedicated runtime surfaces are already shipped.

## Author Authority

Auteur's central safety and product rule is simple:

**Advice is not authority.**

- Story Discovery candidates do not become `StoryIdentity` until explicit acceptance.
- Diagnostics do not apply their own repairs.
- Maps and projections are derived/rebuildable views, not second canon.
- Story Design Packs and Genre Packs are reusable knowledge, not story-instance canon.
- Decision Cards are `DERIVED / NOT CANON`.
- Persisted Tutor sessions are `LOCAL / NONCANONICAL` and record advisory interaction only.
- Existing explicit story-authority/acceptance/revision workflows remain the routes that can change accepted narrative state.

## Current Capability Families on `main`

The current production baseline includes:

- **Story Discovery & StoryIdentity** — explore multiple plausible engines, compare them, receive a bounded recommendation, and explicitly accept the chosen direction.
- **Genre Packs & overrides** — versioned genre knowledge, applicability/recommendation support, subgenre validation, and explicit authority-bearing acceptance/override paths.
- **Interactive genre pipelines** — neutral session/runtime infrastructure for built-in genre-specific StoryIdentity authoring.
- **Story Design Packs** — reusable craft/design knowledge with deterministic composition.
- **Creative Writing Tutor V1** — existing `auteur design tutor ...` guidance over Story Design Packs.
- **Decision-Oriented Tutor** — root `auteur tutor next/explain/show/choose/handoff/propose`, deterministic Decision Cards, source-bound local advisory sessions, stale-source blocking, and explicit routing into existing authority workflows.
- **Structure revision continuation** — explicit proposal inspect/select, fail-closed revision planning/validation, derived Narrative Change Preview, explicit confirmed application, and deterministic/read-only reassessment.
- **Project orientation** — dashboard Author Attention plus a loopback-only Guided Author Workspace that keeps narrative authority explicit and now exposes read-only whole-book, reconciliation, and publication-readiness orientation.
- **Realization/state/provenance** — state coordination plus accumulated impact, convergence, decision, review, planning, simulation, and portfolio support.
- **Series / long-horizon support** — bounded accepted-history/current-state reconstruction, continuity machinery, derived Global Map/Focus support, and Guided Series Continuity Review V1.
- **Outline & drafting** — Cartographer outlines, chapter contracts, Bard/Critics drafting, retry, explicit acceptance, post-draft review, and contextual Chapter N+1 continuation.

For exact current/pending boundaries, including open work, use [STATUS.md](STATUS.md).

## Guided Author Decision Loop

The Tutor now has a bounded continuation path from advice to the existing Structure authority workflow:

```text
Decision Card — DERIVED / NOT CANON
        ↓
Tutor session — LOCAL / NONCANONICAL
        ↓
author choice
        ↓
derived authority handoff
        ↓
noncanonical Structure proposal
        ↓
explicit proposal selection
        ↓
revision plan + validation
        ↓
derived Narrative Change Preview
        ↓
explicit revision apply --confirm
        ↓
read-only Decision Reassessment
        ↓
dashboard / Guided Author Workspace orientation
```

Important boundary: `tutor choose`, `tutor handoff`, `tutor propose`, proposal selection, revision planning, preview, and reassessment do **not** themselves modify accepted story state. For the supported Structure route, `auteur structure revision apply <plan_id> --project . --confirm` is the explicit authority-bearing step.

Core commands:

```powershell
auteur tutor next --pack superhero --decision "power origin"
auteur tutor explain --pack superhero --decision "power origin"
auteur tutor show <session_id> --project .
auteur tutor choose <session_id> choose --value "Keep the origin costly" --project .
auteur tutor handoff <session_id> --project .
auteur tutor propose <session_id> --project .
```

Persisted sessions require project-local source binding when they are created, for example `--project . --source identity=story_identity.yaml --source blueprint=blueprint.yaml`. Auteur fingerprints the actual file bytes and later blocks substantive responses or actionable continuation when the source no longer matches.

### Beginner story-development continuation

The Beginner path now continues beyond the first accepted decision:

```text
premise / narrative architecture
→ explicit accepted foundation
→ whole-story outline
→ Chapter N planning and drafting
→ post-draft review
→ revise or explicit existing-owner Chapter acceptance
→ accepted chapter outcome
→ contextual Chapter N+1 planning
→ whole-book progress / reconciliation orientation
→ existing Book and publication handoffs
```

Whole-book orientation is read-only: it reuses existing status, Book
reconciliation, and publishing owners instead of creating a Beginner-specific
Book authority. Canonical Book acceptance, reconciliation completion, and
publication remain explicit existing-owner operations.

See [docs/guides/guided-author-decision-loop.md](docs/guides/guided-author-decision-loop.md) for the complete beginner-facing walkthrough and [docs/design/decision-oriented-tutor.md](docs/design/decision-oriented-tutor.md) for the Tutor authority/staleness model.

## Install

Use Python 3.11 or newer.

```powershell
python -m pip install -e ".[dev]"
```

For Anthropic support:

```powershell
python -m pip install -e ".[dev,anthropic]"
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```

For OpenAI support:

```powershell
python -m pip install -e ".[dev,openai]"
$env:OPENAI_API_KEY = "sk-..."
```

Install both production adapters with:

```powershell
python -m pip install -e ".[dev,all]"
```

## Quick Start — Story Direction First

For a fresh project, the default Identity-stage path is Story Discovery: explore multiple narrative engines, review the advisory recommendation, and explicitly accept the direction you choose.

```powershell
# 1. Create a fresh working directory and ask Auteur for the next step
New-Item -ItemType Directory -Force .\tmp\shattered_crown | Out-Null
Push-Location .\tmp\shattered_crown
auteur workflow next .

# 2. Explore multiple story engines and receive an advisory recommendation
auteur story-discovery run "A detective investigates a locked manor murder" --recommend --output story_discovery --project .

# 3. Ask again: Auteur points to the recommended candidate
auteur workflow next .

# 4. Review the comparison, then explicitly accept the candidate you choose
# Replace candidate_X with the candidate you want to make authoritative.
auteur story-discovery accept story_discovery\candidate_X.yaml --output story_identity.yaml

# 5. Seed structural design from the accepted identity
auteur blueprint seed story_identity.yaml --output blueprint.yaml

# 6. Run whole-story structure diagnostics
auteur structure diagnose blueprint.yaml
Pop-Location
```

Story Discovery is advisory: search/recommendation writes candidate/comparison artifacts, not canonical `story_identity.yaml`. `auteur workflow next . --execute` will not auto-accept a Story Discovery candidate.

## Story Design Packs and Tutor Surfaces

List or inspect reusable Story Design Packs:

```powershell
auteur design pack list
auteur design pack list --json
auteur design pack inspect <pack_id>
```

Use the root decision-oriented Tutor for one bounded author decision:

```powershell
auteur tutor next --pack <pack_id> --decision "next creative decision" --premise "your story"
auteur tutor explain --pack <pack_id> --decision "next creative decision" --premise "your story"
```

The earlier V1 Tutor surface remains available for backward compatibility:

```powershell
auteur design tutor recommend --pack <pack_id> --decision "next creative decision" --premise "your story"
auteur design tutor explain --pack <pack_id> --decision "next creative decision" --premise "your story"
auteur design tutor alternatives --pack <pack_id> --decision "next creative decision" --premise "your story"
```

All of this guidance is advisory. It does not silently accept StoryIdentity or mutate the story.

## Major CLI Surfaces

### Story Discovery & Identity

```text
auteur story-discovery run <premise> --recommend --output <directory> [--project <path>]
auteur story-discovery accept <candidate.yaml> --output <story_identity.yaml>
auteur identity recommend <premise> --output <path>
auteur identity validate <story_identity.yaml>
auteur blueprint seed <story_identity.yaml> --output <blueprint.yaml>
```

### Structure

```text
auteur structure diagnose <blueprint.yaml>
auteur structure propose-repairs <blueprint.yaml>
auteur structure apply <proposal.yaml> <blueprint.yaml> [--in-place]
auteur structure generate <blueprint.yaml> [--symptom "text"]
auteur structure proposal inspect <proposal.yaml> --project .
auteur structure proposal select <proposal.yaml> --option <option_id> --project .
auteur structure revision plan --proposal <proposal.yaml> --project .
auteur structure revision validate <plan_id> --project .
auteur structure revision preview <plan_id> --project .
auteur structure revision apply <plan_id> --project . --confirm
auteur structure revision reassess <application_id> --project .
```

### Project Orientation

```text
auteur dashboard --project .
auteur workspace --project . --port 8765
```

`dashboard` and Guided Author Workspace V1 are derived/read-only. The workspace binds only to `127.0.0.1` and exposes no mutation POST endpoints; it presents Author Attention and the exact existing safe next command.

### Project Planning and Counterfactual Support

```text
auteur plan status
auteur plan graph
auteur plan next
auteur plan critical-path
auteur plan milestones
auteur plan refresh
auteur plan explain <id>
auteur plan history

auteur simulate create --decision <id> --candidate <id>
auteur simulate compare <scenario-a> <scenario-b>
auteur simulate inspect <id> --evidence --uncertainty
auteur simulate promote <id> --confirm
```

Planning and simulation are noncanonical decision-support surfaces. Promotion routes a scenario into review; it is not automatic narrative acceptance.

### Interactive Genre Pipelines

```text
auteur netorare init <project>
auteur mystery init <project>
auteur gentlefemdom init <project>
auteur gentlefemdom resume <project>
```

Interactive genre working state lives under `.auteur/genre_sessions/<genre>/session.json` and remains noncanonical until the documented completion/compilation/acceptance boundary is crossed.

### Outline & Drafting

```powershell
auteur init .\tmp\shattered_crown_project --from .\tmp\shattered_crown\blueprint.yaml
auteur cartographer compile .\tmp\shattered_crown\blueprint.yaml --output .\tmp\shattered_crown\cartographer_outline.yaml
auteur draft .\tmp\shattered_crown_project 1 --provider anthropic --max-iterations 3
```

If drafting exhausts its iteration cap:

```powershell
auteur accept .\tmp\shattered_crown_project 1
auteur retry .\tmp\shattered_crown_project 1 --max-iterations 2
```

Drafting is a downstream consumer of accepted/planned narrative state; it is not Auteur's primary first-value surface.

## Series and Long-Horizon Narrative Intelligence

Auteur has a bounded long-horizon architecture for preserving accepted history, rebuilding current narrative state, and projecting decision-relevant context through derived Global Map/Focus machinery. The architecture deliberately separates:

```text
accepted Direction / Realization
        ↓
accepted history + provenance
        ↓
deterministic current-state projection
        ↓
relationship/dependency index
        ↓
derived Global Map
        ↓
planning intent / question / horizon
        ↓
derived Focus / Decision Map
        ↓
advisory recommendation
        ↓
explicit author action
```

The current campaign is **not** authorizing speculative expansion. It is in `PROSPECTIVE_NATIVE_EVIDENCE_INCUBATION`: new ontology, extraction, V2 review, and scale work wait for a natural Auteur-native planning case that produces a concrete failure or opportunity.

See [docs/campaign/auteur-long-horizon-campaign-state.md](docs/campaign/auteur-long-horizon-campaign-state.md) and [docs/architecture/detailed-narrative-architecture-v1.md](docs/architecture/detailed-narrative-architecture-v1.md).

## Work That Is Not Shipped

Historical PR #167 for bounded Episode 1 Direction support is **closed / not merged / superseded**. Its ratified contract was reconstructed on contemporary architecture through PRs #291 → #292 → #293. The bounded Episode 1 Direction capability is now implemented on `main`, but issue #218 remains open for full requalification and the contract's human-validation boundary; implementation does not imply release qualification, publication, or general multi-episode support.

Broader Episode 2+/season expansion remains evidence-gated under the long-horizon campaign posture and must not follow automatically from the Episode 1 implementation.

See [STATUS.md](STATUS.md) for current reconciliation details.

## Project Artifacts

A basic drafting project still uses transparent file artifacts such as:

```text
project/
  blueprint.yaml
  bible.json
  chapters/
    01/
      outline.yaml
      draft_v1.md
      validation_v1.json
      final.md
```

Additional subsystems persist their own derived, local, candidate, or authoritative artifacts under the documented project-local paths. Scene Realization and relationship-state artifacts are part of that model even when a basic drafting project omits them. See [docs/artifacts.md](docs/artifacts.md) and [docs/project-format.md](docs/project-format.md).

## Documentation Map

- [Current repository status](STATUS.md) — living operational state, open milestone work, next recommended action.
- [Guided Author Decision Loop](docs/guides/guided-author-decision-loop.md) — beginner-facing advice → proposal → revision → reassessment → orientation walkthrough.
- [Decision-Oriented Tutor](docs/design/decision-oriented-tutor.md) — root Tutor workflow, Decision Cards, session lifecycle, staleness, and authority boundaries.
- [Product Evolution Roadmap](docs/product-evolution-roadmap.md) — forward-looking product/repository candidates and evidence gates; advisory, not implementation authority.
- [Architecture Roadmap](docs/architecture-roadmap.md) — architecture integrity and architecture-specific extension history.
- [Mission](MISSION.md) — durable scope and invariants.
- [Product requirements](docs/PRD.md) — product contract and primary user.
- [Canonical narrative architecture](docs/narrative-architecture.md) — five semantic layers × scope axis.
- [Narrative artifact map](docs/artifacts.md) — current durable/workflow-significant artifact ownership and persistence surfaces.
- [Realization State Contract](docs/realization-state-contract.md) — Scene Realization, exact knowledge continuity, temporal/state ownership, and downstream boundaries.
- [Emotional Trajectory Contract](docs/emotional-trajectory-contract.md) — reader promise vs. structural progression vs. character state vs. rendering.
- [Character and Relationship Architecture](docs/character-and-relationship-architecture.md) — character semantics, canonical relationship state, Series continuity, and derived projections.
- [Theme and Motif Contract](docs/theme-and-motif-contract.md) — thematic commitment/progression/evidence/rendering and motif ownership.
- [System ownership and product compression](docs/architecture/system-ownership-and-product-compression.md) — which systems own semantics/authority, how Beginner/UI projections compose them, and the one-primary-action progressive-disclosure rule.
- [Opinionated Narrative Engine](docs/opinionated-narrative-engine.md) — product design, first value, guided authoring, Map/Focus framing.
- [Detailed long-horizon architecture](docs/architecture/detailed-narrative-architecture-v1.md) — accepted-history/current-state/relevance architecture.
- [Long-horizon campaign state](docs/campaign/auteur-long-horizon-campaign-state.md) — evidence posture and authorization boundary.
- [Runtime/domain context](CONTEXT.md) — genre pipeline and compatibility terminology.
- [Project format](docs/project-format.md) — artifact contract.
- [Version 1.0 support scope](docs/1.0-scope.md) — bounded RC1/final-release promise.
- [Public Python contract](docs/engineering/public-api-contract.md) — stable exports and compatibility rules.
- [CLI contract](docs/engineering/cli-contract.md) — stable commands, output, and failure semantics.
- [Release qualification](docs/engineering/release-qualification.md) — development validation, stabilization, candidate, and release-evidence rules.
- [Changelog](CHANGELOG.md) and [release records](docs/releases/README.md) — release history.

ADRs, qualification reports, research records, experiments, and product-validation documents are historical evidence. Do not rewrite them merely to make current status cleaner.

## Development Validation

Auteur uses risk-tiered validation:

- **L1 Focused Validation** — default development and PR gate.
- **L2 Targeted Integration** — used only when a changed integration boundary or named risk justifies it.
- **L3 Full Regression** — reserved for explicit stabilization, recovery, and milestone checkpoints.
- **Release Qualification** — separate exact-SHA qualification for an explicitly frozen release candidate.

`main` represents the latest stable development state; it is not continuously release-qualified.

See [docs/engineering/release-qualification.md](docs/engineering/release-qualification.md) for the canonical policy.

## Tests and Local Verification

For broad local verification, run the full test suite:

```powershell
python -m pytest
```

Run the repository verification stack:

```powershell
python scripts/check.py
```

That default form runs the historical full `ruff check src tests` scope. Current
`main` carries inherited Ruff violations in that scope, so the default command
is not the green focused gate. For the focused gate that CI runs, pass the
changed Python paths explicitly:

```powershell
python scripts/check.py --skip-pytest --ruff-paths <changed-python-paths>
```

CI runs the same verification entrypoint with `python scripts/check.py --skip-pytest --ruff-paths $RUFF_PATHS` in the focused development gate. Ordinary PR/main CI uses the L1 focused gate in `.github/workflows/validation.yml`. L3 full regression and exact-SHA release qualification are separate explicit workflows and are not normal inner-loop PR costs. Real-provider smoke checks remain separate because they spend external API tokens. The inherited full-scope Ruff violations are not suppressed and are not mass-remediated here.

## Versioning

`pyproject.toml` currently reports `1.0.0`. That is development/package metadata, not proof of publication. Remote GitHub release/tag inspection on 2026-09-20 shows the latest published release remains `v0.37.1`; current `main` contains later 1.0 candidate/hardening and product-development work.

Use [STATUS.md](STATUS.md) for the present-tense repository map and [docs/releases/](docs/releases/README.md) for release-specific claims.
# Open Auteur

For normal author-facing use, install the project once and then open Auteur with:

```powershell
cd H:\\GithubRepositories\\auteur
python -m pip install -e ".[dev]"
auteur
```

`auteur open` is equivalent. Auteur starts its local application server if
needed, opens the browser, and shows **Auteur Home**. From Home you can enter a
premise directly or continue a recent story; no workspace ID is required.

**Exploratory Studio preview (Studio branch only):** To try the graph-first canvas with disposable work **before** trusted-use qualification, use the [first-look sandbox launch instructions](docs/design/2026-10-09-living-story-studio.md#first-look-sandbox-launch). This is hands-on UX discovery, not a release claim or change to the normal default.

On Windows you can also double-click `Auteur.cmd`. To create a Desktop
shortcut:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install-auteur-shortcut.ps1
```

The author-facing path is now:

```text
Open Auteur
  -> New Story / Your Stories
  -> premise
  -> Story Architecture Overview
  -> Story Direction
  -> Story Identity
  -> Structure
  -> chapters
```

Advanced/developer commands remain available:

```powershell
npm start
npm run dev
npm run workspace:new -- --id test-story
```

`npm start` serves the development surface at `http://127.0.0.1:8791/`.
The legacy `workspace:new` helper is intended for development/qualification;
use a **new workspace ID** when you need fresh persisted test state.

Those commands expose implementation concepts intentionally; they are not the
primary product entry.

See
[docs/design/2026-09-24-auteur-application-entry.md](docs/design/2026-09-24-auteur-application-entry.md)
for the launch/Home contract.
