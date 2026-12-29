# The Velvet Ledger (Book 1) — Narrative Architecture (Layer 2)

> **Status:** `WORKING / NOT ACCEPTED` — vertical-slice project scaffold exercising Auteur's Architecture → Realization → Expression pipeline.

## Global Constraints
- **Title (working):** *The Velvet Ledger* — Book 1
- **Scope:** Standalone Book 1 vertical slice (expandable to multi-book series)
- **Medium:** Visual novel / prose hybrid (`visual_novel` cues + rich tactile prose)
- **Genre Hierarchy:**
  - Primary: Wish-fulfillment **netori** (MC seduces and converts guarded targets into his faction)
  - Secondary POV Route: **gentle femdom** (converted heroine recruits and converts a guarded male rival)
  - Setting: Epic-scope fantasy with **cozy** hearth/sanctuary anchors
- **Expression Contract (`writing_style_ontology.yaml` v1.2):**
  - Style: **tactile maximalism** + **glossy high-contrast provocation** — delivered with **simple, clear vocabulary** (no ornate/rare words)
  - `SplitRegister`: polished exterior court/salon composure vs. raw interior want & calculation
  - `micro_pace`: **fast baseline** (`medium_fast` / `fast`), slowing briefly only on key tension beats
  - `macro_pace`: **very_slow** (relationship levels are a marathon of many small steps, never a single-scene jump)
  - **Scene structure:** every scene follows **Conflict → Pressure Cooker → External Payoff + Internal Payoff** (mini character arc inside each scene, not passive low-tension valleys)
  - Content boundary: strictly non-explicit (sensual tension, emotional leverage, power dynamics)

## Magic / Progression System: *The Velvet Ledger*
- **Active System Tropes (`system_tropes_ontology.yaml` v1.0):** `StatusPageReward`, `CostScalingUnlock`, `ScopedOverridePayoff`
- **Resource:** **Essence** — earned by increasing emotional connection with other characters.
- **Interface:** **Full Status Page (VN / RPG Maker style)** (`StatusPageReward`) — core genre reward displaying target name, faction allegiance, guard, active Traits, Essence cost curve, and Connection Level.
- **Universal Typed Traits:** **Everything** on the Status Page is a **Trait**, grouped by type:
  - `Affection / Bond` (e.g., Affection toward Julian, Loyalty to a faction)
  - `Knowledge / Memory` (secrets, records, skills, personal memories)
  - `Physical / Genetic / Ability` (body traits, senses, combat or magic talent)
  - `Mindset / Guard` (duty, skepticism, pride, emotional habits)
- **Two Ways to Edit (Time vs. Essence):**
  1. **Trait Slot (free, time-gated):** Each Connection Level grants a Trait Slot that assimilates or edits a Trait **for free by waiting time**.
  2. **Essence (paid, instant):** Spending Essence edits any Trait **immediately** without waiting.
- **Affection vs. Guard:**
  - **Affection** sets how fast Connection Level grows (higher starting affection = easier to build Connection).
  - **Guard** is simply how weak/unestablished the character's connection with the MC is.
- **Anti-OP Balance & Payoff:**
  1. **Proximity gate:** MC must be physically close to inspect, slot, or spend Essence on a target.
  2. **Cost-scaling curve (`CostScalingUnlock`):** Connection Level heavily *discounts* Essence cost. Early edits on high-guard targets are prohibitively expensive, **preserving one earned "brute-force" enemies-to-lovers payoff (`ScopedOverridePayoff`)** — reserved for **one impossibly high-guard enemy target** introduced as the later-arc apex prize so it never becomes a lazy plot device for the whole cast.

## Book 1 Narrative Engine
- **Main Thread (MC — Julian):**
  - *Want:* Convert **Lady Seraphine Vance** (high-guard Quartermaster of the Sunburst Pact) to his fledgling House of Amber.
  - *Resistance:* Seraphine's pride, institutional duty, and sharp suspicion of charm.
  - *Rising Action:* 4-tier escalation — Surface Comfort → First Proximity Nudge → Dropped Armor → Voluntary Allegiance Flip.
- **Subordinate Thread (Gentle Femdom POV — Seraphine):**
  - *Want:* Protect, comfort, and win over overlooked **lower-status men** (starting with junior clerk **Rowan Halvors**) using calm warmth, high-competence leadership, and noble acts done *for* them.
  - **Inverted Escalation Mirror:**
    - **Julian (`netori`):** escalates **upward** in status & guard (higher and higher status women).
    - **Seraphine (`gentle femdom`):** escalates **downward** in status (more exhausted, overlooked, lower-status men — maximizing the status-contrast wish-fulfillment where a powerful, capable woman steps down to care for and shield him).
