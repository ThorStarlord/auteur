# *Aurelia Prime* — 5-Book × 10-Chapter Outline (`Test #12`, Prose-Free Layers 2 & 3)

**Status:** Durable worked example / reference outline (`WORKING / NOT CANON`, prose-free).  
**Purpose:** Preserves the complete **50-chapter** *Aurelia Prime* Layer 2 (Structure) + Layer 3 (Realization & Status Page deltas) test exercising `narrative_modes_ontology.yaml` v0.5 (`micro_pace` vs. `macro_pace`), `story_packs.yaml` (`netorare_mystery`), `author_brief_template.yaml` (*Glossy Pulp* split register), and `ntr_variants_ontology.yaml` v0.1.

## Series Contract

| Field | Value |
| --- | --- |
| **Story Pack** | `netorare_mystery` (`netorare` + `mystery` + `psychological`) |
| **Author Brief ref** | *Glossy Pulp* (`split register`: golden-age skyscraper glamour outside / raw interior psychology; reserved for Layer 4 prose) |
| **`PacingProfile`** | `micro_pace: very_slow` · `macro_pace: very_slow` (tightening only at B5 Ch. 8–10 to `slow` / `medium`) |
| **Baseline `POV`** | **Dual First-Person (`Claire` + `Evan`)** — Japanese VN convention; no sudden Rival-POV jump |
| **`epistemic_mode`** | `fair_play` (B2 Ch. 1) → `dramatic_irony` (B2 Ch. 2 – B4 Ch. 8) → `symmetric` (B4 Ch. 9 – B5 Ch. 10) |
| **AI-Double Mechanic** | Hard-light gala hologram (`RELAY_04`) with a deliberate **0.3-second vocal latency** on unseeded private memories (`Mercer Street`) |
| **Status Page Tracker** | Non-diegetic reader projection (`public_mask`, `ai_sync_fidelity`, `interior_strain`, `self_deception`, `suspicion`, `trust`, `exclusivity_integrity`, `boundary_drift`) |

### Medium Contract *(grounded in `medium_ontology.yaml` v1.0)*

| Concept | Value |
| --- | --- |
| **Medium** | `visual_novel` (Japanese visual novel format) |
| **`DeliveryUnit`** | `Volume` (Book) → `Chapter` (10 per Book) → `Scene` / `Message Box` |
| **`NarrationConvention`** | `first_person_internal` (direct dialogue + first-person internal monologue; minimal/no 3rd-person narration) |
| **`PresentationCue`s** | `BackgroundAsset` (`[BG]`), `SpriteExpression` (`[SPRITE]`), `EventCG` (`[CG]` reserved for peaks/Fun & Games), `SoundEffectCue` (`[SFX]`), `MusicCue` (`[BGM]`), `TimingCue` (deliberate pauses & silence) |
| **`InteractivityMode`** | `linear` (kinetic VN baseline; optional future `branching_route` choices at `EscalationCycle` turns) |
| **`StateOverlay`** | Non-diegetic Status Page tracker updated after each completed `EscalationCycle` |
| **`MediumFailureMode` to watch** | Wall-of-text dialogue boxes; `[BG]`/`[CG]` cues repeating dialogue verbatim |

### Writing Style Contract *(grounded in `writing_style_ontology.yaml` v1.0)*

| Concept | Value |
| --- | --- |
| **`GrammaticalPOV`** | `first_person` (switching cleanly between `Claire` and `Evan` only at chapter boundaries) |
| **`NarrativeTense`** | `present` for immediate VN internal reactions / `past` for brief recollections |
| **`PsychicDistance`** | Level `4–5` (immediate, raw interior voice) |
| **`InteriorityDepth`** | `deep` (matches `psychological` contract and `very_slow` pacing) |
| **`InternalMonologueMode`** | `italic_direct_thought` / `dialectical_self_argument` (avoid detached summary) |
| **`SplitRegister`** | Exterior = `glossy` / `ornate` (silk, marble, candlelight, composed etiquette) · Interior = raw, jagged, circular dread |
| **`SensoryDensity` / `SensoryModalityWeight`** | `rich` — prioritizing *visual* (frosted glass, amber light), *auditory* (rain, radio static, latch click), *tactile* (silk, damp wool, cold slate), and *olfactory* (cedar, bergamot) |
| **`DialogueStyle` / `SubtextDensity`** | `heightened_theatrical` in public gala scenes; `high_subtext` under asymmetric `KnowledgeDelta` |
| **`StyleAntiPattern`** | Uniform glossy interiority; explaining subtext on the nose; 3rd-person narrator drift inside VN scenes |

