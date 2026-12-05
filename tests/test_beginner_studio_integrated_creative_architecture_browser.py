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


def test_composition_handoff_stages_exact_source_without_sending(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    store = working_store(tmp_path, case["vision"])
    prepared = prepare_architecture(store)
    applied = complete_architecture(store, response(prepared, deepcopy(case["candidate"])))
    prior_sha = applied["candidate_request_sha256"]
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    posts = []
    page.on("request", lambda req: posts.append(req.url) if req.method == "POST" and "/architecture/inquiry" in req.url else None)
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=story-one")
        page.locator("#studio-mode-full").click()
        root = page.locator("#studio-full-architecture")
        expect(root).to_contain_text("Reader experience and recorded mechanisms")
        record = root.locator(".engine-composition-record").filter(
            has=page.get_by_text("Unequal knowledge · Narrative engine", exact=True)
        )
        record.locator(":scope > summary").click()
        record.get_by_role("button", name="Explore alternatives", exact=True).click()
        panel = page.locator("#architecture-creative-agent-panel")
        expect(panel.get_by_label("Selected source anchors")).to_contain_text("knowledge / engine_design")
        field = panel.get_by_role("textbox", name="Your creative intention")
        field.fill("What changes if only the reader learns the rule earlier?")
        assert not posts
        edge = root.locator(".engine-composition-record").filter(
            has=page.get_by_text("Costly speech → Unequal knowledge · Engine relationship", exact=True)
        )
        edge.locator(":scope > summary").click()
        edge.get_by_role("button", name="Compare these engines", exact=True).click()
        expect(field).to_have_value("What changes if only the reader learns the rule earlier?")
        expect(panel.get_by_label("Selected source anchors")).to_contain_text("knowledge / engine_design")
        assert not posts
        with page.expect_response(lambda res: res.request.method == "POST" and "/architecture/inquiry/prepare" in res.url) as sent:
            panel.get_by_role("button", name="Ask coding agent (no revision)", exact=True).click()
        assert sent.value.ok
        intent = sent.value.request.post_data_json
        assert intent["expected_candidate_request_sha256"] == prior_sha
        assert intent["anchors"] == [{"kind": "node", "id": "knowledge", "field": "engine_design"}]
        assert intent["operation"] == "explore"
        assert len(posts) == 1
        from auteur.beginner.studio_architecture import project_architecture
        assert project_architecture(store)["candidate_request_sha256"] == prior_sha
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)
