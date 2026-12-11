"""Served later-Book Direction routes preserve the Series owner's review boundary."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from auteur.beginner.server import BeginnerWorkspaceServer
from tests.test_beginner_studio_series_book_direction import _planned_project, _response_for


@pytest.fixture
def served_project(tmp_path: Path):
    project = tmp_path / "project"
    service, _fact_ref = _planned_project(project)
    server = BeginnerWorkspaceServer(project, port=0)
    thread = server.start_in_thread()
    try:
        yield project, service, f"http://127.0.0.1:{server.port}"
    finally:
        server.stop()
        thread.join(timeout=5)


def _json_response(url: str, payload: dict | None = None) -> dict:
    request = None
    if payload is not None:
        request = Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
    with urlopen(request or url, timeout=10) as response:
        return json.loads(response.read())


def test_served_direction_handoff_remains_a_proposal_until_explicit_acceptance(served_project) -> None:
    _project, service, base = served_project
    endpoint = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/direction"
    current = _json_response(endpoint)
    assert current["state"] == "current"
    assert service.load_accepted_book_direction(2) is None

    prepared = _json_response(endpoint + "/prepare", {})
    assert prepared["state"] == "awaiting_host_agent"
    candidate = _json_response(endpoint + "/host-agent-response", {
        "response": _response_for(prepared),
    })
    assert candidate["state"] == "proposal_ready"
    proposal_id = candidate["proposal"]["proposal_id"]
    assert service.load_accepted_book_direction(2) is None

    accepted = _json_response(endpoint + "/accept", {
        "proposal_id": proposal_id,
        "rationale": "The later Book follows the selected Series planning intent.",
    })
    assert accepted["state"] == "accepted"
    assert service.load_accepted_book_direction(2).direction.identity.title == "The Public Ledger"


def test_served_direction_response_refuses_changed_planning_sources(served_project) -> None:
    _project, service, base = served_project
    endpoint = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/direction"
    prepared = _json_response(endpoint + "/prepare", {})
    response = _response_for(prepared)
    service.enter_repeated_book_planning(
        2,
        entered_by="test author",
        intent="Revise the earlier planning intent.",
        relevance_refs=[],
    )
    service.build_global_map(2)
    service.derive_focus_from_global_map(2)

    with pytest.raises(HTTPError) as raised:
        _json_response(endpoint + "/host-agent-response", {"response": response})
    assert raised.value.code == 422
    assert service.load_accepted_book_direction(2) is None
