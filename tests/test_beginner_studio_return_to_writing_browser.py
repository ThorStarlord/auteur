"""Return to Writing: inspecting a working item or Architecture pauses, never replaces, writing (#603, #604)."""
import json
import os
import re
import time

import pytest
from playwright.sync_api import sync_playwright

from auteur.beginner.persistence import BeginnerPersistenceError
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import (
    apply_architecture_review, complete_architecture, prepare_architecture,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response

CANVAS = "ferry-story"
OPENING = "Mara pushed off before the bell finished ringing. The fog took the bank behind her."
INSERT = " She did not look back"
GENRE = "Gothic mystery"
TROPE = "The keeper who cannot leave her post"
TROPE_REF = "genre_contracts/gothic_mystery/trope_functions/0"


def architecture_candidate(trope):
    return {
        "schema_version": 2,
        "summary": "A ferry crossing where an inherited post and fear of the far shore pull against each other.",
        "nodes": [
            {"id": "gothic_mystery", "title": GENRE, "category": "genre",
             "summary": "Dread gathers around a shore nobody explains."},
            {"id": "inherited_post", "title": "Inherited post", "category": "theme",
             "summary": "Keeping a dead parent's duty."},
        ],
        "links": [{"id": "shore-tests-duty", "source": "gothic_mystery", "target": "inherited_post",
                   "function": "turns duty into risk"}],
        "emotion_targets": [{"id": "dread", "emotion": "fear", "role": "primary",
                             "intended_effect": "Unease about the far landing.",
                             "eliciting_condition": "Each crossing withholds more.",
                             "aesthetic_strategy": "Fog, bells and unanswered lights.",
                             "provenance": "agent_proposed"}],
        "genre_contracts": [{"genre_node_id": "gothic_mystery", "role": "governing",
                             "emotion_target_ids": ["dread"], "trope_functions": [trope],
                             "narrative_engine": "Each crossing reveals what the shore withholds.",
                             "structural_pattern": "Crossings escalate toward the landing no one returns from.",
                             "payoff_expectations": ["The shore's secret is named"]}],
    }


def complete_working_architecture(store, trope, instruction=""):
    """A host agent answers a source-bound request; a revision is applied as another session would."""
    pending = prepare_architecture(store, instruction)
    request = HostAgentRequest(**pending["request"])
    response = build_host_agent_response(request, json.dumps(architecture_candidate(trope)),
                                         runtime="browser-test", model="fixture")
    complete_architecture(store, response.model_dump())
    sha = pending["request"]["request_sha256"]
    if instruction:
        apply_architecture_review(store, sha)
    return sha


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        options = {"headless": True, "args": ["--no-sandbox"]}
        if os.environ.get("CHROMIUM_PATH"):
            options["executable_path"] = os.environ["CHROMIUM_PATH"]
        instance = playwright.chromium.launch(**options)
        yield instance
        instance.close()


def seeded_store(root):
    store = CanvasStore(root, CANVAS)
    store.create()
    items = [
        ("scene-crossing", "scene", "The night crossing", OPENING, (60, 60)),
        ("char-mara", "character", "Mara, the pilot", "Keeps the lantern because her mother did.", (300, 60)),
        ("scene-landing", "scene", "Arrival at the far landing", "No one has stepped off here.", (60, 260)),
    ]
    for index, (item_id, kind, title, content, (x, y)) in enumerate(items):
        store.apply(
            "create-item", expected_revision=index, command_id=f"seed-{item_id}",
            payload={"item": {"id": item_id, "kind": kind, "title": title, "content": content},
                     "position": {"x": x, "y": y}},
        )
    doc = store.load()
    store.apply(
        "replace-working-document", expected_revision=doc.revision, command_id="seed-links",
        payload={
            "items": [item.model_dump(exclude_none=True) for item in doc.items],
            "connections": [{"id": "edge-pov", "source": "scene-crossing", "target": "char-mara",
                             "label": "point of view"}],
            "positions": {key: value.model_dump() for key, value in doc.positions.items()},
            "viewport": doc.viewport.model_dump(),
        },
    )
    return store


def scene_text(store, item_id="scene-crossing"):
    # On Windows, reading canvas.json while the server atomically replaces it can fail transiently.
    for _ in range(20):
        try:
            return next(item.content for item in store.load().items if item.id == item_id)
        except BeginnerPersistenceError:
            time.sleep(0.05)
    return next(item.content for item in store.load().items if item.id == item_id)


def persisted_text(store, item_id="scene-crossing"):
    # A scene restored a moment ago is absent from the file until its save completes: that is not yet a failure.
    try:
        return scene_text(store, item_id)
    except StopIteration:
        return None


def wait_for_persisted(page, store, expected):
    # The store is the evidence; a pause announcement may already have replaced "saved locally".
    for _ in range(80):
        if persisted_text(store) == expected:
            break
        page.wait_for_timeout(100)
    assert scene_text(store) == expected
    assert "SAVE FAILED" not in page.locator("#status").inner_text()


def wait_for_saved(page, store, expected):
    page.wait_for_function(
        "document.querySelector('#status').textContent.includes('saved locally')"
    )
    wait_for_persisted(page, store, expected)


class Studio:
    def __init__(self, browser, root, width, height, architecture=False):
        self.store = seeded_store(root)
        self.architecture_sha = complete_working_architecture(self.store, TROPE) if architecture else None
        self.root = root
        self.server = BeginnerWorkspaceServer(root, port=0)
        self.thread = self.server.start_in_thread()
        self.page = browser.new_page(viewport={"width": width, "height": height})
        self.errors, self.requests = [], []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("request", lambda request: self.requests.append((request.method, request.url)))
        self.page.goto(f"http://127.0.0.1:{self.server.port}/studio.html?canvas={CANVAS}")
        self.wait_loaded()

    def wait_loaded(self):
        self.page.wait_for_function(
            "document.querySelector('#status').textContent.includes('Working canvas loaded')"
        )

    def close(self):
        self.page.close()
        self.server.stop()
        self.thread.join(timeout=2)
        assert not self.thread.is_alive()

    def selection(self):
        return self.page.evaluate(
            "() => { const t = document.querySelector('#scene-text');"
            " return [t.selectionStart, t.selectionEnd, document.activeElement.id]; }"
        )

    def assert_no_authority_or_generation(self):
        # Only the existing canvas open-on-load call and versioned working-document saves may write.
        opened = f"http://127.0.0.1:{self.server.port}/api/beginner/studio/canvases"
        mutations = [url for method, url in self.requests if method != "GET" and url != opened]
        assert mutations and all(url.endswith(f"/canvases/{CANVAS}/commands/replace-working-document")
                                 for url in mutations), mutations
        assert not any(name in url for _, url in self.requests
                       for name in ("quick-draft", "/architecture/prepare", "/realization/prepare", "accept"))
        assert not (self.root / "story_identity.yaml").exists()
        assert not (self.root / "blueprint.yaml").exists()
        assert self.errors == []


def test_inspecting_a_connected_item_pauses_writing_and_return_restores_exact_position(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.get_by_role("button", name="Write this scene").click()
        editor = page.locator("#scene-text")
        editor.wait_for()
        assert page.locator("#scene-heading").inner_text() == "The night crossing"
        editor.evaluate("(t, n) => { t.focus(); t.setSelectionRange(n, n); }", OPENING.index("."))
        page.keyboard.type(INSERT)
        page.keyboard.press("Shift+ArrowLeft")
        page.keyboard.press("Shift+ArrowLeft")
        written = OPENING.replace(".", INSERT + ".", 1)
        start, end, _ = studio.selection()
        assert (start, end) == (OPENING.index(".") + len(INSERT) - 2, OPENING.index(".") + len(INSERT))

        page.locator('#nodes .node[data-item-id="char-mara"]').click()
        assert page.locator("#scene-panel").is_hidden()
        assert page.locator("#title").input_value() == "Mara, the pilot"
        bar = page.locator("#writing-return")
        assert bar.is_visible()
        assert "The night crossing" in bar.inner_text()
        assert page.locator('#nodes .node[data-item-id="char-mara"]').get_attribute("aria-pressed") == "true"
        wait_for_saved(page, studio.store, written)

        # The paused position is an explicit contract, not the hidden textarea's leftover selection.
        editor.evaluate("t => { t.value = 'stale buffer'; t.setSelectionRange(0, 0); }")
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-panel").is_visible()
        assert page.locator("#scene-heading").inner_text() == "The night crossing"
        assert editor.input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        assert bar.is_hidden()
        assert page.locator('#nodes .node[data-item-id="scene-crossing"]').get_attribute("aria-pressed") == "true"

        # Return to canvas still ends writing explicitly and offers no return.
        page.get_by_role("button", name="Return to canvas").click()
        assert page.locator("#scene-panel").is_hidden()
        assert bar.is_hidden()
        assert scene_text(studio.store) == written
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_selecting_another_scene_inspects_it_until_its_editor_is_opened_explicitly(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.get_by_role("button", name="Write this scene").click()
        page.locator("#scene-text").evaluate("t => { t.focus(); t.setSelectionRange(5, 5); }")

        page.locator('#nodes .node[data-item-id="scene-landing"]').click()
        assert page.locator("#scene-panel").is_hidden()
        assert page.locator("#title").input_value() == "Arrival at the far landing"
        assert "The night crossing" in page.locator("#writing-return").inner_text()

        page.reload()
        studio.wait_loaded()
        page.locator('#nodes .node[data-item-id="scene-landing"]').wait_for(state="attached")
        assert page.locator("#writing-return").is_visible()
        assert "The night crossing" in page.locator("#writing-return").inner_text()

        page.get_by_role("button", name="Write this scene").click()
        assert page.locator("#scene-heading").inner_text() == "Arrival at the far landing"
        assert page.locator("#writing-return").is_hidden()

        # Creating a working item mid-scene also pauses, rather than abandons, the writing task.
        page.get_by_role("button", name="+ Character").click()
        assert page.locator("#scene-panel").is_hidden()
        assert "Arrival at the far landing" in page.locator("#writing-return").inner_text()
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-heading").inner_text() == "Arrival at the far landing"
        page.get_by_role("button", name="Return to canvas").click()
        assert page.locator("#writing-return").is_hidden()
        assert scene_text(studio.store) == OPENING
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


@pytest.mark.parametrize("pause", ["inspect item", "explore architecture"])
def test_rejected_save_keeps_live_text_and_never_reports_success_across_return(tmp_path, browser, pause):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=pause == "explore architecture")
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.get_by_role("button", name="Write this scene").click()
        page.locator("#scene-text").evaluate("t => { t.focus(); t.setSelectionRange(t.value.length, t.value.length); }")
        page.keyboard.type(" Saved line.")
        wait_for_saved(page, studio.store, OPENING + " Saved line.")

        # Another writer advances the working document, so the next versioned save is rejected for real.
        studio.store.apply(
            "create-item", expected_revision=studio.store.load().revision, command_id="other-tab",
            payload={"item": {"id": "other-tab-note", "title": "Written elsewhere"}, "position": {"x": 500, "y": 500}},
        )
        page.keyboard.type(" Unsaved line.")
        page.wait_for_function("document.querySelector('#status').textContent.includes('SAVE FAILED')")

        if pause == "inspect item":
            page.locator('#nodes .node[data-item-id="char-mara"]').click()
        else:
            page.get_by_role("button", name="Explore architecture").click()
            follow_trope_from_genre(page)
        assert "SAVE FAILED" in page.locator("#status").inner_text()
        # While paused, the return offer never claims the unsaved text is kept.
        assert "Not saved" in page.locator("#writing-return").inner_text()
        assert "keeps your text" not in page.locator("#writing-return").inner_text()
        # Retry refuses to overwrite the newer version; nothing is reported as saved.
        page.get_by_role("button", name="Retry saving").click()
        page.wait_for_function("document.querySelector('#status').textContent.includes('Cannot retry safely')")
        assert "Not saved" in page.locator("#writing-return").inner_text()
        assert page.evaluate(LEAVE_GUARDED)
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == OPENING + " Saved line. Unsaved line."
        assert "SAVE FAILED" in page.locator("#status").inner_text()
        assert "saved locally" not in page.locator("#status").inner_text()
        assert scene_text(studio.store) == OPENING + " Saved line."
        assert any(item.id == "other-tab-note" for item in studio.store.load().items)
    finally:
        studio.close()


def test_text_changed_while_paused_is_not_given_a_stale_cursor(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.get_by_role("button", name="Write this scene").click()
        page.locator("#scene-text").evaluate("t => { t.focus(); t.setSelectionRange(4, 4); }")
        page.locator('#nodes .node[data-item-id="char-mara"]').click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.locator("#content").fill("Rewritten while paused.")
        page.get_by_role("button", name="Return to Writing").click()
        assert studio.selection() == [23, 23, "scene-text"]
        assert "changed while you were away" in page.locator("#status").inner_text()
    finally:
        studio.close()


def test_keyboard_narrow_journey_inspects_from_editor_and_returns_focus(tmp_path, browser):
    studio = Studio(browser, tmp_path, 390, 844)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").focus()
        page.keyboard.press("Enter")
        page.locator('#nodes .node[data-item-id="scene-crossing"]').focus()
        page.keyboard.press("Enter")
        page.get_by_role("button", name="Write this scene").focus()
        page.keyboard.press("Enter")
        editor = page.locator("#scene-text")
        assert studio.selection()[2] == "scene-text"
        page.keyboard.press("End")
        page.keyboard.type(" Night held.")
        written = OPENING + " Night held."
        start, end, _ = studio.selection()

        page.get_by_role("button", name="Return to canvas").focus()
        page.keyboard.press("Tab")
        connected = page.get_by_role("button", name="Inspect Mara, the pilot")
        assert connected.evaluate("b => b === document.activeElement")
        assert "point of view" in connected.inner_text()
        page.keyboard.press("Enter")
        assert page.locator("#scene-panel").is_hidden()
        assert page.locator("#title").input_value() == "Mara, the pilot"
        back = page.get_by_role("button", name="Return to Writing")
        assert back.evaluate("b => b === document.activeElement")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        wait_for_saved(page, studio.store, written)

        page.keyboard.press("Enter")
        assert page.locator("#scene-panel").is_visible()
        assert editor.input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def start_writing(studio):
    """Open the crossing scene, write mid-sentence and leave a two-character selection."""
    page = studio.page
    page.get_by_role("button", name="Story Realization").click()
    page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
    page.get_by_role("button", name="Write this scene").click()
    page.locator("#scene-text").evaluate("(t, n) => { t.focus(); t.setSelectionRange(n, n); }", OPENING.index("."))
    page.keyboard.type(INSERT)
    page.keyboard.press("Shift+ArrowLeft")
    page.keyboard.press("Shift+ArrowLeft")
    start, end, _ = studio.selection()
    return OPENING.replace(".", INSERT + ".", 1), start, end


def follow_trope_from_genre(page):
    page.locator('[data-architecture-facet="genres"]').click()
    assert page.locator(".studio-explanation-title").inner_text() == GENRE
    page.get_by_role("button", name=re.compile("^Explore " + TROPE)).click()
    assert page.locator(".studio-explanation-title").inner_text() == TROPE


def test_architecture_investigation_follows_a_source_link_and_returns_to_the_scene(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        assert page.locator("#scene-panel").is_hidden()
        assert page.locator("#workspace-architecture").get_attribute("aria-pressed") == "true"
        bar = page.locator("#writing-return")
        assert bar.is_visible() and "The night crossing" in bar.inner_text()
        assert "Return to Writing resumes “The night crossing”" in page.locator("#status").inner_text()
        wait_for_persisted(page, studio.store, written)

        follow_trope_from_genre(page)
        arrival = page.locator("#studio-semantic-arrival").inner_text()
        assert f"“{GENRE}” → lists trope function → “{TROPE}”" in arrival
        assert "not accepted story" in arrival and f"Source: {TROPE_REF}" in arrival
        assert bar.is_visible()

        # Previous context navigates the investigation's own trail; the writing origin is untouched.
        page.get_by_role("button", name="← Previous context").click()
        assert page.locator(".studio-explanation-title").inner_text() == GENRE
        assert page.locator("#studio-semantic-trail").is_hidden()
        assert bar.is_visible()
        follow_trope_from_genre(page)
        page.get_by_role("button", name=re.compile("^Inspect source")).focus()
        page.keyboard.press("Enter")
        assert "NOT ACCEPTED" in page.locator("#source-state").inner_text()
        assert f"Response {studio.architecture_sha}" in page.locator("#source-ref").inner_text()

        page.locator("#scene-text").evaluate("t => { t.value = 'stale buffer'; t.setSelectionRange(0, 0); }")
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#workspace-realization").get_attribute("aria-pressed") == "true"
        assert page.locator("#scene-heading").inner_text() == "The night crossing"
        assert page.locator("#scene-text").input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        assert bar.is_hidden()
        assert scene_text(studio.store) == written

        # Re-entering Architecture later finds its own local trail; no writing origin is left behind.
        page.get_by_role("button", name="Return to canvas").click()
        page.get_by_role("button", name="Narrative Architecture").click()
        assert page.locator("#studio-semantic-trail").is_visible()
        assert bar.is_hidden()
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_keyboard_narrow_focus_writing_investigation_restores_range_scroll_and_mode(tmp_path, browser):
    studio = Studio(browser, tmp_path, 390, 844, architecture=True)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").focus()
        page.keyboard.press("Enter")
        page.locator('#nodes .node[data-item-id="scene-crossing"]').focus()
        page.keyboard.press("Enter")
        page.get_by_role("button", name="Write this scene").focus()
        page.keyboard.press("Enter")
        page.get_by_role("button", name="Focus writing").focus()
        page.keyboard.press("Enter")
        editor = page.locator("#scene-text")
        editor.focus()
        page.keyboard.press("Control+End")
        page.keyboard.type("".join(f"\nThe bell rang {n}." for n in range(30)))
        page.keyboard.press("Shift+ArrowLeft")
        page.keyboard.press("Shift+ArrowLeft")
        start, end, _ = studio.selection()
        scroll = editor.evaluate("t => t.scrollTop")
        assert scroll > 0
        written = editor.input_value()

        page.get_by_role("button", name="Return to canvas").focus()
        page.keyboard.press("Shift+Tab")
        explore = page.get_by_role("button", name="Explore architecture")
        assert explore.evaluate("b => b === document.activeElement")
        page.keyboard.press("Enter")
        assert page.locator("#scene-panel").is_hidden()
        assert page.evaluate("document.activeElement.dataset.architectureFacet") == "overview"
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        wait_for_persisted(page, studio.store, written)

        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.dataset.architectureFacet") == "genres"
        page.keyboard.press("Enter")
        page.get_by_role("button", name=re.compile("^Explore " + TROPE)).focus()
        page.keyboard.press("Enter")
        assert page.locator(".studio-explanation-title").inner_text() == TROPE
        back = page.get_by_role("button", name="Return to Writing")
        box = back.bounding_box()
        assert box and 0 <= box["y"] and box["y"] + box["height"] <= 844 and box["x"] + box["width"] <= 390
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

        # Return to Writing is reachable in the keyboard order from the explanation itself.
        for _ in range(80):
            if back.evaluate("b => b === document.activeElement"):
                break
            page.keyboard.press("Shift+Tab")
        assert back.evaluate("b => b === document.activeElement")
        page.keyboard.press("Enter")
        assert page.locator("#scene-panel").is_visible()
        assert "expanded" in page.locator("#scene-panel").get_attribute("class")
        assert editor.input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        assert abs(editor.evaluate("t => t.scrollTop") - scroll) <= 1
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_architecture_source_change_while_investigating_is_announced_and_writing_still_returns(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Narrative Architecture").click()
        bar = page.locator("#writing-return")
        assert page.locator("#scene-panel").is_hidden() and bar.is_visible()
        wait_for_persisted(page, studio.store, written)
        follow_trope_from_genre(page)

        # Another session applies a revised working architecture whose trope keeps its key and a similar title.
        revised = "The keeper who will not leave her post"
        complete_working_architecture(studio.store, revised, "Sharpen the keeper's refusal.")
        page.get_by_role("button", name="Check agent result").click()
        page.wait_for_function(
            "document.querySelector('#status').textContent.includes('Previous semantic source changed')"
        )
        # The stale explanation is not swapped for its same-key successor: the overview is shown instead.
        assert page.locator('[data-architecture-facet="overview"]').get_attribute("aria-pressed") == "true"
        assert page.locator("#studio-explanatory-hero").is_hidden()
        assert page.locator("#studio-semantic-arrival").is_hidden()
        assert page.locator("#studio-semantic-trail").is_hidden()
        assert bar.is_visible()
        page.locator('[data-architecture-facet="tropes"]').click()
        assert page.locator(".studio-explanation-title").inner_text() == revised
        assert page.locator("#studio-semantic-arrival").is_hidden()

        page.reload()
        studio.wait_loaded()
        assert page.locator("#workspace-architecture").get_attribute("aria-pressed") == "true"
        assert bar.is_visible() and "The night crossing" in bar.inner_text()
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        assert scene_text(studio.store) == written
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_return_keeps_the_architecture_focus_chosen_for_realization(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        page.locator('#nodes .node.candidate[data-item-id="gothic_mystery"]').click()
        page.get_by_role("button", name="Develop this in Story Realization").click()
        focus = page.locator("#realization-focus-label")
        assert page.locator("#workspace-realization").get_attribute("aria-pressed") == "true"
        assert focus.inner_text() == f"Architecture focus: {GENRE}"
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        assert focus.inner_text() == f"Architecture focus: {GENRE}"
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


# --- #605: authoring continuity when saving, sources or navigation fail ---------------------------------

LEAVE_GUARDED = ("() => { const e = new Event('beforeunload', {cancelable: true});"
                 " window.dispatchEvent(e); return e.defaultPrevented; }")
COVERED_BY_EDITOR = ("() => [2, 20, 40, 54].map(y => { const e = document.elementFromPoint(window.innerWidth / 2, y);"
                     " return !!(e && e.closest('#scene-panel')); })")


def test_only_durable_text_is_called_saved_and_rapid_round_trips_keep_one_origin(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        start_writing(studio)
        page.keyboard.type(" tail")
        live = page.locator("#scene-text").input_value()
        # While edits exist only in the page (typing debounce pending), leaving is guarded.
        assert page.evaluate(LEAVE_GUARDED) and scene_text(studio.store) != live
        # A pause is a navigation boundary: the edit is saved then, and only then announced as saved.
        page.get_by_role("button", name="Explore architecture").click()
        wait_for_persisted(page, studio.store, live)
        page.wait_for_function("document.querySelector('#status').textContent.includes('saved locally')")
        assert not page.evaluate(LEAVE_GUARDED)

        # Rapid repeated round trips: every edit lands, in order, and only one origin ever exists.
        page.get_by_role("button", name="Return to Writing").click()
        for n in range(4):
            page.keyboard.type(f" r{n}")
            page.get_by_role("button", name="Explore architecture").click()
            assert page.locator("#writing-return-title").inner_text() == "“The night crossing”"
            page.get_by_role("button", name="Return to Writing").click()
            assert page.locator("#writing-return").is_hidden()
        page.keyboard.type(" end")
        page.get_by_role("button", name="Explore architecture").click()
        live = page.locator("#scene-text").input_value()
        assert " tail r0 r1 r2 r3 end. The fog" in live
        # Each pause saved at its boundary, so the page can vanish now without a final debounce outstanding.
        wait_for_persisted(page, studio.store, live)
        page.get_by_role("button", name="Return to Writing").click()
        saved_focus = page.evaluate("JSON.parse(localStorage.getItem('auteur:studio:focus:ferry-story'))")
        assert saved_focus["editorOpen"] and saved_focus["writing"] is None

        # A fresh browser session re-enters the durable text; the paused-writing offer is browser-local.
        fresh = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            fresh.goto(page.url)
            fresh.wait_for_function("document.querySelector('#status').textContent.includes('Working canvas loaded')")
            fresh.get_by_role("button", name="Story Realization").click()
            fresh.locator('#nodes .node[data-item-id="scene-crossing"]').click()
            assert fresh.locator("#content").input_value() == live
            assert fresh.locator("#writing-return").is_hidden()
        finally:
            fresh.close()

        # Rapid navigation, then an abrupt end that bypasses the leave guard (a crash or kill): the edit
        # typed before the first pause was saved at that boundary, not left to a re-armed debounce.
        page.keyboard.type(" last")
        page.get_by_role("button", name="Explore architecture").click()
        page.get_by_role("button", name="Return to Writing").click()
        page.get_by_role("button", name="Explore architecture").click()
        abrupt = page.locator("#scene-text").input_value()
        studio.assert_no_authority_or_generation()
        page.close()
        for _ in range(80):
            if scene_text(studio.store) == abrupt:
                break
            time.sleep(0.1)
        assert scene_text(studio.store) == abrupt
    finally:
        studio.close()


@pytest.mark.parametrize("width,height,expanded", [(390, 844, False), (1440, 900, True)])
def test_full_width_writing_covers_the_page_so_scrolled_controls_never_show_or_take_clicks(
    tmp_path, browser, width, height, expanded,
):
    studio = Studio(browser, tmp_path, width, height, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        if expanded:
            page.get_by_role("button", name="Focus writing").click()
            page.locator("#scene-text").evaluate("(t, r) => { t.focus(); t.setSelectionRange(r[0], r[1]); }", [start, end])
        page.get_by_role("button", name="Explore architecture").click()
        follow_trope_from_genre(page)
        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        assert page.evaluate("window.scrollY") > 100
        page.get_by_role("button", name="Return to Writing").focus()
        page.keyboard.press("Enter")
        assert page.evaluate(COVERED_BY_EDITOR) == [True, True, True, True]
        assert page.locator("#status").get_attribute("aria-live") == "polite"
        assert "Returned to writing" in page.locator("#status").inner_text()
        assert studio.selection() == [start, end, "scene-text"]
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


@pytest.mark.parametrize("width,height", [(390, 844), (1440, 900)])
def test_double_clicked_return_resumes_once_and_keeps_the_prose_focused(tmp_path, browser, width, height):
    studio = Studio(browser, tmp_path, width, height, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        page.evaluate("window.scrollTo(0, 0)")
        # At 390px the second click lands where the editor shows Return to canvas.
        page.get_by_role("button", name="Return to Writing").dblclick()
        assert page.locator("#scene-panel").is_visible()
        assert studio.selection() == [start, end, "scene-text"]
        page.keyboard.type("X")
        assert page.locator("#scene-text").input_value() == written[:start] + "X" + written[end:]
        # Only the continuation of that double-click is absorbed: selecting a word right after still works.
        page.locator("#scene-text").dblclick(position={"x": 60, "y": 30})
        selected = page.evaluate("(t => t.selectionEnd - t.selectionStart)(document.querySelector('#scene-text'))")
        assert selected > 0  # an absorbed double-click would leave only the first click's caret
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_reentry_after_the_architecture_changed_never_reopens_a_similar_explanation(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        follow_trope_from_genre(page)
        wait_for_persisted(page, studio.store, written)

        # Between sessions, another session applies a revision whose trope keeps its key and a similar title.
        complete_working_architecture(studio.store, "The keeper who will not leave her post", "Sharpen her refusal.")
        page.reload()
        page.wait_for_function(
            "document.querySelector('#status').textContent.includes('Previous semantic source changed')"
        )
        assert page.locator('[data-architecture-facet="overview"]').get_attribute("aria-pressed") == "true"
        assert page.locator("#studio-explanatory-hero").is_hidden()
        assert page.locator("#writing-return").is_visible()
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_explanation_recorded_without_its_source_reopens_at_the_overview(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        page.get_by_role("button", name="Narrative Architecture").click()
        follow_trope_from_genre(page)
        # A focus record written before #605 carries the selection but not the response it belongs to.
        page.evaluate("""() => { const key = 'auteur:studio:focus:ferry-story';
            const saved = JSON.parse(localStorage.getItem(key)); delete saved.source;
            localStorage.setItem(key, JSON.stringify(saved)); }""")
        page.reload()
        studio.wait_loaded()
        assert page.locator('[data-architecture-facet="overview"]').get_attribute("aria-pressed") == "true"
        assert page.locator("#studio-explanatory-hero").is_hidden()
        assert studio.errors == []
    finally:
        studio.close()


def test_read_only_book_overview_pauses_writing_instead_of_dropping_it(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_text("More tools", exact=True).click()
        page.get_by_role("button", name="Book overview").click()
        page.locator("#writing-return").wait_for()
        assert page.locator("#scene-panel").is_hidden()
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_transient_save_failure_is_reported_and_an_explicit_retry_confirms_the_text(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        start_writing(studio)
        # The next save never reaches the server (a dropped local connection); the store stays untouched.
        page.route("**/commands/replace-working-document", lambda route: route.abort(), times=1)
        page.keyboard.type(" kept")
        page.wait_for_function("document.querySelector('#status').textContent.includes('SAVE FAILED')")
        live = page.locator("#scene-text").input_value()
        page.get_by_role("button", name="Explore architecture").click()
        assert "Not saved" in page.locator("#writing-return").inner_text()
        assert page.evaluate(LEAVE_GUARDED) and " kept" not in scene_text(studio.store)
        page.get_by_role("button", name="Retry saving").focus()
        page.keyboard.press("Enter")
        wait_for_persisted(page, studio.store, live)
        page.wait_for_function("document.querySelector('#status').textContent.includes('saved locally')")
        assert "keeps your text" in page.locator("#writing-return").inner_text()
        assert not page.evaluate(LEAVE_GUARDED)
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == live
    finally:
        studio.close()


def test_native_undo_survives_a_pause_but_never_restores_text_changed_meanwhile(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, _, _ = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        follow_trope_from_genre(page)
        page.get_by_role("button", name="Return to Writing").click()
        # Chromium groups typing into undo steps by timing, so the insertion may take several steps to undo;
        # every intermediate state must still be the typed insertion shortened, never other text.
        cut = OPENING.index(".")
        for _ in range(10):
            page.keyboard.press("Control+z")
            text = page.locator("#scene-text").input_value()
            assert text[:cut] == OPENING[:cut] and text[-len(OPENING) + cut:] == OPENING[cut:]
            assert INSERT.startswith(text[cut:len(text) - len(OPENING) + cut])
            if text == OPENING:
                break
        assert page.locator("#scene-text").input_value() == OPENING  # the typed insertion is fully undone
        # Text changed while paused replaces the history: undo cannot bring back the superseded prose.
        page.locator('#nodes .node[data-item-id="char-mara"]').click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.locator("#content").fill("Rewritten while paused.")
        page.get_by_role("button", name="Return to Writing").click()
        page.keyboard.press("Control+z")
        assert page.locator("#scene-text").input_value() == "Rewritten while paused."
    finally:
        studio.close()


def test_unavailable_architecture_shows_no_substitute_and_writing_still_returns(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        follow_trope_from_genre(page)
        # The working architecture becomes unavailable (removed from the project) while it is being read.
        (tmp_path / ".auteur/beginner/studio/canvases" / CANVAS / "architecture/current.json").unlink()
        page.get_by_role("button", name="Check agent result").click()
        page.wait_for_function(
            "document.querySelector('#status').textContent.includes('Previous semantic source changed')"
        )
        assert page.locator("#studio-semantic-arrival").is_hidden()
        assert TROPE not in page.locator("main").inner_text()
        page.get_by_role("button", name="Return to Writing").click()
        assert page.locator("#scene-text").input_value() == written
        assert studio.selection() == [start, end, "scene-text"]
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_paused_scene_removed_elsewhere_is_announced_and_recoverable(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900, architecture=True)
    page = studio.page
    try:
        written, start, end = start_writing(studio)
        page.get_by_role("button", name="Explore architecture").click()
        wait_for_persisted(page, studio.store, written)
        studio.store.apply("delete-item", expected_revision=studio.store.load().revision, command_id="elsewhere",
                           payload={"item_id": "scene-crossing"})
        page.reload()
        studio.wait_loaded()
        assert "The scene you paused was removed" in page.locator("#status").inner_text()
        assert page.locator("#writing-return").is_hidden()
        # Recoverable through the existing removed-items journal; no origin outlives its scene.
        page.get_by_role("button", name="Story Realization").click()
        page.get_by_role("button", name="Restore removed idea").click()
        page.get_by_role("button", name="Write this scene").click()
        assert page.locator("#scene-heading").inner_text() == "The night crossing"
        assert page.locator("#scene-text").input_value() == written
        wait_for_persisted(page, studio.store, written)
    finally:
        studio.close()


def test_scene_inspector_preview_tracks_shared_working_prose_and_type(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        preview = page.locator("#scene-preview-text")
        assert preview.text_content() == OPENING
        assert "same text" in page.locator("#working-content-label").text_content()
        edited = OPENING + " She kept the lantern lit."
        page.locator("#content").fill(edited)
        assert preview.text_content() == edited
        wait_for_persisted(page, studio.store, edited)
        page.locator("#kind").select_option("character")
        assert page.locator("#scene-preview").is_hidden()
        assert page.locator("#save").text_content() == "Save working note"
        page.locator("#kind").select_option("scene")
        assert page.locator("#scene-preview").is_visible()
        assert page.locator("#write").is_visible()
        assert page.locator("#save").text_content() == "Save working prose"
        assert preview.text_content() == edited
        page.locator("#write").click()
        assert page.locator("#scene-text").input_value() == edited
        assert not page.locator("#scene-generation").evaluate("(node) => node.open")
        revised = edited + " The landing was silent."
        page.locator("#scene-text").fill(revised)
        page.locator("#save-scene").click()
        assert preview.text_content() == revised
        wait_for_persisted(page, studio.store, revised)
        page.locator("#write").click()
        assert page.locator("#scene-text").input_value() == revised
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()


def test_read_connected_working_notes_without_pausing_and_refresh_after_edit(tmp_path, browser):
    studio = Studio(browser, tmp_path, 1440, 900)
    page = studio.page
    try:
        page.get_by_role("button", name="Story Realization").click()
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.get_by_role("button", name="Write this scene").click()
        editor = page.locator("#scene-text")
        panel = page.locator("#scene-working-context")
        assert panel.is_visible() and not panel.evaluate("(node) => node.open")
        editor.evaluate("(node) => node.setSelectionRange(3, 9)")
        panel.locator("summary").click()
        assert "Keeps the lantern because her mother did." in panel.inner_text()
        assert editor.is_visible() and page.locator("#writing-return").is_hidden()
        assert editor.evaluate("(node) => [node.selectionStart, node.selectionEnd]") == [3, 9]
        panel.locator("summary").click()
        assert not panel.evaluate("(node) => node.open")
        revised = OPENING + " She cupped the lantern."
        editor.fill(revised)
        page.locator('#scene-connection-list .scene-connection').click()
        assert page.locator("#scene-panel").is_hidden()
        page.locator("#content").fill("The lantern belonged to her mother. <script>literal note</script>")
        page.get_by_role("button", name="Return to Writing").click()
        assert not panel.evaluate("(node) => node.open")
        panel.locator("summary").click()
        assert "The lantern belonged to her mother. <script>literal note</script>" in panel.inner_text()
        assert panel.locator("script").count() == 0
        assert editor.input_value() == revised
        assert not page.locator("#scene-generation").evaluate("(node) => node.open")
        page.locator("#save-scene").click()
        wait_for_persisted(page, studio.store, revised)
        page.locator('#nodes .node[data-item-id="char-mara"]').click()
        page.locator("#content").fill("")
        page.locator('#nodes .node[data-item-id="scene-crossing"]').click()
        page.get_by_role("button", name="Write this scene").click()
        assert panel.is_hidden()
        studio.assert_no_authority_or_generation()
    finally:
        studio.close()
