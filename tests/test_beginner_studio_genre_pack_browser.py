"""Served Studio regression for genre-pack guidance (requires Playwright/Chromium)."""
import json

from playwright.sync_api import expect

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, project_architecture
from test_beginner_studio_architecture import candidate, response, working_store
from test_beginner_studio_architecture_to_realization_browser import browser  # noqa: F401


def test_genre_knowledge_distinguishes_selected_and_captured_sources(tmp_path, browser):
    store = working_store(tmp_path, "A world of unexpected encounters.\nGenre packs: fantasy, mystery")
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=story-one")
        status = page.locator("#architecture-genre-status")
        panel = page.locator("#architecture-genre-knowledge")
        content = page.locator("#architecture-genre-content")
        expect(status).to_contain_text("fantasy")
        panel.locator("summary").first.click()
        expect(content).to_contain_text("Selected now")
        with page.expect_response(lambda res: res.request.method == "POST" and "/architecture/prepare" in res.url) as pending:
            page.locator("#architecture-develop").click()
        assert pending.value.ok
        prepared = project_architecture(store)
        packet = json.loads(prepared["request"]["user"])["narrative_design_context"]["genre_pack_context"]
        assert [pack["pack_id"] for pack in packet["packs"]] == ["fantasy", "mystery"]
        complete_architecture(store, response(prepared, candidate()))
        page.locator("#architecture-refresh").click()
        expect(content).to_contain_text("Supplied to the applied working Architecture")
        disclosure = page.locator("#vision-disclosure")
        if disclosure.get_attribute("open") is None:
            disclosure.locator("summary").first.click()
        page.locator("#vision-text").fill("A world of unexpected encounters.\nGenre packs: none")
        page.locator("#vision-save").click()
        expect(status).to_contain_text("No current selection")
        expect(content).to_contain_text("Supplied to the applied working Architecture")
        assert project_architecture(store)["genre_pack_guidance"]["applied"]["context"] == packet
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)
