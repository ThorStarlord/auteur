"""Later-Book planning projects accepted history through the Series owner."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import yaml

from auteur.beginner.studio_series_planning import (
    enter_repeated_book_planning_from_studio,
    project_repeated_book_planning,
    project_saved_repeated_planning,
)
from auteur.series.repeated_map_focus import selection_token_display
from auteur.series.vertical_slice_models import (
    AcceptedFactRef,
    ArtifactRef,
    BookDirection,
    RealizationCandidate,
    SeriesDirection,
    StateTransition,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from seed_atelier_study import SPECIMENS, seed as seed_atelier  # noqa: E402
from seed_series_context_study import SPARSE  # noqa: E402


def _tree_digest(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _accepted_project(root: Path) -> AcceptedFactRef:
    seed_atelier(root, "atelier-small", SPECIMENS["atelier-small"])
    service = SeriesVerticalSliceService(root)
    series = SeriesDirection.model_validate(
        yaml.safe_load((SPARSE / "series_direction.yaml").read_text(encoding="utf-8"))
    )
    series_proposal = service.propose_series_direction(series)
    service.accept_series_direction(series_proposal.proposal_id, accepted_by="test author")
    book = BookDirection.model_validate(
        yaml.safe_load((SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    )
    book_proposal = service.propose_book_direction(book)
    accepted_book = service.accept_book_direction(book_proposal.proposal_id, accepted_by="test author")
    realization = RealizationCandidate(
        candidate_id="studio-planning-history",
        book_number=1,
        summary="A public choice is preserved for the next Book.",
        transitions=[StateTransition(
            transition_id="public-ledger-choice",
            subject="the council",
            attribute="ledger access",
            after="the record is publicly readable",
            explanation="The council accepts public access.",
        )],
        source_refs=[ArtifactRef(artifact_id=accepted_book.artifact_id, revision=1)],
    )
    outcome = service.accept_realization(
        service.propose_realization(realization).candidate_id,
        accepted_by="test author",
    )
    return AcceptedFactRef(
        artifact_id=outcome.artifact_id,
        revision=1,
        fact_id="public-ledger-choice",
    )


def test_later_book_planning_uses_accepted_history_without_mutating_canon(tmp_path: Path) -> None:
    project = tmp_path / "project"
    fact_ref = _accepted_project(project)
    accepted_dir = project / ".auteur" / "series" / "vertical-slice" / "accepted"
    accepted_before = _tree_digest(accepted_dir)
    owner = SeriesVerticalSliceService(project)
    canonical_before = owner.load_canonical_state()

    initial = project_repeated_book_planning(project, 2)
    assert initial["state"] == "not_planned"
    (fact,) = initial["accepted_facts"]
    assert fact["token"] == selection_token_display(1, 1, fact_ref)
    assert fact["source"] == fact_ref.model_dump(mode="json")

    result = enter_repeated_book_planning_from_studio(
        project,
        2,
        intent="Carry the public record into a dispute about who may interpret it.",
        relevance_tokens=[fact["token"]],
    )

    assert result["state"] == "current"
    assert result["planning_intent"]["intent"] == (
        "Carry the public record into a dispute about who may interpret it."
    )
    assert result["planning_intent"]["relevance_refs"] == [fact_ref.model_dump(mode="json")]
    assert result["global_map"]["snapshot"]["planning_book_number"] == 2
    assert result["focus"]["context"]["book_number"] == 2
    assert owner.repeated_book_context_is_current(2)
    assert _tree_digest(accepted_dir) == accepted_before
    assert SeriesVerticalSliceService(project).load_canonical_state() == canonical_before

    (saved,) = project_saved_repeated_planning(project)["books"]
    assert saved["state"] == "current"
    assert saved["planning_intent"]["intent"] == result["planning_intent"]["intent"]
