"""Bridge wiring Layer 4 writing_style_ontology.yaml linting into auteur.expression."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from auteur.narrative_ontology.style_linter import (
    ChapterStyleSample,
    StyleLintFinding,
    check_multi_chapter_drift,
    lint_scene_style,
)


def check_expression_style(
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
    """Run deterministic Layer 4 style checks on an Expression draft."""
    return lint_scene_style(
        text,
        medium=medium,
        micro_pace=micro_pace,
        is_baseline_bonding=is_baseline_bonding,
        is_crossing_beat=is_crossing_beat,
        split_register=split_register,
        max_thought_chars=max_thought_chars,
        chapter_index=chapter_index,
        ontology_path=ontology_path,
    )


def check_chapters_style_drift(
    chapters: list[ChapterStyleSample],
    *,
    max_thought_chars: int = 220,
    ontology_path: Path | None = None,
) -> dict[str, Any]:
    """Run deterministic multi-chapter style and POV/tense drift checks."""
    return check_multi_chapter_drift(
        chapters,
        max_thought_chars=max_thought_chars,
        ontology_path=ontology_path,
    )
