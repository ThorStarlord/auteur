"""Source-qualified Studio realization, not canonical Scene or Expression acceptance."""
import json
from urllib.request import Request, urlopen

import pytest
from pydantic import ValidationError

from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_realization import (
    apply_realization_review, complete_realization, main, prepare_realization,
    project_realization, realization_proposal_source,
)
from auteur.series import creative_proposals as cp
from auteur.series import working_book_architecture as wba

from test_creative_proposals import construction, proposal
from test_prior_book_inheritance import book_one_artifact, develop_book_one
from test_series_working_book_architecture import make_store, respond

BOOK_REF = "book-1#fn-question"


def seeded(tmp_path):
    store = make_store(tmp_path)
    develop_book_one(store)
    refs = cp.record_creative_proposals(
        store, construction(proposal("d-ctg"), proposal("d-other", label="Unselected idea")),
    )["refs"]
    return store, refs


def packet(pending):
    return json.loads(pending["request"]["user"])["source"]["creative_context"]


def scene(refs, version=2):
    element = {
        "id": "meeting", "kind": "scene", "title": "A gift beyond the ledger",
        "description": "A carrier delivers a gift and refuses to make its reply a claim.",
        "architecture_refs": ["eng_ledger"],
    }
    if version == 2:
        element["context_refs"] = refs
    return {"schema_version": version, "summary": "A provisional concrete scene.", "elements": [element]}


def prepare(store, refs):
    return prepare_realization(store, ["eng_ledger"], creative_refs=[refs[0]], book_element_refs=[BOOK_REF])


def revise_book_one(store):
    pending = wba.book_prepare(store, 1, instruction="Develop the ledger.", targets=("inh-ledger",))
    artifact = book_one_artifact()
    artifact["inherited"][0] = {
        "id": "inh-ledger", "attribution": "agent_proposed", "epistemic_status": "asserted",
        "text": "The ledger records withdrawals and their public disputes.",
        "refs": [{"kind": "series_node", "id": "eng_ledger"}],
    }
    wba.book_complete(store, 1, respond(pending, artifact))
    assert wba.book_apply_review(store, 1, pending["request"]["request_sha256"])["result"] == "applied"


def test_selected_sources_are_pinned_and_the_result_stays_provisional(tmp_path):
    store, refs = seeded(tmp_path)
    pending = prepare(store, refs)
    context = packet(pending)
    creative, book = context["sources"]
    assert creative["authority"] == "noncanonical_creative_proposal"
    assert creative["source_ref"] == refs[0]
    assert refs[1] not in pending["request"]["user"]
    assert book["source_ref"] == BOOK_REF
    assert book["authority"] == "accepted_noncanonical_working_record"
    assert book["realization"] == "not_realized_prose"
    assert len(book["request_sha256"]) == len(book["content_sha256"]) == 64
    assert any(ref.get("recorded_source_authority") == "operator_construction_placeholder"
               for ref in book["direct_refs"])
    assert "creative_context" in pending["request"]["settings"]["dependency_components"]
    cited = [row["ref"] for row in context["sources"]]
    result = complete_realization(store, respond(pending, scene(cited)))
    assert result["status"] == "ready"
    assert result["candidate_creative_context"] == context
    assert result["candidate"]["elements"][0]["context_refs"] == cited
    source = realization_proposal_source(store, result["candidate_request_sha256"])
    assert source["authority"] == "noncanonical_working_proposal"
    assert source["creative_context"] == context
    assert source["elements"][0]["context_refs"] == cited
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()


def test_unselected_context_and_missing_coverage_are_refused(tmp_path):
    store, refs = seeded(tmp_path)
    pending = prepare(store, refs)
    cited = [row["ref"] for row in packet(pending)["sources"]]
    with pytest.raises(ValueError, match="supplied supplementary context"):
        complete_realization(store, respond(pending, scene(cited + [f"creative_proposal:{refs[1]}"])))
    with pytest.raises(ValueError, match="cover each selected supplementary"):
        complete_realization(store, respond(pending, scene(cited[:1])))
    wrong = scene(cited)
    wrong["elements"][0]["architecture_refs"] = [BOOK_REF]
    with pytest.raises(ValueError, match="existing architecture nodes"):
        complete_realization(store, respond(pending, wrong))
    with pytest.raises(ValidationError):
        complete_realization(store, respond(pending, scene([], version=1)))
    assert project_realization(store)["status"] == "awaiting_host_agent"


def test_unknown_and_duplicate_selections_fail_before_preparation(tmp_path):
    store, refs = seeded(tmp_path)
    with pytest.raises(ValueError, match="distinct"):
        prepare_realization(store, creative_refs=[refs[0], refs[0]])
    with pytest.raises(ValueError, match="no accepted working Book element"):
        prepare_realization(store, book_element_refs=["book-1#unknown"])
    with pytest.raises(ValueError, match="no accepted working record"):
        prepare_realization(store, book_element_refs=["book-3#fn-question"])
    with pytest.raises(ValueError, match="not a Book element reference"):
        prepare_realization(store, book_element_refs=["bad-ref"])
    assert project_realization(store)["status"] == "not_started"


