"""Served Studio: from an Atelier concept into Book and Series context, read-only, and back.

A concept shows a Book plan only when that Book records a reference to the concept's node id. The
project's Series plan and Directions are offered as context, never as related plans. Opening the view
changes nothing, and Back (or Escape) returns to the same concept, trail and camera.
"""
import copy
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from urllib.request import urlopen

import pytest
import yaml
from playwright.sync_api import sync_playwright

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import complete_architecture, project_architecture
from auteur.beginner.studio_book_development import project_book_development
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.vertical_slice_models import (
    ArtifactRef,
    BookDirection,
    RealizationCandidate,
    SeriesDirection,
    StateTransition,
)
from auteur.series.vertical_slice_service import SeriesVerticalSliceService

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "tests"))
import seed_series_context_study as seed  # noqa: E402
from seed_atelier_study import SPECIMENS, seed as seed_atelier  # noqa: E402
from test_series_book_expression_import import (  # noqa: E402
    _accept_reconciled_book,
    _prepare_series_project,
)

LEDGER = "structure|structure-node:eng_ledger"
SOURCE = "structure|structure-node:eng_source"
SNAP = "document.getElementById('studio-atelier').atelierStudy.snapshot()"
FOLIO = "document.querySelector('#studio-atelier .atl-folio').innerText"
SECTION = "(document.querySelector('#studio-atelier .atl-series')||{}).innerText||''"
LIVE = "document.querySelector('#studio-atelier .atl-live').textContent"
ACTIVE_KEY = "document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.key || null : null"
CLICK = """(id) => document.querySelector('#studio-atelier .atl-star[data-id="' + id + '"]').click()"""
ARM = """() => { const r = document.getElementById('studio-atelier');
  window.__settled = new Promise(res => r.addEventListener('atelier:settled', e => res(e.detail), {once: true})); }"""
WAIT = "Promise.race([window.__settled, new Promise(r => setTimeout(() => r(null), 8000))])"
PANEL = "#architecture-creative-agent-panel"
FIELD = "#architecture-creative-agent-panel textarea"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        options = {"headless": True, "args": ["--no-sandbox"]}
        if os.environ.get("CHROMIUM_PATH"):
            options["executable_path"] = os.environ["CHROMIUM_PATH"]
        instance = playwright.chromium.launch(**options)
        yield instance
        instance.close()


@pytest.fixture(scope="module")
def projects(tmp_path_factory):
    root = tmp_path_factory.mktemp("series-context")
    seed.seed_spring(root / "linked")
    context = root / "context"
    seed_atelier(context, "atelier-small", SPECIMENS["atelier-small"])
    shutil.copyfile(seed.FULL_PLAN, context / "series_identity.yaml")
    seed.seed_sparse(context, accepted_outcome=True)
    seed_atelier(root / "none", "atelier-small", SPECIMENS["atelier-small"])
    damaged = root / "damaged"
    seed.remove_node(seed.seed_spring(damaged), seed.REMOVED_NODE)
    (damaged / "series_identity.yaml").write_text("title: Unfinished\nbook_plans: [\n", encoding="utf-8")
    seed.seed_sparse(damaged)
    accepted = damaged / ".auteur/series/vertical-slice/accepted/series-direction.yaml"
    accepted.write_text(accepted.read_text(encoding="utf-8").replace("Archive of Lies", "Archive of Truths"),
                        encoding="utf-8")
    planning = root / "planning"
    planning_service = _seed_later_book_planning(planning)
    handoff = root / "handoff"
    _seed_later_book_handoff(handoff)
    servers = {}
    for name in ("linked", "context", "none", "damaged", "planning", "handoff"):
        server = BeginnerWorkspaceServer(root / name, port=0)
        servers[name] = (server, server.start_in_thread())
    yield {name: f"http://127.0.0.1:{server.port}" for name, (server, _thread) in servers.items()} | {
        "root": root,
        "planning_project": planning,
        "handoff": f"http://127.0.0.1:{servers['handoff'][0].port}",
        "handoff_project": handoff,
        "planning_canonical_state": planning_service.load_canonical_state(),
    }
    for server, thread in servers.values():
        server.stop()
        thread.join(timeout=5)


