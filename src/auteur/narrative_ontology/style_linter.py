"""Deterministic linter for Layer 4 rules in data/ontology/writing_style_ontology.yaml."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

import yaml

_CUE_LINE_RE = re.compile(r"^\s*\[(BG|CG|SFX)\s*:?\s*([^\]]+)\]\s*$", re.IGNORECASE)
_DIEGETIC_TOKEN_RE = re.compile(
    r"(\[(?:LOG|SYS|RELAY_[A-Z0-9_]+|TIMESTAMP)[^\]]*\]|\b\d{2}:\d{2}(?::\d{2})?\b)",
    re.IGNORECASE,
)
_QUOTED_DIALOGUE_RE = re.compile(r'"([^"]+)"')
_PREMATURE_LOSS_RE = re.compile(
    r"\b("
    r"before I lose|"
    r"won't last forever|"
    r"enjoy it while it lasts|"
    r"when (?:all )?this ends|"
    r"I know I'll lose|"
    r"already mourning|"
    r"bracing (?:myself )?for (?:the )?(?:end|loss)"
    r")\b",
    re.IGNORECASE,
)
_EXIT_OFFRAMP_RE = re.compile(
    r"\b("
    r"abort|"
    r"turn back|"
    r"walk away|"
    r"step back|"
    r"cancel|"
    r"stop now|"
    r"call it off|"
    r"still time to|"
    r"could still leave|"
    r"exit window|"
    r"off-ramp"
    r")\b",
    re.IGNORECASE,
)
_FILTER_WORD_RE = re.compile(
    r"\bI\s+(?:saw|felt|heard|noticed|realized|watched|seemed|appeared)\b",
    re.IGNORECASE,
)
_CONTENT_WORD_RE = re.compile(r"\b[a-zA-Z]{6,}\b")


@dataclass(frozen=True)
class StyleLintFinding:
    rule_id: str
    severity: str
    message: str
    line_number: int | None = None
    excerpt: str = ""
    chapter_index: int | None = None


@dataclass(frozen=True)
class ChapterStyleSample:
    chapter_index: int
    text: str
    medium: str = "visual_novel"
    micro_pace: str = "very_slow"
    declared_pov: str | None = None
    declared_tense: str | None = None
    is_baseline_bonding: bool = False
    is_crossing_beat: bool = False
    split_register: bool = False


def load_style_rules(ontology_path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Load validation_rules keyed by rule_id from writing_style_ontology.yaml."""
    if ontology_path is None:
        ontology_path = Path(__file__).resolve().parents[3] / "data/ontology/writing_style_ontology.yaml"
    data = yaml.safe_load(ontology_path.read_text(encoding="utf-8"))
    rules: dict[str, dict[str, Any]] = {}
    for concept in data.get("concepts", {}).values():
        for rule in concept.get("validation_rules", []):
            rules[rule["rule_id"]] = rule
    return rules