## 5-Book Outer Staircase (`macro_pace: very_slow`)

| Book | Title | Single Dramatic Phase | `Fun & Games` / Promise of the Premise *(Ch. 3–6)* | `trust` | `exclusivity` | `boundary_drift` | `mask` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **1** | *The Golden Hour* | Earned love, heroism, building `RELAY_04` for rest; harmless intro to Viktor | Warm, genuine marital intimacy (`Claire + Evan`) + golden-age heroism so the reader feels what is worth losing. | `100 → 100` | `100 → 100` | `0 → 0` | `92` |
| **2** | *Three Tenths of a Second* | First hairline cracks only (`0.3s` lag, mute, unused card, calendar block) | Charged friction & near-misses (`Claire + Viktor`) contrasted against slightly stiffer, guilt-tinged closeness with Evan. | `100 → 75` | `100 → 85` | `0 → 22` | `98` |
| **3** | *The Unlogged Hour* | First Tuesday bypass, raw log found, spare key left | Major private-life boundary crossed during the unlogged Tuesday hours + sharp double-life contrast back home. | `75 → 45` | `85 → 68` | `22 → 48` | `98` |
| **4** | *Floor Sixty-Six* | `+30m` extension, frosted glass, Viktor heard, white printout | Peak risk & proximity tension—private intimacy under active danger while Evan monitors telemetry and climbs the lift. | `45 → 15` | `68 → 35` | `48 → 65` | `98 → 42` |
| **5** | *No More Ghosts* | Hologram killed, card shredded, keys left, armor retired | Stripped-bare emotional reckoning—zero hologram, zero mask, honest resolution of who Claire chooses. | `15 → 10` | `35 → 0` | `65 → 48` *(frozen)* | `42 → 0` |

**Per-Book Beat Rule (`Fun & Games` = "songs in a musical"):** Keep **Ch. 1–2** for setup/destabilization, **Ch. 3–6** for 1–2 signature genre beats that fulfill that Book's `Promise of the Premise` independently, and **Ch. 7–10** for rising cost, `IrreversibleChange`, and `ScopeHandoff`. *(All descriptions remain structural and non-explicit.)*

---

## Book 1 — *The Golden Hour* (`trust: 100 → 100`, Zero Betrayal Yet)

| Ch | Title | POV | Beat / `setup_contract` Job | Concrete Plot Beats (No Prose) |
| --- | --- | --- | --- | --- |
| **1** | *The Harbor Bridge* | Evan | `relationship_establishment` | Storm rescue over the harbor. Claire saves a trapped commuter cable-car as *Aurelia Prime* while Evan guides her through zero-visibility telemetry. Afterward, she collapses laughing onto the hangar floor; he brings dry towels and warm tea. |
| **2** | *Mercer Street* | Claire | `emotional_runway` *(lived, not told)* | Quiet evening in their modest old Mercer Street flat before moving full-time into Sentinel Tower. Caught in a downpour without an umbrella, they ruin her favorite silk coat and laugh under a broken awning. |
| **3** | *The Weight of Brass* | Claire | *Virtue by Excess* seed | Three back-to-back civic hearings, a press photo shoot, and an emergency patrol. Claire refuses to let anyone see her tremble. That night, she hides a nosebleed from Evan so he won't worry. |
| **4** | *The Gala Proposal* | Evan | *AI Double* origin (noble intent) | Seeing Claire exhausted, Evan pitches a hard-light gala hologram (`RELAY_04`) solely for dull press dinners so she can rest upstairs. She agrees *only* if he controls the safety rails. |
| **5** | *First Calibration* | Evan | Warm partnership + fair-play seed | They record Claire's posture, laugh, and phrasing together in the sunlit penthouse atrium. Evan playfully omits private memories (like Mercer Street) so the machine *"never sounds like my real wife."* |
| **6** | *The Empty Chair* | Claire | First subtle crack (no Rival yet) | First test run of `RELAY_04` at a tedious donor dinner. Claire watches from the quiet orchid atrium on floor 66 and feels an unexpected, scary wave of relief—nobody is asking her to shine for one hour. |
| **7** | *The Quiet Promise* | Evan | Peak baseline trust | Anniversary dinner on the balcony. Claire asks Evan to promise he'll tell her if she ever starts disappearing behind *Aurelia Prime*. He promises honestly. Trust hits **100%**. |
| **8** | *The Endowment Crisis* | Claire | *Scale* pressure tightens | A rival transit faction threatens to pull funding for the Sentinel civic wing unless Claire signs an impossible round of donor commitments. Evan is pulled into a 72-hour league telemetry upgrade. |
| **9** | *The Man in the Colonnade* | Claire | Harmless Rival introduction | At a rainy charity reception, Claire meets **Viktor**—an urbane, unhurried financier who saves the civic wing's bridge grant in ten minutes without demanding a photo or a speech. Polite, zero flirtation, zero secrecy. |
| **10** | *One Clear Night* | Evan | Book 1 close / `ScopeHandoff` | Rain clears over Sentinel Tower. Evan finishes the telemetry upgrade, brings Claire bergamot tea in the atrium, and mentions he heard Viktor stepped in on the endowment—mildly grateful. Zero betrayal yet. |