def open_atelier(browser, base, canvas, width=1440, height=900, atelier=True):
    page = browser.new_page(viewport={"width": width, "height": height})
    errors, writes, series = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: (writes.append(r.url) if r.method != "GET" else None,
                                  series.append(r.url) if "series-context" in r.url else None))
    page.goto(f"{base}/studio.html?canvas={canvas}" + ("&atelier" if atelier else ""), wait_until="networkidle")
    if atelier:
        page.wait_for_selector("#studio-atelier .atl-star", state="attached", timeout=20000)
        time.sleep(0.6)
    writes.clear()  # opening the Studio ensures its canvas exists; only what follows is the journey's
    return page, errors, writes, series


def choose(page, concept):
    page.evaluate(CLICK, concept)
    page.wait_for_function("document.querySelector('#studio-atelier .atl-series .atl-series-status')", timeout=10000)
    time.sleep(0.4)


def place(snapshot):
    return {key: snapshot[key] for key in ("focus", "trail", "mode", "depth", "camera", "positions")}


def accept_book_outcome(project):
    service = SeriesVerticalSliceService(project)
    metadata = service.load_book_direction_metadata(1)
    assert metadata is not None
    candidate = RealizationCandidate(
        candidate_id="studio-browser-book-1-outcome",
        book_number=1,
        summary="A resident chooses a bounded interval.",
        transitions=[StateTransition(
            transition_id="resident-choice",
            subject="resident",
            attribute="access interval",
            after="one week, chosen by the resident",
            explanation="The resident makes the current choice privately.",
        )],
        source_refs=[ArtifactRef(artifact_id="book-1-direction", revision=metadata.revision)],
    )
    service.propose_realization(candidate)
    service.accept_realization(candidate.candidate_id, accepted_by="browser test author")


