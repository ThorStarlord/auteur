from auteur.narrative_ontology.style_linter import (
    ChapterStyleSample,
    check_multi_chapter_drift,
    lint_scene_style,
    load_style_rules,
)


def test_load_style_rules_includes_v1_2_rules() -> None:
    rules = load_style_rules()
    for rule_id in (
        "vn_message_box_splits_long_thoughts",
        "no_cue_text_duplication",
        "no_premature_loss_foreshadowing_in_baseline",
        "split_register_distinguishes_diegetic_framing",
        "agency_exit_window_visibility",
    ):
        assert rule_id in rules


def test_vn_message_box_splits_long_thoughts_applies_to_slow_and_very_slow() -> None:
    long_thought = "I keep thinking about what happened in the shaft " * 8
    for pace in ("very_slow", "slow"):
        findings = lint_scene_style(long_thought, medium="visual_novel", micro_pace=pace)
        assert any(f.rule_id == "vn_message_box_splits_long_thoughts" for f in findings)

    split_thought = f"{long_thought[:120]} [PAUSE] {long_thought[120:]}"
    findings_ok = lint_scene_style(split_thought, medium="visual_novel", micro_pace="slow")
    assert not any(f.rule_id == "vn_message_box_splits_long_thoughts" for f in findings_ok)


def test_no_cue_text_duplication_flags_verbatim_echo() -> None:
    script = "[SFX: rain hitting atrium glass]\nRain hitting atrium glass fills my ears.\n"
    findings = lint_scene_style(script, medium="visual_novel")
    assert any(f.rule_id == "no_cue_text_duplication" for f in findings)


def test_no_premature_loss_foreshadowing_in_baseline() -> None:
    scene = "She laughs over tea, and I try to enjoy it while it lasts."
    findings = lint_scene_style(scene, is_baseline_bonding=True)
    assert any(f.rule_id == "no_premature_loss_foreshadowing_in_baseline" for f in findings)


def test_split_register_distinguishes_diegetic_framing() -> None:
    scene = 'Claire says, "[RELAY_04 03:12] Access confirmed."'
    findings = lint_scene_style(scene, split_register=True)
    assert any(f.rule_id == "split_register_distinguishes_diegetic_framing" for f in findings)

    spoken_id = 'CLAIRE: "Routing maintenance sweep through `RELAY_04`. Logging manual verification."'
    findings_ok = lint_scene_style(spoken_id, split_register=True)
    assert not any(f.rule_id == "split_register_distinguishes_diegetic_framing" for f in findings_ok)


def test_agency_exit_window_visibility() -> None:
    missing = "[BG: floor 66 corridor]\nI step forward and press my badge to the reader."
    findings_missing = lint_scene_style(missing, is_crossing_beat=True)
    assert any(f.rule_id == "agency_exit_window_visibility" for f in findings_missing)

    present = "[BG: floor 66 corridor]\nI could still abort before the reader chimes. I press my badge anyway."
    findings_present = lint_scene_style(present, is_crossing_beat=True)
    assert not any(f.rule_id == "agency_exit_window_visibility" for f in findings_present)


def test_multi_chapter_drift_check_detects_pov_tense_and_rule_drift() -> None:
    chapters = [
        ChapterStyleSample(
            chapter_index=1,
            text="I pour the tea. [PAUSE] Warm sunlight catches the rim.",
            declared_pov="first_person",
            declared_tense="present",
            is_baseline_bonding=True,
        ),
        ChapterStyleSample(
            chapter_index=2,
            text="[SFX: rain on glass]\nRain on glass keeps me awake.",
            declared_pov="third_person_limited",
            declared_tense="past",
        ),
        ChapterStyleSample(
            chapter_index=3,
            text="I step up to the glass door without looking back.",
            declared_pov="first_person",
            declared_tense="present",
            is_crossing_beat=True,
        ),
    ]
    report = check_multi_chapter_drift(chapters)
    assert report["chapters_checked"] == 3
    assert report["pov_drift_chapters"] == [2]
    assert report["tense_drift_chapters"] == [2]
    assert report["rule_counts"]["no_cue_text_duplication"] == 1
    assert report["rule_counts"]["agency_exit_window_visibility"] == 1
    assert report["rule_counts"]["grammatical_pov_is_consistent"] == 1
    assert report["rule_counts"]["narrative_tense_is_stable"] == 1


def test_ten_chapter_drift_check_synthetic_arc() -> None:
    """10-chapter synthetic VN arc verifying zero false positives on clean chapters and drift detection."""
    chapters = [
        ChapterStyleSample(
            chapter_index=i,
            text=(
                "[BG: cafe sunlit corner]\n"
                "Warm steam curls between our cups. [PAUSE] She laughs before I can finish my excuse.\n"
            ),
            declared_pov="first_person",
            declared_tense="present",
            is_baseline_bonding=(i <= 3),
            split_register=(i >= 4),
            is_crossing_beat=(i == 10),
        )
        for i in range(1, 10)
    ]
    # Add ch 10 crossing beat with live exit off-ramp (clean)
    chapters.append(
        ChapterStyleSample(
            chapter_index=10,
            text=(
                "[BG: floor 66 atrium]\n"
                "There is still time to abort and step back into the stairwell. [PAUSE] I press the badge.\n"
            ),
            declared_pov="first_person",
            declared_tense="present",
            is_crossing_beat=True,
            split_register=True,
        )
    )
    report = check_multi_chapter_drift(chapters)
    assert report["chapters_checked"] == 10
    assert report["total_findings"] == 0
    assert report["pov_drift_chapters"] == []
    assert report["tense_drift_chapters"] == []


def test_cli_ontology_lint_style_handler(tmp_path) -> None:
    from types import SimpleNamespace

    from auteur.narrative_ontology.cli_ontology import handle_ontology_lint_style

    clean_file = tmp_path / "clean.txt"
    clean_file.write_text("[BG: tea room]\nI breathe in the cedar scent. [PAUSE] Quiet holds.\n", encoding="utf-8")

    args = SimpleNamespace(
        path=str(clean_file),
        medium="visual_novel",
        micro_pace="very_slow",
        baseline=True,
        crossing=False,
        split_register=False,
        json=True,
    )
    assert handle_ontology_lint_style(args) == 0

    bad_file = tmp_path / "bad.txt"
    bad_file.write_text("[SFX: glass shatter]\nGlass shatter echoes through the hall.\n", encoding="utf-8")
    args_bad = SimpleNamespace(
        path=str(bad_file),
        medium="visual_novel",
        micro_pace="very_slow",
        baseline=False,
        crossing=False,
        split_register=False,
        json=False,
    )
    assert handle_ontology_lint_style(args_bad) == 1


def test_filter_word_overload_and_crutch_word_repetition() -> None:
    filtered = "I saw the light. I felt the cold. I heard the hum. I noticed the crack."
    findings = lint_scene_style(filtered, medium="visual_novel")
    assert any(f.rule_id == "filter_word_overload" for f in findings)

    repeated = "Shadows curl. Shadows bend. Shadows whisper. Shadows linger. Shadows press. Shadows wait."
    findings_rep = lint_scene_style(repeated, medium="visual_novel")
    assert any(f.rule_id == "crutch_word_repetition" for f in findings_rep)


