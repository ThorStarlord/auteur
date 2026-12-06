"""Served Studio realization review: advisory check, authoritative apply, recovery."""

from __future__ import annotations

import json
import os
import time

import pytest
from playwright.sync_api import sync_playwright

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, prepare_architecture
from auteur.beginner.studio_realization import complete_realization, prepare_realization
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        options = {"headless": True, "args": ["--no-sandbox"]}
        if os.environ.get("CHROMIUM_PATH"):
            options["executable_path"] = os.environ["CHROMIUM_PATH"]
        instance = playwright.chromium.launch(**options)
        yield instance
        instance.close()


def _response(state, payload):
    request = HostAgentRequest(**state["request"])
    return build_host_agent_response(
        request, json.dumps(payload), runtime="browser-test", model="fixture"
    ).model_dump()


def _candidate():
    return {
        "schema_version": 1, "summary": "A working realization.",
        "elements": [{
            "id": "assembly", "kind": "scene", "title": "The allocation",
            "description": "Neighbors disagree about the price of a gift.",
            "architecture_refs": ["allocation_engine"],
        }],
        "links": [], "architecture_feedback": [], "open_questions": [],
    }


def _store(root):
    store = CanvasStore(root, "check-apply")
    store.create()
    store.apply(
        "create-item", expected_revision=0, command_id="vision",
        payload={"item": {
            "id": "story-vision", "kind": "note", "title": "Story Vision",
            "content": "A recurring allocation changes what people owe one another.",
        }, "position": {"x": 40, "y": 50}},
    )
    pending = prepare_architecture(store)
    complete_architecture(store, _response(pending, {
        "schema_version": 2, "summary": "Allocation becomes contested.",
        "nodes": [{
            "id": "allocation_engine", "title": "Allocation",
            "category": "engine", "summary": "Communities negotiate distribution.",
        }],
        "links": [],
    }))
    first = prepare_realization(store, ["allocation_engine"])
    complete_realization(store, _response(first, _candidate()))
    revision = prepare_realization(store, ["allocation_engine"], "Adjust the stakes.")
    review = complete_realization(store, _response(revision, _candidate()))
    assert review["status"] == "review_ready"
    return store, review


def _open_review(page, server):
    page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=check-apply")
    page.locator('#nodes .node.candidate[data-item-id="allocation_engine"]').wait_for()
    page.locator("#workspace-realization").click()
    page.locator("#realization-review").wait_for(state="visible")
    page.locator("#realization-check-result").wait_for(state="attached")


def test_review_check_is_advisory_apply_is_authoritative_and_persists(tmp_path, browser):
    store, review = _store(tmp_path)
    sha = review["review"]["request_sha256"]
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        _open_review(page, server)
        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/realization/check")
        ) as checked:
            page.locator("#realization-check").click()
        payload = checked.value.json()
        assert checked.value.ok and payload["ok"] is True
        assert payload["request_sha256"] == sha
        assert payload["state"]["state_token"]
        page.wait_for_function(
            "document.querySelector('#realization-check-result').textContent.includes('advisory')"
        )
        check_text = page.locator("#realization-check-result").inner_text().lower()
        assert "advisory" in check_text
        assert "re-validates authoritatively" in check_text

        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/realization/apply")
        ) as applied:
            page.locator("#realization-apply").click()
        assert applied.value.ok
        page.locator("#realization-review").wait_for(state="hidden")
        page.wait_for_function(
            "document.querySelector('#status').textContent.includes('applied')"
        )
        assert "Accepted fiction and canon are unchanged" in page.locator("#status").inner_text()

        page.reload()
        page.locator("#workspace-realization").click()
        page.locator("#realization-refresh").click()
        page.wait_for_function(
            "document.querySelector('#realization-status').textContent.includes('Working concrete story proposal ready')"
        )
        page.locator("#realization-review").wait_for(state="hidden")
        assert page.locator("#realization-check-result").inner_text() == ""
        # The applied revision is the working proposal, rendered as a realization
        # node rather than a pending candidate.
        assert page.locator('#nodes .node.realization[data-item-id="assembly"]').count() >= 1
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_late_check_response_is_ignored_after_a_save(tmp_path, browser):
    _store(tmp_path)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        _open_review(page, server)

        def delayed_check(route):
            # Evaluate the check while the working state is still ready, hold the
            # already-computed response, let the browser save change the state, then
            # deliver the now-late success response.
            held = route.fetch()
            time.sleep(1.5)
            route.fulfill(response=held)

        page.route("**/realization/check", delayed_check)
        # The browser executes this timer while Playwright is blocked in the route
        # handler, so the save completes before the held check response is fulfilled.
        page.evaluate(
            """() => setTimeout(() => {
                const text = document.querySelector('#vision-text');
                text.value = text.value + ' A saved change.';
                document.querySelector('#vision-save').click();
            }, 300)"""
        )
        page.locator("#realization-check").click()
        page.wait_for_function(
            "document.querySelector('#status').textContent.includes('saved locally')"
        )
        page.wait_for_timeout(2200)
        assert page.locator("#realization-check-result").inner_text() == ""

        page.unroute("**/realization/check")
        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/realization/check")
        ) as checked:
            page.locator("#realization-check").click()
        assert checked.value.json()["status"] == "source_stale"
        page.wait_for_function(
            "document.querySelector('#realization-check-result').textContent.includes('SOURCE_STALE')"
        )
        assert "did not establish that apply would succeed" in page.locator(
            "#realization-check-result"
        ).inner_text()
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_stale_review_shows_source_stale_and_apply_refusal_code(tmp_path, browser):
    store, _review = _store(tmp_path)
    vision = next(item for item in store.load().items if item.id == "story-vision")
    store.apply(
        "update-item", expected_revision=store.load().revision,
        command_id="browser-change-vision", payload={"item": vision.model_copy(
            update={"content": vision.content + " Revised."}
        ).model_dump(mode="json")},
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        _open_review(page, server)
        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/realization/check")
        ) as checked:
            page.locator("#realization-check").click()
        assert checked.value.json()["status"] == "source_stale"
        page.wait_for_function(
            "document.querySelector('#realization-check-result').textContent.includes('SOURCE_STALE')"
        )
        result_text = page.locator("#realization-check-result").inner_text()
        assert "Prepare a new revision" in result_text

        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/realization/apply")
        ) as refused:
            page.locator("#realization-apply").click()
        assert refused.value.status == 409
        body = refused.value.json()
        assert body["code"] == "REALIZATION_SOURCE_STALE"
        assert body["errors"]
        page.wait_for_function(
            "document.querySelector('#realization-status').textContent.includes('REALIZATION_SOURCE_STALE')"
        )
        assert page.locator("#realization-review").is_visible()
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()