def _seed_later_book_planning(project):
    seed_atelier(project, "atelier-small", SPECIMENS["atelier-small"])
    service = SeriesVerticalSliceService(project)
    series = SeriesDirection.model_validate(
        yaml.safe_load((seed.SPARSE / "series_direction.yaml").read_text(encoding="utf-8"))
    )
    series_proposal = service.propose_series_direction(series)
    service.accept_series_direction(series_proposal.proposal_id, accepted_by="browser test author")
    book = BookDirection.model_validate(
        yaml.safe_load((seed.SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    )
    book_proposal = service.propose_book_direction(book)
    accepted_book = service.accept_book_direction(book_proposal.proposal_id, accepted_by="browser test author")
    outcome = RealizationCandidate(
        candidate_id="studio-browser-planning-history",
        book_number=1,
        summary="A public choice establishes later pressure.",
        transitions=[StateTransition(
            transition_id="public-ledger-choice",
            subject="the council",
            attribute="ledger access",
            after="the record is publicly readable",
            explanation="The council accepts public access.",
        )],
        source_refs=[ArtifactRef(artifact_id=accepted_book.artifact_id, revision=1)],
    )
    service.accept_realization(
        service.propose_realization(outcome).candidate_id,
        accepted_by="browser test author",
    )
    return service


def _seed_later_book_handoff(project):
    """Use the current Working Series Architecture with accepted history, before a Book 2 Direction exists."""
    seed.seed_spring(project)
    service = SeriesVerticalSliceService(project)
    series = SeriesDirection.model_validate(
        yaml.safe_load((seed.SPARSE / "series_direction.yaml").read_text(encoding="utf-8"))
    )
    service.accept_series_direction(service.propose_series_direction(series).proposal_id,
                                    accepted_by="browser handoff author")
    book1 = BookDirection.model_validate(
        yaml.safe_load((seed.SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    )
    accepted_book1 = service.accept_book_direction(
        service.propose_book_direction(book1).proposal_id, accepted_by="browser handoff author"
    )
    outcome = RealizationCandidate(
        candidate_id="studio-browser-direction-history",
        book_number=1,
        summary="A public choice establishes a later interpretive conflict.",
        transitions=[StateTransition(
            transition_id="public-ledger-choice", subject="the council", attribute="ledger access",
            after="the record is publicly readable", explanation="The council accepts public access.",
        )],
        source_refs=[ArtifactRef(artifact_id=accepted_book1.artifact_id, revision=1)],
    )
    service.accept_realization(service.propose_realization(outcome).candidate_id,
                                accepted_by="browser handoff author")
    return service


def _accepted_digest(project):
    root = project / ".auteur/series/vertical-slice/accepted"
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


def test_a_concept_opens_the_book_that_records_it_and_returns(browser, projects):
    page, errors, writes, _ = open_atelier(browser, projects["linked"], seed.SPRING)
    choose(page, LEDGER)
    section = page.evaluate(SECTION)
    assert "Book 24 · The Uncounted Crew" in section and "Records a reference to this concept in 4 elements" in section
    assert "not accepted" in section and "Read at " in section
    before = place(page.evaluate(SNAP))
    opener = page.locator('#studio-atelier [data-key="series-open:24"]')
    opener.focus()
    page.keyboard.press("Enter")
    page.wait_for_function(f"({SNAP}).series.leaf && ({SNAP}).series.status === 'ready'", timeout=10000)
    time.sleep(0.3)
    folio = page.evaluate(FOLIO)
    assert "What Book 24 records about “Ledger engine”" in folio
    assert "The craft-mark answers all three." in folio
    assert "This concept is unchanged in the Architecture since the Book was written." in folio
    assert "Written against the current working Architecture." in folio
    assert page.evaluate("document.activeElement.classList.contains('atl-folio-title')")
    assert "Back returns to “Ledger engine”" in page.evaluate(LIVE)  # opening orients; it is not a re-read
    assert place(page.evaluate(SNAP)) == before  # the atlas did not move while the plans are read
    page.keyboard.press("Escape")
    time.sleep(0.4)
    after = page.evaluate(SNAP)
    assert after["series"]["leaf"] is None and place(after) == before
    assert page.evaluate(ACTIVE_KEY) == "series-open:24"
    assert "Your place in the atlas is unchanged" in page.evaluate(LIVE)
    assert not writes and not errors


def test_another_concept_the_book_refers_to_is_shown_in_the_atlas(browser, projects):
    page, errors, writes, _ = open_atelier(browser, projects["linked"], seed.SPRING)
    choose(page, LEDGER)
    page.locator('#studio-atelier [data-key="series-open:24"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    page.locator('#studio-atelier [data-key="series-node:24:eng_source"]').click()
    time.sleep(0.5)
    snap = page.evaluate(SNAP)
    assert snap["focus"] == SOURCE and snap["trail"] == [LEDGER, SOURCE] and snap["series"]["leaf"] is None
    assert "Book 24 · The Uncounted Crew" in page.evaluate(SECTION)
    assert not writes and not errors


def test_project_plans_are_context_not_links_and_a_hypothesis_is_only_drafted(browser, projects):
    page, errors, writes, _ = open_atelier(browser, projects["context"], "atelier-small")
    genre = next(c["id"] for c in page.evaluate(SNAP)["concepts"] if c["facet"] == "genres" and c["tier"] == 1)
    choose(page, genre)
    assert "1 accepted Book outcome" in page.evaluate(SECTION)
    section = page.evaluate(SECTION)
    assert "Recorded in Book plans" not in section
    assert "Not linked to this concept" in section and "The Ash Empire Trilogy" in section
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    folio = page.evaluate(FOLIO)
    for text in ("Author-declared plan · no acceptance record", "series_identity.yaml · narrative_setups[0]",
                 "The plan records its payoff in Book 3", "Accepted · revision 2",
                 "Accepted against Series Direction revision 1; the Series Direction is now revision 2",
                 "nothing records that they describe the same Series", "Equal words are not a link"):
        assert text in folio, text
    page.locator('#studio-atelier [data-key="series-ask:series_identity.yaml#narrative_setups[0]"]').click()
    time.sleep(0.5)
    field = page.locator("#architecture-creative-agent-panel textarea").first
    assert "not a recorded link" in field.input_value() and "narrative_setups[0]" in field.input_value()
    assert page.evaluate("document.activeElement === document.querySelector('#architecture-creative-agent-panel textarea')")
    assert page.evaluate(SNAP)["series"]["leaf"]["from"] == genre  # the view the author left is still open
    assert not writes and not errors  # a drafted question is not a sent one


def test_accepted_book_outcome_is_visible_in_served_series_context(browser, projects):
    page, errors, writes, _ = open_atelier(browser, projects["context"], "atelier-small")
    api = json.loads(urlopen(f"{projects['context']}/api/beginner/studio/canvases/atelier-small/series-context").read())
    assert api["sources"]["series_outcomes"]["state"] == "available"
    browser_api = page.evaluate("fetch('/api/beginner/studio/canvases/atelier-small/series-context').then(r => r.json())")
    assert browser_api["sources"]["series_outcomes"]["state"] == "available"
    genre = next(c["id"] for c in page.evaluate(SNAP)["concepts"] if c["facet"] == "genres" and c["tier"] == 1)
    choose(page, genre)
    assert page.evaluate(SNAP)["series"]["version"] == browser_api["version"]
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    assert not errors, errors
    page.locator('#studio-atelier .atl-folio details summary').filter(has_text="Book 1 accepted outcome").click()
    folio = page.evaluate(FOLIO)
    assert "ACCEPTED BOOK OUTCOMES" in folio.upper()
    for text in (
        "Accepted against the current Book 1 Direction (revision 1).",
        "one week, chosen by the resident",
        "realization-bundle-studio-browser-book-1-outcome.yaml",
        "They are not links to a working Architecture.",
    ):
        assert text in folio, text
    assert not writes and not errors


def test_studio_records_later_book_intent_and_shows_current_map_and_focus(browser, projects):
    project = projects["planning_project"]
    accepted_before = _accepted_digest(project)
    canonical_before = SeriesVerticalSliceService(project).load_canonical_state()
    page, errors, writes, _ = open_atelier(browser, projects["planning"], "atelier-small")
    planning_concept = page.evaluate(f"({SNAP}).concepts.find(c => c.facet === 'genres').id")
    choose(page, planning_concept)
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)

    planning = page.locator(".atl-series-planning")
    planning.get_by_label("Book number to plan").fill("2")
    planning.locator('[data-key="series-planning-read"]').click()
    planning.locator('input[type="checkbox"]').wait_for()
    fact = planning.locator('input[type="checkbox"]').first
    assert fact.is_visible()
    planning.get_by_label("Planning intent for Book 2").fill(
        "Carry the public record into a dispute about who may interpret it."
    )
    fact.check()
    planning.locator('[data-key="series-planning-save"]').click()
    page.wait_for_function(
        "document.querySelector('.atl-repeat-plan')?.innerText.includes('Focus: current')",
        timeout=10000,
    )
    folio = page.evaluate(FOLIO)
    for text in (
        "Noncanonical Series planning context",
        "Carry the public record into a dispute about who may interpret it.",
        "Global Map: current",
        "Focus: current",
        "public-ledger-choice",
    ):
        assert text in folio
    assert any("series/books/2/planning" in url for url in writes)
    assert _accepted_digest(project) == accepted_before
    assert SeriesVerticalSliceService(project).load_canonical_state() == canonical_before

    planning = page.locator(".atl-series-planning")
    planning.get_by_label("Book number to plan").fill("2")
    planning.locator('[data-key="series-planning-read"]').click()
    fact = planning.locator('input[type="checkbox"]').first
    fact.wait_for()
    assert fact.is_checked()
    owner = SeriesVerticalSliceService(project)
    revision = RealizationCandidate(
        candidate_id="studio-browser-planning-history-revised",
        book_number=1,
        summary="A revised accepted history fact.",
        transitions=[StateTransition(
            transition_id="public-ledger-choice",
            subject="the council",
            attribute="ledger access",
            after="the record is publicly readable by residents",
            explanation="The public record is preserved in a resident-accessible copy.",
        )],
        source_refs=[ArtifactRef(artifact_id="book-1-direction", revision=1)],
    )
    owner.propose_realization(revision)
    owner.accept_realization_revision(
        "realization-bundle-studio-browser-planning-history",
        revision.candidate_id,
        accepted_by="browser test author",
    )
    accepted_after_revision = _accepted_digest(project)
    canonical_after_revision = owner.load_canonical_state()
    planning.locator('[data-key="series-planning-save"]').click()
    page.wait_for_function(
        "document.querySelector('.atl-repeat-plan')?.innerText.includes('Focus: stale')",
        timeout=10000,
    )
    assert "Not saved:" in page.locator(".atl-series-planning-status").inner_text()
    assert "Global Map: stale" in page.locator(".atl-repeat-plan").inner_text()
    assert _accepted_digest(project) == accepted_after_revision
    assert SeriesVerticalSliceService(project).load_canonical_state() == canonical_after_revision
    assert not errors, errors


def test_studio_hands_later_book_direction_to_author_for_explicit_acceptance(browser, projects):
    project = projects["handoff_project"]
    page, errors, writes, _ = open_atelier(browser, projects["handoff"], seed.SPRING)
    choose(page, LEDGER)
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)

    planning = page.locator(".atl-series-planning")
    planning.get_by_label("Book number to plan").fill("2")
    planning.locator('[data-key="series-planning-read"]').click()
    planning.locator('input[type="checkbox"]').first.wait_for()
    planning.get_by_label("Planning intent for Book 2").fill(
        "Carry the public record into a dispute about who may interpret it."
    )
    planning.locator('input[type="checkbox"]').first.check()
    planning.locator('[data-key="series-planning-save"]').click()
    card = page.locator('.atl-repeat-plan[aria-label="Book 2 planning context"]')
    page.wait_for_function("document.querySelector('.atl-repeat-plan')?.innerText.includes('Focus: current')", timeout=10000)
    card.locator('[data-key="series-book-direction-open:2"]').click()
    card.locator('[data-key="series-book-direction-prepare:2"]').wait_for()
    card.locator('[data-key="series-book-direction-prepare:2"]').click()
    request_text = card.get_by_label("Exact host-agent request").input_value()
    request = HostAgentRequest(**json.loads(request_text))

    body = yaml.safe_load((seed.SPARSE / "book_1_direction.yaml").read_text(encoding="utf-8"))
    body["book_number"] = 2
    body["identity"]["title"] = "The Public Ledger"
    response = build_host_agent_response(
        request,
        json.dumps(body, ensure_ascii=False, sort_keys=True),
        backend="host-agent",
        runtime="browser-test",
        model="fixture",
    )
    card.get_by_label("Host-agent response JSON").fill(json.dumps(response.model_dump()))
    card.locator('[data-key="series-book-direction-submit:2"]').click()
    card.locator('[data-key="series-book-direction-accept:2"]').wait_for()
    assert "noncanonical proposal" in card.inner_text()
    assert SeriesVerticalSliceService(project).load_accepted_book_direction(2) is None

    with page.expect_response(lambda response: response.request.method == "POST" and
                              response.url.endswith("/series/books/2/direction/accept")) as accepted_response:
        card.locator('[data-key="series-book-direction-accept:2"]').click()
    assert accepted_response.value.status == 200
    accepted = SeriesVerticalSliceService(project).load_accepted_book_direction(2)
    assert accepted is not None
    assert accepted.direction.identity.title == "The Public Ledger"
    page.locator('[data-key="book-start:2"]').wait_for()
    with page.expect_response(lambda response: response.request.method == "POST" and
                              response.url.endswith("/books/2/develop")) as started_response:
        page.locator('[data-key="book-start:2"]').click()
    assert started_response.value.status == 202
    working_book = project_book_development(project, seed.SPRING, 2)
    assert working_book["state"] == "no_book"
    assert working_book["phase"] == "awaiting_coding_agent"
    packet = json.loads(working_book["request"]["user"])
    assert packet["accepted_book_direction"]["direction"]["identity"]["title"] == "The Public Ledger"
    assert packet["accepted_series_history"]["planning_intent"]["intent"].startswith("Carry the public record")
    page.locator('[data-key="book-copy:2"]').wait_for()

    page.reload(wait_until="networkidle")
    page.wait_for_selector("#studio-atelier .atl-star", state="attached", timeout=20000)
    choose(page, LEDGER)
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    page.locator('[data-key="book-copy:2"]').wait_for()
    assert "The Public Ledger" in page.evaluate(FOLIO)
    assert any("series/books/2/direction/host-agent-response" in url for url in writes)
    assert any("series/books/2/direction/accept" in url for url in writes)
    assert not errors, errors


def test_damaged_and_stale_records_are_reported_and_withheld(browser, projects):
    page, errors, writes, _ = open_atelier(browser, projects["damaged"], seed.SPRING)
    choose(page, LEDGER)
    section = page.evaluate(SECTION)
    assert "A concept it refers to is no longer in the working Architecture." in section
    assert "series_identity.yaml could not be read as a Series plan." in section
    page.locator('#studio-atelier [data-key="series-open:24"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    folio = page.evaluate(FOLIO)
    # The Book's evidence: how far behind it is, and the removed concept by the name the Book recorded.
    assert "Written against the working Architecture as it was 1 applied revision ago." in folio
    assert "Gate Table · no longer in the Architecture" in folio and "inst_gate_table · no longer" not in folio
    assert "does not match its acceptance record" in folio and "Archive of Truths" not in folio
    assert "the current Series Direction does not verify" in folio
    assert not writes and not errors


def test_no_plans_is_said_plainly_and_the_ordinary_studio_never_asks(browser, projects):
    page, errors, _, _ = open_atelier(browser, projects["none"], "atelier-small")
    choose(page, next(c["id"] for c in page.evaluate(SNAP)["concepts"] if c["facet"] == "genres"))
    assert "No Book or Series plan is kept for this canvas or project" in page.evaluate(SECTION)
    assert page.locator('#studio-atelier [data-key="series-open"]').count() == 0
    plain, plain_errors, _, series = open_atelier(browser, projects["linked"], seed.SPRING, atelier=False)
    time.sleep(1.0)
    assert not series and not plain_errors and not errors
    assert plain.locator(".atl-series").count() == 0


def test_phone_width_reads_the_plans_and_returns(browser, projects):
    page, errors, _, _ = open_atelier(browser, projects["linked"], seed.SPRING, width=390, height=844)
    choose(page, LEDGER)
    page.locator('#studio-atelier [data-key="series-open:24"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.locator('#studio-atelier [data-key="series-back-end"]').click()
    time.sleep(0.4)
    snap = page.evaluate(SNAP)
    assert snap["series"]["leaf"] is None and snap["focus"] == LEDGER
    assert page.evaluate(ACTIVE_KEY) == "series-open:24"
    assert not errors


def serve(project):
    server = BeginnerWorkspaceServer(project, port=0)
    return server, server.start_in_thread(), f"http://127.0.0.1:{server.port}"


def test_an_applied_revision_reads_the_open_plans_again(browser, projects, tmp_path):
    project = tmp_path / "linked"
    shutil.copytree(projects["root"] / "linked", project)
    store = CanvasStore(project, seed.SPRING)
    server, thread, base = serve(project)
    try:
        page, errors, _, _ = open_atelier(browser, base, seed.SPRING)
        choose(page, LEDGER)
        page.evaluate(ARM)
        page.locator('#studio-atelier .atl-develop button[data-operation="revise"]').click()
        page.evaluate(WAIT)
        page.keyboard.type("Reword only the Ledger engine summary.")
        page.locator(f"{PANEL} [data-creative-submit]").click()
        time.sleep(1.5)
        waiting = project_architecture(store)
        revised = copy.deepcopy(waiting["candidate"])
        node = next(n for n in revised["nodes"] if n["id"] == "eng_ledger")
        node["summary"] += " Reworded for the test."
        complete_architecture(store, build_host_agent_response(
            HostAgentRequest(**waiting["request"]), json.dumps(revised), runtime="series-test").model_dump())
        page.locator("#studio-atelier .atl-desk-back").first.click()
        time.sleep(0.6)
        page.locator('#studio-atelier [data-key="series-open:24"]').click()
        page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
        assert "Written against the current working Architecture." in page.evaluate(FOLIO)
        page.locator("#architecture-refresh").click()
        page.wait_for_selector("#architecture-review:not([hidden])", timeout=10000)
        page.evaluate(ARM)
        page.locator("#architecture-apply").click()
        page.evaluate(WAIT)
        page.wait_for_function(f"({SNAP}).series.status === 'ready' && ({SNAP}).series.changed", timeout=10000)
        time.sleep(0.4)
        snap = page.evaluate(SNAP)
        assert snap["focus"] == LEDGER and snap["series"]["leaf"]["from"] == LEDGER
        folio = page.evaluate(FOLIO)
        assert "Written against the working Architecture as it was 1 applied revision ago." in folio
        assert "This concept changed after the Book was written." in folio
        assert "Written against the current working Architecture." not in folio
        assert not errors
    finally:
        server.stop()
        thread.join(timeout=5)


def test_an_unreadable_book_is_never_reported_as_no_plan(browser, projects, tmp_path):
    project = tmp_path / "linked"
    shutil.copytree(projects["root"] / "linked", project)
    record = project / ".auteur/beginner/studio/canvases" / seed.SPRING / "architecture/books/24/current.json"
    record.write_text(record.read_text(encoding="utf-8")[:200], encoding="utf-8")
    server, thread, base = serve(project)
    try:
        page, errors, _, _ = open_atelier(browser, base, seed.SPRING)
        choose(page, LEDGER)
        section = page.evaluate(SECTION)
        assert "No Book or Series plan is kept" not in section
        assert "Book 24’s working architecture could not be read" in section
        page.locator('#studio-atelier [data-key="series-open"]').click()
        page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
        folio = page.evaluate(FOLIO)
        assert "a Book that could not be read might" in folio and "Plans that record" not in folio
        assert not errors
    finally:
        server.stop()
        thread.join(timeout=5)


def test_a_new_hypothesis_replaces_an_untouched_suggestion_but_keeps_the_authors_words(browser, projects):
    page, errors, writes, _ = open_atelier(browser, projects["context"], "atelier-small")
    genres = [c for c in page.evaluate(SNAP)["concepts"] if c["facet"] == "genres" and c["tier"] == 1]
    first, second = genres[0], genres[1]
    for concept, key in ((first, "series_identity.yaml#narrative_setups[0]"), (second, "series_identity.yaml#narrative_setups[1]")):
        choose(page, concept["id"])
        page.locator('#studio-atelier [data-key="series-open"]').click()
        page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
        page.locator(f'#studio-atelier [data-key="series-ask:{key}"]').click()
        time.sleep(0.5)
        page.locator("#studio-atelier .atl-desk-back").first.click()
        time.sleep(0.4)
        page.keyboard.press("Escape")
        time.sleep(0.3)
    text = page.locator(FIELD).first.input_value()
    assert second["title"] in text and first["title"] not in text and "narrative_setups[1]" in text
    # The desk closed when the loop returned to the atlas: the author asks again from the concept, then writes.
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    page.locator(f'#studio-atelier [data-key="series-ask:{key}"]').click()
    time.sleep(0.5)
    page.locator(FIELD).first.fill("My own question.")
    choose(page, first["id"])
    page.locator("#studio-atelier .atl-desk-back").click()  # the folio is behind the desk until the author returns
    page.locator('#studio-atelier [data-key="series-open"]').click()
    page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
    page.locator('#studio-atelier [data-key="series-ask:series_identity.yaml#narrative_setups[0]"]').click()
    time.sleep(0.5)
    assert page.locator(FIELD).first.input_value() == "My own question."
    assert not writes and not errors


def test_studio_connects_accepted_book_proposes_and_explicitly_accepts_series_outcome(browser, tmp_path):
    series_project = tmp_path / "series-project"
    identity_candidate = tmp_path / "identity-candidates" / "book-3.yaml"
    service, identity_candidate, _source_record = _prepare_series_project(series_project, identity_candidate)
    book_project = tmp_path / "book-project"
    _accept_reconciled_book(book_project, identity_candidate)
    book_before = {
        path.relative_to(book_project): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in book_project.rglob("*") if path.is_file()
    }
    seed_atelier(series_project, "atelier-small", SPECIMENS["atelier-small"])
    server = BeginnerWorkspaceServer(series_project, port=0)
    thread = server.start_in_thread()
    try:
        page, errors, writes, _ = open_atelier(browser, f"http://127.0.0.1:{server.port}", "atelier-small")
        genre = next(c["id"] for c in page.evaluate(SNAP)["concepts"] if c["facet"] == "genres")
        choose(page, genre)
        page.locator('#studio-atelier [data-key="series-open"]').click()
        page.wait_for_function(f"({SNAP}).series.status === 'ready'", timeout=10000)
        book = page.locator('#studio-atelier [data-key="series-lifecycle-book:3"]')
        book.locator("summary").click()
        book.locator('input[aria-label="Separate Book project folder"]').fill(str(book_project))
        book.locator('[data-key="series-book-source-import:3"]').click()
        page.wait_for_function(
            "document.querySelector('#studio-atelier .atl-series-lifecycle').innerText.includes('Current accepted Book Expression')",
            timeout=20000,
        )
        book = page.locator('#studio-atelier [data-key="series-lifecycle-book:3"]')
        assert "Series receipt book-expression-source-" in book.inner_text()

        book.locator('textarea[aria-label="What changed in this Book?"]').fill(
            "Mara treats the inspection mark as evidence of a present condition, not proof of when it formed."
        )
        book.locator('input[aria-label="Who or what changed?"]').fill("Mara")
        book.locator('input[aria-label="What changed?"]').fill("interpretation of the inspection mark")
        book.locator('input[aria-label="New value"]').fill(
            "The mark records a present condition; its formation time remains unknown."
        )
        book.locator('textarea[aria-label="Why this change matters"]').fill(
            "The accepted Book distinguishes observation from a claim about cause or timing."
        )
        book.locator('button[type="submit"]').click()
        page.wait_for_function(
            "document.querySelector('#studio-atelier .atl-series-proposal') !== null",
            timeout=20000,
        )
        proposal = page.locator('#studio-atelier .atl-series-proposal')
        proposal.locator("summary").click()
        assert "This is a proposal, not accepted Series state." in proposal.inner_text()
        assert "Mara" in proposal.inner_text() and "formation time remains unknown" in proposal.inner_text()
        assert service.store.load_accepted_realization_bundles() == []
        proposal.locator('button[data-key^="series-outcome-accept:"]').click()
        page.wait_for_function(
            "document.querySelector('#studio-atelier .atl-series-owner[aria-label=\"Accepted Book outcomes · this project\"]')?.innerText.includes('Book 3 accepted outcome')",
            timeout=20000,
        )
        accepted = service.store.load_accepted_realization_bundles()
        assert len(accepted) == 1
        source = accepted[0][0].source_book_expression
        assert source is not None and source.source_receipt_id
        assert len(writes) == 3 and all("/series/" in url for url in writes)
        assert not errors, errors
        book_after = {
            path.relative_to(book_project): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in book_project.rglob("*") if path.is_file()
        }
        assert book_after == book_before
        page.close()
    finally:
        server.stop()
        thread.join(timeout=5)


def test_studio_surfaces_unreadable_pending_series_outcome(browser, tmp_path):
    series_project = tmp_path / "series-project"
    seed_atelier(series_project, "atelier-small", SPECIMENS["atelier-small"])
    shutil.copyfile(seed.FULL_PLAN, series_project / "series_identity.yaml")
    seed.seed_sparse(series_project)
    service = SeriesVerticalSliceService(series_project)
    book_direction = service.load_accepted_book_direction(1)
    assert book_direction is not None
    refreshed_book = service.propose_book_direction(book_direction.direction)
    service.accept_book_direction(refreshed_book.proposal_id, accepted_by="browser test author")
    accept_book_outcome(series_project)

    metadata = service.load_book_direction_metadata(1)
    assert metadata is not None
    candidate_id = "unreadable-studio-outcome"
    service.propose_realization(RealizationCandidate(
        candidate_id=candidate_id,
        book_number=1,
        summary="A pending proposal that will become unreadable.",
        transitions=[StateTransition(
            transition_id="unreadable-transition",
            subject="Mara",
            attribute="interpretation",
            after="the mark remains unexplained",
            explanation="The source does not establish when the mark formed.",
        )],
        source_refs=[ArtifactRef(artifact_id=metadata.artifact_id, revision=metadata.revision)],
    ))
    service.store.realization_candidate_path(candidate_id).write_text(
        "candidate_id: [invalid", encoding="utf-8"
    )
    series_direction = service.store.accepted_series_direction_path
    series_direction.write_text(
        series_direction.read_text(encoding="utf-8").replace(
            "Archive of Lies", "Archive of Truths", 1
        ),
        encoding="utf-8",
    )
    service.store.accepted_book_direction_path(1).write_text(
        "direction: [invalid", encoding="utf-8"
    )

    server = BeginnerWorkspaceServer(series_project, port=0)
    thread = server.start_in_thread()
    try:
        page, errors, _writes, _ = open_atelier(
            browser, f"http://127.0.0.1:{server.port}", "atelier-small"
        )
        genre = next(c["id"] for c in page.evaluate(SNAP)["concepts"] if c["facet"] == "genres")
        choose(page, genre)
        page.locator('#studio-atelier [data-key="series-open"]').click()
        diagnostic = page.locator("#studio-atelier .atl-series-unavailable-proposal")
        page.wait_for_function(
            "document.querySelector('#studio-atelier .atl-series-unavailable-proposal') !== null",
            timeout=10000,
        )
        assert candidate_id in diagnostic.inner_text()
        assert "could not be read" in diagnostic.inner_text()
        assert diagnostic.locator("p").count() == 1
        assert "accepted Series Directions cannot be verified" in page.locator(
            "#studio-atelier .atl-series-lifecycle"
        ).inner_text()
        assert not errors, errors
        page.close()
    finally:
        server.stop()
        thread.join(timeout=5)