---

## Book 2 — *Three Tenths of a Second* (`trust: 100 → 75`)

| Ch | Title | POV | `epistemic_mode` | Concrete Plot Beats (No Prose) | `trust` | `strain` |
| --- | --- | --- | --- | --- | --- | --- |
| **1** | *The Gala Lag* | Evan | `fair_play` | Gala night. Hologram hits **0.3s latency** on Mercer Street memory (omitted in B1 Ch. 5). Evan assumes firmware cache. | `100 → 98` | `14 → 16` |
| **2** | *The Mute Toggle* | Claire | `dramatic_irony` | Claire watches her hologram on floor 66 monitor while Viktor waits nearby. Reaches for kill switch, hits **mute** instead. | `98 → 95` | `16 → 26` |
| **3** | *Clean Diagnostics* | Evan | `dramatic_irony` | Next morning, Evan checks `RELAY_04` cache logs—looks clean. He blames himself for being paranoid and deletes the warning flag. | `95 → 96` | `26 → 24` |
| **4** | *Morning Tea* | Evan | `dramatic_irony` | Breakfast test: Evan casually mentions the *"harbor roof toast"* (never happened). Claire answers smoothly. Doubt returns quietly. | `96 → 90` | `24 → 31` |
| **5** | *The Polite Offer* | Claire | `dramatic_irony` | Rainy civic luncheon. Viktor quietly offers the matte-black legacy card (`OVERRIDE_BLACK_01`) *"for emergencies only."* Claire refuses—then pauses when he leaves it beside her glass. | `90 → 88` | `31 → 37` |
| **6** | *The Unused Card* | Claire | `dramatic_irony` | **False normalcy.** Quiet weekend with Evan at home. He fixes her cuff, laughs genuinely, trusts her fully. The unused card sits hidden inside her coat pocket all weekend. | `88 → 86` | `37 → 45` |
| **7** | *One Slip* | Evan | `dramatic_irony` | Evan notices Claire's coat pocket hangs heavier when he hangs it in the foyer—feels guilty for even noticing and hangs it without checking. | `86 → 82` | `45 → 44` |
| **8** | *The Mirror* | Claire | `dramatic_irony` | **Book 2 Midpoint/Climax:** Claire finally takes the card out to return it to the watchman's tray, fails, and locks it inside her private desk drawer instead. *(First conscious concealment.)* | `82 → 79` | `44 → 52` |
| **9** | *Unspoken Dinner* | Evan | `dramatic_irony` | Anniversary-eve dinner at the penthouse. Both smile impeccably; both know something tiny sits between them that neither will name. | `79 → 76` | `52 → 55` |
| **10** | *Tuesday Set* | Claire | `dramatic_irony` | **Book 2 Close (`ScopeHandoff` → B3):** Claire opens her calendar and quietly blocks **Tuesday 2:00–3:00 PM**—*no bypass used yet*, just the intention locked in. | `76 → 75` | `55 → 58` |

---

## Book 3 — *The Unlogged Hour* (`trust: 75 → 45`)

