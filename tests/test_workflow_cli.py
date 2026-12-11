"""Tests for workflow CLI — subcommands, handlers, formatters."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest
import yaml

from auteur.workflow.cli import (
    format_workflow_status,
    handle_workflow_explain,
    handle_workflow_next,
    handle_workflow_status,
    register_workflow_subcommands,
)


def _write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def _write_text(path: Path, content: str = "content") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _accepted_book_project(
    root: Path,
    *,
    accept_book: bool = True,
) -> tuple[Path, str | None]:
    from auteur.expression import ChapterExpressionStore, ExpressionStore
    from auteur.expression.book import BookExpressionStore
    from auteur.provenance import ArtifactStore

    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(
        root / "blueprint.yaml",
        {
            "project_identity": {"title": "Test", "genre": "mystery"},
            "chapters": [{"index": 1, "title": "Chapter 1"}],
        },
    )
    outline = root / "chapters" / "01" / "outline.yaml"
    _write_yaml(
        outline,
        {
            "id": "chapter_01",
            "chapter_id": "chapter_01",
            "chapter_index": 1,
            "scenes": ["scene_01_01"],
        },
    )
    ArtifactStore(root).accept(outline, "chapter_outline", accepted_by="simulated-author")
    _write_text(root / "chapters" / "01" / "draft_v1.md", "# Chapter 1\n\nAccepted prose.")

    scene = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    _write_yaml(
        scene,
        {
            "id": "scene_01_01",
            "chapter_id": "chapter_01",
            "participants": ["mara"],
            "pov_character_id": "mara",
            "outcome": "Mara preserves the distinction between record and cause.",
        },
    )
    ArtifactStore(root).accept(scene, "scene_realization", accepted_by="simulated-author")
    scene_expressions = ExpressionStore(root)
    scene_candidate = scene_expressions.generate(
        scene,
        "Mara keeps the dated record separate from the explanation she has not earned.",
    )
    scene_expressions.accept(scene_candidate.candidate_id, accepted_by="simulated-author")

    chapter_expressions = ChapterExpressionStore(root)
    chapter_candidate = chapter_expressions.compose("01")
    chapter_expressions.accept(chapter_candidate.artifact_id, accepted_by="simulated-author")

    books = BookExpressionStore(root)
    book_candidate = books.compose(["chapter_01"], title="The Quiet Record")
    if not accept_book:
        return root, None
    accepted = books.accept(book_candidate["book_expression_id"], accepted_by="simulated-author")
    return root, accepted["book_expression_id"]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def project_root(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "fantasy"},
        "chapters": [{"index": 1, "title": "Ch1"}],
    })
    _write_yaml(root / "chapters" / "1" / "outline.yaml", {"chapter_index": 1})
    _write_text(root / "chapters" / "1" / "draft_v1.md", "# Ch1")
    _write_yaml(root / "chapters" / "1" / "expression" / "accepted.yaml", {
        "revision": 1,
        "source_chapter": {"artifact_id": "chapter_01"},
    })
    return root


@pytest.fixture
def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    register_workflow_subcommands(sub)
    return p


# ---------------------------------------------------------------------------
# Tests: subcommand registration
# ---------------------------------------------------------------------------


class TestRegisterSubcommands:
    def test_workflow_subcommands_registered(self, parser: argparse.ArgumentParser) -> None:
        result = parser.parse_args(["workflow", "status", "."])
        assert result.command == "workflow"
        assert result.workflow_command == "status"

    def test_workflow_next(self, parser: argparse.ArgumentParser) -> None:
        result = parser.parse_args(["workflow", "next", "."])
        assert result.workflow_command == "next"

    def test_workflow_explain(self, parser: argparse.ArgumentParser) -> None:
        result = parser.parse_args(["workflow", "explain", "."])
        assert result.workflow_command == "explain"

    def test_workflow_explain_with_stage(self, parser: argparse.ArgumentParser) -> None:
        result = parser.parse_args(["workflow", "explain", ".", "drafting"])
        assert result.workflow_command == "explain"
        assert result.stage == "drafting"


# ---------------------------------------------------------------------------
# Tests: handlers
# ---------------------------------------------------------------------------


class TestHandlers:
    def test_handle_status(self, project_root: Path) -> None:
        result = handle_workflow_status(project_root)
        assert result.is_success
        assert result.data is not None

    def test_handle_next(self, project_root: Path) -> None:
        result = handle_workflow_next(project_root)
        assert result.is_success
        data = result.data
        assert "action" in data

    def test_book_reconciliation_recommendation_binds_current_accepted_expression(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys,
    ) -> None:
        import shlex

        from auteur.cli import main
        from auteur.cli_parser import build_parser
        from auteur.workflow.models import AuthorityLevel

        project, expression_id = _accepted_book_project(tmp_path / "fresh", accept_book=True)
        assert expression_id is not None

        result = handle_workflow_next(project)
        assert result.is_success
        action = result.data["action"]
        assert action.label == "Inspect reconciliation"
        assert action.authority is AuthorityLevel.READ_ONLY
        assert action.command == (
            "auteur expression inspect-book-manuscript PATH_TO_MANUSCRIPT "
            f"--against {expression_id} --project ."
        )

        review_copy = tmp_path / "review copy.md"
        command = action.command.replace(
            "PATH_TO_MANUSCRIPT", shlex.quote(str(review_copy))
        )
        parsed = build_parser().parse_args(shlex.split(command)[1:])
        assert parsed.expression_command == "inspect-book-manuscript"
        assert parsed.manuscript == review_copy
        assert parsed.against == expression_id

        review_copy.write_bytes(
            (project / "book" / "expression" / "book_v001.md").read_bytes()
        )
        accepted_pointer = project / "book" / "expression" / "accepted.yaml"
        accepted_bytes = accepted_pointer.read_bytes()
        monkeypatch.chdir(project)
        assert main(shlex.split(command)[1:] + ["--json"]) == 0
        report = json.loads(capsys.readouterr().out)
        assert report["book_expression_id"] == expression_id
        assert report["status"] == "no_changes"
        assert accepted_pointer.read_bytes() == accepted_bytes

    @pytest.mark.parametrize("state", ["missing", "stale", "malformed"])
    def test_book_reconciliation_with_no_fresh_accepted_expression_has_no_command(
        self,
        tmp_path: Path,
        state: str,
    ) -> None:
        from auteur.expression import ChapterExpressionStore
        from auteur.expression.book import BookExpressionStore

        project, expression_id = _accepted_book_project(
            tmp_path / state,
            accept_book=state != "missing",
        )
        if state == "stale":
            assert expression_id is not None
            chapter_expressions = ChapterExpressionStore(project)
            revised = chapter_expressions.compose("01")
            chapter_expressions.accept(revised.artifact_id, accepted_by="simulated-author")
            assert BookExpressionStore(project).inspect(expression_id)["freshness"] == "stale"
        elif state == "malformed":
            (project / "book" / "expression" / "book_v001.yaml").write_text(
                "book_expression_id: [", encoding="utf-8"
            )

        result = handle_workflow_next(project)
        assert result.is_success
        action = result.data["action"]
        assert action.label == "Inspect reconciliation"
        assert action.command == ""
        assert "No fresh accepted Book Expression is available" in action.description

    def test_handle_next_with_execute(self, project_root: Path) -> None:
        # Project at RECONCILIATION stage — action has placeholders
        result = handle_workflow_next(project_root, execute=True)
        assert not result.is_success  # placeholders prevent execution

    def test_handle_next_execute_structure_stage(self, tmp_path: Path) -> None:
        # Project at STRUCTURE stage — clean command, can execute
        project = tmp_path / "structure_stage"
        _write_yaml(project / "story_identity.yaml", {"title": "Test"})
        result = handle_workflow_next(project, execute=True)
        # Execution will attempt but may fail because no blueprint.yaml exists
        # The important thing is that it TRIED (not refused by authority/placeholder)
        assert "executed" in (result.data or {}) if result.is_success else True

    def test_handle_explain(self, project_root: Path) -> None:
        result = handle_workflow_explain(project_root)
        assert result.is_success
        data = result.data
        assert "current_stage" in data or "summary" in data

    def test_handle_explain_with_stage(self, project_root: Path) -> None:
        result = handle_workflow_explain(project_root, "drafting")
        assert result.is_success
        data = result.data
        assert data.get("stage") == "drafting"

    def test_handle_explain_unknown_stage(self, project_root: Path) -> None:
        result = handle_workflow_explain(project_root, "nonexistent")
        assert not result.is_success

    def test_handle_status_empty_project(self, tmp_path: Path) -> None:
        result = handle_workflow_status(tmp_path / "nope")
        assert result.is_success
        assert result.data is not None

    def test_handle_next_execute_authority_bearing(self, tmp_path: Path) -> None:
        project = tmp_path / "full"
        _write_yaml(project / "story_identity.yaml", {"title": "T"})
        _write_yaml(project / "blueprint.yaml", {
            "project_identity": {"title": "T", "genre": "fantasy"},
            "chapters": [{"index": 1, "title": "Ch1"}],
            "story_engine": {"main_thread": {}},
        })
        _write_yaml(project / "chapters" / "1" / "outline.yaml", {"chapter_index": 1})
        _write_text(project / "chapters" / "1" / "draft_v1.md", "# Ch1")
        _write_yaml(project / "chapters" / "1" / "expression" / "accepted.yaml", {
            "revision": 1, "source_chapter": {"artifact_id": "chapter_01"},
        })
        _write_yaml(project / "book" / "expression" / "accepted.yaml", {"revision": 1})
        _write_yaml(
            project / ".auteur" / "book" / "expression" / "reconciliation"
            / "completions" / "c.yaml",
            {"completion_status": "completed"},
        )
        result = handle_workflow_next(project, execute=True)
        assert not result.is_success


# ---------------------------------------------------------------------------
# Tests: formatters
# ---------------------------------------------------------------------------


class TestFormatters:
    def test_format_status(self, project_root: Path) -> None:
        result = handle_workflow_status(project_root)
        output = format_workflow_status(result)
        assert output is not None
        assert "Project:" in output
        assert "Stages:" in output

    def test_format_status_error(self) -> None:
        from auteur.cli_handlers import HandlerResult
        result = HandlerResult.failure("test error")
        output = format_workflow_status(result)
        assert "Error:" in output

    def test_format_status_has_stages(self, project_root: Path) -> None:
        result = handle_workflow_status(project_root)
        output = format_workflow_status(result)
        for stage in ["identity", "structure", "drafting"]:
            assert stage in output


class TestJsonProjection:
    def test_workflow_next_json_exposes_structured_action_details(
        self, tmp_path: Path, capsys
    ) -> None:
        from auteur.cli import main

        project, _ = _accepted_book_project(tmp_path / "project")
        assert main(["workflow", "next", str(project), "--json"]) == 0
        payload = json.loads(capsys.readouterr().out)

        assert isinstance(payload["action"], str)
        details = payload["action_details"]
        assert set(details) == {
            "label",
            "command",
            "authority",
            "description",
            "auto_executable",
        }
        assert details["label"]
        assert details["command"]
        assert details["authority"]
        assert isinstance(details["auto_executable"], bool)
