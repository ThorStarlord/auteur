"""Served Studio integration: the authored composition remains readable and source-bound."""
from copy import deepcopy

from playwright.sync_api import expect

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, prepare_architecture
from test_beginner_studio_architecture import response, working_store
from test_beginner_studio_architecture_to_realization_browser import browser  # noqa: F401
from test_beginner_studio_integrated_creative_architecture import CASES


def test_full_architecture_and_pending_revision_are_separate(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    store = working_store(tmp_path, case["vision"])
    prepared = prepare_architecture(store)
    applied = complete_architecture(store, response(prepared, deepcopy(case["candidate"])))
    prior_sha = applied["candidate_request_sha256"]
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=story-one")
        page.locator("#studio-mode-full").click()
        root = page.locator("#studio-full-architecture")
        expect(root).to_contain_text("Engine anatomy")
        expect(root).to_contain_text("Engine relationships")
        expect(root).to_contain_text("Development across phases")
        record = root.locator(".engine-composition-record").filter(
            has=page.get_by_text("Unequal knowledge · Narrative engine", exact=True)
        )
        record.locator(":scope > summary").click()
        expect(record).to_contain_text("Retrospective recognition")
        source = record.locator(".engine-composition-source")
        assert source.get_attribute("open") is None
        source.locator("summary").click()
        expect(source).to_contain_text(prior_sha)
        pending = prepare_architecture(store, case["revision_instruction"])
        review = complete_architecture(store, response(pending, deepcopy(case["revised"])))
        assert review["candidate_request_sha256"] == prior_sha
        page.locator("#architecture-refresh").click()
        diff = page.locator("#architecture-diff")
        expect(diff).to_contain_text("Proposed engine composition change · Unequal knowledge")
        expect(diff).to_contain_text("After (not applied)")
        expect(diff).to_contain_text("Anticipatory dread and understanding")
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)
