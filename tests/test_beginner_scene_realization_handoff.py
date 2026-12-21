from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

import pytest
import yaml

from auteur.beginner.chapter_generation import (
    complete_chapter_generation,
    prepare_accepted_chapter_plan_structure_projection,
    prepare_chapter_generation,
)
from auteur.beginner.chapter_planning import (
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
)
from auteur.beginner.drafting import accept_beginner_chapter
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.scene_realization_handoff import (
    accept_scene_realization_handoff,
    complete_scene_realization_handoff,
    prepare_scene_realization_handoff,
    project_scene_realization_handoff,
)
from auteur.expression import ExpressionStore
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.provenance import ArtifactStore, Lifecycle

from tests.test_beginner_chapter_n_planning import _chapter_two_plan
from tests.test_beginner_chapter_generation_handoff import _workspace


def _ready_scene() -> dict:
    return {
        "id": "scene_01_01",
        "chapter_id": "chapter_01",
        "status": "ready",
        "narrative_position": 1,
        "story_time": "after the ferry departs",
        "pov_character_id": "mara",
        "participants": ["mara"],
        "goal": {"actor_id": "mara", "objective": "preserve the ledger entry"},
        "opposition": {"source_id": "external", "pressure": "the ferry is leaving"},
        "turn": {
            "type": "discovery",
            "event": "the ledger exposes an earlier notation",
            "impact": "the clue remains unresolved",
        },
        "decision": {
            "actor_id": "mara",
            "choice": "copy the notation before leaving",
        },
        "outcome": {
            "result": "partial",
            "knowledge_added": [],
            "knowledge_questioned": [],
            "emotional_shifts": {},
            "consequences": ["the notation can be checked later"],
        },
        "entry_state": {"knowledge": [], "emotional": {}},
        "exit_state": {"knowledge": [], "emotional": {}},
        "notes": "The record does not establish who wrote the notation.",
    }


def _accepted_chapter_workspace(root: Path):
    app = _workspace(root)
    version = app.projection().session_version
    prepared = app.prepare_host_agent_chapter_drafting(
        expected_session_version=version,
        command_id="accepted-chapter-for-scene-realization",
    )
    response = build_host_agent_response(
        load_host_agent_request(prepared.request_path),
        "Mara copied the ledger entry before the ferry left. The mark did not identify its writer.",
    )
    app.complete_host_agent_chapter_generation(
        expected_session_version=version,
        command_id="accepted-chapter-for-scene-realization",
        response_payload=response.model_dump(),
    )
    accept_latest_chapter(
        root,
        1,
        command_id="accept-chapter-for-scene-realization",
        owner=accept_beginner_chapter,
    )
    return app


def _accepted_chapter_two(root: Path) -> None:
    command_id = "scene-realization-chapter-2-plan"
    prepared = prepare_chapter_plan(root, 2, command_id=command_id)
    request = load_host_agent_request(prepared.request_path)
    proposed = complete_chapter_plan(
        root,
        2,
        command_id=command_id,
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-scene-realization-chapter-2-plan",
    )
    projection = prepare_accepted_chapter_plan_structure_projection(root, 2)
    assert projection.scene_id_map == {
        "scene-02-01": "scene_02_01",
        "scene-02-02": "scene_02_02",
    }

    draft_command = "scene-realization-chapter-2-draft"
    generation = prepare_chapter_generation(root, 2, command_id=draft_command)
    generation_request = load_host_agent_request(generation.request_path)
    prose = (
        "Mara tests the copied ledger entry beside the fixed datum. The references do not align, "
        "so she records the mismatch without deciding what caused it. She returns to the harbor "
        "workroom and asks that the chart and note remain together while she traces how the entries were made."
    )
    complete_chapter_generation(
        root,
        2,
        command_id=draft_command,
        response_payload=build_host_agent_response(generation_request, prose).model_dump(),
    )
    accept_latest_chapter(
        root,
        2,
        command_id="accept-scene-realization-chapter-2",
    )


def test_projection_uses_accepted_chapter_and_scene_plan_sources(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)

    projection = project_scene_realization_handoff(app, chapter_index=1)

    assert projection["chapter_accepted"] is True
    assert projection["author_acceptance_required"] is True
    assert projection["outline_sha256"]
    assert projection["chapter_sha256"]
    assert [item["scene_id"] for item in projection["scenes"]] == ["scene_01_01"]
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    assert projection["scenes"][0]["scene_status"] == "incomplete"
    assert projection["scenes"][0]["status"] == Lifecycle.DRAFT.value
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
    assert projection["scenes"][0]["candidate"] is None


