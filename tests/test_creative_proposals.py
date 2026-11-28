"""Series creative proposals carried into a Working Book (2026-11-28, Series-scale inheritance increment).

A Series-level construction is recorded as a noncanonical set of source-qualified creative proposals. A Book develop names the
proposals it needs; the owner carries only those into the packet, and a Book element cites one with a `creative_proposal`
reference that the owner checks against the packet. Proposals are never author material and never accepted.
"""
import json

import pytest

from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series import creative_proposals as cp
from auteur.series import working_book_architecture as wba
from auteur.series.working_book_architecture import book_complete, book_prepare

from test_series_working_book_architecture import book_artifact, make_store  # noqa: F401


def proposal(pid: str = "d-ctg", **overrides) -> dict:
    data = {
        "id": pid,
        "label": "Counter-gift token and notation",
        "statement": "A relay community returns a carved token in a notation neither side reads.",
        "artistic_purpose": "Generosity performed across uncertainty whose answer is ambiguous rather than failed.",
        "placement": {"kind": "book", "book": 2},
        "source": {"section": "stage-a section D, Book 2; section F.2", "label": "proposed"},
        "depends_on": [],
        "relationships": ["The relay community holds contact it does not disclose."],
        "alternatives": ["A plain acknowledgement with no token."],
        "future_significance": "The notation is read differently in later Books.",
        "unresolved": ["Whether the relay had contact with the island's people."],
    }
    data.update(overrides)
    return data


def construction(*rows: dict) -> dict:
    return {"schema_version": 1, "construction": "The Wandering Islands: initial series construction",
            "proposals": list(rows) or [proposal()]}


def test_a_creative_set_is_recorded_once_under_its_own_digest(tmp_path):
    store = make_store(tmp_path)
    first = cp.record_creative_proposals(store, construction(proposal()))
    again = cp.record_creative_proposals(store, construction(proposal()))
    assert first == again
    assert first["authority"] == "noncanonical_creative_proposal"
    assert first["refs"] == [f"{first['set_sha256']}#d-ctg"]
    stored = json.loads((store.directory / "architecture" / "creative" / f"{first['set_sha256']}.json")
                        .read_text(encoding="utf-8"))
    assert stored["authority"] == "noncanonical_creative_proposal"
    assert stored["set"]["proposals"][0]["id"] == "d-ctg"


def test_a_different_construction_has_a_different_digest(tmp_path):
    store = make_store(tmp_path)
    first = cp.record_creative_proposals(store, construction(proposal()))
    other = cp.record_creative_proposals(store, construction(proposal(statement="A different token.")))
    assert first["set_sha256"] != other["set_sha256"]


@pytest.mark.parametrize("mutate, message", [
    (lambda c: c["proposals"].append(proposal()), "duplicate proposal id"),
    (lambda c: c["proposals"][0].update(depends_on=["d-missing"]), "d-missing, which is not in this set"),
    (lambda c: c["proposals"][0].update(depends_on=["d-ctg"]), "depends on itself"),
    (lambda c: c["proposals"][0].update(placement={"kind": "sometime"}), "placement"),
    (lambda c: c["proposals"][0].update(placement={"kind": "after", "stage": "s1"}), "relative placement"),
    (lambda c: c["proposals"][0]["source"].update(label="author-decided"), "Input should be"),
    (lambda c: c.update(authority="author_fixed"), "Extra inputs are not permitted"),
    (lambda c: c["proposals"][0].update(id="Bad Id"), "pattern"),
])
def test_a_malformed_set_is_refused_and_nothing_is_recorded(tmp_path, mutate, message):
    store = make_store(tmp_path)
    payload = construction(proposal())
    mutate(payload)
    with pytest.raises(ValueError, match=message):
        cp.record_creative_proposals(store, payload)
    folder = store.directory / "architecture" / "creative"
    assert not folder.exists() or not any(folder.iterdir())


def test_a_book_develop_carries_only_the_creative_proposals_it_names(tmp_path):
    store = make_store(tmp_path)
    recorded = cp.record_creative_proposals(store, construction(proposal("d-ctg"), proposal("d-gap", label="Marked gap")))
    wanted, unwanted = recorded["refs"]
    status = book_prepare(store, 2, creative=(wanted,))
    carried = json.loads(status["request"]["user"])["series_creative_proposals"]
    assert carried["authority"] == "noncanonical_creative_proposal"
    assert [row["ref"] for row in carried["proposals"]] == [wanted]
    assert unwanted not in status["request"]["user"]
    assert status["request"]["settings"]["series_creative_proposals"] == [wanted]


