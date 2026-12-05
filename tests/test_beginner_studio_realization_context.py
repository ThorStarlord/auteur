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


def prepare_inquiry_alternative(store, book_evidence=None):
    from auteur.beginner.studio_architecture import _candidate
    from auteur.beginner.studio_architecture_inquiry import (
        complete_architecture_inquiry, prepare_architecture_inquiry,
    )

    pending = prepare_architecture_inquiry(store, {
        "version": 1, "canvas_id": store.canvas_id, "target": "current", "operation": "explain",
        "expected_candidate_request_sha256": _candidate(store)["request_sha256"],
        "anchors": [{"kind": "node", "id": "eng_ledger"}],
        "author_text": "Can a gift change the ledger without making its recipient owe repayment?",
        **({"book_evidence": book_evidence} if book_evidence is not None else {}),
    })
    body = {
        "schema_version": 1, "analysis": "A gift can be recorded separately from an obligation.",
        "hypotheses": [{"title": "An unowed gift", "description": "The receiver may decline a return gift."}],
        "uncertainties": ["Whether the ledger's keeper recognizes the gift."],
    }
    complete_architecture_inquiry(store, respond(pending, body))
    return pending["request"]["request_sha256"] + "#h1"


def test_inquiry_alternative_is_an_explicit_source_with_exact_intent(tmp_path):
    store, _ = seeded(tmp_path)
    ref = prepare_inquiry_alternative(store)
    pending = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    context = packet(pending)
    (row,) = context["sources"]
    assert row["kind"] == "inquiry_alternative"
    assert row["authority"] == "noncanonical_creative_alternative"
    assert row["ref"] == "inquiry_alternative:" + ref
    assert row["alternative"]["title"] == "An unowed gift"
    assert row["intent_as_read"]["author_text"].startswith("Can a gift")
    assert len(row["result_view_sha256"]) == len(row["response_view_sha256"]) == 64
    assert "preserve the" in pending["request"]["system"]
    assert "deliberation_as_read" in pending["request"]["system"]
    with pytest.raises(ValueError, match="cover each selected supplementary"):
        complete_realization(store, respond(pending, scene([])))
    ready = complete_realization(store, respond(pending, scene([row["ref"]])))
    assert ready["candidate_creative_context"] == context
    assert realization_proposal_source(store, ready["candidate_request_sha256"])["creative_context"] == context
    revision = prepare_realization(store, ["eng_ledger"], "Develop the same gift.")
    assert packet(revision) == context
    cleared = prepare_realization(store, ["eng_ledger"], "Explore independently.", inquiry_refs=[])
    assert packet(cleared)["sources"] == []
    assert "inquiry_refs" not in packet(cleared)
    assert "schema_version:2" in cleared["request"]["system"]


def test_inquiry_selection_is_bounded_and_rejects_missing_results(tmp_path):
    store, _ = seeded(tmp_path)
    ref = prepare_inquiry_alternative(store)
    with pytest.raises(ValueError, match="at most three"):
        prepare_realization(store, inquiry_refs=[ref, *[ref.split("#")[0] + f"#h{i}" for i in (2, 3, 4)]])
    with pytest.raises(ValueError, match="same completed inquiry"):
        prepare_realization(store, inquiry_refs=[ref, "0" * 64 + "#h1"])
    with pytest.raises(ValueError, match="request-sha256#hypothesis-id"):
        prepare_realization(store, inquiry_refs=["../not-a-ref"])
    with pytest.raises(ValueError, match="no completed result"):
        prepare_realization(store, inquiry_refs=["0" * 64 + "#h1"])
    with pytest.raises(ValueError, match="selected hypothesis does not exist"):
        prepare_realization(store, inquiry_refs=[ref.split("#")[0] + "#h2"])
    assert project_realization(store)["status"] == "not_started"


