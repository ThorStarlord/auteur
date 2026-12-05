from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import yaml

from auteur.cli import main
from auteur.series.vertical_slice_models import (
    BookDirection,
    RealizationCandidate,
    SeriesDirection,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService
from auteur.status import format_status, gather_status
from auteur.workflow.engine import WorkflowEngine
from auteur.workflow.models import AuthorityLevel, WorkflowAction


FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "archive_of_lies_vertical_slice"


def _load_model(path: Path, model_type):
    return model_type.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def _build_active_book_two(project: Path) -> None:
    service = SeriesVerticalSliceService(project)
    series_proposal = service.propose_series_direction(
        _load_model(FIXTURE_ROOT / "series_direction.yaml", SeriesDirection)
    )
    service.accept_series_direction(
        series_proposal.proposal_id, accepted_by="test-author"
    )

    book_one = _load_model(FIXTURE_ROOT / "book_1_direction.yaml", BookDirection)
    book_one_proposal = service.propose_book_direction(book_one)
    service.accept_book_direction(
        book_one_proposal.proposal_id, accepted_by="test-author"
    )

    outcome = _load_model(
        FIXTURE_ROOT / "book_1_outcome.yaml", RealizationCandidate
    )
    outcome_proposal = service.propose_realization(outcome)
    service.accept_realization(
        outcome_proposal.candidate_id, accepted_by="test-author"
    )
    service.enter_repeated_book_planning(
        2,
        entered_by="test-author",
        intent="Test a distinct second Book direction using accepted history.",
        relevance_refs=[],
    )

    book_two = book_one.model_copy(
        update={
            "book_number": 2,
            "identity": book_one.identity.model_copy(
                update={"title": "A Different Harbor"}
            ),
        }
    )
    book_two_proposal = service.propose_book_direction(book_two)
    service.accept_book_direction(
        book_two_proposal.proposal_id, accepted_by="test-author"
    )


def _complete_book_workflow(project: Path) -> None:
    records = {
        "story_identity.yaml": {"title": "The Missing Ledger"},
        "blueprint.yaml": {"chapters": [{"index": 1}]},
        "chapters/1/outline.yaml": {"chapter_index": 1},
        "chapters/1/expression/accepted.yaml": {
            "revision": 1,
            "source_chapter": {"artifact_id": "chapter_01"},
        },
        "book/expression/accepted.yaml": {"revision": 1, "lifecycle": "accepted"},
        "book/expression/completion.yaml": {"status": "completed"},
        "book/expression/reconciliation/completions/complete.yaml": {
            "completion_status": "completed"
        },
        ".auteur/publishing/releases/local.yaml": {"status": "published"},
    }
    for relative, payload in records.items():
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(payload), encoding="utf-8")
    draft = project / "chapters/1/draft_v1.md"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text("# Accepted chapter\n", encoding="utf-8")