def test_no_context_request_keeps_legacy_contract_and_identity(tmp_path):
    store, _ = seeded(tmp_path)
    first = prepare_realization(store, ["eng_ledger"])
    second = prepare_realization(store, ["eng_ledger"], creative_refs=[], book_element_refs=[])
    assert first["request"]["request_sha256"] == second["request"]["request_sha256"]
    assert "creative_context" not in json.loads(first["request"]["user"])["source"]
    assert "creative_context" not in first["request"]["settings"]["dependency_components"]
    ready = complete_realization(store, respond(second, scene([], version=1)))
    assert "candidate_creative_context" not in ready
    assert "context_refs" not in ready["candidate"]["elements"][0]


def test_selected_book_change_blocks_pending_completion_and_preserves_stale_response(tmp_path):
    store, refs = seeded(tmp_path)
    pending = prepare(store, refs)
    cited = [row["ref"] for row in packet(pending)["sources"]]
    revise_book_one(store)
    with pytest.raises(BeginnerConcurrencyError, match="creative_context"):
        complete_realization(store, respond(pending, scene(cited)))
    assert (store.directory / "realization" / "requests" / pending["request"]["request_sha256"]
            / "stale_response.json").exists()
    assert project_realization(store)["candidate"] is None


def test_changed_book_marks_accepted_candidate_stale_and_explicit_reselection_is_needed(tmp_path):
    store, refs = seeded(tmp_path)
    first = prepare(store, refs)
    cited = [row["ref"] for row in packet(first)["sources"]]
    ready = complete_realization(store, respond(first, scene(cited)))
    revise_book_one(store)
    stale = project_realization(store)
    assert stale["status"] == "stale"
    assert "creative_context" in stale["changed_sources"]
    assert stale["candidate"] == ready["candidate"]
    with pytest.raises(ValueError, match="explicitly reselect"):
        prepare_realization(store, ["eng_ledger"], "Reconsider the scene.")
    revision = prepare_realization(
        store, ["eng_ledger"], "Reconsider the scene.", book_element_refs=[BOOK_REF],
    )
    assert packet(revision)["creative_refs"] == [refs[0]]
    assert packet(revision)["sources"][1]["revision_number"] == 1
    review = complete_realization(store, respond(revision, scene(cited)))
    assert review["status"] == "review_ready"
    applied = apply_realization_review(store, review["review"]["request_sha256"])
    assert applied["status"] == "ready"


def test_missing_selected_source_blocks_review_application(tmp_path):
    store, refs = seeded(tmp_path)
    first = prepare(store, refs)
    cited = [row["ref"] for row in packet(first)["sources"]]
    ready = complete_realization(store, respond(first, scene(cited)))
    revision = prepare_realization(store, ["eng_ledger"], "Reconsider the scene.")
    assert packet(revision) == packet(first)
    review = complete_realization(store, respond(revision, scene(cited)))
    (store.directory / "architecture" / "books" / "1" / "current.json").unlink()
    with pytest.raises(BeginnerConcurrencyError, match="review again"):
        apply_realization_review(store, review["review"]["request_sha256"])
    assert project_realization(store)["candidate"] == ready["candidate"]


def test_corrupted_creative_proposal_makes_result_stale(tmp_path):
    store, refs = seeded(tmp_path)
    first = prepare(store, refs)
    cited = [row["ref"] for row in packet(first)["sources"]]
    complete_realization(store, respond(first, scene(cited)))
    path = store.directory / "architecture" / "creative" / f"{refs[0].split('#')[0]}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["set"]["proposals"][0]["statement"] = "Tampered."
    path.write_text(json.dumps(record), encoding="utf-8")
    assert project_realization(store)["status"] == "stale"


def test_revision_can_clear_context_explicitly(tmp_path):
    store, refs = seeded(tmp_path)
    first = prepare(store, refs)
    complete_realization(store, respond(first, scene([row["ref"] for row in packet(first)["sources"]])))
    revision = prepare_realization(
        store, ["eng_ledger"], "Release both selected sources.", creative_refs=[], book_element_refs=[],
    )
    assert packet(revision)["sources"] == []
    review = complete_realization(store, respond(revision, scene([])))
    applied = apply_realization_review(store, review["review"]["request_sha256"])
    assert applied["candidate_creative_context"]["sources"] == []


def test_cli_and_http_prepare_carry_the_same_sources(tmp_path, capsys):
    store, refs = seeded(tmp_path)
    assert main(["--project", str(tmp_path), "--canvas", store.canvas_id, "prepare",
                 "--focus", "eng_ledger", "--creative-ref", refs[0], "--book-element-ref", BOOK_REF]) == 0
    cli = json.loads(capsys.readouterr().out)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        req = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/studio/canvases/{store.canvas_id}/realization/prepare",
            data=json.dumps({"focus_ids": ["eng_ledger"], "creative_refs": [refs[0]],
                             "book_element_refs": [BOOK_REF]}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urlopen(req, timeout=10) as response:
            assert response.status == 202
            http = json.load(response)
        assert packet(http) == packet(cli)
        assert http["request"]["request_sha256"] == cli["request"]["request_sha256"]
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()
