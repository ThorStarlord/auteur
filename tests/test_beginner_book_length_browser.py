"""The served Beginner workspace carries Book length through Identity acceptance."""
from __future__ import annotations

import json
from urllib.request import urlopen

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.blueprint import LengthClass
from auteur.identity import StoryIdentity
from tests.fixtures.beginner_hybrid_mystery import app_after_direction_acceptance


def test_author_sets_book_length_in_served_workspace_and_accepts_identity_owner(tmp_path) -> None:
    from playwright.sync_api import sync_playwright

    app = app_after_direction_acceptance(tmp_path)
    workspace_id = app.workspace_id
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page_errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(
                f"http://127.0.0.1:{server.port}/beginner.html?workspace={workspace_id}",
                wait_until="networkidle",
            )
            page.wait_for_selector("#book-length-body #book-length-choice", timeout=15000)
            page.select_option("#book-length-choice", "novella")
            page.get_by_role("button", name="Set Book length").click()
            projection_path = f"/api/beginner/workspaces/{workspace_id}"
            page.wait_for_function(
                """async (path) => {
                  const response = await fetch(path);
                  const projection = await response.json();
                  return projection.mapping_preview?.candidate_identity?.story_type?.length_class === "novella";
                }""",
                arg=projection_path,
                timeout=10000,
            )

            with urlopen(
                f"http://127.0.0.1:{server.port}{projection_path}"
            ) as response:
                projection = json.loads(response.read().decode("utf-8"))
            assert projection["mapping_preview"]["candidate_identity"]["story_type"]["length_class"] == "novella"
            assert "story_identity" not in {item["milestone_id"] for item in projection["canonical_refs"]}

            with page.expect_response(
                lambda response: response.request.method == "POST"
                and response.url.endswith("/commands/accept-identity")
            ) as acceptance_response:
                page.locator("#accept-story-identity").click()
            accepted_projection = acceptance_response.value
            assert accepted_projection.status == 200
            accepted_payload = accepted_projection.json()
            assert "story_identity" in {
                item["milestone_id"] for item in accepted_payload["canonical_refs"]
            }
            accepted_path = app.session_store.workspace_root / "story_identity.yaml"
            assert accepted_path.is_file()
            accepted = StoryIdentity.from_yaml(accepted_path)

            assert accepted.story_type.length_class is LengthClass.NOVELLA
            assert not page_errors, page_errors
    finally:
        server.stop()
        thread.join(timeout=5)
        assert not thread.is_alive()
