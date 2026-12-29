from auteur.expression.style_check import (
    check_chapters_style_drift,
    check_expression_style,
)
from auteur.narrative_ontology.style_linter import ChapterStyleSample


def test_check_expression_style_passes_clean_vn_draft() -> None:
    text = "[BG: harbor bridge]\nWind tastes like iron. [PAUSE] Warm coffee steadies my hands.\n"
    findings = check_expression_style(text, medium="visual_novel", micro_pace="very_slow", is_baseline_bonding=True)
    assert findings == []


def test_check_expression_style_flags_cue_duplication() -> None:
    text = "[SFX: override chime]\nOverride chime echoes in the hall.\n"
    findings = check_expression_style(text, medium="visual_novel", micro_pace="slow")
    assert any(f.rule_id == "no_cue_text_duplication" for f in findings)


def test_check_chapters_style_drift_reports_pov_drift() -> None:
    samples = [
        ChapterStyleSample(1, "I pour tea. [PAUSE] Quiet holds.", declared_pov="first_person", declared_tense="present"),
        ChapterStyleSample(2, "She pours tea. [PAUSE] Quiet holds.", declared_pov="third_person_limited", declared_tense="present"),
    ]
    report = check_chapters_style_drift(samples)
    assert report["chapters_checked"] == 2
    assert report["pov_drift_chapters"] == [2]
    assert report["tense_drift_chapters"] == []