def test_prepare_binds_scene_proposal_to_accepted_plan_and_prose(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    scene_before = scene_path.read_bytes()

    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="first-scene-realization",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
        instruction="Preserve what remains unresolved.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    receipt_path = (
        root
        / ".auteur"
        / "beginner"
        / "scene_realization"
        / "chapter-01"
        / "scene_01_01"
        / "first-scene-realization.receipt.json"
    )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    replay = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="first-scene-realization",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
        instruction="Preserve what remains unresolved.",
    )

    assert request.role == "scene_realization"
    assert receipt["status"] == "awaiting_host_agent"
    assert receipt["outline_sha256"] in request.user
    assert receipt["chapter_sha256"] in request.user
    assert "Preserve what remains unresolved." in request.user
    assert replay["request_id"] == prepared["request_id"]
    assert scene_path.read_bytes() == scene_before
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT


def test_complete_creates_reviewable_candidate_without_mutating_scene(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    scene_before = scene_path.read_bytes()
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="complete-first-scene",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    response = build_host_agent_response(request, json.dumps(_ready_scene()))

    completed = complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="complete-first-scene",
        response_payload=response.model_dump(),
    )
    replay = complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="complete-first-scene",
        response_payload=response.model_dump(),
    )

    assert completed["candidate"]["status"] == "ready"
    assert completed["candidate_status"] == "awaiting_author_acceptance"
    assert completed["replayed"] is False
    assert replay["replayed"] is True
    assert replay["candidate_sha256"] == completed["candidate_sha256"]
    assert scene_path.read_bytes() == scene_before
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT


def test_complete_rejects_response_after_accepted_chapter_prose_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="stale-first-scene",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    response = build_host_agent_response(request, json.dumps(_ready_scene()))
    draft = root / "chapters" / "01" / "draft_v2.md"
    draft.write_text(
        "Mara copied the ledger entry before the ferry left. She later learned what the mark meant.",
        encoding="utf-8",
    )
    accept_latest_chapter(
        root,
        1,
        command_id="accept-revised-chapter-for-stale-scene",
        owner=accept_beginner_chapter,
    )

    with pytest.raises(ValueError, match="stale"):
        complete_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_01",
            command_id="stale-first-scene",
            response_payload=response.model_dump(),
        )


def test_accept_records_chapter_and_plan_dependencies_then_exposes_staleness(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="accept-first-scene",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    response = build_host_agent_response(request, json.dumps(_ready_scene()))
    complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="accept-first-scene",
        response_payload=response.model_dump(),
    )

    accepted = accept_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="accept-first-scene",
    )
    replay = accept_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="accept-first-scene",
    )
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    status = ArtifactStore(root).status(scene_path, "scene_realization")

    assert accepted["accepted"] is True
    assert accepted["replayed"] is False
    assert replay["replayed"] is True
    assert status.lifecycle is Lifecycle.ACCEPTED
    assert status.health == "valid"
    assert status.freshness == "fresh"
    assert any(item.path.endswith("final.md") for item in status.dependencies)
    assert any(item.path.endswith("outline.yaml") for item in status.dependencies)

    chapter_path = root / "chapters" / "01" / "final.md"
    expression = ExpressionStore(root).generate(
        scene_path,
        chapter_path.read_text(encoding="utf-8"),
    )
    assert expression.source_scene.content_hash == ArtifactStore(root).content_hash(scene_path)
    (root / "chapters" / "01" / "draft_v2.md").write_text(
        "Mara copied the ledger entry before the ferry left. She learned what the mark meant.",
        encoding="utf-8",
    )
    accept_latest_chapter(
        root,
        1,
        command_id="accept-chapter-after-scene-realization",
        owner=accept_beginner_chapter,
    )
    stale = ArtifactStore(root).status(scene_path, "scene_realization")
    assert stale.freshness == "stale"


def test_incomplete_scene_candidate_cannot_be_accepted(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="incomplete-first-scene",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    incomplete = _ready_scene()
    incomplete["status"] = "incomplete"
    response = build_host_agent_response(request, json.dumps(incomplete))
    completed = complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="incomplete-first-scene",
        response_payload=response.model_dump(),
    )

    assert completed["candidate_status"] == "needs_author_revision"
    with pytest.raises(ValueError, match="ready before the author can accept"):
        accept_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_01",
            command_id="incomplete-first-scene",
        )