| Ch | Title | POV | Concrete Plot Beats (No Prose) | `trust` | `strain` | `drift` |
| --- | --- | --- | --- | --- | --- | --- |
| **1** | *The Blank Slot* | Claire | Tuesday arrives. Claire sits beside the locked desk drawer holding `OVERRIDE_BLACK_01`, stares at the 2:00 PM block, and **cancels** the civic briefing without activating the card yet. | `75 → 74` | `58 → 62` | `22 → 22` |
| **2** | *Small Adjustments* | Evan | Evan notices Claire cleared her Tuesday afternoon manually—something *Aurelia Prime* never does. Tells himself she's finally taking his B1 advice to rest. | `74 → 76` | `62 → 60` | `22 → 22` |
| **3** | *First Activation* | Claire | Next Tuesday. Claire unlocks the drawer, engages `OVERRIDE_BLACK_01` (`01:00:00`), and sends `RELAY_04` to Hall B while taking `LIFT_SERVICE_E` to floor 66. **First actual unlogged hour.** | `76 → 70` | `60 → 67` | `22 → 31` |
| **4** | *The Quiet Room* | Claire | Floor 66 atrium with Viktor. No grand confession, no kiss—just an hour where she sets her mantle down and talks plainly about how exhausted she is. The *absence* of performance is the real hook. | `70 → 66` | `67 → 64` | `31 → 36` |
| **5** | *Normal Dinner* | Evan | **False normalcy.** Claire returns smiling, cooks dinner with Evan, laughs warmly. One tiny discrepancy: she doesn't remember a minor bill Evan mentioned the night before. | `66 → 63` | `64 → 66` | `36 → 36` |
| **6** | *Power Draw* | Evan | Floor 42 Telemetry. Evan runs routine maintenance and spots an unexplained **+12% power spike** on floor 30 during Tuesday 2:00–3:00 PM. Doesn't open the raw log yet. | `63 → 58` | `66 → 66` | `36 → 36` |
| **7** | *Second Tuesday* | Claire | Claire tries to leave the card at home, turns back at the lobby, and rides up to floor 66 anyway. Tells Viktor *"no extensions, no notes"*—trying to manage the spiral with rules. | `58 → 53` | `66 → 71` | `36 → 43` |
| **8** | *The Raw Log* | Evan | **Book 3 Midpoint/Turn:** Evan opens the raw relay log and sees `OVERRIDE_BLACK_01` + `DURATION_CAP: 01:00:00` + `LIFT_SERVICE_E -> FLOOR_66`. Hovers over `--KILL`, pulls back, chooses to watch. | `53 → 48` | `71 → 71` | `43 → 43` |
| **9** | *Unspoken Truce* | Evan | Evan brings Claire bergamot tea after Tuesday patrol. Neither mentions floor 66. Evan watches her fingers tighten slightly around the cup—first quiet confirmation both are hiding something. | `48 → 46` | `71 → 73` | `43 → 43` |
| **10** | *One Rule Broken* | Claire | **Book 3 Close (`ScopeHandoff` → B4):** On the way out of floor 66, Claire leaves her **spare atrium key** on the iron table for Viktor instead of taking it back. | `46 → 45` | `73 → 74` | `43 → 48` |

---

## Book 4 — *Floor Sixty-Six* (`trust: 45 → 15`)

