"""Architecture context leads into source-focused, explicitly requested realization."""
import json
import os

import pytest
from playwright.sync_api import sync_playwright

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, prepare_architecture
from auteur.beginner.studio_realization import (
    complete_realization, prepare_realization, project_realization,
)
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


def store_with_architecture(root, canvas_id):
    store = CanvasStore(root, canvas_id)
    store.create()
    store.apply(
        "create-item",
        expected_revision=0,
        command_id="vision",
        payload={
            "item": {
                "id": "story-vision",
                "kind": "note",
                "title": "Story Vision",
                "content": "A recurring allocation changes what people owe one another.",
            },
            "position": {"x": 40, "y": 50},
        },
    )
    pending = prepare_architecture(store)
    request = HostAgentRequest(**pending["request"])
    candidate = {
        "schema_version": 2,
        "summary": "Recurring allocation turns shared constraints into contested choices.",
        "nodes": [
            {
                "id": "allocation_engine",
                "title": "Water allocation process",
                "category": "engine",
                "summary": "Communities negotiate distribution and repair priorities.",
            },
            {
                "id": "inherited_obligation",
                "title": "Inherited obligations",
                "category": "theme",
                "summary": "Past decisions become present claims.",
            },
        ],
        "links": [
            {
                "id": "allocation-carries-forward",
                "source": "allocation_engine",
                "target": "inherited_obligation",
                "function": "Decisions create claims that return in later cycles.",
            },
        ],
    }
    response = build_host_agent_response(
        request, json.dumps(candidate), runtime="browser-test", model="fixture",
    )
    complete_architecture(store, response.model_dump())
    return store


def realization_focus(store):
    projection = project_realization(store)
    assert projection["request"] is not None
    request_user = json.loads(projection["request"]["user"])
    return request_user["source"]["focus_ids"]


def test_component_continuation_preserves_focus_and_whole_story_remains_available(
    tmp_path, browser,
):
    focused = store_with_architecture(tmp_path, "focused-story")
    whole = store_with_architecture(tmp_path, "whole-story")
    focused_revision = focused.load().revision
    whole_revision = whole.load().revision
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append((request.method, request.url)))
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=focused-story")
        engine = page.locator('#nodes .node.candidate[data-item-id="allocation_engine"]')
        engine.wait_for()
        engine.click()
        assert page.locator("#source-title").inner_text() == "Water allocation process"
        assert "Communities negotiate distribution" in page.locator("#source-description").inner_text()
        assert page.locator("#architecture-realization-continuation").is_visible()

        page.get_by_role("button", name="Develop this in Story Realization").click()
        assert page.locator("#realization-focus-label").inner_text() == (
            "Architecture focus: Water allocation process"
        )
        assert not any(method == "POST" and "/realization/prepare" in url
                       for method, url in requests)
        assert focused.load().revision == focused_revision
        assert project_realization(focused)["request"] is None

        page.get_by_role("button", name="Develop concrete story material").click()
        page.locator("#realization-handoff").wait_for(state="visible")
        assert realization_focus(focused) == ["allocation_engine"]
        assert page.locator("#realization-request").input_value()
        assert focused.load().revision == focused_revision
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not (tmp_path / "blueprint.yaml").exists()

        page.get_by_role("button", name="Narrative Architecture").click()
        assert page.locator("#source-title").inner_text() == "Water allocation process"
        assert page.locator("#architecture-realization-continuation").is_visible()
        page.reload()
        page.locator('#nodes .node.candidate[data-item-id="allocation_engine"]').wait_for()
        assert page.locator("#source-title").inner_text() == "Water allocation process"
        assert page.locator('#nodes .node.candidate[data-item-id="allocation_engine"]')\
            .get_attribute("aria-pressed") == "true"
        assert focused.load().revision == focused_revision

        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=whole-story")
        page.locator('#nodes .node.candidate[data-item-id="allocation_engine"]').wait_for()
        assert page.locator("#architecture-realization-continuation").is_hidden()
        page.get_by_role("button", name="Story Realization").click()
        assert page.locator("#realization-focus-label").inner_text() == "Architecture focus: whole story"
        page.get_by_role("button", name="Develop concrete story material").click()
        page.locator("#realization-handoff").wait_for(state="visible")
        assert realization_focus(whole) == []
        assert whole.load().revision == whole_revision
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not (tmp_path / "blueprint.yaml").exists()
        assert errors == []
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()

