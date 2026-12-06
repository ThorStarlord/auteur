from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import yaml

from auteur.cli import main
from auteur.expression.book import BookExpressionStore
from auteur.expression.book_reconciliation import BookReconciliationStore
from auteur.identity import StoryIdentity
from auteur.series.productization import SeriesProductizationService
from auteur.series.vertical_slice_models import (
    ArtifactRef,
    BookDirection,
    RealizationCandidate,
    SeriesDirection,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService


FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "archive_of_lies_vertical_slice"
SERIES_INPUT = FIXTURE_ROOT / "series_direction.yaml"
BOOK_INPUT = FIXTURE_ROOT / "book_1_direction.yaml"
OUTCOME_INPUT = FIXTURE_ROOT / "book_1_outcome.yaml"


def _load_model(path: Path, model_type):
    return model_type.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def _prepare_series_project(project: Path, candidate_path: Path):
    service = SeriesVerticalSliceService(project)
    series_proposal = service.propose_series_direction(
        _load_model(SERIES_INPUT, SeriesDirection)
    )
    service.accept_series_direction(
        series_proposal.proposal_id, accepted_by="series-source-author"
    )
    book_direction = _load_model(BOOK_INPUT, BookDirection).model_copy(
        update={"book_number": 3}
    )
    book_proposal = service.propose_book_direction(book_direction)
    service.accept_book_direction(
        book_proposal.proposal_id, accepted_by="series-source-author"
    )
    candidate_path, source_record_path = (
        SeriesProductizationService(project).prepare_book_identity_candidate(
            3, candidate_path
        )
    )
    return service, candidate_path, source_record_path


def _accept_reconciled_book(book_project: Path, candidate_path: Path) -> bytes:
    from conftest import copy_bootstrap_template

    copy_bootstrap_template(book_project)
    assert main(
        [
            "identity",
            "accept-candidate",
            str(candidate_path),
            "--output",
            str(book_project / "story_identity.yaml"),
            "--keep-candidates",
        ]
    ) == 0

    identity_bytes = (book_project / "story_identity.yaml").read_bytes()
    StoryIdentity.from_yaml(book_project / "story_identity.yaml")

    book = BookExpressionStore(book_project).compose(
        ["chapter_01", "chapter_02"], title="The Lantern at Low Water"
    )
    BookExpressionStore(book_project).accept(book["book_expression_id"])
    reconciliation = BookReconciliationStore(book_project)
    manuscript = book_project / "book" / "expression" / "book_v001.md"
    edited = book_project / "edited-title.md"
    edited.write_text(
        manuscript.read_text(encoding="utf-8").replace(
            "The Lantern at Low Water", "The Lantern at Low Water (review)", 1
        ),
        encoding="utf-8",
    )
    inspection = reconciliation.inspect(edited, book["book_expression_id"])
    routed = reconciliation.route(inspection["inspection_id"])
    plan = reconciliation.plan(
        inspection["inspection_id"], routed["book_proposals"]
    )
    publication = reconciliation.publish(plan["plan_id"])
    candidate_id = publication["published_candidates"][0]
    reconciliation.decide_candidate(
        candidate_id, "rejected", "Keep the accepted Book title"
    )
    ok, recomposed = reconciliation.recompose_book_from_accepted_sources(
        publication["publication_id"]
    )
    assert ok
    ok, comparison = reconciliation.compare_book_recomposition(
        recomposed["recomposition_id"], manuscript
    )
    assert ok and comparison["summary"]["ready_for_acceptance"] is True
    reconciliation.accept_recomposed_book(
        comparison["comparison_id"], reason="Keep the accepted Book text"
    )
    return identity_bytes


def test_imported_book_source_flows_through_existing_series_owners(
    tmp_path: Path,
    capsys,
) -> None:
    series_project = tmp_path / "series-project"
    book_project = tmp_path / "separate-book-project"
    candidate_path = tmp_path / "identity-candidates" / "book-3.yaml"
    service, candidate_path, source_record_path = _prepare_series_project(
        series_project, candidate_path
    )
    accepted_identity = _accept_reconciled_book(book_project, candidate_path)
    assert hashlib.sha256(candidate_path.read_bytes()).digest() == hashlib.sha256(
        accepted_identity
    ).digest()

    book_files_before_import = {
        path.relative_to(book_project): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in book_project.rglob("*")
        if path.is_file()
    }
    assert main(
        [
            "series",
            "import-book-expression-source",
            str(series_project),
            "--book",
            "3",
            "--book-project",
            str(book_project),
            "--identity-candidate",
            str(candidate_path),
        ]
    ) == 0
    import_output = capsys.readouterr().out
    assert "Imported accepted Book 3 Expression reference" in import_output
    assert "does not accept a Series outcome" in import_output
    assert main(
        [
            "series",
            "import-book-expression-source",
            str(series_project),
            "--book",
            "3",
            "--book-project",
            str(book_project),
            "--identity-candidate",
            str(candidate_path),
        ]
    ) == 0
    capsys.readouterr()
    assert len(service.store.load_imported_book_expression_source_receipts(3)) == 1

    book_files_after_import = {
        path.relative_to(book_project): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in book_project.rglob("*")
        if path.is_file()
    }
    assert book_files_after_import == book_files_before_import
    assert source_record_path.is_file()

    accepted_book_pointer = yaml.safe_load(
        (book_project / "book" / "expression" / "accepted-book-pointer.yaml").read_text(
            encoding="utf-8"
        )
    )
    accepted_series_metadata = service.load_series_direction_metadata()
    accepted_book_metadata = service.load_book_direction_metadata(3)
    assert accepted_series_metadata is not None
    assert accepted_book_metadata is not None
    outcome = _load_model(OUTCOME_INPUT, RealizationCandidate).model_copy(
        update={
            "candidate_id": "book-3-imported-expression",
            "book_number": 3,
            "source_refs": [
                ArtifactRef(
                    artifact_id=accepted_book_metadata.artifact_id,
                    revision=accepted_book_metadata.revision,
                )
            ],
        }
    )
    outcome_path = tmp_path / "book-3-outcome.json"
    outcome_path.write_text(
        json.dumps(outcome.model_dump(mode="json"), indent=2), encoding="utf-8"
    )
    assert main(
        [
            "series",
            "journey",
            "propose-outcome",
            str(series_project),
            "--input",
            str(outcome_path),
            "--use-current-book-expression",
        ]
    ) == 0
    proposal_output = capsys.readouterr().out
    assert "project Book " + accepted_book_pointer["book_id"] in proposal_output
    assert accepted_book_pointer["accepted_book_expression_id"] in proposal_output
    assert accepted_book_pointer["acceptance_id"] in proposal_output

    assert main(
        [
            "series",
            "journey",
            "accept-outcome",
            str(series_project),
            outcome.candidate_id,
        ]
    ) == 0
    capsys.readouterr()
    accepted_outcomes = service.store.load_accepted_realization_bundles()
    assert len(accepted_outcomes) == 1
    accepted_source = accepted_outcomes[0][0].source_book_expression
    assert accepted_source is not None
    current_receipt = service.store.load_current_imported_book_expression_source(3)
    assert current_receipt is not None
    assert accepted_source.book_number == 3
    assert accepted_source.source_receipt_id == current_receipt.receipt_id
    assert accepted_source.book_id == accepted_book_pointer["book_id"]
    assert accepted_source.revision == accepted_book_pointer["current_revision"]
    assert accepted_source.expression_id == accepted_book_pointer[
        "accepted_book_expression_id"
    ]

    accepted_series = service.load_accepted_series_direction()
    assert accepted_series is not None
    revised_series = accepted_series.direction.model_copy(
        update={"title": "Archive of Lies: Revised"}
    )
    series_revision = service.propose_series_direction(revised_series)
    service.accept_series_direction(
        series_revision.proposal_id, accepted_by="series-source-author"
    )
    source_status = service._inspect_accepted_book_expression_source(
        accepted_source, realization_artifact_id=accepted_outcomes[0][0].artifact_id
    )
    assert source_status.currentness == "historical"
    with pytest.raises(ValueError, match="current Series source"):
        service.current_accepted_book_expression_ref(3)

    current_book_direction = _load_model(BOOK_INPUT, BookDirection).model_copy(
        update={"book_number": 3}
    )
    current_book_proposal = service.propose_book_direction(current_book_direction)
    service.accept_book_direction(
        current_book_proposal.proposal_id, accepted_by="series-source-author"
    )
    revised_candidate_path = tmp_path / "identity-candidates" / "book-3-current.yaml"
    SeriesProductizationService(series_project).prepare_book_identity_candidate(
        3, revised_candidate_path
    )
    assert main(
        [
            "series",
            "import-book-expression-source",
            str(series_project),
            "--book",
            "3",
            "--book-project",
            str(book_project),
            "--identity-candidate",
            str(revised_candidate_path),
        ]
    ) == 0
    capsys.readouterr()
    revised_receipt = service.store.load_current_imported_book_expression_source(3)
    assert revised_receipt is not None
    assert revised_receipt.receipt_id != current_receipt.receipt_id
    revised_source = service.current_accepted_book_expression_ref(3)
    assert revised_source.expression_id == accepted_source.expression_id
    assert revised_source.source_receipt_id == revised_receipt.receipt_id
    old_source_status = service._inspect_accepted_book_expression_source(
        accepted_source, realization_artifact_id=accepted_outcomes[0][0].artifact_id
    )
    assert old_source_status.currentness == "historical"
    assert {
        path.relative_to(book_project): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in book_project.rglob("*")
        if path.is_file()
    } == book_files_before_import


def test_import_rejects_candidate_changed_after_export_without_series_write(
    tmp_path: Path,
    capsys,
) -> None:
    series_project = tmp_path / "series-project"
    candidate_path = tmp_path / "identity-candidates" / "book-3.yaml"
    service, candidate_path, _source_record_path = _prepare_series_project(
        series_project, candidate_path
    )
    candidate_path.write_bytes(candidate_path.read_bytes() + b"\n")
    book_project = tmp_path / "separate-book-project"
    book_project.mkdir()

    assert main(
        [
            "series",
            "import-book-expression-source",
            str(series_project),
            "--book",
            "3",
            "--book-project",
            str(book_project),
            "--identity-candidate",
            str(candidate_path),
        ]
    ) == 1
    assert "does not match its source record" in capsys.readouterr().out
    assert service.store.load_imported_book_expression_source_receipts(3) == []


def test_import_keeps_an_earlier_local_outcome_pinned_as_historical(
    tmp_path: Path,
    capsys,
) -> None:
    from conftest import copy_bootstrap_template

    series_project = tmp_path / "series-project"
    copy_bootstrap_template(series_project)
    candidate_path = tmp_path / "identity-candidates" / "book-3.yaml"
    service, candidate_path, _source_record_path = _prepare_series_project(
        series_project, candidate_path
    )
    _accept_reconciled_book(series_project, candidate_path)
    local_source = service.current_accepted_book_expression_ref(3)
    assert local_source.source_receipt_id is None
    book_metadata = service.load_book_direction_metadata(3)
    assert book_metadata is not None
    local_outcome = _load_model(OUTCOME_INPUT, RealizationCandidate).model_copy(
        update={
            "candidate_id": "book-3-local-expression",
            "book_number": 3,
            "source_refs": [
                ArtifactRef(
                    artifact_id=book_metadata.artifact_id,
                    revision=book_metadata.revision,
                )
            ],
            "source_book_expression": local_source,
        }
    )
    service.propose_realization(local_outcome)
    service.accept_realization(
        local_outcome.candidate_id, accepted_by="series-source-author"
    )

    external_book_project = tmp_path / "external-book-project"
    _accept_reconciled_book(external_book_project, candidate_path)
    assert main(
        [
            "series",
            "import-book-expression-source",
            str(series_project),
            "--book",
            "3",
            "--book-project",
            str(external_book_project),
            "--identity-candidate",
            str(candidate_path),
        ]
    ) == 0
    capsys.readouterr()

    accepted_outcomes = service.store.load_accepted_realization_bundles()
    assert len(accepted_outcomes) == 1
    accepted_bundle = accepted_outcomes[0][0]
    assert accepted_bundle.candidate_id == local_outcome.candidate_id
    assert accepted_bundle.source_book_expression == local_source
    status = service._inspect_accepted_book_expression_source(
        local_source, realization_artifact_id=accepted_bundle.artifact_id
    )
    assert status.currentness == "historical"
    current_import = service.store.load_current_imported_book_expression_source(3)
    assert current_import is not None
    assert current_import.source.acceptance_id != local_source.acceptance_id