| Ch | Title | POV | Concrete Plot Beats (No Prose) | `trust` | `strain` | `drift` |
| --- | --- | --- | --- | --- | --- | --- |
| **1** | *The Spare Key* | Claire | First Tuesday after leaving the atrium key with Viktor. The atrium is already lit and warm when she steps off `LIFT_SERVICE_E`. Her own rule ("I manage this") slips quietly out of her hands. | `45 → 43` | `74 → 76` | `48 → 52` |
| **2** | *Routine Maintenance* | Evan | Floor 42. Evan notices `OVERRIDE_BLACK_01` fires on schedule every Tuesday. Prints a silent copy of the raw log and locks it in his desk. | `43 → 39` | `76 → 76` | `52 → 52` |
| **3** | *The Second Half-Hour* | Claire | **Timer Extension:** Countdown hits `00:07:00`. Knowing she could leave cleanly and restore the hour limit, Claire taps **+00:30:00** (`01:30:00` total). | `39 → 34` | `76 → 82` | `52 → 60` |
| **4** | *The Blink* | Evan | Live on floor 42, Evan watches `DURATION_CAP` jump cleanly from `01:00:00` to `01:30:00`. Rationalization collapses. Pockets the folded telemetry sheet and stands up. | `34 → 28` | `82 → 82` | `60 → 60` |
| **5** | *The Empty Gala* | Claire | Below on floor 30, a senator notices Claire's hologram repeats a polite smile beat. Up on floor 66, Claire watches the monitor with dread—the public shield is thinning. | `28 → 26` | `82 → 85` | `60 → 63` |
| **6** | *Twenty-Four Floors* | Evan | Evan rides `LIFT_SERVICE_E` up from 42 to 66 in silence. Steady, bruised dread watching the floor indicator climb. | `26 → 24` | `85 → 85` | `63 → 63` |
| **7** | *Behind the Frosted Pane* | Evan | Stops outside the frosted glass double doors. Sees two silhouettes near the cedar bench and hears **Viktor's** voice drift through the brass crack. Now knows *who*. | `24 → 18` | `85 → 85` | `63 → 65` |
| **8** | *One Soft Knock* | Evan | Decides not to turn it into a scene. Slides the folded telemetry printout (`0.3s`, `OVERRIDE_BLACK_01`, `01:30:00`) under the threshold, knocks **once**, and walks back to the lift. | `18 → 16` | `85 → 87` | `65 → 65` |
| **9** | *White Paper* | Claire | **Symmetric Awareness:** Claire picks up and unfolds the printout. Viktor offers to check the lift relays; Claire stops him cleanly. Orders the hologram left untouched to die at zero. | `16 → 15` | `87 → 92` | `65 → 65` |
| **10** | *Still Running* | Claire | **Book 4 Close (`ScopeHandoff` → B5):** Stands alone in the cooling atrium watching `00:18:44` tick down—knowing Evan is downstairs deciding whether to press `ENTER` on `--KILL`. | `15 → 15` | `92 → 94` | `65 → 65` |

---

## Book 5 — *No More Ghosts* (`trust: 15 → 10`, Series Finale)

| Ch | Title | POV | Pacing | Concrete Plot Beats (No Prose) | `trust` | `strain` | `mask` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **1** | *Eighteen Minutes* | Evan | `very_slow` | Floor 42. Timer reads `00:18:44`. Evan stares at `RELAY_04 --KILL`, reflecting on B1 Ch. 5. Presses `ENTER`; hologram dissolves mid-committee in Hall B. | `15 → 14` | `94 → 94` | `98 → 65` |
| **2** | *Empty Chair* | Claire | `very_slow` | Floor 66 blue monitor goes dark. Claire watches the board react, leaves Viktor standing in the atrium without making a promise or a threat. | `14 → 14` | `94 → 96` | `65 → 42` |
| **3** | *The Descent* | Claire | `very_slow` | Rides `LIFT_SERVICE_E` down alone carrying `OVERRIDE_BLACK_01` and the white printout. No armor, hair unpinned. | `14 → 14` | `96 → 97` | `42 → 20` |
| **4** | *Side by Side* | Evan | `very_slow` | Claire enters floor 42 and sets `OVERRIDE_BLACK_01` beside Evan's cold espresso cup. First honest conversation without the hologram between them. | `14 → 13` | `97 → 95` | `20 → 12` |
| **5** | *Mercer Street* | Claire | `very_slow` | Claire confesses **why** she used the machine—terror of cracking in front of the man she loved. Evan names the real cost: *Mercer Street* was theirs, and she outsourced it to a buffer. | `13 → 12` | `95 → 90` | `12 → 8` |
| **6** | *The Shredder* | Evan | `very_slow` | Evan drops `OVERRIDE_BLACK_01` into the desk shredder chute. Tells Claire plainly he cannot stay in a tower where he has to measure latency to know who's in the room. | `12 → 11` | `90 → 88` | `8 → 8` |
| **7** | *Keys on Marble* | Evan | `very_slow` | Leaves penthouse keys and League badge neatly on the console. Declines to report Viktor to the board. Exits quietly for air. | `11 → 10` | `88 → 86` | `8 → 5` |
| **8** | *The Senator's Call* | Claire | `slow` | Phones light up across the desk. Claire answers **one** call honestly: *"The buffer is retired. Tomorrow I speak in person."* | `10 → 10` | `86 → 83` | `5 → 0` |
| **9** | *The Final Ledger* | Claire | `slow` | Formally locks down `RELAY_04` with Telemetry, revokes Viktor's unlogged atrium access, and clears her own desk. | `10 → 10` | `83 → 80` | `0 → 0` |
| **10** | *Dusk Without Glass* | Claire | `medium` | **Series Finale (`IrreversibleChange`):** Walks out of Sentinel Tower into evening air—no mantle, no hologram, no double life. Sees Evan walking alone toward the bay; neither crosses yet. | `10` | `78` | `0` |

