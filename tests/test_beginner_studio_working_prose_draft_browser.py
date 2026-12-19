import pytest

pytest.importorskip("playwright.sync_api")

from playwright.sync_api import expect

from auteur.beginner.server import BeginnerWorkspaceServer
from test_beginner_studio_architecture_to_realization_browser import browser as _browser_source_fixture  # noqa: F401
from tests.test_beginner_studio_working_prose_draft import _ready_handoff_app


@pytest.fixture(name="browser")
def _browser_alias(request):
    return request.getfixturevalue("_browser_source_fixture")


def test_served_workspace_stages_studio_working_prose_as_chapter_one_draft(tmp_path, browser):
    app, manifest, projection = _ready_handoff_app(tmp_path)
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(
            f"{base_url}/index.html?workspace={manifest.canvas_id}",
            wait_until="networkidle",
        )
        source_panel = page.locator("#literary-source-context")
        expect(source_panel).to_be_visible()
        page.locator("#literary-source-context > summary").click()
        room = page.locator("#literary-source-items details").filter(
            has_text="The Room at Four"
        )
        room.locator(":scope > summary").click()
        button = page.locator("[data-use-studio-prose='room-at-four']")
        expect(button).to_be_visible()
        button.click()

        review = page.locator("#post-draft-review")
        expect(review).to_be_visible()
        expect(review).to_contain_text("Working draft source")
        expect(review).to_contain_text("Studio scene The Room at Four")
        expect(review).to_contain_text("Scope book")
        expect(review).to_contain_text("Inez sees the hinge mark and asks")
        assert not (tmp_path / "chapters" / "01" / "final.md").exists()
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)
