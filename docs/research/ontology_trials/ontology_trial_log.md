# Auteur Bounded Trial Log

Persistent session-scoped log for bounded tests on `ThorStarlord/auteur` (`main` at `a69be59`). Repo docs (`STATUS.md`) are updated only when a test changes a product decision or code contract.

## Summary Table

| # | Test | Status | Core Finding |
| --- | --- | --- | --- |
| **1** | Deterministic Discovery fallback (bell-founder causal inversion) | Done | Empty-signal fallback produced identical boilerplate (`The inward cost` / `The outward reckoning`). Fixed disclosure in `1d7cccc`. |
| **2** | Horizon 2 matched 3-Ch. coding-agent trial (`n=2` pairs) | Done | **2/2 repeatable win** for Auteur Discovery contract on upfront causal forks + line-level staleness tracking; prose vividness at parity (Hypothesis F variance). |
| **3** | `NestedSeries` 3-Book × 3-Chapter blueprint (`narrative_modes_ontology.yaml` v0.2) | Done | **Strong fit overall.** `KnowledgeDelta` + scoped `Promise`/`IrreversibleChange` + `StatusQuo` sharpened the plan. Shipped v0.3 (`bea7ea5`): widened `EscalationTier`, added `ScopeHandoff`. |
| **4** | `nested_series` 10-Book spine + Book 1 (10 Ch.) stress test (`story_structures.yaml` v0.1) | Done | **Held up remarkably well.** All 10 Tiers shifted arena/constraints; `ScopeHandoff` gave crisp baton passes. Shipped `mode_transition_point` in `story_structures.yaml` v0.2 (`ffe8973`). |
| **5** | `wish_fulfillment_progression` 6-Book spine + Book 1 (10 Ch.) (*The Scrapwright's Ledger*) | Done | **Strong fit.** Every `EscalationTier` shifted arena/constraints; core identity stayed stable; B1 Ch. 9 paid off cleanly & Ch. 10 spawned B2. Shipped 2 tiny alignment fixes (`a215be6`). |
| **6** | `transformational_drama` 3-Book spine + Book 1 (10 Ch.) (*The Redline Protocol*) | Done | **Strong fit.** `IrreversibleChange` persisted across B1→B2→B3 with zero filler; `reset_policy: none` held. Added `Payoff` and `Fact` to `optional_concepts` (`02ed8f5`). |
| **7** | `episodic_reset` 4-Episode spine + Ep 1 (8 Ch.) (*The Borrowed Hour*) | Done | **Clean 4/4 coverage.** `reset_policy: full` held with zero macro-arc creep; 4 distinct disruption mechanics avoided formula fatigue. Optional future idea: `variation_tag` / `disruption_mechanic`. |
| **8** | `ntr_variants_ontology.yaml` v0.1 — 4-way variant separation (Sora / Mina / Kenji) | Done | **Clean 4/4 separation.** All four variants stayed structurally distinct under `PerspectiveAgencyAxis`. No urgent edits needed; optional future cues (`pov_holder`, `deception_required: false`, `formal_bond_exists: false`). |
| **9** | *The Glass Conservatory* — 10-Ch. outline + Act 1 Scene 1 (`epistemic_mode` shifts) | Done | **Smooth fit.** `fair_play` (Ch. 1–2) → `dramatic_irony` (Ch. 3–8) → `inverted` (Ch. 9–10) worked cleanly with 2/7/3 pacing and Act 2 Midpoint wave shift. Zero repo changes (`main` at `d129f77`). |
| **10** | `EscalationCycle` + `PacingProfile` chain test (v0.4, 3 cycles: `slow → medium → fast`) | Done | **Strong fit.** Each `Shifted Normalization` ratcheted the baseline upward with zero reset; `PacingProfile` compressed the external container (*weeks → weekend → 3h clock*) while preserving raw internal friction. |
| **12** | *Aurelia Prime* — `micro_pace: very_slow` + `macro_pace: very_slow` (prose-free, v0.5) | Done | **Clean pass.** 5-Book staircase + 10-Ch. Book 2 moving `trust: 100 → 75` only; zero premature finale burn. Saved full 50-ch. outline in `examples/aurelia_prime_outline.md`. |
| **13** | Full-stack composition stress test (5 ontologies on *Aurelia Prime* B3 Ch. 3) | Done | **Clean composition, heavy full-checklist.** Keep all 5 ontology files as-is; distilled into `scene_card_template.yaml` (`b8bc63e`). |
| **14** | Full-stack VN prose execution test (*Aurelia Prime* B1 Ch. 1–2) | Done | **Zero 3rd-person drift.** Caught 3 general Layer 4 rules to watch: (1) avoid echoing `[BG]`/`[CG]` visuals in text, (2) split long lines across clicks for `very_slow` VN boxes, (3) avoid on-the-nose foreshadowing in pure `BaselineBondingBeat` scenes. |
| **15** | A/B re-draft verification of B1 Ch. 1–2 (`writing_style_ontology.yaml` v1.1) | Done | **3/3 v1.1 rules PASSED.** Zero 3rd-person drift, clean `[PAUSE]` click pacing, zero verbatim cue echo, pure warm baseline with zero premature loss foreshadowing. |
| **16** | High-tension VN stress test (`book3_ch03_scene01`, `first_boundary_crossing`) | Done | **`SplitRegister` + `SensoryMaskingContext` held cleanly** (non-explicit, 1st-person present). Found 3 new general Layer 4 gaps: extend `[PAUSE]` splitting to `micro_pace: slow`, distinguish diegetic log/proxy framing from exterior dialogue in `SplitRegister`, and add `agency_exit_window_visibility`. |

---

## Test #3 — `NestedSeries` 3-Book × 3-Chapter Blueprint (*The Saltwater Ledger*)

- **Objective:** Evaluate `data/ontology/narrative_modes_ontology.yaml` v0.2 on a real multi-Book planning task (episodic harbor mystery inside a larger maritime-insurance conspiracy).
- **Status:** **Done** (read-only fresh subagent run; no repo files modified).
- **What made the 3-Book plan noticeably sharper:**
  - `KnowledgeDelta` (reader vs. detective) created deliberate dramatic irony right away (e.g., B1 wax seal and B2 clerk-transfer signature seen by reader before detective).
  - Scoped `Promise` and `IrreversibleChange` (`Book` vs. `Series`) cleanly separated local payoffs from the macro-conspiracy.
  - `StatusQuo` + `EpisodicReset` anchored the repeatable baseline so B3's break (`IC4 → IC5`, no reset) felt earned.
- **What felt clunky / missing:**
  - **`EscalationTier` is too narrowly typed:** it was genuinely useful for Tier 1 (Local) → Tier 2 (Institutional) → Tier 3 (Systemic), even though its YAML relationship only targets `RenewableProgression`.
  - **Missing `ScopeHandoff` / `ClueBridge` concept:** no dedicated concept models *how* a local Book resolution leaves behind one un-resettable residue feeding the Series engine (currently overloaded onto `Promise` or `IrreversibleChange`).
  - `EngineMode` acted only as an abstract parent label once concrete modes were chosen; `RenewableProgression` was unused (expected for a transformational outer arc).
- **Action taken:** Shipped `narrative_modes_ontology.yaml` **v0.3** (12 concepts): widened `EscalationTier` to `EngineMode` and added `ScopeHandoff`, with `tests/test_narrative_modes_ontology.py` passing (`1 passed`) and Ruff clean.

---

## Test #4 — `nested_series` 10-Book Spine + Book 1 (10 Ch.) (*The Saltline Ledger*)

- **Objective:** Stress-test `data/ontology/story_structures.yaml` (`nested_series`) + `narrative_modes_ontology.yaml` v0.3 at 10-Book scale without committing to 100 chapters upfront.
- **Status:** **Done** (read-only fresh subagent run; no repo files modified).
- **What held up:**
  - `EscalationTier` forced 10 genuinely distinct arenas/constraints (pier → dry dock → 48h quarantine → admiralty court → inland locks → off-chart islands → radio warfare → municipal vote → direct sabotage → tribunal).
  - `ScopeHandoff` gave every Book ending a crisp, un-resettable baton pass (e.g., Book 1 Ch. 10 hiding the wet ink-blotter inside Pier 4's desk drawer).
- **Honest stress points found:**
  - **Books 5–8 drift:** Books 5 & 7 share "infrastructure/instrument sabotage" flavor; more importantly, **Book 8** destroys the Pier 4 `StatusQuo`, effectively switching Books 8–10 into a continuous `TransformationalArc`.
  - **Book 1 Ch. 5–6 dip:** classic middle-act procedural dip (stakeout → empty warehouse), saved only by planting the Series `ScopeHandoff` and Bell's pushback in Ch. 7.
- **Action taken:** Shipped `story_structures.yaml` **v0.2** adding optional `mode_transition_point` guidance to `nested_series`, verified by `tests/test_story_structures.py` (`1 passed`).
- **5-Point Failure-Mode Scorecard:**
  1. **Inner Book independence — PASS:** Book 1 resolves *Kestrel*'s moved-buoy fraud completely by Ch. 9.
  2. **Repetition in Books 5–8 — WATCH:** Arenas shift cleanly, though Books 5 & 7 both use infrastructure/instrument sabotage.
  3. **Earned `ScopeHandoff`s — PASS (1 dangling thread):** Most batons chain cleanly (B1 stamp, B3 wax, B4 charter, B7 cipher, B8 desk loss), **except B2's brass survey key** is never explicitly paid off in the 10-Book spine.
  4. **Mid-Book sag (Ch. 5–7) — WATCH:** B1 Ch. 5–6 leans procedural (stakeout → empty warehouse), rescued by Ch. 7's boss pushback.
  5. **Mode drift vs. `mode_transition_point` — PASS:** Book 8 cleanly retires the Pier 4 `StatusQuo`; Books 8–10 operate as a continuous `TransformationalArc`.

---

## Test #5 — `wish_fulfillment_progression` 6-Book Spine + Book 1 (10 Ch.) (*The Scrapwright's Ledger*)

- **Objective:** Verify a different template (`wish_fulfillment_progression`) against `narrative_modes_ontology.yaml` v0.3.
- **Status:** **Done** (read-only fresh subagent run).
- **What held up:**
  - All 6 `EscalationTier`s changed arena/constraints cleanly: *local workshop → public infrastructure → hostile altitude/prestige → foreign materials/diplomacy → live-patch legacy system → open-standard governance*.
  - Core protagonist identity stayed cheerful, pragmatic, and stable (no forced monotonic angst).
  - Book 1 paid off its wish-fulfillment loop cleanly in Ch. 9 (wins trial, saves forge, beats rival Veyne) and spawned Book 2 in Ch. 10 (Lower Ward tide-gate plea).
- **2 tiny gaps found & fixed:**
  1. Added `ScopeHandoff` to `optional_concepts` of `wish_fulfillment_progression` in `story_structures.yaml`.
  2. Updated `StatusQuo` definition in `narrative_modes_ontology.yaml` to mention `RenewableProgression` alongside `EpisodicReset` and `NestedSeries`.

---

## Test #6 — `transformational_drama` 3-Book Spine + Book 1 (10 Ch.) (*The Redline Protocol*)

- **Objective:** Verify `transformational_drama` (`reset_policy: none`) on a non-maritime clinical-ethics premise.
- **Status:** **Done** (read-only fresh subagent run).
- **What held up:**
  - Every `IrreversibleChange` persisted across Books 1 → 2 → 3 without silently resetting (severed mentorship → live override & marital separation → public testimony & license revocation).
  - Tight 3-Book arc stayed taut with zero filler; escalated moral cost of agency rather than repeating committee arguments.
- **2 tiny gaps found & fixed:**
  1. Added `Payoff` to `optional_concepts` of `transformational_drama` (matching `wish_fulfillment_progression` and `episodic_reset`).
  2. Added `Fact` to `optional_concepts` for revelation-driven dramas.

---

## Test #7 — `episodic_reset` 4-Episode Spine + Ep 1 (8 Ch.) (*The Borrowed Hour*)

- **Objective:** Complete 4/4 template coverage by testing `episodic_reset` (`reset_policy: full`).
- **Status:** **Done** (read-only fresh subagent run; no repo files modified).
- **What held up:**
  - `reset_policy: full` held cleanly with zero `ScopeHandoff` or macro-arc creep.
  - All 4 episodes used distinct disruption mechanics: *human sabotage → acoustic physics → calendar interpretation → superstition/wildlife jam*.
  - Episode 1 closed every local `Promise` and restored Clara & Pip's baseline cleanly in Ch. 8.
- **Optional future note:** Adding a lightweight `variation_tag` / `disruption_mechanic` field would let deterministic checks catch consecutive repeated disruption types.

---

## Test #8 — `ntr_variants_ontology.yaml` v0.1 4-Way Separation (*Sora / Mina / Kenji*)

- **Objective:** Confirm one shared, non-explicit triangle setup separates cleanly into `Netorare`, `Netori`, `Netorase`, and `BSS`.
- **Status:** **Done** (read-only fresh subagent run; no repo files modified).
- **What held up:**
  - `Netorare`: Sora's POV, broken `ConsentBoundary` / deception, claimed bond lost.
  - `Netori`: Kenji's POV, active `Goal`-driven pursuit reshaping an existing bond.
  - `Netorase`: shared negotiated `NetoraseArrangement` + `ConsentBoundary`, deception removed.
  - `BSS`: Sora's POV, `BSSPriorClaim` + `KnowledgeDelta` + unspoken `Promise`, no formal betrayal.
- **Watch note:** `Netorare` and `Netori` share the same external event topology, so declaring POV ownership (`PerspectiveAgencyAxis`) is what keeps them distinct. No urgent schema edits needed.

---

## Test #9 — *The Glass Conservatory* (10-Ch. Outline + Act 1 Scene 1)

- **Objective:** Exercise `epistemic_mode` lens shifts (`fair_play → dramatic_irony → inverted`) alongside `2 / 7 / 3` pacing, *Hiddenness* motifs, and *Glossy Pulp* tone.
- **Status:** **Done** (in-session artifact; no repo files modified; `main` clean at `d129f77`).
- **What held up:**
  - `fair_play` (Ch. 1–2) → `dramatic_irony` (Ch. 3–8) → `inverted` (Ch. 9–10) cleanly shifted how the exact same motifs (*frosted glass, locked doors, watchman logs, masks*) functioned dramatically.
  - Act 2 Midpoint (Ch. 5) created two crisp waves (*The Chase* → *The Double Life*).

---

## Test #10 — `EscalationCycle` + `PacingProfile` Chain Test (v0.4)

- **Objective:** Verify 3 chained `EscalationCycle`s with shifting `PacingProfile` (`slow → medium → fast`) in a `Psychological + Mystery + Netorare` story.
- **Status:** **Done** (read-only fresh subagent run; no repo files modified).
- **What held up:**
  - Zero baseline reset: Cycle 1 (broken physical privacy: key) → Cycle 2 (broken epistemic innocence: shared complicity) → Cycle 3 (permanent cold truce / moral captivity).
  - `PacingProfile` compressed the external container (*weeks → weekend → 3-hour auction clock*) while keeping raw internal friction dense.
  - Zero redundancy between `PacingProfile` and `EscalationCycle`.
- **Action taken:** Shipped `narrative_modes_ontology.yaml` **v0.5** (`def0b51`): separated `micro_pace` / `macro_pace` in `PacingProfile` and added optional `KnowledgeDelta` edge on `EscalationCycle`.

---

## Test #12 — *Aurelia Prime* (`micro_pace: very_slow` + `macro_pace: very_slow`, Prose-Free)

- **Objective:** Re-run *Aurelia Prime* with separated `micro_pace` and `macro_pace` (`v0.5`, `def0b51`) so Book 2 moves `trust: 100 → 75` across 10 distinct intermediate states instead of burning the whole finale.
- **Status:** **Done** (in-session artifact; no repo files modified; `main` clean at `def0b51`).
- **Result:** Clean pass—completed all **5 Books × 10 Chapters (50 chapters)** prose-free: B1 *The Golden Hour* (`100→100`), B2 *Three Tenths of a Second* (`100→75`), B3 *The Unlogged Hour* (`75→45`), B4 *Floor Sixty-Six* (`45→15`), B5 *No More Ghosts* (`15→10`, `exclusivity: 0`, `mask: 0`). Every Book owns a distinct dramatic phase with zero premature finale burn.

---

## Test #13 — Full-Stack Composition Stress Test (5 Ontologies, *Aurelia Prime* B3 Ch. 3)

- **Objective:** Run all 5 new ontology packs together on one non-explicit, prose-free scene (*First Activation / First Unlogged Tuesday*, Japanese VN 1st-person Claire POV) to catch overlaps or bloat.
- **Status:** **Done** (read-only fresh subagent run; no repo files modified; `main` clean at `0c3fc95`).
- **Complementary wins:**
  - `PacingProfile` × `TimingCue` × `SentenceRhythm` aligned cleanly (concept → staging → syntax).
  - `DoubleLifeSplit` × `SplitRegister` × `BackgroundAsset` / `MusicCue` reinforced one unified tension across story, prose, and presentation.
  - `KnowledgeDelta` acted as a clean shared hub connecting `DeceptionLayer`, `SubtextDensity`, and `ProximityRiskLevel`.
- **Minor overlaps flagged:**
  - `SensoryMaskingContext` is a scene-level specialization of `HiddennessBarrier` — fill one per scene, not both.
  - `BeforeAfterStateDelta` is the per-variable diff feeding `StateOverlay` (single owner of the Status Page).
- **Verdict:** Keep all 5 ontology files as-is; distilled into `data/ontology/scene_card_template.yaml` (`b8bc63e`).

---

## Test #14 — Full-Stack VN Prose Execution Test (*Aurelia Prime* B1 Ch. 1–2)

- **Objective:** Run *Aurelia Prime* B1 Ch. 1–2 through the full general stack (`aurelia_prime_outline.md` + `scene_card_template.yaml` + `medium_ontology.yaml` + `writing_style_ontology.yaml`) in pure Japanese VN format (`first_person_internal`, zero 3rd-person narration, `micro_pace: very_slow`, non-explicit).
- **Status:** **Done** (read-only fresh subagent run; no repo files modified; `main` clean at `b8bc63e`).
- **What held up:**
  - **Zero 3rd-person drift** across both chapters; crisp sensory mix (auditory, tactile, olfactory).
  - Scene Cards mapped directly to the live VN scripts without overhead.
- **3 general Layer 4 failures caught (story-agnostic):**
  1. **Cue-vs-text duplication:** avoid echoing `[BG]`/`[CG]` visuals verbatim inside monologue (e.g., `"wet floor"` right after `[BG: SENTINEL_HANGAR_FLOOR_RAIN]`).
  2. **Message-box length:** split longer internal thoughts across two clicks with `[PAUSE]` to honor `micro_pace: very_slow` VN rhythm.
  3. **Premature foreshadowing in `BaselineBondingBeat`:** keep warmth lived-in rather than bracing against future loss too early.

---

## Test #15 — A/B Re-Draft Verification (*Aurelia Prime* B1 Ch. 1–2, `writing_style_ontology.yaml` v1.1)

- **Objective:** Verify that the 3 new general Layer 4 rules encoded in `writing_style_ontology.yaml` v1.1 (`f85db9c`) resolve Test #14's exact failures on fresh re-drafts of B1 Ch. 1 (*The Harbor Bridge*, Evan POV) and Ch. 2 (*Mercer Street*, Claire POV).
- **Status:** **Done** (read-only fresh subagent run; no repo files modified; `main` clean at `f85db9c`).
- **Rule-by-rule result:**
  1. `vn_message_box_splits_long_thoughts` — **PASS** (every multi-beat internal thought split across clicks with `[PAUSE]`).
  2. `no_cue_text_duplication` — **PASS** (zero verbatim echo right after `[BG]`, `[CG]`, or `[SFX]`; minor watch note on generic state nouns like `steam` in `[CG]` cues).
  3. `no_premature_loss_foreshadowing_in_baseline` — **PASS** (both scenes stay warm, comic, and lived-in with zero bracing against future tragedy).
- **POV & Contract Check:** Strict `first_person_internal`, zero 3rd-person narration, `micro_pace: very_slow`, strictly non-explicit.

---

## Test #16 — High-Tension VN Stress Test (`book3_ch03_scene01`, `first_boundary_crossing`)

- **Objective:** Stress-test `writing_style_ontology.yaml` v1.1 and `scene_card_template.yaml` on a high-tension mid-story scene (`SplitRegister` + `SensoryMaskingContext`, Claire POV, present tense, `micro_pace: slow`, strictly non-explicit).
- **Status:** **Done** (read-only fresh subagent run; no repo files modified; `main` clean at `f85db9c`).
- **What held up:**
  - `SplitRegister`: spoken clinical/procedural lines stayed crisp while interior fragments carried somatic countdown dread.
  - `SensoryMaskingContext`: sound-dampened service shaft, atrium glass/humidity, and `RELAY_04` proxy all carried active dramatic load.
  - `no_cue_text_duplication` and POV/tense consistency held throughout; the `abort before floor 66` off-ramp was dramatized as an explicit un-taken choice.
- **3 new general Layer 4 rule gaps discovered:**
  1. Extend `vn_message_box_splits_long_thoughts` from `very_slow` only to `micro_pace in [very_slow, slow]`.
  2. Clarify diegetic log/proxy framing (timestamps, IDs) vs. exterior spoken dialogue inside `SplitRegister`.
  3. Add `agency_exit_window_visibility` to verify an authorized exit off-ramp is dramatized inside the prose before a crossing beat.

