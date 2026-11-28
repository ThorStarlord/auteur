"""Lineage through a Working Book revision (2026-11-28, Series-scale inheritance increment).

An applied revision keeps the proposal and predecessor records its Book was developed from, and the review states, for each
creative proposal the baseline cited, whether the revision still cites it (continued), no longer does (released), or newly does
(introduced). The owner cannot tell an accidental release from a deliberate one, so it records the release and does not judge it.
"""
import json

from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series import creative_proposals as cp
from auteur.series.working_book_architecture import book_apply_review, book_complete, book_prepare

from test_creative_proposals import construction, proposal
from test_series_working_book_architecture import book_artifact, make_store


def developed_with_creative_citation(store) -> str:
    ref = cp.record_creative_proposals(store, construction(proposal()))["refs"][0]
    status = book_prepare(store, 2, creative=(ref,))
    artifact = book_artifact(2)
    artifact["inherited"][0]["refs"].append({"kind": "creative_proposal", "id": ref})
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    return ref


def revised_ledger(refs: list[dict]) -> dict:
    """The revised element, in explicit form (a changed element must use attribution and epistemic_status)."""
    return {"id": "inh-ledger", "attribution": "agent_proposed", "epistemic_status": "asserted",
            "text": "The ledger keeps every withdrawal open to dispute and names its carriers.", "refs": refs}


def revise(store, artifact: dict) -> str:
    status = book_prepare(store, 2, instruction="Reword the ledger's carriers.", targets=("inh-ledger",))
    response = build_host_agent_response(HostAgentRequest(**status["request"]), json.dumps(artifact),
                                         runtime="test", model="UNAVAILABLE").model_dump()
    book_complete(store, 2, response)
    return status["request"]["request_sha256"]


def test_a_revision_request_carries_the_proposals_its_baseline_cites(tmp_path):
    store = make_store(tmp_path)
    ref = developed_with_creative_citation(store)
    status = book_prepare(store, 2, instruction="Reword the ledger's carriers.", targets=("inh-ledger",))
    packet = json.loads(status["request"]["user"])
    assert [row["ref"] for row in packet["series_creative_proposals"]["proposals"]] == [ref]
    assert status["request"]["settings"]["series_creative_proposals"] == [ref]


def test_an_applied_revision_keeps_the_creative_lineage_and_reports_a_continued_citation(tmp_path):
    store = make_store(tmp_path)
    ref = developed_with_creative_citation(store)
    artifact = book_artifact(2)
    artifact["inherited"][0] = revised_ledger([{"kind": "series_node", "id": "eng_ledger"},
                                               {"kind": "creative_proposal", "id": ref}])
    sha = revise(store, artifact)
    assert book_apply_review(store, 2, sha)["result"] == "applied"
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text(encoding="utf-8"))
    assert record["series_creative_proposals"] == [ref]
    assert record["lineage"][-1]["carried_lineage"] == [{"kind": "creative_proposal", "ref": ref, "state": "continued"}]


def test_a_revision_that_drops_a_citation_records_it_as_released_without_judging_why(tmp_path):
    store = make_store(tmp_path)
    ref = developed_with_creative_citation(store)
    artifact = book_artifact(2)
    artifact["inherited"][0] = revised_ledger([{"kind": "series_node", "id": "eng_ledger"}])  # no longer cites the proposal
    sha = revise(store, artifact)
    assert book_apply_review(store, 2, sha)["result"] == "applied"
    record = json.loads((store.directory / "architecture" / "books" / "2" / "current.json").read_text(encoding="utf-8"))
    assert record["lineage"][-1]["carried_lineage"] == [{"kind": "creative_proposal", "ref": ref, "state": "released"}]
    assert record["series_creative_proposals"] == [ref]
