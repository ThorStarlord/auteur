from __future__ import annotations

from pathlib import Path

import yaml

from auteur.cli import main
from auteur.expression.book import BookExpressionStore
from auteur.expression.book_acceptance import BookAcceptanceStore
from auteur.expression.book_reconciliation import BookReconciliationStore
from auteur.identity import StoryIdentity
from auteur.series.vertical_slice_models import (
    ArtifactRef,
    BookDirection,
    DirectionCommitment,
    RealizationCandidate,
    SeriesDirection,
    StateTransition,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService
from conftest import copy_bootstrap_template


def _accept_book_expression(
    project: Path,
    *,
    draft_title: str,
    accepted_title: str,
) -> dict:
    if not (project / "bible.json").exists():
        copy_bootstrap_template(project)

    book_store = BookExpressionStore(project)
    book = book_store.compose(
        ["chapter_01", "chapter_02"], title=draft_title
    )
    acceptance_store = BookAcceptanceStore(project)
    if acceptance_store.load_accepted_book_pointer() is None:
        book_store.accept(book["book_expression_id"])

    source_text = book_store._path(book["revision"], "md").read_text(
        encoding="utf-8"
    )
    external_text = source_text.replace(
        f"# {draft_title}", f"# {accepted_title}", 1
    )
    external = project / "series-book-source.md"
    external.write_text(external_text, encoding="utf-8")

    reconciliation = BookReconciliationStore(project)
    inspection = reconciliation.inspect(
        external, book["book_expression_id"]
    )
    routed = reconciliation.route(inspection["inspection_id"])
    plan = reconciliation.plan(
        inspection["inspection_id"], routed["book_proposals"]
    )
    publication = reconciliation.publish(plan["plan_id"])
    for candidate_id in publication["published_candidates"]:
        ok, decision = reconciliation.decide_candidate(
            candidate_id,
            "approved",
            "The accepted Book title identifies this manuscript.",
        )
        assert ok, decision
    ok, recomposition = reconciliation.recompose_book_from_accepted_sources(
        publication["publication_id"]
    )
    assert ok, recomposition
    ok, comparison = reconciliation.compare_book_recomposition(
        recomposition["recomposition_id"], external
    )
    assert ok, comparison
    ok, acceptance = reconciliation.accept_recomposed_book(
        comparison["comparison_id"],
        "Accepted after exact comparison of the Book source.",
    )
    assert ok, acceptance
    reconciliation.complete_book_reconciliation(
        acceptance["acceptance_record"]["acceptance_id"]
    )

    pointer = acceptance_store.load_accepted_book_pointer()
    assert pointer is not None
    return pointer


def _prepare_series_book_one(
    project: Path, book_title: str
) -> tuple[SeriesVerticalSliceService, ArtifactRef]:
    service = SeriesVerticalSliceService(project)
    series = SeriesDirection(
        series_id="lantern-harbor",
        title="The Harbor Lights",
        series_type="ongoing",
        promise="Each rescue changes who may keep the harbor's records.",
        pressure="Rising water and divided authority make every warning costly.",
        open_question="Can mercy preserve accountability as the harbor grows?",
        commitments=[
            DirectionCommitment(
                commitment_id="public-safety",
                statement="Keep the beacon available for safe passage.",
                scope="series",
            )
        ],
    )
    series_proposal = service.propose_series_direction(series)
    service.accept_series_direction(
        series_proposal.proposal_id, accepted_by="simulated-author"
    )

    identity = StoryIdentity.model_validate(
        yaml.safe_load(
            (project / "story_identity.yaml").read_text(encoding="utf-8")
        )
    ).model_copy(update={"title": book_title})
    book_direction = BookDirection(
        book_number=1,
        identity=identity,
        series_commitment_ids=["public-safety"],
    )
    book_proposal = service.propose_book_direction(book_direction)
    service.accept_book_direction(
        book_proposal.proposal_id, accepted_by="simulated-author"
    )
    metadata = service.load_book_direction_metadata(1)
    assert metadata is not None
    return service, ArtifactRef(
        artifact_id="book-1-direction", revision=metadata.revision
    )


def _book_one_outcome(source: ArtifactRef) -> RealizationCandidate:
    return RealizationCandidate(
        candidate_id="mara-keeps-ledger-and-repairs-tower",
        book_number=1,
        summary=(
            "Mara keeps the ledger after refusing payment and asks Tomas "
            "to help repair the tower before the next flood."
        ),
        transitions=[
            StateTransition(
                transition_id="mara-keeps-ledger",
                subject="mara",
                attribute="ledger",
                after="kept after refusing payment",
                explanation="The accepted ending leaves Mara responsible for the record.",
            ),
            StateTransition(
                transition_id="tomas-repair-obligation",
                subject="tomas",
                attribute="tower-repair",
                after="asked to help repair the tower before the next flood",
                explanation="The accepted ending carries Tomas's help into the next flood season.",
            ),
        ],
        source_refs=[source],
    )


def test_series_outcome_pins_and_displays_actual_accepted_book_source(
    tmp_path: Path, capsys
) -> None:
    project = tmp_path / "project"
    pointer = _accept_book_expression(
        project,
        draft_title="The Lantern at Low Water",
        accepted_title="The Beacon's Ledger",
    )
    service, book_source = _prepare_series_book_one(
        project, "The Beacon's Ledger"
    )
    candidate = _book_one_outcome(book_source)
    input_path = tmp_path / "realization.yaml"
    input_path.write_text(
        yaml.safe_dump(
            candidate.model_dump(
                mode="json", exclude={"source_book_expression"}
            ),
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    assert (
        main(
            [
                "series",
                "journey",
                "propose-outcome",
                str(project),
                "--input",
                str(input_path),
                "--use-current-book-expression",
            ]
        )
        == 0
    )
    proposal_output = capsys.readouterr().out
    assert "Candidate ID: mara-keeps-ledger-and-repairs-tower" in proposal_output
    assert (
        "Declared Series Book 1 Book Expression source: project Book book_01, "
        "book_01:accepted_v002"
    ) in proposal_output
    assert pointer["acceptance_id"] in proposal_output
    assert pointer["content_hash"] in proposal_output
    proposed = service.store.load_realization_candidate(
        "mara-keeps-ledger-and-repairs-tower"
    )
    assert proposed.source_book_expression is not None
    assert proposed.source_book_expression.expression_id == pointer[
        "accepted_book_expression_id"
    ]

    assert (
        main(
            [
                "series",
                "journey",
                "accept-outcome",
                str(project),
                candidate.candidate_id,
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (
        main(
            [
                "series",
                "journey",
                "accepted-facts",
                str(project),
                "--book",
                "2",
                "--detail",
            ]
        )
        == 0
    )
    facts = capsys.readouterr().out
    assert "mara-keeps-ledger" in facts
    assert "Book Expression source declared for Series Book 1" in facts
    assert "project Book ID book_01" in facts
    assert pointer["accepted_book_expression_id"] in facts
    assert pointer["acceptance_id"] in facts
    assert pointer["content_hash"] in facts
    assert "Currentness: current" in facts

    newer_pointer = _accept_book_expression(
        project,
        draft_title="The Beacon's Ledger",
        accepted_title="The Open Beacon",
    )
    assert newer_pointer["accepted_book_expression_id"] != (
        pointer["accepted_book_expression_id"]
    )

    assert (
        main(
            [
                "series",
                "journey",
                "accepted-facts",
                str(project),
                "--book",
                "2",
                "--detail",
            ]
        )
        == 0
    )
    historical_facts = capsys.readouterr().out
    assert pointer["accepted_book_expression_id"] in historical_facts
    assert newer_pointer["accepted_book_expression_id"] in historical_facts
    assert "Currentness: historical" in historical_facts
    assert "Current accepted Book Expression:" in historical_facts


def test_series_outcome_refuses_a_book_source_that_changed_after_proposal(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    _accept_book_expression(
        project,
        draft_title="The Lantern at Low Water",
        accepted_title="The Beacon's Ledger",
    )
    service, book_source = _prepare_series_book_one(
        project, "The Beacon's Ledger"
    )
    candidate = _book_one_outcome(book_source)
    candidate = candidate.model_copy(
        update={
            "source_book_expression": (
                service.current_accepted_book_expression_ref(1)
            )
        }
    )
    service.propose_realization(candidate)

    newer_pointer = _accept_book_expression(
        project,
        draft_title="The Beacon's Ledger",
        accepted_title="The Open Beacon",
    )
    assert newer_pointer["accepted_book_expression_id"] != (
        candidate.source_book_expression.expression_id
    )

    import pytest

    with pytest.raises(ValueError, match="current accepted Book Expression"):
        service.accept_realization(
            candidate.candidate_id, accepted_by="simulated-author"
        )
    assert service.store.load_accepted_realization_bundles() == []


def test_cli_shows_author_declared_series_number_beside_project_book_id(
    tmp_path: Path, capsys
) -> None:
    project = tmp_path / "project"
    _accept_book_expression(
        project,
        draft_title="The Lantern at Low Water",
        accepted_title="The Beacon's Ledger",
    )
    service, _book_one_source = _prepare_series_book_one(
        project, "The Beacon's Ledger"
    )
    book_one = service.load_accepted_book_direction(1)
    assert book_one is not None
    book_two_direction = BookDirection(
        book_number=2,
        identity=book_one.direction.identity.model_copy(
            update={"title": "A New Harbor Story"}
        ),
        series_commitment_ids=["public-safety"],
    )
    book_two_proposal = service.propose_book_direction(book_two_direction)
    service.accept_book_direction(
        book_two_proposal.proposal_id, accepted_by="simulated-author"
    )
    book_two_metadata = service.load_book_direction_metadata(2)
    assert book_two_metadata is not None
    candidate = RealizationCandidate(
        candidate_id="book-two-project-local-source-declaration",
        book_number=2,
        summary="A bounded later-Book outcome candidate.",
        transitions=[
            StateTransition(
                transition_id="book-two-rescue",
                subject="rescue-crew",
                attribute="outcome",
                after="candidate remains unaccepted",
                explanation="The source display is checked before acceptance.",
            )
        ],
        source_refs=[
            ArtifactRef(
                artifact_id="book-2-direction",
                revision=book_two_metadata.revision,
            )
        ],
    )
    input_path = tmp_path / "book-two-outcome.yaml"
    input_path.write_text(
        yaml.safe_dump(
            candidate.model_dump(
                mode="json", exclude={"source_book_expression"}
            ),
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    assert (
        main(
            [
                "series",
                "journey",
                "propose-outcome",
                str(project),
                "--input",
                str(input_path),
                "--use-current-book-expression",
            ]
        )
        == 0
    )
    output = capsys.readouterr().out
    assert (
        "Declared Series Book 2 Book Expression source: project Book book_01, "
        "book_01:accepted_v002"
    ) in output
    assert service.store.load_accepted_realization_bundles() == []