def test_served_handoff_routes_review_and_accept_through_scene_owner(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    endpoint = (
        f"http://127.0.0.1:{server.port}/api/beginner/workspaces/"
        f"{app.workspace_id}/chapters/1/scene-realization"
    )

    def post(action: str, payload: dict) -> tuple[int, dict]:
        request = Request(
            f"{endpoint}/{action}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())

    try:
        with urlopen(endpoint, timeout=10) as response:
            initial = json.loads(response.read())
        assert initial["chapter_accepted"] is True

        status, prepared = post(
            "prepare",
            {
                "command_id": "served-first-scene",
                "scene_id": "scene_01_01",
                "source_excerpt": "Mara copied the ledger entry before the ferry left.",
            },
        )
        assert status == 202
        request = load_host_agent_request(root / prepared["request_path"])
        response = build_host_agent_response(request, json.dumps(_ready_scene()))
        status, completed = post(
            "complete",
            {
                "command_id": "served-first-scene",
                "scene_id": "scene_01_01",
                "response": response.model_dump(),
            },
        )
        assert status == 200
        assert completed["candidate_status"] == "awaiting_author_acceptance"
        status, accepted = post(
            "accept",
            {"command_id": "served-first-scene", "scene_id": "scene_01_01"},
        )

        assert status == 200
        assert accepted["accepted"] is True
        assert ArtifactStore(root).status(
            root / "chapters" / "01" / "scenes" / "scene_01_01.yaml",
            "scene_realization",
        ).lifecycle is Lifecycle.ACCEPTED
    finally:
        server.stop()
        thread.join(timeout=2)


def test_served_scene_realization_handoff_supports_accepted_chapter_two(
    tmp_path: Path,
) -> None:
    playwright_api = pytest.importorskip("playwright.sync_api")
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    _accepted_chapter_two(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    endpoint = (
        f"http://127.0.0.1:{server.port}/api/beginner/workspaces/"
        f"{app.workspace_id}/chapters/2/scene-realization"
    )

    def post(action: str, payload: dict) -> tuple[int, dict]:
        request = Request(
            f"{endpoint}/{action}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())

    try:
        with urlopen(endpoint, timeout=10) as response:
            initial = json.loads(response.read())
        assert initial["chapter_index"] == 2
        assert [item["scene_id"] for item in initial["scenes"]] == [
            "scene_02_01",
            "scene_02_02",
        ]

        excerpt = (
            "Mara tests the copied ledger entry beside the fixed datum. The references do not align, "
            "so she records the mismatch without deciding what caused it."
        )
        status, prepared = post(
            "prepare",
            {
                "command_id": "served-chapter-two-scene",
                "scene_id": "scene_02_01",
                "source_excerpt": excerpt,
            },
        )
        assert status == 202
        request = load_host_agent_request(root / prepared["request_path"])
        candidate = _ready_scene()
        candidate["id"] = "scene_02_01"
        candidate["chapter_id"] = "chapter_02"
        response = build_host_agent_response(request, json.dumps(candidate))
        status, completed = post(
            "complete",
            {
                "command_id": "served-chapter-two-scene",
                "scene_id": "scene_02_01",
                "response": response.model_dump(),
            },
        )
        assert status == 200
        assert completed["candidate_status"] == "awaiting_author_acceptance"
        status, accepted = post(
            "accept",
            {"command_id": "served-chapter-two-scene", "scene_id": "scene_02_01"},
        )
        assert status == 200
        assert accepted["accepted"] is True

        scene_path = root / "chapters" / "02" / "scenes" / "scene-02-01.yaml"
        scene_status = ArtifactStore(root).status(scene_path, "scene_realization")
        assert scene_status.lifecycle is Lifecycle.ACCEPTED
        assert scene_status.health == "valid"
        assert scene_status.freshness == "fresh"
        assert any(
            Path(item.path).as_posix().endswith("chapters/02/outline.yaml")
            for item in scene_status.dependencies
        )
        assert any(
            Path(item.path).as_posix().endswith("chapters/02/final.md")
            for item in scene_status.dependencies
        )

        errors: list[str] = []
        with playwright_api.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.goto(
                    f"http://127.0.0.1:{server.port}/beginner.html"
                    f"?workspace={app.workspace_id}&chapter=2"
                )
                page.locator("#scene-realization-handoff").wait_for(state="visible")
                assert "scene_02_02" in page.locator("#scene-realization-scenes").inner_text()
                # Scene Realization is optional; it does not gate planning Chapter 3.
                assert page.locator("#post-draft-plan-next").is_visible()
                assert errors == []
            finally:
                page.close()
                browser.close()
    finally:
        server.stop()
        thread.join(timeout=2)


def test_chapter_two_scene_realization_rejects_a_modified_accepted_plan(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    _accepted_chapter_two(root)
    outline_path = root / "chapters" / "02" / "outline.yaml"
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    outline["chapter_summary"] += " The accepted context has changed."
    outline_path.write_text(yaml.safe_dump(outline, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="stale"):
        project_scene_realization_handoff(app, chapter_index=2)


def test_browser_exposes_review_and_explicit_scene_acceptance_controls() -> None:
    browser_dir = Path("src/auteur/beginner/browser")
    html = (browser_dir / "index.html").read_text(encoding="utf-8")
    app = (browser_dir / "app.js").read_text(encoding="utf-8")

    assert 'id="scene-realization-prepare"' in html
    assert 'id="scene-realization-review-response"' in html
    assert 'id="scene-realization-accept"' in html
    assert 'sceneRealizationUrl("prepare")' in app
    assert 'sceneRealizationUrl("accept")' in app
    assert "window.confirm" in app


def test_served_browser_plans_chapter_two_without_scene_realization(
    tmp_path: Path,
) -> None:
    """T4 trial: Scene Realization is optional and must not hide next-Chapter planning."""
    playwright_api = pytest.importorskip("playwright.sync_api")
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    errors: list[str] = []

    try:
        with playwright_api.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.goto(
                    f"http://127.0.0.1:{server.port}/beginner.html"
                    f"?workspace={app.workspace_id}&chapter=1"
                )
                page.locator("#scene-realization-handoff").wait_for(state="visible")
                assert "optional" in page.locator("#scene-realization-handoff").inner_text()
                page.locator("#post-draft-plan-next").wait_for(state="visible")
                page.locator("#post-draft-plan-next").click()
                page.get_by_text("Chapter 2 context", exact=True).wait_for(state="visible")
                assert errors == []
            finally:
                page.close()
                browser.close()
    finally:
        server.stop()
        thread.join(timeout=2)


def test_served_open_next_chapter_starts_planning_instead_of_reloading(
    tmp_path: Path,
) -> None:
    """T4 trial: "Open Chapter 2" with no Chapter 2 draft must not reload Chapter 1."""
    playwright_api = pytest.importorskip("playwright.sync_api")
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    errors: list[str] = []

    try:
        with playwright_api.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.goto(
                    f"http://127.0.0.1:{server.port}/beginner.html"
                    f"?workspace={app.workspace_id}&chapter=1"
                )
                page.locator("#post-draft-review").wait_for(state="visible")
                page.evaluate(
                    "() => { const b = document.querySelector('#book-open-current-chapter');"
                    " b.hidden = false; b.dataset.chapter = '2'; b.click(); }"
                )
                page.get_by_text("Chapter 2 context", exact=True).wait_for(state="visible")
                assert errors == []
            finally:
                page.close()
                browser.close()
    finally:
        server.stop()
        thread.join(timeout=2)


def test_invalid_ready_scene_is_refused_at_submission_with_fixes_and_resubmittable(
    tmp_path: Path,
) -> None:
    """T4 trial: an invalid proposal was accepted at complete, then refused opaquely at Accept."""
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="resubmit-first-scene",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    invalid = _ready_scene()
    # Knowledge added in the Scene but missing from its exit state.
    invalid["outcome"]["knowledge_added"] = ["The notation predates the ferry."]
    response = build_host_agent_response(request, json.dumps(invalid))

    with pytest.raises(ValueError) as refused:
        complete_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_01",
            command_id="resubmit-first-scene",
            response_payload=response.model_dump(),
        )
    message = str(refused.value)
    assert "The notation predates the ferry." in message
    assert "submit it again to the same request" in message

    corrected = _ready_scene()
    corrected["outcome"]["knowledge_added"] = ["The notation predates the ferry."]
    corrected["exit_state"]["knowledge"] = [
        {
            "what": "The notation predates the ferry.",
            "how_known": "perceived",
            "degree": "certain",
            "source": "chapter_position",
        }
    ]
    completed = complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="resubmit-first-scene",
        response_payload=build_host_agent_response(
            request, json.dumps(corrected)
        ).model_dump(),
    )
    assert completed["candidate_status"] == "awaiting_author_acceptance"
    accepted = accept_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="resubmit-first-scene",
    )
    assert accepted["accepted"] is True


def test_incomplete_scene_candidate_can_be_replaced_on_the_same_request(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _accepted_chapter_workspace(root)
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="replace-incomplete-scene",
        source_excerpt="Mara copied the ledger entry before the ferry left.",
    )
    request = load_host_agent_request(root / prepared["request_path"])
    incomplete = _ready_scene()
    incomplete["status"] = "incomplete"
    complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="replace-incomplete-scene",
        response_payload=build_host_agent_response(request, json.dumps(incomplete)).model_dump(),
    )

    replaced = complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="replace-incomplete-scene",
        response_payload=build_host_agent_response(request, json.dumps(_ready_scene())).model_dump(),
    )

    assert replaced["candidate_status"] == "awaiting_author_acceptance"
    assert replaced["replayed"] is False
