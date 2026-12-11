"""Served Series planning routes retain the Series owner's source and authority."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.series.vertical_slice_service import SeriesVerticalSliceService
from tests.test_beginner_studio_series_planning import _accepted_project


@pytest.fixture
def served_project(tmp_path: Path):
    project = tmp_path / "project"
    fact_ref = _accepted_project(project)
    server = BeginnerWorkspaceServer(project, port=0)
    thread = server.start_in_thread()
    try:
        yield project, f"http://127.0.0.1:{server.port}", fact_ref
    finally:
        server.stop()
        thread.join(timeout=5)


def _json_response(url: str) -> dict:
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read())


def _post_json(url: str, payload: dict) -> dict:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read())


def test_served_planning_uses_current_accepted_facts_and_reopens(served_project) -> None:
    project, base, fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    initial = _json_response(planning_url)
    (fact,) = initial["accepted_facts"]
    assert fact["source"] == fact_ref.model_dump(mode="json")

    owner = SeriesVerticalSliceService(project)
    canonical_before = owner.load_canonical_state()
    saved = _post_json(planning_url, {
        "intent": "Carry the public record into a dispute about who may interpret it.",
        "relevance_tokens": [fact["token"]],
    })

    assert saved["state"] == "current"
    assert saved["planning_intent"]["relevance_refs"] == [fact_ref.model_dump(mode="json")]
    assert saved["global_map"]["state"] == "current"
    assert saved["focus"]["state"] == "current"
    assert SeriesVerticalSliceService(project).load_canonical_state() == canonical_before

    context = _json_response(
        base + "/api/beginner/studio/canvases/atelier-small/series-context"
    )
    (reopened,) = context["sources"]["repeated_planning"]["books"]
    assert reopened["state"] == "current"
    assert reopened["planning_intent"]["intent"] == saved["planning_intent"]["intent"]


def test_served_planning_rejects_unknown_fact_before_writing(served_project) -> None:
    project, base, _fact_ref = served_project
    planning_url = base + "/api/beginner/studio/canvases/atelier-small/series/books/2/planning"
    request = Request(
        planning_url,
        data=json.dumps({
            "intent": "Carry the public record into a dispute.",
            "relevance_tokens": ["B1-01~STALE00"],
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with pytest.raises(HTTPError) as raised:
        urlopen(request, timeout=10)
    assert raised.value.code == 422
    owner = SeriesVerticalSliceService(project)
    assert owner.store.load_book_planning_intent(2) is None
    assert owner.load_global_map(2) is None
    assert owner.store.load_repeated_book_context(2) is None


def test_planning_route_requires_a_real_canvas(served_project) -> None:
    _project, base, _fact_ref = served_project
    with pytest.raises(HTTPError) as raised:
        _json_response(base + "/api/beginner/studio/canvases/missing/series/books/2/planning")
    assert raised.value.code == 404
