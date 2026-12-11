"""Owner-routed Studio actions for connecting an accepted Book to its Series."""

from __future__ import annotations

from pathlib import Path
import uuid
from typing import Any

from auteur.series.productization import SeriesProductizationService
from auteur.series.vertical_slice_models import ArtifactRef, RealizationCandidate
from auteur.series.vertical_slice_service import SeriesVerticalSliceService


def import_book_expression_source(
    project_root: Path, book_number: int, book_project: str | None
) -> dict[str, Any]:
    """Use the Series owner to bind the current accepted Book source."""
    root = Path(project_root).resolve()
    service = SeriesVerticalSliceService(root)
    if not book_project or not book_project.strip():
        source = service.current_accepted_book_expression_ref(book_number)
        return {"source": source.model_dump(mode="json"), "receipt": None}

    path = Path(book_project).expanduser()
    book_root = (path if path.is_absolute() else root / path).resolve()
    if book_root == root:
        source = service.current_accepted_book_expression_ref(book_number)
        return {"source": source.model_dump(mode="json"), "receipt": None}

    direction_metadata = service.load_book_direction_metadata(book_number)
    series_metadata = service.load_series_direction_metadata()
    if direction_metadata is None or series_metadata is None:
        raise ValueError(f"Accepted Book {book_number} and Series Directions are required")

    candidate_path = (
        root
        / ".auteur"
        / "series"
        / "identity-candidates"
        / f"book-{book_number}-series-r{series_metadata.revision}-direction-r{direction_metadata.revision}.yaml"
    )
    source_record_path = candidate_path.with_name(candidate_path.name + ".source.json")
    if candidate_path.exists() != source_record_path.exists():
        raise FileExistsError("An incomplete Identity candidate already occupies this source")
    if not candidate_path.exists():
        SeriesProductizationService(root).prepare_book_identity_candidate(
            book_number, candidate_path
        )

    receipt = service.import_accepted_book_expression_source(
        book_number,
        book_project=book_root,
        identity_candidate=candidate_path,
    )
    source = service.current_accepted_book_expression_ref(book_number)
    return {
        "source": source.model_dump(mode="json"),
        "receipt": receipt.model_dump(mode="json"),
    }


def propose_book_outcome(
    project_root: Path, book_number: int, payload: dict[str, Any]
) -> dict[str, Any]:
    """Persist a source-bound, noncanonical outcome through the Series owner."""
    if not isinstance(payload, dict):
        raise ValueError("outcome must be an object")
    allowed = {"summary", "transitions", "resolved_commitment_ids"}
    unexpected = sorted(set(payload) - allowed)
    if unexpected:
        raise ValueError("outcome contains unsupported field(s): " + ", ".join(unexpected))

    service = SeriesVerticalSliceService(Path(project_root).resolve())
    metadata = service.load_book_direction_metadata(book_number)
    if metadata is None:
        raise ValueError(f"Accepted Book {book_number} Direction is required")
    source_expression = service.current_accepted_book_expression_ref(book_number)
    candidate = RealizationCandidate.model_validate(
        {
            "candidate_id": f"studio-book-{book_number}-outcome-{uuid.uuid4().hex}",
            "book_number": book_number,
            "summary": payload.get("summary"),
            "transitions": payload.get("transitions"),
            "resolved_commitment_ids": payload.get("resolved_commitment_ids", []),
            "source_refs": [
                ArtifactRef(artifact_id=metadata.artifact_id, revision=metadata.revision).model_dump()
            ],
            "source_book_expression": source_expression.model_dump(mode="json"),
        }
    )
    proposed = service.propose_realization(candidate)
    return {"candidate": proposed.model_dump(mode="json")}


def accept_book_outcome(project_root: Path, candidate_id: str) -> dict[str, Any]:
    """Accept a reviewed Studio proposal through the Series acceptance owner."""
    accepted = SeriesVerticalSliceService(Path(project_root).resolve()).accept_realization(
        candidate_id, accepted_by="Studio author"
    )
    return accepted.model_dump(mode="json")