def test_changed_inquiry_makes_pending_realization_stale(tmp_path):
    store, _ = seeded(tmp_path)
    ref = prepare_inquiry_alternative(store)
    pending = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    folder = store.directory / "architecture" / "inquiries" / "requests" / ref.split("#")[0]
    saved = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    saved["hypotheses"][0]["description"] = "A different possibility."
    (folder / "result.json").write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(BeginnerConcurrencyError, match="creative_context"):
        complete_realization(store, respond(pending, scene(["inquiry_alternative:" + ref])))
    assert (store.directory / "realization" / "requests" / pending["request"]["request_sha256"]
            / "stale_response.json").exists()


def test_superseded_inquiry_cannot_be_rebound_by_id(tmp_path):
    from auteur.beginner.studio_architecture import _candidate
    from test_series_working_book_architecture import revise_series

    store, _ = seeded(tmp_path)
    ref = prepare_inquiry_alternative(store)
    pending = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    complete_realization(store, respond(pending, scene(["inquiry_alternative:" + ref])))
    candidate = _candidate(store)["candidate"]
    candidate["summary"] += " A different working interpretation."
    revise_series(store, candidate)
    assert project_realization(store)["status"] == "stale"
    with pytest.raises(ValueError, match="historical"):
        prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    assert realization_proposal_source(store, pending["request"]["request_sha256"])["creative_context"] == packet(pending)


def test_inquiry_cli_and_http_selection_equivalence(tmp_path, capsys):
    store, _ = seeded(tmp_path)
    ref = prepare_inquiry_alternative(store)
    assert main(["--project", str(tmp_path), "--canvas", store.canvas_id, "prepare",
                 "--focus", "eng_ledger", "--inquiry-ref", ref]) == 0
    cli = json.loads(capsys.readouterr().out)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        req = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/studio/canvases/{store.canvas_id}/realization/prepare",
            data=json.dumps({"focus_ids": ["eng_ledger"], "inquiry_refs": [ref]}).encode("utf-8"),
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


def test_inquiry_direct_book_evidence_cannot_be_rebound(tmp_path):
    store, _ = seeded(tmp_path)
    evidence = wba.book_element_evidence(store, 1, "inh-ledger")
    ref = prepare_inquiry_alternative(store, {
        "book_number": 1,
        "element_id": "inh-ledger",
        "expected_book_request_sha256": evidence["book_request_sha256"],
        "expected_element_content_sha256": evidence["element"]["content_sha256"],
    })
    pending = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    (row,) = packet(pending)["sources"]
    assert row["book_evidence_as_read"]["book"]["request_sha256"] == evidence["book_request_sha256"]
    revise_book_one(store)
    with pytest.raises(BeginnerConcurrencyError, match="creative_context"):
        complete_realization(store, respond(pending, scene([row["ref"]])))
    with pytest.raises(ValueError, match="direct Book evidence changed"):
        prepare_realization(store, inquiry_refs=[ref])


@pytest.mark.parametrize("field,bad", [("hypotheses", [None]), ("recorded_observations", "bad")])
def test_malformed_inquiry_projection_is_refused_without_rebinding(tmp_path, field, bad):
    store, _ = seeded(tmp_path)
    ref = prepare_inquiry_alternative(store)
    pending = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    path = store.directory / "architecture" / "inquiries" / "requests" / ref.split("#")[0] / "result.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved[field] = bad
    path.write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(BeginnerConcurrencyError, match="creative_context"):
        complete_realization(store, respond(pending, scene(["inquiry_alternative:" + ref])))
    with pytest.raises(ValueError, match="malformed observation or hypothesis"):
        prepare_realization(store, inquiry_refs=[ref])


