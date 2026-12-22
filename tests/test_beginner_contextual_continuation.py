import json
from pathlib import Path

from auteur.beginner import book_orientation
from auteur.beginner.continuation import (
    ChapterContinuationState,
    build_contextual_chapter_plan,
    build_contextual_scene_plans,
)


def _accepted_chapter(root: Path, index: int) -> Path:
    chapter = root / "chapters" / f"{index:02d}"
    chapter.mkdir(parents=True, exist_ok=True)
    (chapter / "final.md").write_text("accepted", encoding="utf-8")
    return chapter


def test_contextual_plan_uses_accepted_prior_state_and_reuses_orientation(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _accepted_chapter(tmp_path, 1)
    chapter_two = tmp_path / "chapters" / "02"
    chapter_two.mkdir()
    (chapter_two / "outline.yaml").write_text(
        "chapter_index: 2\nchapter_summary: confront the hidden witness\n",
        encoding="utf-8",
    )
    (tmp_path / "bible.json").write_text(
        json.dumps(
            {
                "events": [
                    {
                        "chapter_index": 1,
                        "summary": "Maya trusts Elias",
                        "deltas": {"trust": "partial"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    real_project_book_orientation = book_orientation.project_book_orientation
    projection_calls = 0

    def count_projection_calls(*args, **kwargs):
        nonlocal projection_calls
        projection_calls += 1
        return real_project_book_orientation(*args, **kwargs)

    monkeypatch.setattr(book_orientation, "project_book_orientation", count_projection_calls)
    plan = build_contextual_chapter_plan(tmp_path, 2)

    assert projection_calls == 1
    assert isinstance(plan.continuation, ChapterContinuationState)
    assert plan.continuation.current_chapter_index == 2
    assert plan.intended_role == "confront the hidden witness"
    assert plan.context["accepted_prior_state"][0]["summary"] == "Maya trusts Elias"
    assert plan.draft_handoff_ready is True


def test_contextual_plan_reports_structure_divergence_without_rewrite(tmp_path: Path) -> None:
    prior = _accepted_chapter(tmp_path, 1)
    (prior / "outline.yaml").write_text(
        "chapter_index: 1\nexpected_state:\n  trust: none\n",
        encoding="utf-8",
    )
    (tmp_path / "bible.json").write_text(
        json.dumps(
            {
                "events": [
                    {
                        "chapter_index": 1,
                        "summary": "trust changed",
                        "deltas": {"trust": "partial"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    plan = build_contextual_chapter_plan(tmp_path, 2)

    assert plan.divergences == (
        {
            "field": "trust",
            "planned": "none",
            "accepted": "partial",
            "recommendation": "adapt the next chapter to the accepted state",
        },
    )
    assert "trust: none" in (prior / "outline.yaml").read_text(encoding="utf-8")


def test_contextual_scene_plans_keep_chapter_ownership(tmp_path: Path) -> None:
    chapter = tmp_path / "chapters" / "03"
    chapter.mkdir(parents=True)
    (chapter / "outline.yaml").write_text(
        "chapter_index: 3\nscenes:\n"
        "  - id: opening\n    purpose: pressure\n"
        "  - id: turn\n    purpose: reveal\n",
        encoding="utf-8",
    )

    scenes = build_contextual_scene_plans(tmp_path, 3)

    assert [(scene.chapter_index, scene.scene_id) for scene in scenes] == [
        (3, "opening"),
        (3, "turn"),
    ]


def test_distant_reversal_survives_context_selection(tmp_path: Path) -> None:
    for index in range(1, 12):
        _accepted_chapter(tmp_path, index)
    chapter = tmp_path / "chapters" / "12"
    chapter.mkdir()
    (chapter / "outline.yaml").write_text(
        "chapter_index: 12\nchapter_summary: Return to the lighthouse\n", encoding="utf-8"
    )
    events = [
        {"chapter_index": 1, "summary": "Lighthouse", "deltas": {"has_key": True, "lease": "active"}},
        None,
        {"chapter_index": 4, "summary": "Renewed", "deltas": {"lease": "extended"}},
        {"chapter_index": 7, "summary": "Surrender", "deltas": {"has_key": False, "weather": "rain"}},
        {"chapter_index": 7, "summary": "Expiry", "deltas": {"lease": None}},
        {"chapter_index": 8, "summary": "Sun", "deltas": {"weather": "clear"}},
        {"chapter_index": 12, "summary": "Recovery", "deltas": {"has_key": True}},
    ]
    bible = tmp_path / "bible.json"
    original = json.dumps({"events": events})
    bible.write_text(original, encoding="utf-8")
    context = build_contextual_chapter_plan(tmp_path, 12).context
    state = context["realized_state"]
    assert state["has_key"]["value"] is False
    assert state["has_key"]["source_ref"] == "bible.json#/events/3"
    assert state["lease"]["value"] is None
    assert set(state) == {"has_key", "lease"}
    history = context["accepted_prior_state"]
    assert [row["chapter_index"] for row in history] == [1, 7, 7]
    assert history[1]["deltas"] == {"has_key": False}
    assert history[1]["relevance_reasons"] == ["latest_accepted_update:has_key"]
    assert context["author_context"]["evidence_index"]["omitted_accepted_event_refs"] == [
        "bible.json#/events/2", "bible.json#/events/5"
    ]
    assert bible.read_text(encoding="utf-8") == original
