"""Tests for impact workflow integration — impact repair outranks unrelated work."""

from __future__ import annotations

from pathlib import Path

import yaml

from auteur.impact.analyzer import ImpactAnalyzer
from auteur.impact.models import ImpactSeverity


def _write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


class TestUnresolvedImpact:
    def test_has_unresolved_impact(self) -> None:
        """BLOCKED or RECONCILE impact should be detected as unresolved."""
        from auteur.impact.models import ArtifactRef, ImpactFinding
        analyzer = ImpactAnalyzer.__new__(ImpactAnalyzer)
        analyzer.project_root = Path(".")

        findings = [
            ImpactFinding(
                affected_artifact=ArtifactRef(artifact_id="ch1"),
                severity=ImpactSeverity.BLOCKED,
            )
        ]
        assert analyzer.has_unresolved_impact(findings)

    def test_no_unresolved_impact(self) -> None:
        """NONE or REVIEW impact should not be unresolved."""
        from auteur.impact.models import ArtifactRef, ImpactFinding
        analyzer = ImpactAnalyzer.__new__(ImpactAnalyzer)
        analyzer.project_root = Path(".")

        findings = [
            ImpactFinding(
                affected_artifact=ArtifactRef(artifact_id="ch1"),
                severity=ImpactSeverity.NONE,
            ),
            ImpactFinding(
                affected_artifact=ArtifactRef(artifact_id="ch2"),
                severity=ImpactSeverity.REVIEW,
            ),
        ]
        assert not analyzer.has_unresolved_impact(findings)

    def test_workflow_actions_generated(self) -> None:
        """Impact findings should generate workflow-compatible actions."""
        from auteur.impact.models import ArtifactRef, ImpactFinding
        analyzer = ImpactAnalyzer.__new__(ImpactAnalyzer)
        analyzer.project_root = Path(".")

        findings = [
            ImpactFinding(
                affected_artifact=ArtifactRef(artifact_id="ch1_expression"),
                severity=ImpactSeverity.REGENERATE_CANDIDATE,
                authority_required="candidate_generation",
                reason="Ch1 outline changed",
            )
        ]
        actions = analyzer.workflow_actions(findings)
        assert len(actions) == 1
        assert actions[0]["authority"] == "candidate_generation"
        assert "impact_finding_id" in actions[0]
        assert actions[0]["auto_executable"] is True

    def test_authority_bearing_actions_not_auto(self) -> None:
        """BLOCKED severity should not be auto-executable."""
        from auteur.impact.models import ArtifactRef, ImpactFinding
        analyzer = ImpactAnalyzer.__new__(ImpactAnalyzer)
        analyzer.project_root = Path(".")

        findings = [
            ImpactFinding(
                affected_artifact=ArtifactRef(artifact_id="book"),
                severity=ImpactSeverity.BLOCKED,
                authority_required="authority_bearing",
            )
        ]
        actions = analyzer.workflow_actions(findings)
        assert len(actions) == 1
        assert actions[0]["auto_executable"] is False

    def test_no_impact_preserves_normal_workflow(self) -> None:
        """With no impact, workflow should behave normally."""
        analyzer = ImpactAnalyzer.__new__(ImpactAnalyzer)
        analyzer.project_root = Path(".")

        actions = analyzer.workflow_actions([])
        assert len(actions) == 0


def test_workflow_recommendations_consume_typed_impact_findings(monkeypatch, tmp_path: Path) -> None:
    """Workflow adapts the typed result returned by ImpactAnalyzer."""
    import auteur.impact.analyzer as impact_analyzer
    from auteur.impact.models import (
        ArtifactRef,
        ImpactFinding,
        ImpactSeverity,
        PreservationStatus,
    )
    from auteur.workflow.rules import _recommend_impact_actions

    findings = [
        ImpactFinding(
            affected_artifact=ArtifactRef(artifact_id="chapter_01"),
            severity=ImpactSeverity.RECONCILE,
            preservation=PreservationStatus.PRESERVE_WITH_REVIEW,
        ),
        ImpactFinding(
            affected_artifact=ArtifactRef(artifact_id="scene_01_01"),
            severity=ImpactSeverity.REVIEW,
            preservation=PreservationStatus.PRESERVE,
        ),
    ]
    monkeypatch.setattr(impact_analyzer.ImpactAnalyzer, "analyze", lambda self: findings)

    actions = _recommend_impact_actions(tmp_path)

    assert [action.label for action in actions] == [
        "Resolve 1 impact finding(s)",
        "Review impact plan",
    ]


def test_impact_analyzer_resolves_current_scene_directory(tmp_path: Path) -> None:
    """Accepted Scene Realization paths use the current Chapter-owned directory."""
    from auteur.provenance import ArtifactStore

    scene = tmp_path / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    legacy_scene = tmp_path / "chapters" / "01" / "scene_01_02.yaml"
    _write_yaml(scene, {"id": "scene_01_01", "chapter_id": "chapter_01"})
    _write_yaml(legacy_scene, {"id": "scene_01_02", "chapter_id": "chapter_01"})
    ArtifactStore(tmp_path).accept(scene, "scene_realization")
    ArtifactStore(tmp_path).accept(legacy_scene, "scene_realization")

    analyzer = ImpactAnalyzer(tmp_path)
    graph = analyzer.build_graph()
    ref = graph.get_node("scene_01_01")
    assert ref is not None
    assert ref.file_path == "chapters/01/scenes/scene_01_01.yaml"
    legacy_ref = graph.get_node("scene_01_02")
    assert legacy_ref is not None
    assert legacy_ref.file_path == "chapters/01/scene_01_02.yaml"
    assert not any(
        change.artifact_ref is not None
        and change.artifact_ref.artifact_id in {"scene_01_01", "scene_01_02"}
        for change in analyzer.detect_changes(graph)
    )