def test_book_inquiry_realization_feedback_remains_provisional_through_review(tmp_path):
    """Exercise the positive counterpart of direct Book evidence staleness."""
    from auteur.beginner.studio_architecture import _candidate

    store, _ = seeded(tmp_path)
    architecture_before = _candidate(store)
    evidence = wba.book_element_evidence(store, 1, "inh-ledger")
    ref = prepare_inquiry_alternative(store, {
        "book_number": 1,
        "element_id": "inh-ledger",
        "expected_book_request_sha256": evidence["book_request_sha256"],
        "expected_element_content_sha256": evidence["element"]["content_sha256"],
    })
    pending = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref])
    context = packet(pending)
    (row,) = context["sources"]
    assert row["book_evidence_as_read"]["element"]["content_sha256"] == evidence["element"]["content_sha256"]
    assert row["intent_as_read"]["author_text"].startswith("Can a gift")
    original = scene([row["ref"]])
    ready = complete_realization(store, respond(pending, original))
    initial_sha = ready["candidate_request_sha256"]
    assert ready["status"] == "ready"
    assert ready["candidate_creative_context"] == context
    assert _candidate(store) == architecture_before

    revision = prepare_realization(
        store, ["eng_ledger"], "Test the cost of declining repayment; preserve the original concern.",
    )
    assert packet(revision) == context
    revised = scene([row["ref"]])
    revised["elements"][0]["description"] = (
        "The recipient declines repayment; the carrier must explain the unreturned gift to the keeper."
    )
    revised["architecture_feedback"] = [{
        "id": "gift-reflection", "architecture_node_id": "eng_ledger",
        "observation": "A gift can remain unowed while its public accounting still costs the carrier.",
        "proposed_change": "Investigate whether the ledger distinguishes acknowledgement from obligation.",
    }]
    proposed = complete_realization(store, respond(revision, revised))
    assert proposed["status"] == "review_ready"
    assert proposed["candidate_request_sha256"] == initial_sha
    assert proposed["candidate"]["architecture_feedback"] == []
    review = proposed["review"]
    assert review["creative_context"] == context
    assert review["changes"]["architecture_feedback"]["added"] == ["gift-reflection"]
    assert _candidate(store) == architecture_before

    applied = apply_realization_review(store, review["request_sha256"])
    assert applied["status"] == "ready"
    assert applied["candidate_request_sha256"] == review["request_sha256"]
    assert applied["candidate_creative_context"] == context
    assert applied["candidate"]["architecture_feedback"] == revised["architecture_feedback"]
    assert realization_proposal_source(store, initial_sha)["creative_context"] == context
    assert realization_proposal_source(store, review["request_sha256"])["creative_context"] == context
    assert _candidate(store) == architecture_before
    assert wba.book_element_evidence(store, 1, "inh-ledger") == evidence


def test_initial_creative_goal_is_an_explicit_aim_not_a_revision_or_source(tmp_path):
    store, _ = seeded(tmp_path)
    legacy = prepare_realization(store, ["eng_ledger"])
    assert "creative_goal" not in json.loads(legacy["request"]["user"])
    cleared = prepare_realization(store, ["eng_ledger"], creative_goal="")
    assert cleared["request"]["request_sha256"] == legacy["request"]["request_sha256"]
    goal = "Explore dread through two renderings of the same event; keep the mechanism open."
    pending = prepare_realization(store, ["eng_ledger"], creative_goal=goal)
    user = json.loads(pending["request"]["user"])
    assert user["creative_goal"] == goal
    assert user["revision_instruction"] == ""
    assert "creative_context" not in user["source"]
    assert pending["request"]["settings"]["operation"] == "develop"
    assert pending["request"]["request_sha256"] != legacy["request"]["request_sha256"]
    assert "The explicit creative_goal" in pending["request"]["system"]
    assert "observed" in pending["request"]["system"]
    ready = complete_realization(store, respond(pending, scene([], version=1)))
    assert ready["status"] == "ready"
    assert ready["candidate_creative_goal"] == goal
    assert ready["candidate"]["schema_version"] == 1
    assert realization_proposal_source(store, ready["candidate_request_sha256"])["creative_goal"] == goal