def test_realization_scene_carries_editable_intent_to_quick_draft(tmp_path, browser):
    """A source-linked concrete scene becomes editable, but never automatically accepted."""
    story = "A recurring allocation changes what people owe one another."
    scene = "In the flood assembly, neighbors negotiate repairs before any claim is settled."
    store = store_with_architecture(tmp_path, "scene-bridge")
    pending = prepare_realization(store, ["allocation_engine"])
    request = HostAgentRequest(**pending["request"])
    proposal = {
        "schema_version": 1,
        "summary": "One proposed concrete scene, not accepted story.",
        "elements": [{
            "id": "assembly_scene", "kind": "scene", "title": "Assembly after the storm",
            "description": scene, "architecture_refs": ["allocation_engine"],
        }],
        "links": [], "architecture_feedback": [], "open_questions": [],
    }
    response = build_host_agent_response(
        request, json.dumps(proposal), runtime="browser-test", model="fixture",
    )
    assert complete_realization(store, response.model_dump())["status"] == "ready"

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    quick_draft_requests = []

    def observe_request(request):
        if request.method == "POST" and request.url.endswith("/api/beginner/quick-draft"):
            quick_draft_requests.append(json.loads(request.post_data))
    page.on("request", observe_request)
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=scene-bridge")
        page.wait_for_function('!document.querySelector("#canvas-picker").disabled')
        page.locator("#workspace-realization").click()
        page.locator("#layer-view").select_option("realization_candidates")
        page.locator('#nodes .node.realization[data-item-id="assembly_scene"]').click()
        page.locator("#realization-copy").click()
        page.locator("#write").click()
        page.evaluate('document.getElementById("scene-generation").open = true')

        # The model's concrete proposal stays editable and working only.
        # Provenance is structured (#611): the manuscript starts empty, and the
        # proposal text is editable generation intent without provenance labels.
        assert page.locator("#scene-intent").input_value() == scene
        assert page.locator("#scene-premise").input_value() == ""
        assert page.locator("#scene-text").input_value() == ""
        page.locator("#use-scene-as-intent").click()
        assert "Write some scene notes first" in page.locator("#generation-status").inner_text()
        assert page.locator("#scene-intent").input_value() == scene
        assert quick_draft_requests == []
        copied_origin = next(
            item for item in store.load().items if item.title == "Assembly after the storm"
        ).proposal_origin
        assert copied_origin.model_dump(mode="json") == {
            "request_sha": pending["request"]["request_sha256"],
            "source_ref": "realization/elements/assembly_scene",
            "source_kind": "realization_element", "focus_id": "assembly_scene",
            "architecture_request_sha": json.loads(pending["request"]["user"])["source"][
                "architecture_request_sha256"],
            "architecture_refs": ["allocation_engine"], "stale_at_adoption": False,
        }

        # Premise is NOT inferred from a Story Vision that might only describe mood.
        page.locator("#generate-scene").click()
        assert "premise and a scene intent" in page.locator("#generation-status").inner_text()
        assert quick_draft_requests == []
        page.locator("#use-vision-as-premise").click()
        assert page.locator("#scene-premise").input_value() == story
        assert quick_draft_requests == []

        # The explicit copy must not overwrite a user-edited premise.
        authored_premise = "A town decides how to share the water and repair the canal."
        authored_scene = "The assembly refuses a seemingly fair but harmful compromise."
        authored_experience = "Wonder at communal care, with unease about what it costs."
        page.locator("#scene-premise").fill(authored_premise)
        page.locator("#use-vision-as-premise").click()
        assert page.locator("#scene-premise").input_value() == authored_premise
        page.locator("#scene-intent").fill(authored_scene)
        page.locator("#scene-reader-experience").fill(authored_experience)

        page.locator("#scene-text").fill("The hall smelled of river mud.")
        page.locator("#draft-story").check()
        page.locator("#draft-context").check()
        # Quick Draft is staged only through a fresh, explicit action.
        with page.expect_response(
            lambda res: res.url.endswith("/api/beginner/quick-draft")
            and res.request.method == "POST"
        ) as staging:
            page.locator("#generate-scene").click()
        assert staging.value.status == 202
        assert quick_draft_requests == [{
            "premise": authored_premise,
            "first_scene": authored_scene,
            "reader_experience": authored_experience,
            "complete_story": True,
            "scene_source": quick_draft_requests[0]["scene_source"],
        }]
        page.wait_for_function(
            'document.querySelector("#generation-status").textContent'
            '.includes("Request staged for the active coding agent")'
        )
        page.locator("#save-scene").click()
        page.wait_for_function(
            'document.querySelector("#status").textContent.includes("Working canvas saved locally")'
        )
        saved = store.load()
        copied = [item for item in saved.items if item.title == "Assembly after the storm"]
        assert len(copied) == 1
        assert copied[0].scene_premise == authored_premise
        assert copied[0].scene_intent == authored_scene
        assert copied[0].scene_reader_experience == authored_experience
        assert copied[0].quick_draft_session_id
        assert copied[0].proposal_origin == copied_origin
        path = tmp_path / ".auteur" / "quick_draft" / copied[0].quick_draft_session_id
        staged = json.loads((path / "host_agent_request.json").read_text(encoding="utf8"))
        context = json.loads(staged["user"].split("## SELECTED LITERARY CONTEXT\n")[1])
        assert context["prior_prose"] == "The hall smelled of river mud."
        assert context["possibility"]["description"] == scene
        assert context["origin"]["request_sha"] == request.request_sha256
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not (tmp_path / "blueprint.yaml").exists()
        assert not (tmp_path / "chapters").exists()

        page.reload()
        page.wait_for_function('!document.querySelector("#canvas-picker").disabled')
        page.locator("#write").click()
        assert page.locator("#scene-premise").input_value() == authored_premise
        assert page.locator("#scene-intent").input_value() == authored_scene
        assert page.locator("#scene-reader-experience").input_value() == authored_experience
        assert page.locator("#refresh-draft").is_visible()
        page.locator("#scene-reader-experience").fill("Only the unease remains.")
        assert "linked Quick Draft" in page.locator("#generation-status").inner_text()
        assert len(quick_draft_requests) == 1

        # Copying the same proposal again after re-entry selects the working copy.
        page.locator("#workspace-realization").click()
        page.locator("#layer-view").select_option("realization_candidates")
        page.locator('#nodes .node.realization[data-item-id="assembly_scene"]').click()
        # Leaving the open editor saves it first; let that save settle before copying.
        page.wait_for_function(
            'document.querySelector("#status").textContent.includes("Working canvas saved locally")'
        )
        page.locator("#realization-copy").click()
        assert "Already copied" in page.locator("#status").inner_text()
        assert [item.title for item in store.load().items].count("Assembly after the storm") == 1

        # Linked candidates survive subsequent source edits. Compare actual sources,
        # since merely linking a request has already advanced the canvas revision.
        from auteur.quick_draft import complete_quick_draft_host_agent_response
        session = copied[0].quick_draft_session_id
        url = f"http://127.0.0.1:{server.port}/api/beginner/quick-draft/{session}"
        assert not page.request.get(url).json().get("historical_sources")
        page.goto("about:blank")
        current = store.load()
        saved_item = next(row for row in current.items if row.id == copied[0].id)
        store.apply("update-item", expected_revision=current.revision, command_id="new-prose",
                    payload={"item": saved_item.model_copy(update={"content": "Grit on the benches."})
                             .model_dump(mode="json")})
        assert page.request.get(url).json()["historical_sources"] == ["saved prose"]
        store.apply("create-item", expected_revision=store.load().revision, command_id="new-direction",
                    payload={"item": {"id": "aim", "kind": "note", "title": "Cost",
                                      "content": "Let the compromise hurt.", "intention_status": "active"},
                             "position": {"x": 15, "y": 35}})
        complete_quick_draft_host_agent_response(tmp_path, session, build_host_agent_response(
            HostAgentRequest(**staged), "Earlier working prose.", runtime="browser-test", model="fixture",
        ))
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=scene-bridge")
        page.wait_for_function('!document.querySelector("#canvas-picker").disabled')
        page.locator("#write").click()
        page.locator("#refresh-draft").click()
        page.wait_for_function(
            'document.querySelector("#generation-status").textContent.includes("saved prose and creative intentions")'
        )
        assert page.locator("#generated-prose").input_value().strip() == "Earlier working prose."
        assert (path / "scene_draft.md").read_text(encoding="utf8").strip() == "Earlier working prose."
        assert len(quick_draft_requests) == 1
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_vision_to_premise_refuses_truncation_or_fabrication(tmp_path, browser):
    """A broad author Vision is not silently converted into a clipped premise."""
    long_store = CanvasStore(tmp_path, "long-vision")
    long_store.create()
    long_store.apply(
        "create-item", expected_revision=0, command_id="long-vision",
        payload={
            "item": {
                "id": "story-vision", "title": "Story Vision", "kind": "note",
                "content": "A" * 4001,
            },
            "position": {"x": 40, "y": 50},
        },
    )
    empty_store = CanvasStore(tmp_path, "empty-vision")
    empty_store.create()
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    quick_draft_requests = []
    page.on("request", lambda req: quick_draft_requests.append(req)
            if req.method == "POST" and req.url.endswith("/api/beginner/quick-draft")
            else None)
    try:
        for canvas, fragment in (
            ("long-vision", "longer than the 4,000-character premise field"),
            ("empty-vision", "No saved Story Vision to copy"),
        ):
            page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas={canvas}")
            page.wait_for_function('!document.querySelector("#canvas-picker").disabled')
            page.locator("#workspace-realization").click()
            page.locator("#write-shortcut").click()
            assert page.locator("#scene-premise").input_value() == ""
            page.evaluate('document.getElementById("scene-generation").open = true')
            page.locator("#use-vision-as-premise").click()
            assert fragment in page.locator("#generation-status").inner_text()
            assert page.locator("#scene-premise").input_value() == ""
            # Authored scene notes must not be silently clipped when used as intent.
            page.locator("#scene-text").fill("N" * 4001)
            page.locator("#use-scene-as-intent").click()
            assert "longer than the 4,000-character intent field" in (
                page.locator("#generation-status").inner_text()
            )
            assert page.locator("#scene-intent").input_value() == ""
            assert not quick_draft_requests
            page.locator("#save-scene").click()
            page.wait_for_function(
                'document.querySelector("#status").textContent'
                '.includes("Working canvas saved locally")'
            )
            assert not (tmp_path / "story_identity.yaml").exists()
            assert not (tmp_path / "blueprint.yaml").exists()
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_stale_realization_copy_retains_provenance_warning(tmp_path, browser):
    """Stale proposed scenes remain creatively reusable but are never labeled current."""
    store = store_with_architecture(tmp_path, "stale-copy")
    pending = prepare_realization(store, ["allocation_engine"])
    request = HostAgentRequest(**pending["request"])
    scene = "An assembly debates repairs before the old distribution is restored."
    proposal = {
        "schema_version": 1, "summary": "A provisional scene.",
        "elements": [{
            "id": "stale_assembly", "kind": "scene",
            "title": "An old proposed assembly", "description": scene,
            "architecture_refs": ["allocation_engine"],
        }],
        "links": [], "architecture_feedback": [], "open_questions": [],
    }
    response = build_host_agent_response(
        request, json.dumps(proposal), runtime="browser-test", model="fixture",
    )
    assert complete_realization(store, response.model_dump())["status"] == "ready"

    before = store.load()
    vision = next(item for item in before.items if item.id == "story-vision")
    changed = vision.model_copy(update={"content": "The author revised the governing vision."})
    store.apply(
        "update-item", expected_revision=before.revision, command_id="vision-revised",
        payload={"item": changed.model_dump(mode="json")},
    )
    assert project_realization(store)["status"] == "stale"

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=stale-copy")
        page.wait_for_function('!document.querySelector("#canvas-picker").disabled')
        page.locator("#workspace-realization").click()
        page.locator("#layer-view").select_option("realization_candidates")
        page.locator('#nodes .node.realization[data-item-id="stale_assembly"]').click()
        assert "stale" in page.locator("#realization-status").inner_text().lower()
        page.locator("#realization-copy").click()
        page.locator("#write").click()
        # The status line is transient; a later save confirmation must not erase the source warning (#624).
        page.locator("#scene-proposal-notice").wait_for()
        assert "Copied while its proposal was stale" in page.locator("#scene-proposal-notice").inner_text()
        # The stale source is recorded structurally (#611), never in the manuscript.
        assert page.locator("#scene-text").input_value() == ""
        assert page.locator("#scene-intent").input_value() == scene
        page.locator("#save-scene").click()
        page.wait_for_function(
            'document.querySelector("#status").textContent'
            '.includes("Working canvas saved locally")'
        )
        # The save confirmation has replaced the status line; the source warning must still be visible.
        assert "Copied while its proposal was stale" in page.locator("#scene-proposal-notice").inner_text()
        stored = store.load()
        copies = [item for item in stored.items if item.title == "An old proposed assembly"]
        assert len(copies) == 1
        assert copies[0].content == ""
        assert copies[0].proposal_origin.stale_at_adoption is True
        assert copies[0].proposal_origin.focus_id == "stale_assembly"
        assert copies[0].scene_intent == scene
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not (tmp_path / "blueprint.yaml").exists()
        assert not (tmp_path / "chapters").exists()
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_legacy_footer_is_kept_and_a_duplicate_copy_is_never_restored(tmp_path, browser):
    """A historical footer stays author data; restoring a twin copy is refused, not a failed save (#611)."""
    store = store_with_architecture(tmp_path, "legacy-copy")
    pending = prepare_realization(store, ["allocation_engine"])
    request = HostAgentRequest(**pending["request"])
    proposal = {
        "schema_version": 1, "summary": "A provisional scene.",
        "elements": [{"id": "assembly", "kind": "scene", "title": "Assembly",
                      "description": "Neighbors decide.", "architecture_refs": ["allocation_engine"]}],
        "links": [], "architecture_feedback": [], "open_questions": [],
    }
    complete_realization(store, build_host_agent_response(
        request, json.dumps(proposal), runtime="browser-test", model="fixture").model_dump())
    footer = ("Neighbors decide.\n\nArchitecture refs: allocation_engine\nOrigin: working realization "
              + request.request_sha256 + "/assembly. Not accepted story.")
    store.apply("create-item", expected_revision=store.load().revision, command_id="legacy", payload={
        "item": {"id": "legacy", "kind": "scene", "title": "Old copy", "group": "Story Realization",
                 "content": footer, "scene_intent": "Neighbors decide."},
        "position": {"x": 300, "y": 300}})
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    saved = 'document.querySelector("#status").textContent.includes("saved locally")'
    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=legacy-copy")
        page.wait_for_function('!document.querySelector("#canvas-picker").disabled')
        page.locator("#workspace-realization").click()
        page.locator('#nodes .node[data-item-id="legacy"]').click()
        page.locator("#write").click()
        assert page.locator("#scene-text").input_value() == footer
        page.evaluate('document.getElementById("scene-generation").open = true')
        page.locator("#use-scene-as-intent").click()
        assert "provenance footer" in page.locator("#generation-status").inner_text()
        page.locator("#save-scene").click()
        page.wait_for_function(saved)
        assert next(item for item in store.load().items if item.id == "legacy").content == footer

        def copy_proposal():
            page.locator("#layer-view").select_option("realization_candidates")
            page.locator('#nodes .node.realization[data-item-id="assembly"]').click()
            page.locator("#realization-copy").click()
            page.wait_for_function(saved)

        copy_proposal()
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="Remove working item").click()
        page.wait_for_function('!document.querySelector("#restore-deleted").hidden')
        copy_proposal()
        page.locator("#restore-deleted").click()
        page.wait_for_function('document.querySelector("#status").textContent.includes("Recovery unavailable")')
        assert "already a working copy of the same proposal" in page.locator("#status").inner_text()
        assert page.locator("#retry-save").is_hidden()
        copies = [item for item in store.load().items
                  if item.proposal_origin and item.proposal_origin.focus_id == "assembly"]
        assert len(copies) == 1
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_creative_aim_browser_develop_retain_replace_and_release(tmp_path, browser):
    store = store_with_architecture(tmp_path, "creative-aim")
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    proposal = {
        "schema_version": 1, "summary": "A working encounter.",
        "elements": [{
            "id": "assembly", "kind": "scene", "title": "The allocation",
            "description": "Neighbors disagree about the price of a gift.",
            "architecture_refs": ["allocation_engine"],
        }],
        "links": [], "architecture_feedback": [], "open_questions": [],
    }
    goal = " Explore dread while preserving the cause. "
    replacement = "Contrast different reader access to the same event."

    def prepare(button):
        with page.expect_response(lambda response: response.request.method == "POST"
                                  and response.url.endswith("/realization/prepare")) as result:
            page.locator(button).click()
        response = result.value
        assert response.ok
        request = response.json()["request"]
        page.wait_for_function(
            "sha => document.querySelector('#realization-request').value.includes(sha)",
            arg=request["request_sha256"],
        )
        return request

    def complete(request):
        response = build_host_agent_response(
            HostAgentRequest(**request), json.dumps(proposal), runtime="browser-test", model="fixture",
        )
        projected = complete_realization(store, response.model_dump())
        page.locator("#realization-refresh").click()
        if projected["status"] == "review_ready":
            page.locator("#realization-review").wait_for(state="visible")
        else:
            page.wait_for_function(
                "document.querySelector('#realization-request').value === ''"
            )
        return projected

    def apply_review():
        with page.expect_response(lambda response: response.request.method == "POST"
                                  and response.url.endswith("/realization/apply")) as result:
            page.locator("#realization-apply").click()
        assert result.value.ok
        page.locator("#realization-review").wait_for(state="hidden")

    try:
        page.goto(f"http://127.0.0.1:{server.port}/studio.html?canvas=creative-aim")
        page.locator('#nodes .node.candidate[data-item-id="allocation_engine"]').wait_for()
        page.get_by_role("button", name="Story Realization").click()
        page.locator("#realization-goal-options summary").click()
        page.locator("#realization-creative-goal").fill(goal)
        request = prepare("#realization-develop")
        user = json.loads(request["user"])
        assert user["creative_goal"] == goal
        assert user["revision_instruction"] == ""
        assert request["settings"]["operation"] == "develop"
        assert page.locator("#realization-creative-goal").input_value() == ""
        initial = complete(request)
        assert initial["candidate_creative_goal"] == goal
        assert page.locator("#realization-current-goal").text_content() == "Current creative aim: " + goal

        page.locator("#realization-revision-options summary").click()
        page.locator("#realization-instruction").fill("Try another encounter.")
        request = prepare("#realization-revise")
        assert json.loads(request["user"])["creative_goal"] == goal
        review = complete(request)["review"]
        assert review["creative_goal"] == goal
        assert page.locator("#realization-review-goal").text_content() == "Proposed creative aim: " + goal
        apply_review()

        page.locator("#realization-creative-goal").fill(replacement)
        page.locator("#realization-clear-goal").check()
        page.locator("#realization-revise").click()
        assert "not both" in page.locator("#realization-status").text_content()
        assert project_realization(store)["candidate_creative_goal"] == goal
        assert project_realization(store)["request"] is None
        page.locator("#realization-clear-goal").uncheck()
        page.locator("#realization-instruction").fill("Change the artistic inquiry.")
        request = prepare("#realization-revise")
        assert json.loads(request["user"])["creative_goal"] == replacement
        reviewed = complete(request)
        assert reviewed["candidate_creative_goal"] == goal
        assert reviewed["review"]["creative_goal"] == replacement
        assert page.locator("#realization-review-goal").text_content() == "Proposed creative aim: " + replacement
        apply_review()
        assert project_realization(store)["candidate_creative_goal"] == replacement
        assert page.locator("#realization-current-goal").text_content() == "Current creative aim: " + replacement

        page.locator("#realization-clear-goal").check()
        page.locator("#realization-instruction").fill("Release the previous purpose.")
        request = prepare("#realization-revise")
        assert "creative_goal" not in json.loads(request["user"])
        reviewed = complete(request)
        assert reviewed["review"]["creative_goal"] is None
        assert page.locator("#realization-review-goal").text_content() == "Proposed creative aim: released."
        apply_review()
        assert "candidate_creative_goal" not in project_realization(store)
        assert page.locator("#realization-current-goal").is_hidden()
        assert not (tmp_path / "story_identity.yaml").exists()
        assert not (tmp_path / "blueprint.yaml").exists()
        assert not (tmp_path / "chapters").exists()
    finally:
        page.close()
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()
