"""Served Chapter continuation with a disposable Project and local fixture responses."""

import json
import os
from pathlib import Path

import pytest

from auteur.beginner.chapter_planning import (
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
    project_chapter_planning,
)
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from tests.test_beginner_chapter_n_planning import _chapter_two_plan
from tests.test_beginner_scene_realization_handoff import _accepted_chapter_workspace


def test_author_traces_reversal_and_replaces_stale_plan(tmp_path: Path) -> None:
    playwright = pytest.importorskip("playwright.sync_api")
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    bible = root / "bible.json"
    ledger = json.loads(bible.read_text()) if bible.exists() else {}
    events = ledger.setdefault("events", [])
    events.append({"chapter_index": 1, "summary": "Key issued", "deltas": {"has_key": True}})
    bible.write_text(json.dumps(ledger))
    prepared = prepare_chapter_plan(root, 2, command_id="initial")
    request = load_host_agent_request(prepared.request_path)
    proposal = complete_chapter_plan(
        root, 2, command_id="initial",
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    accept_chapter_plan(root, 2, candidate_id=proposal.candidate_id, command_id="approve")
    events.append({
        "chapter_index": 1, "summary": "Key surrendered",
        "deltas": {"has_key": False, "note": {"holder": "<em>warden</em>"}, "expiry": None},
    })
    bible.write_text(json.dumps(ledger))
    assert not project_chapter_planning(root, 2)["outline_ready"]
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        with playwright.sync_playwright() as driver:
            browser = driver.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"]
            )
            page = browser.new_page(viewport={"width": 390, "height": 840})
            page.set_default_timeout(15000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.port}/beginner.html?workspace={app.workspace_id}&chapter=1")
            page.locator("#post-draft-plan-next").click()
            card = page.locator(".chapter-context-card")
            card.wait_for()
            trace = card.locator(".chapter-state-field").filter(has_text="has_key")
            assert "false" in trace.locator("summary").inner_text()
            trace.locator("summary").click()
            assert "true" in trace.inner_text()
            assert f"bible.json#/events/{len(events) - 1}" in trace.inner_text()
            assert "<em>warden</em>" in card.inner_text()
            assert not card.locator("em").count()
            assert "null" in card.inner_text()
            assert not card.locator('[data-next-chapter-action="prepare-draft"]').count()
            card.get_by_text("Plan a replacement for Chapter 2").click()
            check = card.get_by_text("Check for Chapter plan", exact=True)
            check.wait_for()
            assert "false" in trace.locator("summary").inner_text()
            receipt = project_chapter_planning(root, 2)["latest_plan"]
            request = load_host_agent_request(root / receipt["request_path"])
            revised = _chapter_two_plan().replace("tests what", "questions what")
            complete_chapter_plan(
                root, 2, command_id=receipt["command_id"],
                response_payload=build_host_agent_response(request, revised).model_dump(),
            )
            check.click()
            accept = card.get_by_text("Accept replacement Chapter 2 plan")
            accept.wait_for()
            assert "Mara tests what" in card.inner_text()
            assert "Mara questions what" in card.inner_text()
            assert not project_chapter_planning(root, 2)["outline_ready"]
            page.once("dialog", lambda dialog: dialog.accept())
            accept.click()
            card.get_by_text("Prepare Chapter 2 draft").wait_for()
            assert "Mara questions what" in card.inner_text()
            assert "false" in trace.locator("summary").inner_text()
            assert project_chapter_planning(root, 2)["outline_ready"]
            assert errors == []
            browser.close()
    finally:
        server.stop()
        thread.join(timeout=2)