@pytest.mark.parametrize("bad", [True, [], {}, "   ", "x" * 4001])
def test_invalid_creative_goal_creates_no_request(tmp_path, bad):
    store, _ = seeded(tmp_path)
    with pytest.raises(ValueError, match="creative goal"):
        prepare_realization(store, ["eng_ledger"], creative_goal=bad)
    assert project_realization(store)["status"] == "not_started"


def test_goal_survives_contextual_revision_until_explicitly_changed(tmp_path):
    from auteur.beginner.studio_architecture import _candidate

    store, _ = seeded(tmp_path)
    architecture = _candidate(store)
    ref = prepare_inquiry_alternative(store)
    goal = "Test a costly refusal without making belonging contingent on repayment."
    first = prepare_realization(store, ["eng_ledger"], inquiry_refs=[ref], creative_goal=goal)
    context = packet(first)
    (row,) = context["sources"]
    original = complete_realization(store, respond(first, scene([row["ref"]])))
    original_sha = original["candidate_request_sha256"]
    revision = prepare_realization(store, ["eng_ledger"], "Try another concrete encounter.")
    assert json.loads(revision["request"]["user"])["creative_goal"] == goal
    assert packet(revision) == context
    proposed = complete_realization(store, respond(revision, scene([row["ref"]])))
    assert proposed["candidate_creative_goal"] == goal
    assert proposed["review"]["creative_goal"] == goal
    apply_realization_review(store, proposed["review"]["request_sha256"])

    replacement = "Compare the reader's expectations while keeping the same action."
    revision = prepare_realization(store, ["eng_ledger"], "Change the artistic inquiry.",
                                   creative_goal=replacement)
    proposed = complete_realization(store, respond(revision, scene([row["ref"]])))
    assert proposed["candidate_creative_goal"] == goal
    assert proposed["review"]["creative_goal"] == replacement
    updated = apply_realization_review(store, proposed["review"]["request_sha256"])
    assert updated["candidate_creative_goal"] == replacement
    revision = prepare_realization(store, ["eng_ledger"], "Develop independently.", creative_goal="")
    assert "creative_goal" not in json.loads(revision["request"]["user"])
    assert "The explicit creative_goal" not in revision["request"]["system"]
    assert packet(revision) == context
    proposed = complete_realization(store, respond(revision, scene([row["ref"]])))
    assert proposed["candidate_creative_goal"] == replacement
    assert proposed["review"]["creative_goal"] is None
    updated = apply_realization_review(store, proposed["review"]["request_sha256"])
    assert "candidate_creative_goal" not in updated
    assert updated["candidate_creative_context"] == context
    assert realization_proposal_source(store, original_sha)["creative_goal"] == goal
    assert _candidate(store) == architecture