---

## Detailed `Fun & Games` ("Promise of the Premise") Beat Breakdown *(Ch. 3–6, Structural & Non-Explicit)*

Each Book's middle sequence delivers **2 signature genre beats** ("songs in a musical") paired with the *internal psychological friction* (`split register`) and the exact *state handoff* into Ch. 7–10.

| Book | Signature Beat A *(Ch. 3–4)* | Signature Beat B *(Ch. 5–6)* | Dominant *Split Register* / Friction | Handoff into Ch. 7–10 |
| --- | --- | --- | --- | --- |
| **1 — *The Golden Hour*** | **Heroic Partnership & Warmth:** Back-to-back civic hearings and the noble proposal to build `RELAY_04` solely for Claire's rest. | **Playful Calibration & First Quiet Relief:** Recording Claire's laugh/posture together (deliberately omitting *Mercer Street*), followed by the first test run where Claire watches from floor 66 and feels unexpected peace. | Warm affection vs. early weight of the crown (*Virtue by Excess*—hiding exhaustion to protect Evan). | Sets `trust: 100` and the exact *Mercer Street* omission that makes B2 hurt. |
| **2 — *Three Tenths of a Second*** | **The Bluff & The Polite Offer:** Evan tests her with the invented *"harbor roof toast"*; Viktor calmly offers `OVERRIDE_BLACK_01` without forcing her hand. | **False Normalcy with the Unused Card:** Quiet, loving weekend at home while the matte-black card sits untouched inside her coat pocket—pure simmering guilt beside an unsuspecting Evan. | Immaculate domestic warmth vs. secret dread that her silence has already begun lying. | Pushes Claire to lock the card in her drawer (Ch. 8) and block Tuesday 2–3 PM (Ch. 10). |
| **3 — *The Unlogged Hour*** | **First Unlogged Tuesday:** `RELAY_04` runs Hall B while Claire steps off `LIFT_SERVICE_E` to floor 66—experiencing the relief of *zero public performance* beside Viktor. | **The Double-Life Contrast:** Claire returns home smiling and cooks dinner with Evan (missing one small detail he mentioned), while Evan spots the unexplained **+12% power spike** on floor 42. | Relief of being unguarded with Viktor vs. rising nausea playing flawless wife across the kitchen island. | Drives Evan to open the raw log (Ch. 8) and Claire to leave the spare atrium key (Ch. 10). |
| **4 — *Floor Sixty-Six*** | **The Second Half-Hour:** Countdown nears `00:07:00`; Claire chooses **+00:30:00** while Evan watches `DURATION_CAP` jump live on floor 42. | **Active Proximity Tension:** Below, a senator notices a repeated hologram smile beat; above, Claire hears nothing of `LIFT_SERVICE_E` rising twenty-four floors toward the frosted glass. | Peak *dramatic irony*—private sanctuary turning claustrophobic as the public shield thins out. | Collides directly into Ch. 7–8 (Viktor identified, white printout slid under the door). |
| **5 — *No More Ghosts*** | **The Unmasked Descent:** Riding down alone without armor or hairpin, setting `OVERRIDE_BLACK_01` beside Evan's cold espresso cup—first conversation without the machine. | **The Mercer Street Reckoning & Shredder:** Naming the real wound (*outsourcing a sacred memory to a buffer*), followed by shredding the override card permanently. | Stripped-bare grief and dignity replacing every mask, excuse, and polished gala cadence. | Leads to Evan leaving keys/badge (Ch. 7) and Claire retiring *Aurelia Prime*'s buffer (Ch. 8–10). |