def lint_scene_style(
    text: str,
    *,
    medium: str = "visual_novel",
    micro_pace: str = "very_slow",
    is_baseline_bonding: bool = False,
    is_crossing_beat: bool = False,
    split_register: bool = False,
    max_thought_chars: int = 220,
    chapter_index: int | None = None,
    ontology_path: Path | None = None,
) -> list[StyleLintFinding]:
    """Run deterministic checks for writing_style_ontology.yaml v1.1/v1.2 rules."""
    rules = load_style_rules(ontology_path)
    findings: list[StyleLintFinding] = []
    lines = text.splitlines()

    def _msg(rule_id: str, fallback: str) -> str:
        rule = rules.get(rule_id)
        return str(rule["error_message"]) if rule and "error_message" in rule else fallback

    prev_cue_payload: str | None = None

    for idx, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            continue

        cue_match = _CUE_LINE_RE.match(line)
        if cue_match:
            prev_cue_payload = cue_match.group(2).strip()
            continue

        # Rule: no_cue_text_duplication
        if medium in ("visual_novel", "screenplay", "game") and prev_cue_payload:
            payload_norm = prev_cue_payload.lower()
            if len(payload_norm) >= 4 and payload_norm in line.lower():
                findings.append(
                    StyleLintFinding(
                        rule_id="no_cue_text_duplication",
                        severity="warning",
                        message=_msg(
                            "no_cue_text_duplication",
                            "Cue-vs-text duplication flattens presentation layering",
                        ),
                        line_number=idx,
                        excerpt=line[:160],
                        chapter_index=chapter_index,
                    )
                )
        prev_cue_payload = None

        # Rule: vn_message_box_splits_long_thoughts (v1.2: very_slow or slow)
        if (
            medium == "visual_novel"
            and micro_pace in ("very_slow", "slow")
            and not line.startswith("[")
            and not (line.startswith('"') and line.endswith('"'))
            and len(line) > max_thought_chars
            and "[PAUSE]" not in line
        ):
            findings.append(
                StyleLintFinding(
                    rule_id="vn_message_box_splits_long_thoughts",
                    severity="warning",
                    message=_msg(
                        "vn_message_box_splits_long_thoughts",
                        "Single VN message box overloads pacing instead of letting the beat breathe across clicks",
                    ),
                    line_number=idx,
                    excerpt=line[:160],
                    chapter_index=chapter_index,
                )
            )

        # Rule: no_premature_loss_foreshadowing_in_baseline
        if is_baseline_bonding and _PREMATURE_LOSS_RE.search(line):
            findings.append(
                StyleLintFinding(
                    rule_id="no_premature_loss_foreshadowing_in_baseline",
                    severity="warning",
                    message=_msg(
                        "no_premature_loss_foreshadowing_in_baseline",
                        "Premature foreshadowing breaks lived baseline warmth and telegraphs the arc too early",
                    ),
                    line_number=idx,
                    excerpt=line[:160],
                    chapter_index=chapter_index,
                )
            )

        # Rule: split_register_distinguishes_diegetic_framing
        if split_register:
            for quoted in _QUOTED_DIALOGUE_RE.findall(line):
                if _DIEGETIC_TOKEN_RE.search(quoted):
                    findings.append(
                        StyleLintFinding(
                            rule_id="split_register_distinguishes_diegetic_framing",
                            severity="warning",
                            message=_msg(
                                "split_register_distinguishes_diegetic_framing",
                                "Diegetic framing blurs into spoken dialogue or interior monologue inside SplitRegister",
                            ),
                            line_number=idx,
                            excerpt=line[:160],
                            chapter_index=chapter_index,
                        )
                    )
                    break

    # Rule: agency_exit_window_visibility
    if is_crossing_beat and not _EXIT_OFFRAMP_RE.search(text):
        findings.append(
            StyleLintFinding(
                rule_id="agency_exit_window_visibility",
                severity="warning",
                message=_msg(
                    "agency_exit_window_visibility",
                    "Crossing beat skips dramatizing the live exit off-ramp, undermining perceived agency",
                ),
                line_number=None,
                excerpt="",
                chapter_index=chapter_index,
            )
        )

    # Rule: filter_word_overload (StyleAntiPattern)
    filter_matches = _FILTER_WORD_RE.findall(text)
    if len(filter_matches) >= 4:
        findings.append(
            StyleLintFinding(
                rule_id="filter_word_overload",
                severity="warning",
                message=f"Filter-word overload detected ({len(filter_matches)} occurrences of I saw/felt/heard/etc.)",
                line_number=None,
                excerpt=", ".join(filter_matches[:4]),
                chapter_index=chapter_index,
            )
        )

    # Rule: crutch_word_repetition (StyleAntiPattern) — exclude fenced UI/Status Page blocks & VN speaker tags
    prose_only = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    prose_only = re.sub(r"^\s*>?\s*\*{0,2}[A-Z][A-Z0-9_ ]{1,24}\*{0,2}:\s*", "", prose_only, flags=re.MULTILINE)
    word_counts: dict[str, int] = {}
    for word in _CONTENT_WORD_RE.findall(prose_only.lower()):
        if word in ("claire", "before", "through", "against", "without", "behind", "already", "around", "across", "nothing"):
            continue
        word_counts[word] = word_counts.get(word, 0) + 1
    repeated = [(w, c) for w, c in word_counts.items() if c >= 6]
    if repeated:
        repeated.sort(key=lambda item: (-item[1], item[0]))
        top_word, top_count = repeated[0]
        findings.append(
            StyleLintFinding(
                rule_id="crutch_word_repetition",
                severity="warning",
                message=f"Crutch word '{top_word}' repeats {top_count} times in a single scene",
                line_number=None,
                excerpt=f"{top_word} x{top_count}",
                chapter_index=chapter_index,
            )
        )

    return findings


def check_multi_chapter_drift(
    chapters: list[ChapterStyleSample],
    *,
    max_thought_chars: int = 220,
    ontology_path: Path | None = None,
) -> dict[str, Any]:
    """Run style linting and POV/tense drift checks across multiple chapters."""
    all_findings: list[StyleLintFinding] = []
    per_chapter_counts: dict[int, int] = {}
    rule_counts: dict[str, int] = {}

    baseline_pov = next((c.declared_pov for c in chapters if c.declared_pov), None)
    baseline_tense = next((c.declared_tense for c in chapters if c.declared_tense), None)
    pov_drift_chapters: list[int] = []
    tense_drift_chapters: list[int] = []

    for ch in chapters:
        ch_findings = lint_scene_style(
            ch.text,
            medium=ch.medium,
            micro_pace=ch.micro_pace,
            is_baseline_bonding=ch.is_baseline_bonding,
            is_crossing_beat=ch.is_crossing_beat,
            split_register=ch.split_register,
            max_thought_chars=max_thought_chars,
            chapter_index=ch.chapter_index,
            ontology_path=ontology_path,
        )

        if baseline_pov and ch.declared_pov and ch.declared_pov != baseline_pov:
            pov_drift_chapters.append(ch.chapter_index)
            ch_findings.append(
                StyleLintFinding(
                    rule_id="grammatical_pov_is_consistent",
                    severity="warning",
                    message=f"POV drifted from {baseline_pov} to {ch.declared_pov}",
                    chapter_index=ch.chapter_index,
                )
            )

        if baseline_tense and ch.declared_tense and ch.declared_tense != baseline_tense:
            tense_drift_chapters.append(ch.chapter_index)
            ch_findings.append(
                StyleLintFinding(
                    rule_id="narrative_tense_is_stable",
                    severity="warning",
                    message=f"Tense drifted from {baseline_tense} to {ch.declared_tense}",
                    chapter_index=ch.chapter_index,
                )
            )

        per_chapter_counts[ch.chapter_index] = len(ch_findings)
        for f in ch_findings:
            rule_counts[f.rule_id] = rule_counts.get(f.rule_id, 0) + 1
        all_findings.extend(ch_findings)

    return {
        "chapters_checked": len(chapters),
        "total_findings": len(all_findings),
        "per_chapter_counts": per_chapter_counts,
        "rule_counts": rule_counts,
        "pov_drift_chapters": pov_drift_chapters,
        "tense_drift_chapters": tense_drift_chapters,
        "findings": all_findings,
    }
