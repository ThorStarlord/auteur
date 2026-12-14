"""The Studio's read-only Series and Book context: each owner read as itself, nothing joined or written.

A concept is linked to a Book plan only by a typed reference that working Book records to the concept's
node id. The project's Series plan and Directions are reported beside the Architecture and are never
linked to it or to each other. Accepted records are shown only when their acceptance verifies.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_series_context import project_series_context
from auteur.beginner.studio_store import CanvasStore
from auteur.series.vertical_slice_models import ArtifactRef, RealizationCandidate, StateTransition
from auteur.series.vertical_slice_service import SeriesVerticalSliceService
from auteur.series.working_book_architecture import book_complete, book_prepare

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import seed_series_context_study as seed  # noqa: E402
from seed_atelier_study import SPECIMENS, seed as seed_atelier  # noqa: E402


def tree_digest(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def refresh_book_direction(service: SeriesVerticalSliceService, book_number: int) -> None:
    accepted = service.load_accepted_book_direction(book_number)
    assert accepted is not None
    proposal = service.propose_book_direction(accepted.direction)
    service.accept_book_direction(proposal.proposal_id, accepted_by="projection test author")


@pytest.fixture(scope="module")
def linked(tmp_path_factory):
    project = tmp_path_factory.mktemp("linked")
    seed.seed_spring(project)
    return project


@pytest.fixture(scope="module")
def context(tmp_path_factory):
    project = tmp_path_factory.mktemp("context")
    seed_atelier(project, "atelier-small", SPECIMENS["atelier-small"])
    shutil.copyfile(seed.FULL_PLAN, project / "series_identity.yaml")
    seed.seed_sparse(project)
    return project


def test_book_references_are_exactly_what_the_book_records(linked):
    before = tree_digest(linked)
    result = project_series_context(linked, seed.SPRING)
    assert tree_digest(linked) == before  # reading writes nothing
    books = result["sources"]["working_books"]
    assert books["state"] == "available" and books["authority"] == "working_noncanonical"
    (book,) = books["books"]
    assert (book["book_number"], book["freshness"], book["semantic_impact"]) == (24, "ready", "clear")
    recorded = json.loads((seed.EVIDENCE / "as-qualified/book-24-candidate.json").read_text(encoding="utf-8"))
    expected = {ref["id"] for ref in _refs(recorded) if ref["kind"] == "series_node"}
    assert {ref["node_id"] for ref in book["references"]} == expected
    ledger = next(ref for ref in book["references"] if ref["node_id"] == "eng_ledger")
    assert ledger["present"] and ledger["changed_since_book"] is False
    assert {e["id"] for e in ledger["elements"]} == {
        e["id"] for e in _elements(recorded) if any(r == {"kind": "series_node", "id": "eng_ledger"} for r in e.get("refs", []))}
    # No Book operation can accept anything; nothing reads as a commitment.
    assert {e["commitment_authority"] for ref in book["references"] for e in ref["elements"]} <= {
        "agent_working", "undecided", "author_reserved", "not_adopted", "not_established", "withdrawn"}
    # The project keeps no Series plan or Directions: nothing is invented for them.
    assert result["sources"]["series_plan"]["state"] == "absent"
    assert result["sources"]["series_direction"]["state"] == "absent"


def test_projection_reuses_accepted_history_reads_for_an_existing_later_book(tmp_path, monkeypatch):
    project = tmp_path / "planned"
    seed.seed_planned_later_book(project)
    store = CanvasStore(project, seed.SPRING)
    waiting = book_prepare(store, 2)
    candidate_path = seed.EVIDENCE / "as-qualified/book-24-candidate.json"
    candidate = json.loads(candidate_path.read_text(encoding="utf-8").replace("book-24-source", "story-vision"))
    candidate["book_number"] = 2
    book_complete(store, 2, seed._reply(waiting["request"], candidate, "series-context-cache-test"))
    before = tree_digest(project)

    reads = []
    load_history = SeriesVerticalSliceService.load_repeated_history_for_book

    def count_history_reads(service, book_number):
        reads.append(book_number)
        return load_history(service, book_number)

    monkeypatch.setattr(SeriesVerticalSliceService, "load_repeated_history_for_book", count_history_reads)
    result = project_series_context(project, seed.SPRING)

    book = next(row for row in result["sources"]["working_books"]["books"] if row["book_number"] == 2)
    planned = next(row for row in result["sources"]["planned_books"]["books"] if row["book_number"] == 2)
    assert (book["freshness"], book["source_changed"], book["series_changed"]) == ("ready", False, False)
    assert planned["state"] == "already_started"
    assert reads.count(2) == 1
    assert tree_digest(project) == before

    repeated = project_series_context(project, seed.SPRING)
    assert repeated == result
    assert reads.count(2) == 2  # the next read rechecks owner state instead of reusing a stale cache
    assert tree_digest(project) == before


def test_a_removed_concept_makes_the_book_stale_and_contradictory(tmp_path):
    seed.remove_node(seed.seed_spring(tmp_path), seed.REMOVED_NODE)
    (book,) = project_series_context(tmp_path, seed.SPRING)["sources"]["working_books"]["books"]
    assert (book["freshness"], book["series_changed"], book["semantic_impact"]) == ("stale", True, "contradictory")
    gone = next(ref for ref in book["references"] if ref["node_id"] == seed.REMOVED_NODE)
    assert gone["present"] is False and gone["title"] is None


def test_full_plan_and_directions_are_separate_unlinked_owners(context):
    before = tree_digest(context)
    result = project_series_context(context, "atelier-small")
    assert tree_digest(context) == before
    assert result["architecture_link"]["recorded"] is False
    assert result["separate_owners_note"]
    plan = result["sources"]["series_plan"]
    assert plan["state"] == "available" and plan["authority"] == "author_declared_plan"
    assert [s["id"] for s in plan["setups"]] == ["setup_execution_ledger", "setup_mercy_oath"]
    assert plan["setups"][0]["source"]["ref"] == "narrative_setups[0]"
    assert plan["payoffs"][0]["setup_id"] == "setup_execution_ledger"
    origins = {(e["source_id"], e["type"], e["target_id"]): e["origin"] for e in plan["derived"]["edges"]}
    assert origins[("book_1", "sets_up", "emperor_identity")] == "declared"
    assert origins[("book_1", "transforms", "elena_arc")] == "derived_from_plan"
    assert plan["derived"]["authority"] == "derived_not_canonical"
    assert {c["id"] for c in plan["derived"]["setup_payoff_checks"]} == set()

    direction = result["sources"]["series_direction"]
    assert direction["series"]["state"] == "accepted" and direction["series"]["revision"] == 2
    (book,) = direction["books"]
    assert (book["accepted_against_series_revision"], book["current_series_revision"], book["freshness"]) == (
        1, 2, "series_direction_revised")
    assert book["series_commitment_ids"] == ["contested-history"]
    # Two Series proposals are kept; one is behind the current accepted record. The Book's is current.
    assert direction["other_proposals"] == {"series_direction": 1, "book_direction": 0}


def test_accepted_book_outcomes_are_projected_with_owner_provenance(context, tmp_path):
    project = tmp_path / "accepted-outcome"
    shutil.copytree(context, project)
    service = SeriesVerticalSliceService(project)
    refresh_book_direction(service, 1)
    book_metadata = service.load_book_direction_metadata(1)
    assert book_metadata is not None
    candidate = RealizationCandidate(
        candidate_id="studio-context-book-1-outcome",
        book_number=1,
        summary="The resident chooses a bounded access interval.",
        transitions=[
            StateTransition(
                transition_id="resident-choice",
                subject="resident",
                attribute="access interval",
                before=None,
                after="one week, chosen by the resident",
                explanation="The resident makes the current choice privately.",
            )
        ],
        source_refs=[
            # The accepted Book Direction is the owner-qualified source for this outcome.
            ArtifactRef(artifact_id="book-1-direction", revision=book_metadata.revision)
        ],
    )
    service.propose_realization(candidate)
    service.accept_realization(
        candidate.candidate_id,
        accepted_by="projection test author",
        rationale="Keep the resident's choice visible to later Books.",
    )

    before = tree_digest(project)
    result = project_series_context(project, "atelier-small")
    assert tree_digest(project) == before
    assert result["schema"] == "studio-series-context/5"
    outcomes = result["sources"]["series_outcomes"]
    assert outcomes["state"] == "available"
    (outcome,) = outcomes["outcomes"]
    assert outcome["book_number"] == 1
    assert outcome["accepted_by"] == "projection test author"
    assert outcome["freshness"] == "current"
    assert outcome["accepted_against_book_direction"]["revision"] == book_metadata.revision
    assert outcome["source"]["artifact"] == "realization-bundle-studio-context-book-1-outcome"
    assert outcome["transitions"][0]["after"] == "one week, chosen by the resident"
    assert outcome["transitions"][0]["source"]["ref"] == "transitions[0]"

    accepted_book = service.load_accepted_book_direction(1)
    assert accepted_book is not None
    revised_identity = accepted_book.direction.identity.model_copy(
        update={"title": accepted_book.direction.identity.title + " (revised)"}
    )
    proposal = service.propose_book_direction(
        accepted_book.direction.model_copy(update={"identity": revised_identity})
    )
    service.accept_book_direction(proposal.proposal_id, accepted_by="projection test author")
    revised = project_series_context(project, "atelier-small")["sources"]["series_outcomes"]["outcomes"][0]
    assert revised["freshness"] == "book_direction_revised"
    assert revised["accepted_against_book_direction"]["revision"] == book_metadata.revision
    assert revised["current_book_direction_revision"] == book_metadata.revision + 1


def test_damaged_accepted_outcome_history_is_withheld_without_hiding_directions(context, tmp_path):
    project = tmp_path / "damaged-outcome"
    shutil.copytree(context, project)
    service = SeriesVerticalSliceService(project)
    refresh_book_direction(service, 1)
    book_metadata = service.load_book_direction_metadata(1)
    assert book_metadata is not None
    candidate = RealizationCandidate(
        candidate_id="studio-context-damaged-outcome",
        book_number=1,
        summary="A bounded accepted outcome.",
        transitions=[StateTransition(
            transition_id="choice",
            subject="resident",
            attribute="interval",
            after="one week",
            explanation="The resident chooses.",
        )],
        source_refs=[ArtifactRef(artifact_id="book-1-direction", revision=book_metadata.revision)],
    )
    service.propose_realization(candidate)
    accepted = service.accept_realization(candidate.candidate_id, accepted_by="author")
    payload = service.store.accepted_realization_bundle_path(accepted.bundle_id)
    payload.write_text(payload.read_text(encoding="utf-8").replace("one week", "two weeks"), encoding="utf-8")

    result = project_series_context(project, "atelier-small")
    outcomes = result["sources"]["series_outcomes"]
    assert outcomes["state"] == "unreadable"
    assert outcomes["outcomes"] == []
    assert result["sources"]["series_direction"]["series"]["state"] == "accepted"


def test_damaged_owner_records_are_reported_not_shown(context, tmp_path):
    project = tmp_path / "damaged"
    shutil.copytree(context, project)
    (project / "series_identity.yaml").write_text("title: Unfinished\nbook_plans: [\n", encoding="utf-8")
    accepted = project / ".auteur/series/vertical-slice/accepted/series-direction.yaml"
    accepted.write_text(accepted.read_text(encoding="utf-8").replace("Archive of Lies", "Archive of Truths"),
                        encoding="utf-8")
    result = project_series_context(project, "atelier-small")
    plan = result["sources"]["series_plan"]
    assert plan["state"] == "invalid" and "books" not in plan
    direction = result["sources"]["series_direction"]
    assert direction["series"]["state"] == "unverified"
    assert "Truths" not in json.dumps(result) and "promise" not in direction["series"]
    (book,) = direction["books"]
    assert book["state"] == "accepted" and book["freshness"] == "unknown"
    assert result["version"] != project_series_context(context, "atelier-small")["version"]


def test_one_damaged_owner_never_hides_the_others(linked, context, tmp_path):
    project = tmp_path / "both"
    shutil.copytree(linked, project)
    shutil.copyfile(seed.FULL_PLAN, project / "series_identity.yaml")
    seed.seed_sparse(project)
    # A provenance sidecar that is not even a mapping, and a Book record cut short.
    (project / ".auteur/state/artifacts/series-direction.yaml").write_text("- a\n", encoding="utf-8")
    record = project / ".auteur/beginner/studio/canvases" / seed.SPRING / "architecture/books/24/current.json"
    record.write_text(record.read_text(encoding="utf-8")[:200], encoding="utf-8")
    result = project_series_context(project, seed.SPRING)
    assert result["sources"]["series_plan"]["state"] == "available"
    direction = result["sources"]["series_direction"]
    assert direction["series"]["state"] == "unverified" and "promise" not in direction["series"]
    assert direction["series"]["reason"].startswith("Its acceptance record could not be read")
    assert direction["proposals_accounted"] is False
    (book,) = result["sources"]["working_books"]["books"]
    assert book["state"] == "unreadable" and book["book_number"] == 24


def test_proposals_are_accounted_only_when_records_verify(context):
    direction = project_series_context(context, "atelier-small")["sources"]["series_direction"]
    assert direction["proposals_accounted"] is True
    assert direction["proposal_files"] == {"series_direction": 2, "book_direction": 1}


def test_a_project_without_plans_says_so(tmp_path):
    seed_atelier(tmp_path, "atelier-small", SPECIMENS["atelier-small"])
    result = project_series_context(tmp_path, "atelier-small")
    assert result["available"] is False
    assert {k: v["state"] for k, v in result["sources"].items()} == {
        "working_books": "absent", "series_plan": "absent", "series_direction": "absent",
        "series_outcomes": "absent", "book_expression_sources": "absent",
        "series_outcome_proposals": "absent", "repeated_planning": "absent",
        "planned_books": "absent"}


def test_route_is_read_only_and_canvas_scoped(context):
    server = BeginnerWorkspaceServer(context, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}/api/beginner/studio/canvases"
        before = tree_digest(context)
        body = json.loads(urlopen(f"{base}/atelier-small/series-context").read())
        assert body["schema"] == "studio-series-context/5" and body["canvas_id"] == "atelier-small"
        assert tree_digest(context) == before
        for bad, code in (("missing-canvas", 404), ("..%2F..", 400)):
            with pytest.raises(HTTPError) as raised:
                urlopen(f"{base}/{bad}/series-context")
            assert raised.value.code == code
    finally:
        server.stop()
        thread.join(timeout=5)


def _elements(node):
    if isinstance(node, dict):
        if "id" in node and "text" in node:
            yield node
        for value in node.values():
            yield from _elements(value)
    elif isinstance(node, list):
        for value in node:
            yield from _elements(value)


def _refs(node):
    if isinstance(node, dict):
        if set(node) == {"kind", "id"}:
            yield node
        for value in node.values():
            yield from _refs(value)
    elif isinstance(node, list):
        for value in node:
            yield from _refs(value)
