"""The served Identity review lets authors preserve their selected direction."""
from __future__ import annotations

import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.discovery_models import (
    DiscoveryRecommendationStatus,
)
from auteur.blueprint import Genre
from tests.fixtures.beginner_hybrid_mystery import (
    HYBRID_DISCOVERY,
    HYBRID_SELECTED_IDENTITY,
    CountingDiscoveryRecommender,
    StaticArchitectureAnalyzer,
)
from auteur.beginner.server import BeginnerWorkspaceServer


def test_served_identity_review_can_keep_selected_direction_value(tmp_path) -> None:
    sync_api = pytest.importorskip("playwright.sync_api")
    expect, sync_playwright = sync_api.expect, sync_api.sync_playwright

    selected_identity = HYBRID_SELECTED_IDENTITY.model_copy(
        update={
            "story_type": HYBRID_SELECTED_IDENTITY.story_type.model_copy(
                update={"genre": Genre.OTHER}
            )
        }
    )
    direction = HYBRID_DISCOVERY.directions[0].model_copy(
        update={"identity_candidate": selected_identity}
    )
    discovery = HYBRID_DISCOVERY.model_copy(
        update={
            "status": DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE,
            "recommended_direction_id": None,
            "directions": (direction,),
        }
    )
    app = BeginnerWorkspaceApplication(
        tmp_path,
        "identity-mapping-review",
        architecture_analyzer=StaticArchitectureAnalyzer(),
        discovery_recommender=CountingDiscoveryRecommender(discovery),
    )
    app.create_workspace(
        command_id="create-identity-mapping-review",
        project_id="identity-mapping-review",
        premise="A short literary undertaking keeps its genre open.",
        guidance_genre="generic",
    )
    app.continue_from_architecture(
        command_id="continue-identity-mapping-review",
        expected_session_version=app.projection().session_version,
    )

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page_errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            base = f"http://127.0.0.1:{server.port}"
            page.goto(f"{base}/beginner.html?workspace=identity-mapping-review", wait_until="networkidle")
            expect(page.locator("#discovery-surface")).to_be_visible()
            page.locator("#discovery-directions").get_by_role("button", name="Use this direction").click()
            expect(page.locator("#identity-surface")).to_be_visible()
            expect(page.locator("#identity-candidate")).to_contain_text("Your chosen direction: Other / left open")
            expect(page.locator("#identity-candidate")).to_contain_text("Current composition: mystery")

            path = f"{base}/api/beginner/workspaces/identity-mapping-review"
            before = page.request.get(path).json()
            accepted = {ref["milestone_id"] for ref in before["canonical_refs"]}
            assert "story_direction" in accepted
            assert "story_identity" not in accepted
            assert before["identity_candidate"]["story_type"]["genre"] == "other"
            assert before["mapping_preview"]["candidate_identity"]["story_type"]["genre"] == "mystery"

            page.get_by_test_id("preserve-identity-mapping").click()
            page.wait_for_function(
                """async (path) => {
                  const response = await fetch(path);
                  const projection = await response.json();
                  return projection.mapping_preview?.candidate_identity?.story_type?.genre === "other";
                }""",
                arg=path,
                timeout=10000,
            )
            revised = page.request.get(path).json()
            assert revised["identity_candidate"]["story_type"]["genre"] == "other"
            assert revised["mapping_preview"]["candidate_identity"]["story_type"]["genre"] == "other"
            assert "story_identity" not in {ref["milestone_id"] for ref in revised["canonical_refs"]}

            # T4 trial: Book length must be confirmed before the Identity locks it.
            # Wait for the re-render that follows the mapping change to land first.
            expect(page.get_by_test_id("preserve-identity-mapping")).to_have_count(0)
            assert page.locator("#accept-story-identity").is_disabled()
            assert "What accepting this commits your Book to" in page.locator(
                "#identity-candidate"
            ).inner_text()
            page.locator("#identity-book-length").select_option("novella")
            page.locator("#identity-set-book-length").click()
            expect(page.locator("#accept-story-identity")).to_be_enabled(timeout=10000)
            page.locator("#accept-story-identity").click()
            page.wait_for_function(
                """async (path) => {
                  const response = await fetch(path);
                  const projection = await response.json();
                  return projection.canonical_refs?.some((ref) => ref.milestone_id === "story_identity");
                }""",
                arg=path,
                timeout=10000,
            )
            assert not page_errors, page_errors
            browser.close()
    finally:
        server.stop()
        thread.join(timeout=5)
        assert not thread.is_alive()
