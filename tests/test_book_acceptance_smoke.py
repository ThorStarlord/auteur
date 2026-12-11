from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from auteur.expression.book import BookExpressionStore
from auteur.expression.book_reconciliation import BookReconciliationStore
from auteur.publish import PublishError, PublishingSnapshot, publish
from auteur.status import gather_status
from conftest import copy_bootstrap_template


def test_book_acceptance_minimal_supported_path(tmp_path: Path) -> None:
    """Smallest deterministic Book-acceptance path used to distinguish regression from suite runtime."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    copy_bootstrap_template(project)

    book_store = BookExpressionStore(project)
    book = book_store.compose(["chapter_01", "chapter_02"], title="Acceptance Sentinel")
    book_store.accept(book["book_expression_id"])

    accepted_markdown = project / "book" / "expression" / "book_v001.md"
    external = project / "external.md"
    external.write_bytes(accepted_markdown.read_bytes())
    edited = project / "external_separator_edit.md"
    edited.write_text(
        accepted_markdown.read_text(encoding="utf-8").replace("\n---\n", "\n***\n"),
        encoding="utf-8",
    )

    reconciliation = BookReconciliationStore(project)
    inspection = reconciliation.inspect(edited, book["book_expression_id"])
    routed = reconciliation.route(inspection["inspection_id"])
    assert routed["book_proposals"]
    plan = reconciliation.plan(
        inspection["inspection_id"],
        [routed["book_proposals"][0]],
    )
    publication = reconciliation.publish(plan["plan_id"])
    ok, recomposed = reconciliation.recompose_book_from_accepted_sources(publication["publication_id"])
    assert ok

    ok, comparison = reconciliation.compare_book_recomposition(
        recomposed["recomposition_id"],
        external,
    )
    assert ok
    assert comparison["summary"]["ready_for_acceptance"] is True

    ok, accepted = reconciliation.accept_recomposed_book(comparison["comparison_id"])
    assert ok
    assert accepted["accepted_book_revision"]["authority"] == "accepted"
    assert accepted["accepted_book_revision"]["canonical"] is True
    assert reconciliation.current_accepted_book_pointer()["current_revision"] == 2


def test_reconciled_book_title_is_accepted_published_and_projected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir(parents=True)
    copy_bootstrap_template(project)

    book_store = BookExpressionStore(project)
    book = book_store.compose(["chapter_01", "chapter_02"], title="The Spare Key")
    book_store.accept(book["book_expression_id"])
    external = project / "external.md"
    external.write_text(
        (project / "book" / "expression" / "book_v001.md")
        .read_text(encoding="utf-8")
        .replace("# The Spare Key", "# The Bowl Under the Lamp", 1),
        encoding="utf-8",
    )

    reconciliation = BookReconciliationStore(project)
    inspection = reconciliation.inspect(external, book["book_expression_id"])
    routed = reconciliation.route(inspection["inspection_id"])
    plan = reconciliation.plan(
        inspection["inspection_id"], routed["book_proposals"]
    )
    publication = reconciliation.publish(plan["plan_id"])
    candidate_id = publication["published_candidates"][0]
    ok, _ = reconciliation.decide_candidate(
        candidate_id,
        "approved",
        "The recurring lobby bowl is a clearer title image for this Book.",
    )
    assert ok
    ok, recomposed = reconciliation.recompose_book_from_accepted_sources(
        publication["publication_id"]
    )
    assert ok
    ok, comparison = reconciliation.compare_book_recomposition(
        recomposed["recomposition_id"], external
    )
    assert ok
    assert comparison["summary"]["exact_match"] is True
    ok, acceptance = reconciliation.accept_recomposed_book(
        comparison["comparison_id"],
        "Accepted after exact comparison of the title and both Chapters.",
    )
    assert ok
    ok, completion = reconciliation.complete_book_reconciliation(
        acceptance["acceptance_record"]["acceptance_id"]
    )
    assert ok
    accepted_revision = acceptance["accepted_book_revision"]
    pointer = reconciliation.current_accepted_book_pointer()
    assert completion["completion_record"]["accepted_book"]["content_hash"] == pointer["content_hash"]

    snapshot = PublishingSnapshot(project)
    assert snapshot._manifest["book_expression_id"] == accepted_revision["book_expression_id"]
    assert snapshot._manifest["revision"] == accepted_revision["revision"]
    assert snapshot.title == "The Bowl Under the Lamp"

    outputs = tmp_path / "exports"
    publish(project, formats=["html", "epub"], output_dir=outputs)
    run = yaml.safe_load(
        (project / ".auteur" / "publishing" / "latest.yaml").read_text(
            encoding="utf-8"
        )
    )
    assert run["source_book"]["book_expression_id"] == accepted_revision["book_expression_id"]
    assert run["source_book"]["revision"] == accepted_revision["revision"]
    assert "<title>The Bowl Under the Lamp</title>" in (outputs / "book.html").read_text(encoding="utf-8")

    status = gather_status(project)
    assert status["book"]["expression"] == "accepted (rev 2)"
    assert status["book"]["acceptances"] == 1
    assert status["book"]["completions"] == 1
    assert status["stages"]["assembly"]["complete"] is True
    assert status["reconciliation"]["status"] == "completed"
    assert status["book"]["publication"]["status"] == "published"

    from auteur.workflow.engine import WorkflowEngine

    workflow = WorkflowEngine(project).analyze()
    assert workflow.stages[3].is_complete
    assert workflow.current_stage != workflow.stages[3].stage
    assert not any(action.label == "Draft first chapter" for action in workflow.actions)

    pointer_path = project / "book" / "expression" / "accepted-book-pointer.yaml"
    pointer = yaml.safe_load(pointer_path.read_text(encoding="utf-8"))
    pointer["content_hash"] = "sha256:tampered"
    pointer_path.write_text(yaml.safe_dump(pointer), encoding="utf-8")
    with pytest.raises(PublishError, match="does not match its pointer"):
        PublishingSnapshot(project)