def test_creative_goal_cli_and_http_equivalence(tmp_path, capsys):
    store, _ = seeded(tmp_path)
    goal = "Develop a scene that preserves a local cost while changing the reader's understanding."
    assert main(["--project", str(tmp_path), "--canvas", store.canvas_id, "prepare",
                 "--focus", "eng_ledger", "--creative-goal", goal]) == 0
    cli = json.loads(capsys.readouterr().out)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        req = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/studio/canvases/{store.canvas_id}/realization/prepare",
            data=json.dumps({"focus_ids": ["eng_ledger"], "creative_goal": goal}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urlopen(req, timeout=10) as response:
            assert response.status == 202
            http = json.load(response)
        assert http["request"]["request_sha256"] == cli["request"]["request_sha256"]
        assert json.loads(http["request"]["user"])["creative_goal"] == goal
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_goal_origin_does_not_rebind_to_a_different_valid_request(tmp_path):
    store, _ = seeded(tmp_path)
    first = prepare_realization(store, ["eng_ledger"], creative_goal="First aim.")
    ready = complete_realization(store, respond(first, scene([], version=1)))
    sha = ready["candidate_request_sha256"]
    second = prepare_realization(store, ["eng_ledger"], creative_goal="Different aim.")
    root = store.directory / "realization" / "requests"
    (root / sha / "request.json").write_bytes(
        (root / second["request"]["request_sha256"] / "request.json").read_bytes(),
    )
    assert realization_proposal_source(store, sha) is None
    with pytest.raises(ValueError, match="goal request identity"):
        prepare_realization(store, ["eng_ledger"], "Continue.")


def test_response_only_v1_origin_does_not_invent_a_creative_goal(tmp_path):
    store, _ = seeded(tmp_path)
    first = prepare_realization(store, ["eng_ledger"])
    ready = complete_realization(store, respond(first, scene([], version=1)))
    sha = ready["candidate_request_sha256"]
    path = store.directory / "realization" / "requests" / sha / "request.json"
    path.unlink()
    source = realization_proposal_source(store, sha)
    assert source["request_sha256"] == sha
    assert "creative_goal" not in source


def _whole_design_refs(store):
    from auteur.beginner.studio_architecture import _candidate
    from auteur.beginner.studio_architecture_inquiry import (
        complete_architecture_inquiry, prepare_architecture_inquiry,
    )

    pending = prepare_architecture_inquiry(store, {
        "version": 1, "canvas_id": store.canvas_id, "target": "current", "operation": "explore",
        "expected_candidate_request_sha256": _candidate(store)["request_sha256"],
        "anchors": [],
        "author_text": "What different whole-story designs could develop this premise?",
    })
    body = {
        "schema_version": 1, "analysis": "A gift can change an allocation or a relationship.",
        "hypotheses": [
            {"title": "The shared allocation", "description": "New access changes who can decide how gifts circulate.",
             "divergence_axis": "causal_engine"},
            {"title": "The particular gift", "description": "Voluntary recognition changes a relationship without requiring repayment.",
             "divergence_axis": "character_agency"},
        ],
        "uncertainties": ["Whether the allocation is legitimate and whether recognition is reciprocal."],
    }
    complete_architecture_inquiry(store, respond(pending, body))
    sha = pending["request"]["request_sha256"]
    return [sha + "#h1", sha + "#h2"]


def _comparative_scenes(refs):
    result = scene(["inquiry_alternative:" + refs[0]])
    result["elements"][0]["title"] = "Allocation alternative: the public gift"
    result["elements"][0]["description"] = "At a meeting a carrier offers a gift; the recipients agree who can distribute it."
    other = scene(["inquiry_alternative:" + refs[1]])["elements"][0]
    other.update(id="private-meeting", title="Recognition alternative: the private gift",
                 description="A recipient recalls the carrier's preference, offers company and declines a return gift.")
    result["elements"].append(other)
    result["summary"] = "The first changes public options; the second changes a private relationship. Neither requires the other."
    return result


def test_whole_design_scene_prototypes_remain_distinct_and_provisional(tmp_path):
    from auteur.beginner.studio_architecture import _candidate

    store, _ = seeded(tmp_path)
    baseline = _candidate(store)
    refs = _whole_design_refs(store)
    goal = "Compare two small scenes; keep the shared premise fixed."
    pending = prepare_realization(store, inquiry_refs=list(reversed(refs)), creative_goal=goal)
    context = packet(pending)
    assert context["inquiry_refs"] == refs
    assert [r["source_ref"] for r in context["sources"]] == refs
    assert all(r["intent_as_read"]["scope"] == "whole_architecture" for r in context["sources"])
    assert "scene prototype for EACH selected alternative" in pending["request"]["system"]
    assert json.loads(pending["request"]["user"])["creative_goal"] == goal

    conflated = scene(["inquiry_alternative:" + ref for ref in refs])
    with pytest.raises(ValueError, match="must not conflate"):
        complete_realization(store, respond(pending, conflated))

    incomplete = _comparative_scenes(refs)
    incomplete["elements"][1]["kind"] = "character"
    with pytest.raises(ValueError, match="a separate scene for each"):
        complete_realization(store, respond(pending, incomplete))

    candidate = _comparative_scenes(refs)
    ready = complete_realization(store, respond(pending, candidate))
    assert ready["status"] == "ready"
    assert ready["candidate_creative_context"] == context
    assert _candidate(store) == baseline
    original_sha = ready["candidate_request_sha256"]

    revised_request = prepare_realization(store, instruction="Vary only reader access in the second scene.")
    assert packet(revised_request) == context
    changed = _comparative_scenes(refs)
    changed["elements"][1]["description"] += " Reveal the remembered preference to the reader only afterward."
    review = complete_realization(store, respond(revised_request, changed))
    assert review["status"] == "review_ready"
    assert review["candidate_request_sha256"] == original_sha
    assert review["review"]["changes"]["elements"]["changed"] == ["private-meeting"]
    assert _candidate(store) == baseline
    assert realization_proposal_source(store, original_sha)["creative_context"] == context
    applied = apply_realization_review(store, review["review"]["request_sha256"])
    assert applied["candidate_creative_context"] == context
    assert _candidate(store) == baseline


def test_comparative_realization_rejects_altered_sibling_source(tmp_path):
    store, _ = seeded(tmp_path)
    refs = _whole_design_refs(store)
    pending = prepare_realization(store, inquiry_refs=refs)
    folder = store.directory / "architecture" / "inquiries" / "requests" / refs[0].split("#")[0]
    saved = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    saved["hypotheses"][1]["description"] = "Unrecorded replacement."
    (folder / "result.json").write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(BeginnerConcurrencyError, match="creative_context"):
        complete_realization(store, respond(pending, _comparative_scenes(refs)))
    assert project_realization(store)["candidate"] is None


def test_comparative_realization_cli_can_select_sibling_alternatives(tmp_path, capsys):
    store, _ = seeded(tmp_path)
    refs = _whole_design_refs(store)
    assert main(["--project", str(tmp_path), "--canvas", store.canvas_id, "prepare",
                 "--inquiry-ref", refs[0], "--inquiry-ref", refs[1],
                 "--creative-goal", "Compare the different experiences."]) == 0
    pending = json.loads(capsys.readouterr().out)
    assert packet(pending)["inquiry_refs"] == refs


def test_focused_siblings_are_not_a_whole_story_comparison(tmp_path):
    from auteur.beginner.studio_architecture import _candidate
    from auteur.beginner.studio_architecture_inquiry import (
        complete_architecture_inquiry, prepare_architecture_inquiry,
    )

    store, _ = seeded(tmp_path)
    pending = prepare_architecture_inquiry(store, {
        "version": 1, "canvas_id": store.canvas_id, "target": "current", "operation": "explore",
        "expected_candidate_request_sha256": _candidate(store)["request_sha256"],
        "anchors": [{"kind": "node", "id": "eng_ledger"}],
        "author_text": "Explore how a gift might change this engine.",
    })
    complete_architecture_inquiry(store, respond(pending, {
        "schema_version": 1, "analysis": "Compare accounting and recognition.",
        "hypotheses": [
            {"title": "Recorded gift", "description": "The ledger changes how allocation is decided.",
             "divergence_axis": "causal_engine"},
            {"title": "Unrecorded gift", "description": "The carrier's personal action changes a relationship.",
             "divergence_axis": "character_agency"},
        ],
    }))
    sha = pending["request"]["request_sha256"]
    with pytest.raises(ValueError, match="at most one focused"):
        prepare_realization(store, inquiry_refs=[sha + "#h1", sha + "#h2"])
    assert project_realization(store)["status"] == "not_started"
    pending = prepare_realization(store, inquiry_refs=[sha + "#h1"])
    assert packet(pending)["inquiry_refs"] == [sha + "#h1"]
