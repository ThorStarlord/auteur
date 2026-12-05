from __future__ import annotations

from pathlib import Path

import yaml

from auteur.expression.book import BookExpressionStore
from auteur.publish import publish
from auteur.status import _suggest_command, gather_status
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


def test_missing_blueprint_suggestion_uses_supported_init_syntax(tmp_path: Path) -> None:
    suggestion = _suggest_command(tmp_path)

    assert suggestion is not None
    assert "auteur init <project_path> --from blueprint.yaml" in suggestion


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