def test_the_order_of_named_creative_proposals_does_not_change_the_request(tmp_path):
    store = make_store(tmp_path)
    recorded = cp.record_creative_proposals(store, construction(proposal("d-ctg"), proposal("d-gap", label="Marked gap")))
    forward = book_prepare(store, 2, creative=tuple(recorded["refs"]))["request"]["request_sha256"]
    backward = book_prepare(store, 2, creative=tuple(reversed(recorded["refs"])))["request"]["request_sha256"]
    assert forward == backward


def test_a_book_cites_a_carried_creative_proposal_and_its_record_keeps_the_lineage(tmp_path):
    store = make_store(tmp_path)
    ref = cp.record_creative_proposals(store, construction(proposal()))["refs"][0]
    status = book_prepare(store, 2, creative=(ref,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "creative_proposal", "id": ref})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text(encoding="utf-8"))
    assert record["series_creative_proposals"] == [ref]


def test_a_creative_reference_the_packet_does_not_carry_is_refused(tmp_path):
    store = make_store(tmp_path)
    ref = cp.record_creative_proposals(store, construction(proposal()))["refs"][0]
    status = book_prepare(store, 2)
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "creative_proposal", "id": ref})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(ValueError, match="creative_proposal reference"):
        book_complete(store, 2, response)


def test_a_creative_proposal_is_reported_as_a_proposal_and_never_as_author_source(tmp_path):
    artifact = wba.WorkingBookArchitecture.model_validate_json(json.dumps(book_artifact(2)))
    artifact.inherited[0].refs = [wba.Ref(kind="creative_proposal", id="a" * 64 + "#d-ctg")]
    provenance = wba._inherited_provenance(artifact, {"nodes": []}, {"book-2-source"})
    item = provenance["items"][0]
    assert item["source_basis"] == "creative_proposal"
    assert item["author_grounded"] is False
    assert item["creative_proposal_cited"] is True


def test_a_revision_may_newly_engage_a_creative_proposal_and_the_packet_carries_it(tmp_path):
    store = make_store(tmp_path)
    book_prepare_then_complete(store)  # the Book is developed first, without proposals
    ref = cp.record_creative_proposals(store, construction(proposal()))["refs"][0]
    revision = book_prepare(store, 2, instruction="Engage the counter-gift as a hypothetical working change.",
                            targets=("inh-ledger",), creative=(ref,))
    packet = json.loads(revision["request"]["user"])
    assert [row["ref"] for row in packet["series_creative_proposals"]["proposals"]] == [ref]
    assert revision["request"]["settings"]["series_creative_proposals"] == [ref]


def book_prepare_then_complete(store) -> dict:
    status = book_prepare(store, 2)
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(book_artifact(2)),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    return book_complete(store, 2, response)


def test_synthesis_proposals_stay_refused_on_a_revision_request(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="carried into a develop request only"):
        book_prepare(store, 2, instruction="Tighten the reading rights.", proposals=("a" * 64,))


def test_an_unknown_creative_set_cannot_inform_a_book(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError, match="no Series creative proposal set is recorded"):
        book_prepare(store, 2, creative=("b" * 64 + "#d-ctg",))


def test_a_name_the_packet_does_not_hold_is_refused(tmp_path):
    store = make_store(tmp_path)
    recorded = cp.record_creative_proposals(store, construction(proposal()))
    with pytest.raises(ValueError, match="no creative proposal d-gap"):
        book_prepare(store, 2, creative=(recorded["set_sha256"] + "#d-gap",))


def test_a_typed_edge_cannot_target_a_carried_creative_proposal(tmp_path):
    store = make_store(tmp_path)
    ref = cp.record_creative_proposals(store, construction(proposal()))["refs"][0]
    status = book_prepare(store, 2, creative=(ref,))
    artifact = book_artifact(2)
    artifact["typed_edges"][0]["target"] = {"kind": "creative_proposal", "id": ref}
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    with pytest.raises(ValueError, match="typed-edge target is a Book element or a Series node"):
        book_complete(store, 2, response)


def test_a_recorded_set_whose_body_no_longer_matches_its_digest_is_refused(tmp_path):
    store = make_store(tmp_path)
    recorded = cp.record_creative_proposals(store, construction(proposal()))
    path = store.directory / "architecture" / "creative" / f"{recorded['set_sha256']}.json"
    altered = json.loads(path.read_text(encoding="utf-8"))
    altered["set"]["proposals"][0]["statement"] = "A different token."
    path.write_text(json.dumps(altered), encoding="utf-8")
    with pytest.raises(ValueError, match="does not match its digest"):
        book_prepare(store, 2, creative=(recorded["refs"][0],))
