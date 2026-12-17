"""Served Studio integration: the authored composition remains readable and source-bound."""
from copy import deepcopy
import json

import pytest
from playwright.sync_api import expect

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import (
    complete_architecture,
    prepare_architecture,
    project_architecture,
)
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

        page.locator("#formalization-scope").select_option("book")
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


def test_story_vision_handoff_carries_exact_applied_architecture_as_working_context(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    store = working_store(tmp_path, case["vision"])
    prepared = prepare_architecture(store)
    applied = complete_architecture(store, response(prepared, deepcopy(case["candidate"])))
    candidate_sha = applied["candidate_request_sha256"]
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/studio.html?canvas={store.canvas_id}")
        page.locator("#studio-workspace-return").click()
        expect(page).to_have_url(f"{base_url}/index.html?studio_canvas={store.canvas_id}")
        expect(page.locator("#studio-architecture-context")).to_be_visible()
        expect(page.locator("#studio-architecture-context")).to_contain_text("WORKING / NOT ACCEPTED")
        expect(page.locator("#studio-architecture-context")).to_contain_text(candidate_sha)
        expect(page.locator("#carry-studio-architecture")).to_be_checked()
        page.locator("#formalization-scope").select_option("book")
        page.locator("#new-story-form button[type='submit']").click()
        expect(page.locator("#workspace-meta")).to_contain_text(store.canvas_id)

        projection = page.request.get(
            f"{base_url}/api/beginner/workspaces/{store.canvas_id}"
        ).json()
        source = projection["workspace"]["literary_source"]
        context = source["studio_architecture"]
        assert source["items"][0]["item_id"] == "story-vision"
        assert source["scope"] == "book"
        assert context["authority_status"] == "WORKING / NOT ACCEPTED"
        assert context["candidate_request_sha256"] == candidate_sha
        assert context["candidate_sha256"]
        assert context["candidate"] == applied["candidate"]
        assert projection["canonical_refs"] == []

        # A fresh served process restores the same noncanonical candidate reference.
        page.goto(f"{base_url}/index.html?workspace={store.canvas_id}")
        expect(page.locator("#literary-source-context")).to_be_visible()
        expect(page.locator("#literary-source-context")).to_contain_text("Working Studio Architecture")
        expect(page.locator("#literary-source-context")).to_contain_text(candidate_sha)
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)


def test_story_vision_handoff_refuses_a_superseded_studio_architecture(tmp_path, browser):
    case = next(row for row in CASES if row["id"] == "last-message")
    store = working_store(tmp_path, case["vision"])
    prepared = prepare_architecture(store)
    applied = complete_architecture(store, response(prepared, deepcopy(case["candidate"])))
    candidate_sha = applied["candidate_request_sha256"]
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        base_url = f"http://127.0.0.1:{server.port}"
        page.goto(f"{base_url}/index.html?studio_canvas={store.canvas_id}")
        expect(page.locator("#carry-studio-architecture")).to_be_checked()
        # A newer Studio request supersedes the inspected applied candidate before Project creation.
        prepare_architecture(store, "Preserve the author's intent but develop a different working possibility.")
        page.locator("#formalization-scope").select_option("book")
        page.locator("#new-story-form button[type='submit']").click()
        expect(page.locator("#home-status")).to_contain_text("Studio Architecture changed after inspection")
        assert page.request.get(f"{base_url}/api/beginner/workspaces").json()["workspaces"] == []
        assert project_architecture(store)["status"] == "awaiting_host_agent"
        assert candidate_sha == project_architecture(store)["candidate_request_sha256"]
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