def test_status_exposes_active_series_book_and_review_path(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project with spaces"
    _build_active_book_two(project)
    service = SeriesVerticalSliceService(project)
    canonical_state = service.load_canonical_state()
    accepted_series = service.load_accepted_series_direction()
    accepted_book = service.load_accepted_book_direction(2)
    map_path = service.store.global_map_path(2)
    assert not map_path.exists()

    status = gather_status(project)
    expected_command = (
        "auteur series review "
        f'"{project.resolve().as_posix()}" --book 2'
    )

    assert status["series"] == {
        "title": "Archive of Lies",
        "current_book": {
            "number": 2,
            "title": "A Different Harbor",
            "direction": "accepted",
            "freshness": "fresh",
            "planning_intent": "present",
        },
        "next_action": "Review Series continuity for Book 2",
        "next_command": expected_command,
    }
    assert status["suggested_command"] == expected_command
    assert service.load_canonical_state() == canonical_state
    assert service.load_accepted_series_direction() == accepted_series
    assert service.load_accepted_book_direction(2) == accepted_book
    assert not map_path.exists()

    formatted = format_status(status)
    assert "Series: Archive of Lies" in formatted
    assert "Current Book: 2 — A Different Harbor (accepted direction, fresh)" in formatted
    assert expected_command in formatted


def test_workflow_next_surfaces_series_continuation_before_unrelated_gaps(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project with spaces"
    _build_active_book_two(project)

    state = WorkflowEngine(project).analyze()
    action = state.actions[0]
    expected_command = (
        "auteur series review "
        f'"{project.resolve().as_posix()}" --book 2'
    )

    assert action.label == "Review Series continuity for Book 2"
    assert action.command == expected_command
    assert action.authority.value == "derived_artifact"
    assert "does not accept or change story canon" in action.description


def test_workflow_next_json_exposes_series_continuation_command(
    tmp_path: Path,
    capsys,
) -> None:
    project = tmp_path / "project with spaces"
    _build_active_book_two(project)

    assert main(["workflow", "next", str(project), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["action_details"]["label"] == (
        "Review Series continuity for Book 2"
    )
    assert payload["action_details"]["command"].endswith("--book 2")
    assert "project with spaces" in payload["action_details"]["command"]


def test_workflow_executes_quoted_continuity_review_path(
    tmp_path: Path,
    monkeypatch,
) -> None:
    project = tmp_path / "project with spaces"
    _build_active_book_two(project)
    _complete_book_workflow(project)
    engine = WorkflowEngine(project)
    action = engine.analyze().actions[0]
    assert engine.analyze().current_stage is None
    dispatched: dict[str, object] = {}

    monkeypatch.setattr("auteur.workflow.engine._find_auteur_command", lambda: "auteur")

    def capture_command(command, **kwargs):
        dispatched["command"] = command
        dispatched["cwd"] = kwargs["cwd"]
        return SimpleNamespace(returncode=0, stdout="reviewed", stderr="")

    monkeypatch.setattr("auteur.workflow.engine.subprocess.run", capture_command)

    result = engine.execute(action)

    assert result["executed"] is True
    assert dispatched["command"] == [
        "auteur",
        "series",
        "review",
        project.resolve().as_posix(),
        "--book",
        "2",
    ]
    assert dispatched["cwd"] == str(project)


def test_workflow_preserves_unquoted_windows_absolute_paths(
    tmp_path: Path,
    monkeypatch,
) -> None:
    project = tmp_path / "project"
    engine = WorkflowEngine(project)
    action = WorkflowAction(
        label="Inspect Series status",
        command=r"auteur series status --project C:\Users\Admin\Books",
        authority=AuthorityLevel.READ_ONLY,
    )
    dispatched: dict[str, object] = {}

    monkeypatch.setattr("auteur.workflow.engine._find_auteur_command", lambda: "auteur")

    def capture_command(command, **kwargs):
        dispatched["command"] = command
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("auteur.workflow.engine.subprocess.run", capture_command)

    result = engine.execute(action)

    assert result["executed"] is True
    assert dispatched["command"] == [
        "auteur",
        "series",
        "status",
        "--project",
        "C:/Users/Admin/Books",
    ]


def test_status_does_not_infer_a_later_book_without_author_planning(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    service = SeriesVerticalSliceService(project)
    series_proposal = service.propose_series_direction(
        _load_model(FIXTURE_ROOT / "series_direction.yaml", SeriesDirection)
    )
    service.accept_series_direction(
        series_proposal.proposal_id, accepted_by="test-author"
    )
    book_proposal = service.propose_book_direction(
        _load_model(FIXTURE_ROOT / "book_1_direction.yaml", BookDirection)
    )
    service.accept_book_direction(
        book_proposal.proposal_id, accepted_by="test-author"
    )

    status = gather_status(project)

    assert status["series"]["title"] == "Archive of Lies"
    assert status["series"]["current_book"] == {
        "number": 1,
        "title": "The Missing Ledger",
        "direction": "accepted",
        "freshness": "fresh",
        "planning_intent": "not entered",
    }
    assert status["series"]["next_command"] is None


def test_status_surfaces_stale_book_direction_before_continuation(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    _build_active_book_two(project)
    service = SeriesVerticalSliceService(project)
    accepted_series = service.load_accepted_series_direction()
    assert accepted_series is not None
    revised_series = accepted_series.direction.model_copy(
        update={"pressure": "A revised Series pressure."}
    )
    proposal = service.propose_series_direction(revised_series)
    service.accept_series_direction(
        proposal.proposal_id, accepted_by="test-author"
    )

    status = gather_status(project)

    assert status["series"]["current_book"]["number"] == 2
    assert status["series"]["current_book"]["freshness"] == "stale"
    assert status["series"]["next_command"].endswith("--book 2")
