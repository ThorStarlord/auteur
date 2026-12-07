"""Tests for workflow rules — stage detection, blockers, recommendations."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from auteur.workflow.models import (
    BlockerCategory,
    WorkflowStage,
)
from auteur.workflow.rules import (
    collect_blockers,
    current_stage,
    detect_stages,
    recommend_actions,
)


def _write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def _write_text(path: Path, content: str = "content") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def empty_project(tmp_path: Path) -> Path:
    return tmp_path / "empty"


@pytest.fixture
def identity_project(tmp_path: Path) -> Path:
    root = tmp_path / "identity_only"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    return root


@pytest.fixture
def blueprint_project(tmp_path: Path) -> Path:
    root = tmp_path / "blueprint_only"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "fantasy"},
        "chapters": [],
    })
    return root


@pytest.fixture
def outline_project(tmp_path: Path) -> Path:
    root = tmp_path / "with_outlines"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "fantasy"},
        "chapters": [{"index": 1, "title": "Ch1"}],
    })
    _write_yaml(root / "chapters" / "1" / "outline.yaml", {"chapter_index": 1})
    return root


@pytest.fixture
def drafting_project(tmp_path: Path) -> Path:
    root = tmp_path / "drafting"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "fantasy"},
        "chapters": [{"index": 1, "title": "Ch1"}],
    })
    _write_yaml(root / "chapters" / "1" / "outline.yaml", {"chapter_index": 1})
    _write_text(root / "chapters" / "1" / "draft_v1.md", "# Chapter 1")
    return root


@pytest.fixture
def accepted_project(tmp_path: Path) -> Path:
    root = tmp_path / "accepted"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "fantasy"},
        "chapters": [{"index": 1, "title": "Ch1"}],
    })
    _write_yaml(root / "chapters" / "1" / "outline.yaml", {"chapter_index": 1})
    _write_text(root / "chapters" / "1" / "draft_v1.md", "# Chapter 1")
    _write_yaml(root / "chapters" / "1" / "expression" / "accepted.yaml", {
        "revision": 1, "source_chapter": {"artifact_id": "chapter_01"},
    })
    return root


@pytest.fixture
def reconciled_project(tmp_path: Path) -> Path:
    root = tmp_path / "reconciled"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "fantasy"},
        "chapters": [{"index": 1, "title": "Ch1"}],
    })
    _write_yaml(root / "chapters" / "1" / "outline.yaml", {"chapter_index": 1})
    _write_text(root / "chapters" / "1" / "draft_v1.md", "# Chapter 1")
    _write_yaml(root / "chapters" / "1" / "expression" / "accepted.yaml", {
        "revision": 1, "source_chapter": {"artifact_id": "chapter_01"},
    })
    _write_yaml(
        root / ".auteur" / "book" / "expression" / "reconciliation"
        / "completions" / "completion_001.yaml",
        {"completion_status": "completed"},
    )
    _write_yaml(root / "book" / "expression" / "accepted.yaml", {"revision": 1})
    return root


# ---------------------------------------------------------------------------
# Tests: detect_stages
# ---------------------------------------------------------------------------


class TestDetectStages:
    def test_empty_project(self, empty_project: Path) -> None:
        stages = detect_stages(empty_project)
        assert len(stages) == 9
        assert stages[0].stage == WorkflowStage.IDENTITY
        assert not stages[0].is_complete

    def test_identity_present(self, identity_project: Path) -> None:
        stages = detect_stages(identity_project)
        assert stages[0].is_complete
        assert not stages[1].is_complete  # blueprint missing

    def test_blueprint_present(self, blueprint_project: Path) -> None:
        stages = detect_stages(blueprint_project)
        assert stages[0].is_complete
        assert stages[1].is_complete

    def test_outlines_present(self, outline_project: Path) -> None:
        stages = detect_stages(outline_project)
        assert stages[0].is_complete
        assert stages[1].is_complete
        assert stages[2].is_complete  # realization

    def test_drafting_stage(self, drafting_project: Path) -> None:
        stages = detect_stages(drafting_project)
        assert stages[3].is_complete  # drafting

    def test_reasoning_stage(self, accepted_project: Path) -> None:
        stages = detect_stages(accepted_project)
        assert stages[4].is_complete  # reasoning (has accepted)
        assert current_stage(stages) == WorkflowStage.RECONCILIATION

    def test_reconciled_stage(self, reconciled_project: Path) -> None:
        stages = detect_stages(reconciled_project)
        assert stages[4].is_complete  # reasoning
        assert stages[5].is_complete  # reconciliation


# ---------------------------------------------------------------------------
# Tests: current_stage
# ---------------------------------------------------------------------------


class TestCurrentStage:
    def test_empty(self, empty_project: Path) -> None:
        stages = detect_stages(empty_project)
        assert current_stage(stages) == WorkflowStage.IDENTITY

    def test_identity_only(self, identity_project: Path) -> None:
        stages = detect_stages(identity_project)
        assert current_stage(stages) == WorkflowStage.STRUCTURE

    def test_blueprint(self, blueprint_project: Path) -> None:
        stages = detect_stages(blueprint_project)
        assert current_stage(stages) == WorkflowStage.REALIZATION

    def test_outline(self, outline_project: Path) -> None:
        stages = detect_stages(outline_project)
        assert current_stage(stages) == WorkflowStage.DRAFTING

    def test_all_complete(self, reconciled_project: Path) -> None:
        stages = detect_stages(reconciled_project)
        # Last 3 stages (acceptance, assembly, publishing) may be incomplete
        cs = current_stage(stages)
        assert cs is not None

    def test_reconciled_reasoning_done(self, reconciled_project: Path) -> None:
        stages = detect_stages(reconciled_project)
        assert stages[4].is_complete  # reasoning
        assert stages[5].is_complete  # reconciliation


# ---------------------------------------------------------------------------
# Tests: collect_blockers
# ---------------------------------------------------------------------------


class TestCollectBlockers:
    def test_empty_project_blockers(self, empty_project: Path) -> None:
        stages = detect_stages(empty_project)
        blockers = collect_blockers(stages)
        assert len(blockers) >= 1
        assert any(b.category == BlockerCategory.MISSING_PREREQUISITE for b in blockers)

    def test_identity_project_no_identity_blocker(self, identity_project: Path) -> None:
        stages = detect_stages(identity_project)
        blockers = collect_blockers(stages)
        id_blockers = [b for b in blockers if b.artifact == "story_identity.yaml"]
        assert len(id_blockers) == 0  # identity present, no blocker

    def test_blueprint_project_no_struct_blocker(self, blueprint_project: Path) -> None:
        stages = detect_stages(blueprint_project)
        blockers = collect_blockers(stages)
        bp_blockers = [b for b in blockers if b.artifact == "blueprint.yaml"]
        assert len(bp_blockers) == 0


# ---------------------------------------------------------------------------
# Tests: recommend_actions
# ---------------------------------------------------------------------------


class TestRecommendActions:
    def test_empty_project(self, empty_project: Path) -> None:
        stages = detect_stages(empty_project)
        actions = recommend_actions(stages)
        assert len(actions) >= 1
        assert actions[0].label == "Discover story direction"
        assert "story-discovery run" in actions[0].command

    def test_identity_stage(self, identity_project: Path) -> None:
        stages = detect_stages(identity_project)
        actions = recommend_actions(stages)
        assert any("Blueprint" in a.label or "blueprint" in a.command for a in actions)

    def test_blueprint_stage(self, blueprint_project: Path) -> None:
        stages = detect_stages(blueprint_project)
        actions = recommend_actions(stages)
        assert any("outline" in a.label.lower() or "cartographer" in a.command for a in actions)

    def test_blueprint_stage_cartographer_action_matches_cli(self, blueprint_project: Path) -> None:
        import shlex

        from auteur.cli_parser import build_parser

        stages = detect_stages(blueprint_project)
        action = next(a for a in recommend_actions(stages) if a.label == "Compile chapter outlines")

        args = build_parser().parse_args(shlex.split(action.command)[1:])

        assert args.command == "cartographer"
        assert args.cartographer_command == "compile"
        assert args.blueprint == Path("blueprint.yaml")
        assert args.output == Path("cartographer_outline.yaml")

    def test_outline_stage(self, outline_project: Path) -> None:
        stages = detect_stages(outline_project)
        actions = recommend_actions(stages)
        assert any("Draft" in a.label for a in actions)

    def test_partially_accepted_planned_book_routes_to_next_chapter(self, tmp_path: Path) -> None:
        from auteur.status import gather_status

        from auteur.workflow.models import WorkflowStage

        root = tmp_path / "partial_book"
        _write_yaml(root / "story_identity.yaml", {"title": "Test"})
        _write_yaml(root / "blueprint.yaml", {
            "project_identity": {"title": "Test", "genre": "mystery"},
            "chapters": [],
            "structure": {"estimated_chapters": 3},
        })
        _write_yaml(root / "chapters" / "01" / "expression" / "accepted.yaml", {
            "revision": 1, "source_chapter": {"artifact_id": "chapter_01"},
        })
        _write_yaml(root / "chapters" / "01" / "outline.yaml", {"chapter_index": 1})
        _write_text(root / "chapters" / "01" / "draft_v1.md", "# Chapter 1")

        status = gather_status(root)
        stages = detect_stages(root, status=status)
        actions = recommend_actions(stages, status=status, project_root=root)

        assert status["stages"]["reasoning"]["complete"] is False
        assert current_stage(stages) == WorkflowStage.REASONING
        assert not stages[5].is_complete
        assert not any(
            blocker.category == BlockerCategory.UNRESOLVED_RECONCILIATION
            for blocker in stages[5].blockers
        )
        assert actions[0].label == "Continue with Chapter 2"
        assert actions[0].command == "auteur plan render blueprint.yaml 2"


    def test_all_complete_no_actions(self) -> None:
        from auteur.workflow.models import StageProgress, WorkflowStage
        stages = [
            StageProgress(stage=s, is_complete=True)
            for s in WorkflowStage
        ]
        actions = recommend_actions(stages)
        assert len(actions) == 1
        assert "complete" in actions[0].label.lower()


    def test_impact_actions_with_project_root(self, empty_project: Path) -> None:
        """_recommend_impact_actions should return empty for a fresh project."""
        from auteur.workflow.rules import _recommend_impact_actions
        actions = _recommend_impact_actions(empty_project)
        assert isinstance(actions, list)
        # Fresh project should have no impact findings
        assert len(actions) == 0

    def test_impact_actions_none_project_root(self) -> None:
        """_recommend_impact_actions should return empty when project_root is None."""
        from auteur.workflow.rules import _recommend_impact_actions
        actions = _recommend_impact_actions(None)
        assert actions == []


def _book_workflow_project(tmp_path: Path) -> Path:
    root = tmp_path / "book_workflow"
    _write_yaml(root / "story_identity.yaml", {"title": "Test"})
    _write_yaml(root / "blueprint.yaml", {
        "project_identity": {"title": "Test", "genre": "mystery"},
        "chapters": [{"index": 1, "title": "Chapter 1"}],
    })
    _write_yaml(root / "chapters" / "01" / "outline.yaml", {"chapter_index": 1})
    _write_text(root / "chapters" / "01" / "draft_v1.md", "# Chapter 1")
    _write_yaml(root / "chapters" / "01" / "expression" / "accepted.yaml", {
        "revision": 1, "source_chapter": {"artifact_id": "chapter_01"},
    })
    _write_yaml(root / "book" / "expression" / "accepted.yaml", {"revision": 1})
    return root


def test_new_book_acceptance_routes_to_completion_with_real_acceptance_id(tmp_path: Path) -> None:
    import shlex

    from auteur.cli_parser import build_parser
    from auteur.workflow.models import WorkflowStage

    root = _book_workflow_project(tmp_path)
    acceptance_id = "book_acceptance_1234567890abcdef1234567890abcdef"
    _write_yaml(
        root / "book" / "expression" / "reconciliation" / "acceptances" / f"{acceptance_id}.yaml",
        {"acceptance_id": acceptance_id},
    )
    _write_yaml(
        root / "book" / "expression" / "accepted-book-pointer.yaml",
        {"acceptance_id": acceptance_id},
    )
    status = {
        "blocks": [],
        "blueprint": {"planned_chapters": 1},
        "chapters": [{"chapter_id": "chapter_01", "expression": "accepted (rev 1)"}],
        "book": {
            "accepted": True,
            "acceptances": 1,
            "publication": {"status": "not_published", "formats": []},
        },
        # The status projection truncates IDs for display; the current pointer
        # remains the source for the complete owner ID used by the command.
        "reconciliation": {"status": "accepted", "acceptance": acceptance_id[:32]},
    }

    stages = detect_stages(root, status=status)
    actions = recommend_actions(stages, status=status, project_root=root)

    assert current_stage(stages) == WorkflowStage.ASSEMBLY
    action = next(action for action in actions if action.label == "Complete assembly")
    assert acceptance_id in action.command
    parsed = build_parser().parse_args(shlex.split(action.command)[1:])
    assert parsed.expression_command == "complete-book-reconciliation"
    assert parsed.acceptance_id == acceptance_id


def test_completed_and_published_book_has_no_stale_assembly_action(tmp_path: Path) -> None:
    root = _book_workflow_project(tmp_path)
    _write_yaml(
        root / "book" / "expression" / "reconciliation" / "completions" / "book_completion_001.yaml",
        {"completion_id": "book_completion_001"},
    )
    status = {
        "blocks": [],
        "blueprint": {"planned_chapters": 1},
        "chapters": [{"chapter_id": "chapter_01", "expression": "accepted (rev 1)"}],
        "book": {
            "accepted": True,
            "acceptances": 1,
            "publication": {"status": "published", "formats": ["html", "epub"]},
        },
        "reconciliation": {"status": "completed", "completion": "book_completion_001"},
    }

    stages = detect_stages(root, status=status)
    actions = recommend_actions(stages, status=status, project_root=root)

    assert current_stage(stages) is None
    assert all(stage.is_complete for stage in stages)
    assert not any(action.label == "Complete assembly" for action in actions)
    assert not any("publishing release" in action.command for action in actions)


def test_unpublished_book_recommends_local_html_epub_command(tmp_path: Path) -> None:
    import shlex

    from auteur.cli_parser import build_parser
    from auteur.workflow.models import StageProgress, WorkflowStage

    stages = [
        StageProgress(stage=stage, is_complete=True)
        for stage in WorkflowStage
    ]
    stages[-1].is_complete = False
    status = {
        "book": {"publication": {"status": "not_published", "formats": []}},
    }

    action = next(
        action
        for action in recommend_actions(stages, status=status)
        if action.label == "Export accepted Book locally"
    )
    parsed = build_parser().parse_args(shlex.split(action.command)[1:])

    assert parsed.command == "publish"
    assert parsed.format == "html,epub"
