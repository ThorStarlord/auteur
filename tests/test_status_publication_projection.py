from __future__ import annotations

import json
from pathlib import Path

import yaml

from auteur.expression.book import BookExpressionStore
from auteur.blueprint import StoryBlueprint
from auteur.cli_handlers import handle_accept
from auteur.expression.book_reconciliation import BookReconciliationStore
from auteur.publish import publish
from auteur.project import Project
from auteur.provenance import ArtifactStore
from auteur.status import _suggest_command, format_status, gather_status
from auteur.workflow.engine import WorkflowEngine
from auteur.workflow.rules import detect_stages
from conftest import copy_bootstrap_template


def _make_accepted_book(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir(parents=True)
    copy_bootstrap_template(project)
    store = BookExpressionStore(project)
    book = store.compose(
        ["chapter_01", "chapter_02"], title="The Lantern at Low Water"
    )
    store.accept(book["book_expression_id"])
    return project


def _make_proposed_book(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir(parents=True)
    copy_bootstrap_template(project)
    BookExpressionStore(project).compose(
        ["chapter_01", "chapter_02"], title="The Lantern at Low Water"
    )
    return project


def test_missing_identity_suggestion_starts_story_discovery(tmp_path: Path) -> None:
    suggestion = _suggest_command(tmp_path)

    assert suggestion == f"auteur story-discovery start --project {tmp_path}"


def test_missing_identity_suggestion_precedes_book_assembly(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "blueprint.yaml").write_text(
        "chapters: [chapter_01, chapter_02]\n", encoding="utf-8"
    )
    for chapter in ("01", "02"):
        accepted = project / "chapters" / chapter / "expression" / "accepted.yaml"
        accepted.parent.mkdir(parents=True, exist_ok=True)
        accepted.write_text("lifecycle: accepted\n", encoding="utf-8")

    suggestion = _suggest_command(project)

    assert suggestion == f"auteur story-discovery start --project {project}"


def test_status_reports_proposed_book_expression_without_claiming_acceptance(
    tmp_path: Path,
) -> None:
    project = _make_proposed_book(tmp_path)

    status = gather_status(project)

    assert status["book"]["expression"] == "proposed (rev 1)"
    assert status["book"]["manuscript"] == "candidate (book_v001.md)"
    assert status["book"]["proposal"] == {
        "expression_id": "book_01:expression_v001",
        "revision": 1,
        "freshness": "fresh",
        "manuscript": "book_v001.md",
    }
    assert status["book"]["accepted"] is False
    assert status["stages"]["assembly"]["complete"] is False
    assert "Proposal: rev 1 (fresh), candidate: book_v001.md" in format_status(
        status
    )


def test_non_mapping_proposal_cannot_hide_an_accepted_book(tmp_path: Path) -> None:
    project = _make_accepted_book(tmp_path)
    (project / "book" / "expression" / "book_v999.yaml").write_text(
        "- orphan", encoding="utf-8"
    )
    book = gather_status(project)["book"]
    assert book["accepted"] is True
    assert book["proposal"] is None
def test_fresh_book_proposal_routes_status_to_workflow_next(
    tmp_path: Path,
) -> None:
    project = _make_proposed_book(tmp_path)

    status = gather_status(project)

    assert status["suggested_command"] == f"auteur workflow next {project}"


def test_status_preserves_accepted_book_while_reporting_new_proposal(
    tmp_path: Path,
) -> None:
    project = _make_accepted_book(tmp_path)
    proposed = BookExpressionStore(project).compose(
        ["chapter_01", "chapter_02"], title="A Different Lantern"
    )

    status = gather_status(project)

    assert status["book"]["expression"] == "accepted (rev 1)"
    assert status["book"]["accepted"] is True
    assert status["book"]["proposal"] == {
        "expression_id": proposed["book_expression_id"],
        "revision": 2,
        "freshness": "fresh",
        "manuscript": "book_v002.md",
    }
    assert status["stages"]["assembly"]["complete"] is True


def test_status_reports_proposed_book_freshness_from_current_sources(
    tmp_path: Path,
) -> None:
    project = _make_proposed_book(tmp_path)
    (project / "book" / "structure.yaml").write_text(
        "book_id: book_01\nchapters:\n  - chapter_02\n  - chapter_01\n",
        encoding="utf-8",
    )

    status = gather_status(project)

    assert status["book"]["proposal"]["freshness"] == "stale"


def test_status_counts_current_structure_diagnostic_reports(tmp_path: Path) -> None:
    project = tmp_path / "project"
    report = project / "structure" / "diagnostics" / "structure_report.json"
    report.parent.mkdir(parents=True)
    report.write_text(
        json.dumps(
            {
                "diagnostics": [
                    {"severity": "error"},
                    {"severity": "warning"},
                    {"severity": "warning"},
                    {"severity": "info"},
                ]
            }
        ),
        encoding="utf-8",
    )

    status = gather_status(project)

    assert status["structure_diagnostics"] == {
        "errors": 1,
        "warnings": 2,
        "total": 4,
    }
    assert status["stages"]["structure"]["detail"] == "1 errors, 2 warnings"


def test_status_reports_a_current_local_publication(tmp_path: Path) -> None:
    project = _make_accepted_book(tmp_path)
    publish(project, formats=["html", "epub"], output_dir=tmp_path / "exports")

    status = gather_status(project)

    assert status["book"]["publication"]["status"] == "published"
    assert status["book"]["publication"]["formats"] == ["html", "epub"]
    assert status["book"]["publication"]["created_at"]
    assert status["stages"]["publishing"]["complete"] is True
    assert "html" in status["stages"]["publishing"]["detail"]
    assert "epub" in status["stages"]["publishing"]["detail"]


def test_status_has_no_current_stage_when_completed_journey_is_complete(
    tmp_path: Path,
) -> None:
    project = tmp_path / "completed-project"
    project.mkdir()
    copy_bootstrap_template(project)
    blueprint_path = project / "blueprint.yaml"
    blueprint = yaml.safe_load(blueprint_path.read_text(encoding="utf-8"))
    blueprint["structure"]["estimated_chapters"] = 2
    blueprint_path.write_text(
        yaml.safe_dump(blueprint, sort_keys=False),
        encoding="utf-8",
    )
    ArtifactStore(project).accept(blueprint_path, "blueprint")

    book_store = BookExpressionStore(project)
    book = book_store.compose(
        ["chapter_01", "chapter_02"],
        title="The Bowl Under the Lamp",
    )
    book_store.accept(book["book_expression_id"])
    external = project / "external-title-change.md"
    external.write_text(
        (project / "book" / "expression" / "book_v001.md")
        .read_text(encoding="utf-8")
        .replace("# The Bowl Under the Lamp", "# A Lamp Left Burning", 1),
        encoding="utf-8",
    )

    reconciliation = BookReconciliationStore(project)
    inspection = reconciliation.inspect(external, book["book_expression_id"])
    routed = reconciliation.route(inspection["inspection_id"])
    plan = reconciliation.plan(inspection["inspection_id"], routed["book_proposals"])
    publication = reconciliation.publish(plan["plan_id"])
    candidate_id = publication["published_candidates"][0]
    ok, _decision = reconciliation.decide_candidate(
        candidate_id,
        "approved",
        "The revised title reflects the Book's accepted central image.",
    )
    assert ok
    ok, recomposed = reconciliation.recompose_book_from_accepted_sources(
        publication["publication_id"]
    )
    assert ok
    ok, comparison = reconciliation.compare_book_recomposition(
        recomposed["recomposition_id"],
        external,
    )
    assert ok
    ok, acceptance = reconciliation.accept_recomposed_book(
        comparison["comparison_id"],
        "The completed Book and external title match.",
    )
    assert ok
    ok, _completion = reconciliation.complete_book_reconciliation(
        acceptance["acceptance_record"]["acceptance_id"]
    )
    assert ok
    publish(project, formats=["html", "epub"], output_dir=tmp_path / "exports")

    status = gather_status(project)
    workflow = WorkflowEngine(project).analyze()

    assert all(stage["complete"] for stage in status["stages"].values())
    assert workflow.current_stage is None
    assert status["current_stage"] is None


def test_status_reasoning_stage_matches_workflow_after_accepted_chapters(
    tmp_path: Path,
) -> None:
    project = _make_accepted_book(tmp_path)
    (project / "blueprint.yaml").write_text(
        yaml.safe_dump(
            {
                "project_identity": {"title": "Test", "genre": "mystery"},
                "chapters": [{"index": 1}, {"index": 2}],
                "structure": {"estimated_chapters": 2},
            }
        ),
        encoding="utf-8",
    )

    status = gather_status(project)
    workflow_reasoning = next(
        stage for stage in detect_stages(project, status=status)
        if stage.stage.value == "reasoning"
    )

    assert workflow_reasoning.is_complete is True
    assert status["stages"]["reasoning"]["complete"] is True


def test_status_marks_publication_stale_after_book_changes(tmp_path: Path) -> None:
    project = _make_accepted_book(tmp_path)
    publish(project, formats=["html"], output_dir=tmp_path / "exports")
    store = BookExpressionStore(project)
    updated = store.compose(
        ["chapter_01", "chapter_02"], title="The Key Returned"
    )
    store.accept(updated["book_expression_id"])

    status = gather_status(project)

    assert status["book"]["publication"]["status"] == "stale"
    assert status["stages"]["publishing"]["complete"] is False


def test_status_marks_publication_stale_when_output_changes(tmp_path: Path) -> None:
    project = _make_accepted_book(tmp_path)
    publish(project, formats=["html"], output_dir=tmp_path / "exports")
    run = yaml.safe_load(
        (project / ".auteur" / "publishing" / "latest.yaml").read_text(
            encoding="utf-8"
        )
    )
    output = Path(run["renderers"][0]["output_path"])
    output.write_text("changed after publication", encoding="utf-8")

    status = gather_status(project)

    assert status["book"]["publication"]["status"] == "stale"
    assert status["stages"]["publishing"]["complete"] is False


def test_book_reconciliation_reports_existing_inspection(tmp_path: Path) -> None:
    project = _make_accepted_book(tmp_path)
    inspections = project / "book" / "expression" / "reconciliation" / "inspections"
    inspections.mkdir(parents=True)
    (inspections / "inspection_001.yaml").write_text(
        "inspection_id: inspection_001\n", encoding="utf-8"
    )

    status = gather_status(project)

    assert status["reconciliation"]["status"] == "inspected"
    assert status["stages"]["reconciliation"]["complete"] is False


def test_current_reconciliation_takes_precedence_over_legacy_completion(
    tmp_path: Path,
) -> None:
    project = _make_accepted_book(tmp_path)
    current = (
        project / "book" / "expression" / "reconciliation"
        / "inspections" / "inspection_current.yaml"
    )
    current.parent.mkdir(parents=True, exist_ok=True)
    current.write_text("inspection_id: inspection_current\n", encoding="utf-8")

    legacy_completion = (
        project / ".auteur" / "book" / "expression" / "reconciliation"
        / "completions" / "completion_legacy.yaml"
    )
    legacy_completion.parent.mkdir(parents=True, exist_ok=True)
    legacy_completion.write_text(
        "completion_id: completion_legacy\n", encoding="utf-8"
    )

    status = gather_status(project)

    assert status["book"]["completions"] == 0
    assert status["reconciliation"]["status"] == "inspected"
    assert status["stages"]["reconciliation"]["complete"] is False
    assert status["suggested_command"] is not None


def test_status_reports_legacy_accepted_chapter_prose_without_claiming_expression(
    tmp_path: Path,
) -> None:
    project_path = tmp_path / "legacy-chapter-project"
    blueprint = StoryBlueprint.from_yaml(
        Path(__file__).parents[1] / "examples" / "sample_blueprint.yaml"
    )
    project = Project.init(project_path, blueprint)
    project.write_outline(
        1,
        {"chapter_summary": "A bounded test is proposed.", "estimated_chapter_tension": 3},
    )
    project.write_draft(1, 1, "The reference remained unknown.\n")

    acceptance = handle_accept(Project.load(project_path), 1)
    assert acceptance.is_success

    status = gather_status(project_path)
    chapter = status["chapters"][0]
    assert chapter["expression"] == "missing"
    assert chapter["prose"] == "accepted"
    assert status["stages"]["realization"]["complete"] is False
    assert status["stages"]["drafting"]["complete"] is True
    assert status["suggested_command"] == (
        f"auteur story-discovery start --project {project_path}"
    )

    output = format_status(status)
    assert "prose accepted" in output
    assert "expression missing" in output
    assert f"{status['blueprint']['planned_chapters']} chapters planned" in output


def test_status_does_not_treat_unowned_final_prose_as_accepted(
    tmp_path: Path,
) -> None:
    project_path = tmp_path / "unverified-final-project"
    blueprint = StoryBlueprint.from_yaml(
        Path(__file__).parents[1] / "examples" / "sample_blueprint.yaml"
    )
    project = Project.init(project_path, blueprint)
    project.write_final(1, "A file exists without an acceptance event.\n")

    status = gather_status(project_path)

    assert status["chapters"][0]["prose"] == "unverified"
    assert status["stages"]["drafting"]["complete"] is True


def test_status_does_not_reuse_old_acceptance_after_final_prose_changes(
    tmp_path: Path,
) -> None:
    project_path = tmp_path / "changed-final-project"
    blueprint = StoryBlueprint.from_yaml(
        Path(__file__).parents[1] / "examples" / "sample_blueprint.yaml"
    )
    project = Project.init(project_path, blueprint)
    project.write_draft(1, 1, "The accepted version.\n")
    assert handle_accept(Project.load(project_path), 1).is_success
    (project_path / "chapters" / "01" / "final.md").write_text(
        "A later pipeline or file write replaced it.\n", encoding="utf-8"
    )

    status = gather_status(project_path)

    assert status["chapters"][0]["prose"] == "unverified"


def test_reconciliation_status_selects_latest_completion_by_timestamp(
    tmp_path: Path,
) -> None:
    project = _make_accepted_book(tmp_path)
    completions = (
        project
        / "book"
        / "expression"
        / "reconciliation"
        / "completions"
    )
    completions.mkdir(parents=True)
    (completions / "completion_z_older.yaml").write_text(
        "completion_id: completion_z_older\n"
        "completed_at: '2026-12-01T12:00:00+00:00'\n",
        encoding="utf-8",
    )
    (completions / "completion_a_newer.yaml").write_text(
        "completion_id: completion_a_newer\n"
        "completed_at: '2026-12-05T12:00:00+00:00'\n",
        encoding="utf-8",
    )

    status = gather_status(project)

    assert status["reconciliation"]["completion"] == "completion_a_newer"