def test_observatory_manuscript_transitions_as_a_five_chapter_working_source(tmp_path, browser, capsys):
    from pathlib import Path

    from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
    from auteur.beginner.discovery_models import (
        DiscoveryDirection,
        DiscoveryRecommendation,
        DiscoveryRecommendationStatus,
        LiteraryChapterReading,
        LiterarySourceClaim,
        LiterarySourceReading,
    )
    from auteur.beginner.server import BeginnerRuntimeDependencies
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition
    from auteur.beginner.literary_formalization import source_chapter_sections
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
                chapter_readings=tuple(
                    LiteraryChapterReading(
                        chapter_index=alignment.chapter_index,
                        source_item_id=alignment.source_item_id,
                        source_heading=alignment.source_heading,
                        source_section_sha256=alignment.source_section_sha256,
                        literary_function=(
                            "Establish the expedition's distinct purposes" if alignment.chapter_index == 1 else
                            "Develop the companions' independent purposes through the expedition" if alignment.chapter_index < 5 else
                            "Close the expedition while keeping future choices open"
                        ),
                        advancing_threads=("Sorrel's search for the blue capital", "The companions' independent aims"),
                        character_pressure="The discoveries test how the travelers value different measures of success.",
                        setups=("Sorrel's tile does not establish a destination",) if alignment.chapter_index == 1 else (),
                        payoffs=("Sorrel adds a question-marked island to her imagined map",) if alignment.chapter_index == 5 else (),
                        reader_after="The reader holds wonder and evidential uncertainty together.",
                        interpretation=(
                            "Distinct purposes establish different measures of value before the companions share the expedition."
                            if alignment.chapter_index == 1 else
                            "Travel makes the coastal place valuable in its own right while Jessa forms an independent station ambition."
                            if alignment.chapter_index == 2 else
                            "Sorrel recognizes Ren's key research as independent scholarship, repairing their exchange without settling their future."
                            if alignment.chapter_index == 3 else
                            "Ren's archival method and Sorrel's remembered name make a fragmentary lead newly resonant without proving a route."
                            if alignment.chapter_index == 4 else
                            "The expedition closes while practical gains, independent accomplishments, and Sorrel's open search remain together."
                        ),
                        uncertainty=("The blue capital's location remains unknown.",),
                        proposed_developments=(),
                        evidence=section.splitlines()[2] if len(section.splitlines()) > 2 else section.splitlines()[0],
                    )
                    for alignment, section in source_chapter_sections(source)
                ),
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

        # This is a disposable Project with attributed simulated author choices.
        # Use the served decision and acceptance owners to establish Structure;
        # never seed an accepted prerequisite directly into session files.
        def current_projection():
            response = page.request.get(f"{base_url}/api/beginner/workspaces/{store.canvas_id}")
            assert response.ok
            return response.json()

        def command(slug, payload=None):
            current = current_projection()
            response = page.request.post(
                f"{base_url}/api/beginner/workspaces/{store.canvas_id}/commands/{slug}",
                data={
                    "workspace_id": store.canvas_id,
                    "expected_session_version": current["session_version"],
                    "command_id": f"observatory-{slug}-{current['session_version']}",
                    "payload": payload or {},
                },
            )
            assert response.ok, response.text()
            return response.json()

        structure = current_projection()
        turns = 0
        while not structure["reviews"]["story_structure"]["review_available"]:
            card = structure["decision_card"]
            assert card is not None
            option = card.get("recommendation")
            if option not in card["options"]:
                option = card["options"][0]
            command("select", {"card_id": card["card_id"], "option": option})
            command("continue", {"card_id": card["card_id"]})
            structure = current_projection()
            turns += 1
            assert turns < 100
        command("open-review", {"stage": "story_structure"})
        structure = command("accept-structure")
        assert "whole_story_structure" in [ref["milestone_id"] for ref in structure["canonical_refs"]]
        assert structure["continuation"]["outline_proposal"] is None
        command("seed-blueprint")

        # The live served UI now forms a substantive source-grounded Outline,
        # lets the simulated author revise it, and preserves the prior reading.
        page.reload()
        page.locator("[data-continuation-action='propose-outline']").click()
        editor = page.locator("[aria-label='Review and revise source-grounded Outline']")
        expect(editor).to_be_visible()
        assert editor.locator(".source-outline-chapter").count() == 5
        expect(editor).to_contain_text("Ren's key research")
        purpose = editor.locator('[data-outline-chapter="3"][data-outline-field="purpose"]')
        purpose.fill("Ren's independent scholarship lets Sorrel see the archival lead more clearly.")
        version_before_revision = current_projection()["session_version"]
        page.locator("[data-save-source-outline]").click()
        page.wait_for_function(
            "version => document.querySelector('#workspace-meta').textContent.includes('version ' + version)",
            arg=version_before_revision + 1,
        )
        revised = current_projection()
        assert revised["continuation"]["outline_proposal"]["chapters"][2]["purpose"].startswith("Ren's independent")
        assert (
            revised["continuation"]["outline_proposal"]["chapters"][0]["source_section_sha256"]
            == source_organization["chapters"][0]["source_section_sha256"]
        )
        assert len(revised["continuation"]["outline_history"]) == 1
        assert revised["continuation"]["outline_history"][0]["chapters"][2]["purpose"] != revised["continuation"]["outline_proposal"]["chapters"][2]["purpose"]
        version_before_acceptance = current_projection()["session_version"]
        page.locator("[data-continuation-action='accept-outline']").click()
        page.wait_for_function(
            "version => document.querySelector('#workspace-meta').textContent.includes('version ' + version)",
            arg=version_before_acceptance + 1,
        )
        accepted_outline = current_projection()
        assert accepted_outline["continuation"]["outline_accepted"]
        assert len(accepted_outline["continuation"]["outline_proposal"]["chapters"]) == 5
        expect(page.locator("[data-reopen-source-outline]")).to_be_visible()
        assert page.locator("[aria-label='Review and revise source-grounded Outline']").count() == 0
        version_before_chapter = accepted_outline["session_version"]
        page.locator("[data-continuation-action='propose-chapter-plan']").click()
        page.wait_for_function(
            "version => document.querySelector('#workspace-meta').textContent.includes('version ' + version)",
            arg=version_before_chapter + 1,
        )
        chapter_plan = current_projection()
        assert chapter_plan["continuation"]["chapter_plan"]["chapter_index"] == 1
        assert "Distinct purposes" in chapter_plan["continuation"]["chapter_plan"]["what_changes"]

        command("accept-chapter-plan")
        scene_proposal = command("propose-scene-plans")
        assert len(scene_proposal["continuation"]["scene_plans"]) == 1
        assert not scene_proposal["continuation"]["scene_plans_accepted"]
        page.reload()
        scene_editor = page.locator('[aria-label="Review and revise working Scene proposal"]')
        expect(scene_editor).to_be_visible()
        scene_editor.locator("[data-remove-scene-plan]").click()
        scene_composition = [
            {
                "scene_id": "market-letter",
                "pov": "Sorrel",
                "location": "Noon Market",
                "purpose": "Sorrel receives Ren's archive news and invites Kio, whose own ribbon event gives him a different priority.",
                "key_events": "Ren brings the index letter\nKio chooses his exchange demonstration",
                "entry_state": "Sorrel is drawing a city she has never seen.",
                "immediate_goal": "Learn whether the old observatory offers a real lead.",
                "conflict": "The index opens a bounded inquiry without confirming the city or route.",
                "important_change": "The expedition gains companions with independent purposes.",
                "ending_state": "Sorrel has an invitation; Kio has chosen to stay for his own event.",
                "continuity_constraints": "Keep the blue capital and route unknown.",
            },
            {
                "scene_id": "evening-preparations",
                "pov": "Sorrel",
                "location": "Sorrel's room",
                "purpose": "Jessa prepares for the trip from her practical station-building ambitions while Sorrel confronts what the tile can and cannot prove.",
                "key_events": "Jessa checks return allocations and supplies\nSorrel distinguishes the tile from a destination",
                "entry_state": "The expedition is agreed but has not begun.",
                "immediate_goal": "Prepare for a week away.",
                "conflict": "Sorrel hopes for a lost capital while Jessa attends to durable, ordinary needs.",
                "important_change": "Jessa's independent practical desire becomes part of the journey's texture.",
                "ending_state": "The bags and responsibilities are ready without resolving the mystery.",
                "continuity_constraints": "Jessa's station ambition is not a promise to find the capital.",
            },
            {
                "scene_id": "atlas-in-the-corridor",
                "pov": "Sorrel",
                "location": "Academy corridor",
                "purpose": "The companions gather their things and leave for supper together.",
                "key_events": "Ren struggles with the atlas\nJessa takes it and Sorrel takes Ren's arm",
                "entry_state": "The expedition remains prospective.",
                "immediate_goal": "Get downstairs together.",
                "conflict": "Travel preparation brings their distinct habits into contact without requiring agreement about Kio's choice.",
                "important_change": "Their companionship is shown through small acts of help.",
                "ending_state": "They go downstairs to supper.",
                "continuity_constraints": "Preserve Kio's independent decision to stay for the ribbon event.",
            },
        ]
        for index, scene in enumerate(scene_composition):
            page.locator("[data-add-scene-plan]").click()
            fieldset = scene_editor.locator(".source-scene-plan").nth(index)
            for field, value in scene.items():
                fieldset.locator(f'[data-scene-field="{field}"]').fill(value)
        version_before_scene_revision = current_projection()["session_version"]
        page.locator("[data-save-scene-plans]").click()
        page.wait_for_function(
            "version => document.querySelector('#workspace-meta').textContent.includes('version ' + version)",
            arg=version_before_scene_revision + 1,
        )
        revised_scenes = current_projection()["continuation"]
        assert [scene["scene_id"] for scene in revised_scenes["scene_plans"]] == [
            "market-letter",
            "evening-preparations",
            "atlas-in-the-corridor",
        ]
        assert len(revised_scenes["scene_plan_history"]) == 1
        assert not revised_scenes["scene_plans_accepted"]
        command("accept-scene-plans")
        handoff = command("prepare-draft-handoff")
        assert handoff["continuation"]["draft_handoff"]["source_manifest_sha256"] == manifest["manifest_sha256"]

        page.reload()
        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/chapter-generation/prepare")
        ) as prepared_response:
            page.locator('[data-chapter-launch="host-agent"]').click()
        assert prepared_response.value.status == 202, prepared_response.value.text()
        prepared = prepared_response.value.json()
        expect(page.locator('[data-testid="chapter-agent-handoff"]')).to_be_visible()
        from auteur.host_agent import build_host_agent_response, load_host_agent_request, write_host_agent_response
        from auteur.beginner.chapter_generation import main as chapter_generation_main

        host_request = load_host_agent_request(tmp_path / prepared["request_path"])
        assert manifest["manifest_sha256"] in host_request.user
        assert "working source material; not accepted narrative fact" in host_request.user
        assert "scene_id: market-letter" in host_request.user
        assert "Kio chooses his exchange demonstration" in host_request.user
        first_division = manuscript.split("## I. A holiday that counts as school", 1)[1].split("\n## II.", 1)[0].strip()
        response_path = tmp_path / prepared["response_path"]
        write_host_agent_response(
            response_path,
            build_host_agent_response(host_request, first_division),
        )
        assert chapter_generation_main([
            "--project", str(tmp_path),
            "--chapter", "1",
            "--workspace-id", store.canvas_id,
            "--expected-session-version", str(current_projection()["session_version"]),
            "complete",
            "--command-id", prepared["command_id"],
            "--response-file", str(response_path),
        ]) == 0
        capsys.readouterr()
        page.locator("[data-chapter-agent-check]").click()
        expect(page.locator("#post-draft-review")).to_be_visible()
        expect(page.locator('[aria-label="Chapter draft prose"]')).to_contain_text(
            "Sorrel had a theory that all the most important things"
        )
        drafted = current_projection()
        assert drafted["continuation"]["draft_status"] == "drafted"
        assert drafted["continuation"]["scene_plans_accepted"]
        working_draft = tmp_path / "chapters" / "01" / "draft_v1.md"
        assert working_draft.read_text(encoding="utf-8").rstrip() == first_division
        candidate_meta = json.loads(
            (tmp_path / "chapters" / "01" / "draft_v1.meta.json").read_text(encoding="utf-8")
        )
        assert candidate_meta["candidate_sha256"]
        assert candidate_meta["generation_request_sha256"] == prepared["request_sha256"]
        assert candidate_meta["generation_source_fingerprint"]
        assert candidate_meta["generation_response_sha256"]
        assert not (tmp_path / "chapters" / "01" / "final.md").exists()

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
        assert len(resumed["continuation"]["outline_proposal"]["chapters"]) == 5
        assert len(resumed["continuation"]["outline_history"]) == 1
        assert resumed["continuation"]["outline_proposal"]["source_manifest_sha256"] == manifest["manifest_sha256"]
        assert [scene["scene_id"] for scene in resumed["continuation"]["scene_plans"]] == [
            "market-letter",
            "evening-preparations",
            "atlas-in-the-corridor",
        ]
        assert len(resumed["continuation"]["scene_plan_history"]) == 1
        assert resumed["continuation"]["chapter_plan"]["chapter_index"] == 1
        assert resumed["continuation"]["draft_status"] == "drafted"
        assert resumed["continuation"]["scene_plans_accepted"]
        assert (tmp_path / "chapters" / "01" / "draft_v1.md").read_text(encoding="utf-8").rstrip() == first_division
        assert [entry["source_heading"] for entry in resumed["source_organization"]["chapters"]] == [
            "I. A holiday that counts as school",
            "II. The white country",
            "III. The wrong blue city",
            "IV. The room above the water",
            "V. The returning door",
        ]
        assert "whole_story_structure" in resumed_milestones
        assert resumed["discovery"]["status"] == "needs_author_choice"
        assert not (tmp_path / "chapters" / "01" / "final.md").exists()
        assert not errors
    finally:
        page.close()
        server.stop()
        thread.join(timeout=5)
