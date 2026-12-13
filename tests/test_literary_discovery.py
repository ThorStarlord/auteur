import json

import pytest

from auteur.beginner import literary_discovery as review
from auteur.host_agent import HostAgentRequest, build_host_agent_response, load_host_agent_request
from auteur.quick_draft import (
    complete_quick_draft_host_agent_response,
    prepare_quick_draft_host_agent_request,
    project_quick_draft_session,
    save_quick_draft_revision,
)


def test_readings_follow_saved_sources_without_changing_prose(tmp_path):
    staged = prepare_quick_draft_host_agent_request("A bridge sings", "Cross", project_root=tmp_path)
    sid = staged.session_id
    prose = "The second footfall answered the first."
    complete_quick_draft_host_agent_response(
        tmp_path, sid, build_host_agent_response(load_host_agent_request(staged.request_path), prose)
    )
    before = project_quick_draft_session(tmp_path, sid)
    first, second = [review.prepare(tmp_path, sid, "Who listens?")["request"] for _ in range(2)]
    assert first != second

    def reply(request, passage):
        finding = dict(
            kind="mechanism",
            passage=passage,
            interpretation="An echo",
            alternative="A pursuer",
            possibility="Stop walking",
            cost="Lose momentum",
        )
        return build_host_agent_response(HostAgentRequest(**request), json.dumps({"findings": [finding]})).model_dump()

    with pytest.raises(ValueError, match="passage"):
        review.complete(tmp_path, sid, reply(first, "a stranger"))
    payload = reply(first, "second footfall")
    review.complete(tmp_path, sid, payload)
    review.complete(tmp_path, sid, payload)
    with pytest.raises(ValueError, match="different request"):
        review.complete(tmp_path, sid, dict(payload, request_sha256=second["request_sha256"]))
    assert not review.project(tmp_path, sid)["readings"][0]["historical"]
    with pytest.raises(ValueError, match="already"):
        review.complete(tmp_path, sid, reply(first, "answered"))
    assert project_quick_draft_session(tmp_path, sid) == before
    save_quick_draft_revision(tmp_path, sid, "Silence.")
    review.complete(tmp_path, sid, reply(second, "answered"))
    readings = review.project(tmp_path, sid)["readings"]
    assert len(readings) == 2 and all(row["historical"] for row in readings)
    assert project_quick_draft_session(tmp_path, sid)["draft_text"].strip() == "Silence."
    directory = tmp_path / ".auteur" / "quick_draft" / sid / "readings"
    (directory / first["request_sha256"] / "request.json").write_text("{}", encoding="utf-8")
    result = review.project(tmp_path, sid)
    assert len(result["readings"]) == result["unavailable"] == 1
