# 10-Chapter *Aurelia Prime* VN Stress Test (`writing_style_ontology.yaml` v1.2)

> **Evidence label:** `agent-drafted stress test / agent-simulated review (non-human evidence)`.
> Non-canon research artifact. Does **not** substitute for real human reader evaluation or a human-authored novel.

## Deterministic Lint & Drift Results
Executed via `auteur.narrative_ontology.style_linter.check_multi_chapter_drift()`:

- **Chapters checked:** `10` (`ch01.md` – `ch10.md`)
- **Total findings:** `0`
- **POV drift chapters:** `[]` (stable `first_person`)
- **Tense drift chapters:** `[]` (stable `present`)
- **Per-chapter counts:** `{1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0, 10: 0}`

| Chapters | Phase | `micro_pace` | Active flags | Findings |
| :--- | :--- | :--- | :--- | :--- |
| Ch. 1–3 | Baseline bonding | `very_slow` | `is_baseline_bonding=True` | `0` |
| Ch. 4–7 | Rising tension | `slow` | `split_register=True` | `0` |
| Ch. 8–10 | Crossing beats | `slow` | `split_register=True`, `is_crossing_beat=True` | `0` |

## Agent-Simulated Reader-Experience Review *(non-human / first-pass critique)*
- **Baseline (Ch. 1–3):** Consistent warmth, small domestic callbacks (`takeout menus`, `loose cabinet hinge`, coffee cups), zero premature loss foreshadowing, crisp `[PAUSE]` rhythm.
- **Escalation (Ch. 4–7):** `SplitRegister` contrast holds cleanly without collapsing into uniform polish — clinical spoken protocol lines stay distinct from somatic interior dread (`pulse`, `jaw aches`, `palms stay damp`).
- **Crossing (Ch. 8–10):** Live exit off-ramps are dramatized in prose (`abort and step back`, `turn back`, `cancel the override and walk away`) before each crossing beat without telegraphing the outcome.
- **Known limitation:** Because these 10 scenes are short stress beats rather than full 1,500+ word chapters, real long-form fatigue and subtle cross-chapter prose drift over a full book remain untested until evaluated on full-length drafts and/or real human readers.
