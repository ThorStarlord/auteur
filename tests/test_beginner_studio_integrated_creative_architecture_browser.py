"""Served Studio integration: the authored composition remains readable and source-bound."""
from copy import deepcopy
import json

import pytest
from playwright.sync_api import expect

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, prepare_architecture
from test_beginner_studio_architecture import response, working_store
from test_beginner_studio_architecture_to_realization_browser import browser as _browser_source_fixture  # noqa: F401
from test_beginner_studio_integrated_creative_architecture import CASES


@pytest.fixture(name="browser")
def _browser_alias(request):
    return request.getfixturevalue("_browser_source_fixture")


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


def test_workspace_and_studio_keep_the_same_project_context(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    working_store(tmp_path, case["vision"])
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        created = page.request.post(
            f"{base_url}/api/beginner/workspaces",
            data=json.dumps({
                "command_id": "shared-project-workspace",
                "project_id": "shared-project",
                "workspace_id": "shared-workspace",
                "premise": "A mapmaker and her sibling decide what to share about an incomplete chart.",
                "guidance_genre": "mystery",
            }),
            headers={"Content-Type": "application/json"},
        )
        assert created.status == 201
        page.goto(f"{base_url}/index.html?workspace=shared-workspace")
        expect(page.locator("#workspace-meta")).to_contain_text("shared-workspace")
        studio_link = page.get_by_role("link", name="Open in Living Story Studio")
        expect(studio_link).to_be_visible()
        expect(studio_link).to_have_attribute(
            "href", "/studio.html?canvas=shared-workspace&workspace=shared-workspace"
        )
        studio_link.click()
        expect(page).to_have_url(
            f"{base_url}/studio.html?canvas=shared-workspace&workspace=shared-workspace"
        )
        link = page.locator("#studio-workspace-return")
        expect(page.locator("#evidence-workspace")).to_have_value("shared-workspace")
        page.get_by_text("More tools", exact=True).click()
        page.locator("#show-evidence").click()
        expect(page.locator("#status")).to_contain_text("Read-only story evidence loaded")
        expect(link).to_have_text("Return to this Auteur workspace")
        expect(link).to_have_attribute("href", "/index.html?workspace=shared-workspace")
        link.click()
        expect(page).to_have_url(f"{base_url}/index.html?workspace=shared-workspace")
        expect(page.locator("#workspace-meta")).to_contain_text("shared-workspace")
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_story_vision_handoff_starts_the_same_working_project(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    store = working_store(tmp_path, case["vision"])
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/studio.html?canvas={store.canvas_id}")
        continue_link = page.locator("#studio-workspace-return")
        expect(continue_link).to_have_attribute(
            "href", f"/index.html?studio_canvas={store.canvas_id}"
        )
        continue_link.click()
        expect(page).to_have_url(
            f"{base_url}/index.html?studio_canvas={store.canvas_id}"
        )
        expect(page.locator("#new-story-premise")).to_have_value(case["vision"])
        expect(page.locator("#home-status")).to_contain_text(
            "Your saved Story Vision is ready as a working idea"
        )
        assert page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"] == []

        page.locator("#new-story-form button[type='submit']").click()
        expect(page.locator("#workspace-meta")).to_contain_text(store.canvas_id)
        studio_link = page.locator("#studio-button")
        expect(studio_link).to_have_attribute(
            "href", f"/studio.html?canvas={store.canvas_id}&workspace={store.canvas_id}"
        )
        workspaces = page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"]
        assert len(workspaces) == 1
        assert workspaces[0]["workspace_id"] == store.canvas_id
        assert workspaces[0]["project_id"] == store.canvas_id
        assert workspaces[0]["accepted_milestones"] == []

        studio_link.click()
        expect(page).to_have_url(
            f"{base_url}/studio.html?canvas={store.canvas_id}&workspace={store.canvas_id}"
        )
        expect(page.locator("#vision-text")).to_have_value(case["vision"])
        page.get_by_text("More tools", exact=True).click()
        page.locator("#show-evidence").click()
        expect(page.locator("#status")).to_contain_text("Read-only story evidence loaded")
        return_link = page.locator("#studio-workspace-return")
        expect(return_link).to_have_attribute(
            "href", f"/index.html?workspace={store.canvas_id}"
        )
        return_link.click()
        expect(page).to_have_url(f"{base_url}/index.html?workspace={store.canvas_id}")
        expect(page.locator("#workspace-meta")).to_contain_text(store.canvas_id)
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_story_vision_handoff_preserves_existing_project_identity(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    working_store(tmp_path, case["vision"])
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        created = page.request.post(
            f"{base_url}/api/beginner/workspaces",
            data=json.dumps({
                "command_id": "existing-other-project",
                "project_id": "some-other-project",
                "workspace_id": "story-one",
                "premise": "An existing author's project.",
            }),
            headers={"Content-Type": "application/json"},
        )
        assert created.status == 201
        page.goto(f"{base_url}/index.html?studio_canvas=story-one")
        expect(page).to_have_url(f"{base_url}/index.html?studio_canvas=story-one")
        expect(page.locator("#home-status")).to_contain_text(
            "A different project already uses this canvas ID"
        )
        expect(page.locator("#new-story-premise")).to_have_value("")
        workspaces = page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"]
        assert len(workspaces) == 1
        assert workspaces[0]["project_id"] == "some-other-project"
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_story_vision_handoff_resumes_unique_workspace_for_its_project(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    working_store(tmp_path, case["vision"])
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        created = page.request.post(
            f"{base_url}/api/beginner/workspaces",
            data=json.dumps({
                "command_id": "existing-workspace-for-canvas-project",
                "project_id": "story-one",
                "workspace_id": "existing-workspace",
                "premise": "A mapmaker compares the marks she can support.",
            }),
            headers={"Content-Type": "application/json"},
        )
        assert created.status == 201
        page.goto(f"{base_url}/index.html?studio_canvas=story-one")
        expect(page).to_have_url(
            f"{base_url}/index.html?workspace=existing-workspace&studio_canvas=story-one"
        )
        expect(page.locator("#workspace-meta")).to_contain_text("existing-workspace")
        page.reload()
        expect(page).to_have_url(
            f"{base_url}/index.html?workspace=existing-workspace&studio_canvas=story-one"
        )
        expect(page.locator("#workspace-meta")).to_contain_text("existing-workspace")
        expect(page.locator("#studio-button")).to_have_attribute(
            "href", "/studio.html?canvas=story-one&workspace=existing-workspace"
        )
        workspaces = page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"]
        assert len(workspaces) == 1
        assert workspaces[0]["workspace_id"] == "existing-workspace"
        assert workspaces[0]["project_id"] == "story-one"
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_story_vision_handoff_refuses_ambiguous_project_workspaces(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    working_store(tmp_path, case["vision"])
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        for workspace_id in ("first-workspace", "second-workspace"):
            created = page.request.post(
                f"{base_url}/api/beginner/workspaces",
                data=json.dumps({
                    "command_id": "create-" + workspace_id,
                    "project_id": "story-one",
                    "workspace_id": workspace_id,
                    "premise": "A mapmaker compares the marks she can support.",
                }),
                headers={"Content-Type": "application/json"},
            )
            assert created.status == 201
        page.goto(f"{base_url}/index.html?studio_canvas=story-one")
        expect(page).to_have_url(f"{base_url}/index.html?studio_canvas=story-one")
        expect(page.locator("#home-status")).to_contain_text(
            "Several workspaces use this project identity"
        )
        workspaces = page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"]
        assert {item["workspace_id"] for item in workspaces} == {
            "first-workspace", "second-workspace"
        }
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_canvas_without_saved_story_vision_does_not_create_workspace(tmp_path, browser):
    from auteur.beginner.studio_store import CanvasStore

    CanvasStore(tmp_path, "empty-canvas").create()
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/index.html?studio_canvas=empty-canvas")
        expect(page.locator("#home-status")).to_contain_text(
            "This canvas has no saved Story Vision. No workspace was created."
        )
        assert page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"] == []
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_studio_material_forms_a_source_bound_working_project_and_resumes(tmp_path, browser):
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition

    store = working_store(tmp_path, "A finite story about a crossing.")
    canvas = store.load()
    store.apply(
        "create-item",
        expected_revision=canvas.revision,
        command_id="add-observatory-chapter",
        payload={
            "item": CanvasItem(
                id="movement-one", kind="scene", title="I. The blue thread",
                content="At the threshold, Sorrel discovers a blue thread and cannot tell whether it is a map or a remnant.",
                scene_intent="Preserve wonder without proving what the Gate is.",
            ).model_dump(mode="json"),
            "position": CanvasPosition(x=180, y=120).model_dump(mode="json"),
        },
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/index.html?studio_canvas=story-one")
        expect(page.locator("#studio-source-picker")).to_be_visible()
        expect(page.locator("#studio-source-options")).to_contain_text("I. The blue thread")
        expect(page.locator("#studio-source-options")).to_contain_text("movement-one")
        expect(page.locator("#studio-source-revision")).to_contain_text("revision 2")
        page.locator("input[name='studio-source-item'][value='movement-one']").check()
        page.locator("#formalization-scope").select_option("book")
        page.locator("#new-story-form button[type=submit]").click()
        expect(page.locator("#workspace-meta")).to_contain_text("story-one")
        source_panel = page.locator("#literary-source-context")
        expect(source_panel).to_be_visible()
        expect(source_panel).to_contain_text("Working book scope")
        expect(source_panel).to_contain_text("I. The blue thread")
        expect(source_panel).to_contain_text("cannot tell whether it is a map")
        assert not errors

        server.stop()
        thread.join(timeout=5)
        assert not thread.is_alive()
        server = BeginnerWorkspaceServer(tmp_path, port=0)
        thread = server.start_in_thread()
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/index.html?workspace=story-one&studio_canvas=story-one")
        expect(page.locator("#literary-source-context")).to_contain_text("revision")
        expect(page.locator("#literary-source-context")).to_contain_text("I. The blue thread")
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_observatory_manuscript_transitions_as_a_five_chapter_working_source(tmp_path, browser):
    from pathlib import Path

    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery_models import (
        DiscoveryDirection,
        DiscoveryRecommendation,
        DiscoveryRecommendationStatus,
        LiterarySourceClaim,
        LiterarySourceReading,
    )
    from auteur.beginner.server import BeginnerRuntimeDependencies
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition
    from auteur.identity import StoryIdentity

    manuscript_path = (
        Path(__file__).parents[1]
        / "docs"
        / "creative-knowledge"
        / "progression-fantasy"
        / "the-observatory-of-salt-and-bells.md"
    )
    manuscript = manuscript_path.read_text(encoding="utf-8")
    assert "This five-chapter undertaking" in manuscript
    store = working_store(
        tmp_path,
        "A finite story: Sorrel wants to find the blue capital. Preserve wonder and open futures.",
    )
    canvas = store.load()
    store.apply(
        "create-item",
        expected_revision=canvas.revision,
        command_id="add-exact-observatory-manuscript",
        payload={
            "item": CanvasItem(
                id="observatory-manuscript",
                kind="note",
                title="The Observatory of Salt and Bells - complete five-chapter manuscript",
                content=manuscript,
            ).model_dump(mode="json"),
            "position": CanvasPosition(x=180, y=120).model_dump(mode="json"),
        },
    )
    class SourceGroundedObservatoryReader:
        def recommend(self, **kwargs):
            raise AssertionError("the manuscript journey must use source-grounded Discovery")

        def recommend_from_literary_source(
            self, *, premise, analysis, source, composition, guidance_genre
        ):
            manuscript = next(item.canvas_item.content for item in source.items if item.item_id == "observatory-manuscript")
            assert len(manuscript) < 20_000
            assert "This five-chapter undertaking" in manuscript
            reading = LiterarySourceReading(
                source_manifest_sha256=source.manifest_sha256,
                explicit_meanings=(LiterarySourceClaim(
                    statement="The undertaking is five chapters and limited to the Term 3 discovery.",
                    evidence="This five-chapter undertaking realizes the Term 3 salt observatory discovery and actual limited gate practice.",
                    source_item_ids=("observatory-manuscript",),
                ),),
                supported_interpretations=(LiterarySourceClaim(
                    statement="The discovery changes Sorrel's experience from imagined possibility toward historical evidence.",
                    evidence="It was more extraordinary than an illustration.",
                    source_item_ids=("observatory-manuscript",),
                ),),
                uncertain_inferences=(LiterarySourceClaim(
                    statement="The capital, route and later milestones remain open.",
                    evidence="The exact blue-capital location, long-distance frame recovery, moving-anchor milestone and eventual first entry remain prospective.",
                    source_item_ids=("observatory-manuscript",),
                ),),
            )
            identity = StoryIdentity.model_validate({
                "title": "The Observatory of Salt and Bells",
                "core_answer": "Sorrel and her companions turn a limited observatory expedition into a more specific historical lead while leaving the blue capital's location and route unknown.",
                "story_type": {
                    "medium": "short_story", "mode": "adventure", "genre": "other",
                    "subgenres": [], "length_class": "short_story",
                },
                "target_experience": {
                    "primary": "wonder", "progression": "expectation to uncertainty to wonder", "avoid": [],
                },
                "central_engine": {
                    "want": "Sorrel wants to find the blue capital.",
                    "resistance": "Fragmentary archival evidence cannot prove a destination or working route.",
                    "conflict": "The longing for a place meets the limits of careful historical evidence.",
                    "stakes": "Whether Sorrel can make the capital more imaginable without claiming more than the records establish.",
                    "change": "Sorrel carries a richer, better-grounded question while the search continues.",
                },
                "open_questions": [
                    "Where was the Gate of Blue Rain?",
                    "Does a usable long-distance route remain?",
                    "What future will Sorrel and Ren choose?",
                ],
                "recommendation_mode": "open_ended",
                "best_basis": "faithful_to_input",
            })
            return DiscoveryRecommendation(
                recommendation_id="observatory-source-reading",
                source_analysis_id=analysis.analysis_id,
                source_basis_fingerprint="0" * 64,
                status=DiscoveryRecommendationStatus.NEEDS_AUTHOR_CHOICE,
                recommended_direction_id=None,
                rationale="Review the source-grounded reading and working Identity proposal.",
                directions=(DiscoveryDirection(
                    direction_id="observatory-working-identity",
                    title=identity.title,
                    summary=identity.core_answer,
                    identity_candidate=identity,
                    architecture_summary="A bounded archival expedition yielding a partial discovery.",
                    source_analysis_id=analysis.analysis_id,
                    source_component_ids=tuple(item.component_id for item in analysis.components),
                ),),
                literary_source_manifest_sha256=source.manifest_sha256,
                literary_source_reading=reading,
            )

    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=DeterministicArchitectureAnalyzer(),
        discovery_recommender=SourceGroundedObservatoryReader(),
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/index.html?studio_canvas={store.canvas_id}")
        page.locator(
            "input[name='studio-source-item'][value='observatory-manuscript']"
        ).check()
        page.locator("#formalization-scope").select_option("book")
        page.locator("#new-story-form button[type=submit]").click()
        expect(page.locator("#literary-source-context")).to_be_visible()
        projection = page.request.get(
            f"{base_url}/api/beginner/workspaces/{store.canvas_id}"
        ).json()
        manifest = projection["workspace"]["literary_source"]
        assert manifest["scope"] == "book"
        assert manifest["items"][0]["canvas_item"]["id"] == "story-vision"
        carried = manifest["items"][1]["canvas_item"]["content"]
        assert carried == manuscript
        import re

        assert re.findall(r"(?m)^## ([IVX]+\..*)$", carried) == [
            "I. A holiday that counts as school",
            "II. The white country",
            "III. The wrong blue city",
            "IV. The room above the water",
            "V. The returning door",
        ]
        assert projection["canonical_refs"] == []

        page.locator("#continue-architecture").click()
        expect(page.locator("#discovery-surface")).to_be_visible()
        expect(page.locator("#discovery-directions")).to_contain_text("Reading the selected manuscript")
        expect(page.locator("#discovery-directions")).to_contain_text("Explicitly established")
        expect(page.locator("#discovery-directions")).to_contain_text("Supported interpretation")
        expect(page.locator("#discovery-directions")).to_contain_text("Uncertain inference")
        expect(page.locator("#discovery-directions")).to_contain_text("none are accepted story facts")
        expect(page.locator("#discovery-directions")).to_contain_text("leaving the blue capital's location and route unknown")
        discovery = page.request.get(
            f"{base_url}/api/beginner/workspaces/{store.canvas_id}"
        ).json()
        assert discovery["discovery"]["status"] == "needs_author_choice"
        assert discovery["canonical_refs"] == []
        assert discovery["workspace"]["literary_source"]["manifest_sha256"] == manifest["manifest_sha256"]

        page.locator("#discovery-directions").get_by_role("button", name="Use this direction").click()
        expect(page.locator("#identity-surface")).to_be_visible()
        expect(page.locator("#identity-candidate")).to_contain_text("The Observatory of Salt and Bells")
        expect(page.locator("#identity-candidate")).to_contain_text("This five-chapter undertaking realizes")
        identity_review = page.request.get(
            f"{base_url}/api/beginner/workspaces/{store.canvas_id}"
        ).json()
        assert "story_direction" in [ref["milestone_id"] for ref in identity_review["canonical_refs"]]
        assert "story_identity" not in [ref["milestone_id"] for ref in identity_review["canonical_refs"]]
        assert identity_review["identity_candidate"]["literary_source_reading"]["source_manifest_sha256"] == manifest["manifest_sha256"]
        assert not (tmp_path / "story_identity.yaml").exists()

        # This isolated browser Project makes an explicit simulated-author
        # Identity acceptance through the existing owner, then reviews the
        # source-derived five-Chapter alignment without accepting Structure.
        page.locator("#accept-story-identity").click()
        expect(page.locator("#source-organization-panel")).to_be_visible()
        expect(page.locator("#source-organization-panel")).to_contain_text("WORKING / NOT ACCEPTED")
        expect(page.locator("#source-organization-panel")).to_contain_text("Chapter 5: V. The returning door")
        organization = page.request.get(
            f"{base_url}/api/beginner/workspaces/{store.canvas_id}"
        ).json()
        source_organization = organization["source_organization"]
        assert source_organization["source_manifest_sha256"] == manifest["manifest_sha256"]
        assert [entry["source_heading"] for entry in source_organization["chapters"]] == [
            "I. A holiday that counts as school",
            "II. The white country",
            "III. The wrong blue city",
            "IV. The room above the water",
            "V. The returning door",
        ]
        assert source_organization["scene_boundaries_proposed"] is False
        assert "whole_story_structure" not in [ref["milestone_id"] for ref in organization["canonical_refs"]]

        server.stop()
        thread.join(timeout=5)
        assert not thread.is_alive()
        server = BeginnerWorkspaceServer(tmp_path, port=0)
        thread = server.start_in_thread()
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/index.html?workspace={store.canvas_id}")
        resumed = page.request.get(
            f"{base_url}/api/beginner/workspaces/{store.canvas_id}"
        ).json()
        assert resumed["workspace"]["literary_source"]["manifest_sha256"] == manifest["manifest_sha256"]
        assert resumed["workspace"]["literary_source"]["items"][1]["canvas_item"]["content"] == manuscript
        resumed_milestones = [ref["milestone_id"] for ref in resumed["canonical_refs"]]
        assert "story_direction" in resumed_milestones
        assert "story_identity" in resumed_milestones
        assert resumed["identity_candidate"]["literary_source_reading"]["source_manifest_sha256"] == manifest["manifest_sha256"]
        assert resumed["source_organization"]["source_manifest_sha256"] == manifest["manifest_sha256"]
        assert [entry["source_heading"] for entry in resumed["source_organization"]["chapters"]] == [
            "I. A holiday that counts as school",
            "II. The white country",
            "III. The wrong blue city",
            "IV. The room above the water",
            "V. The returning door",
        ]
        assert "whole_story_structure" not in resumed_milestones
        assert resumed["discovery"]["status"] == "needs_author_choice"
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)
