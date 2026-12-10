from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
import yaml
from playwright.sync_api import sync_playwright

from auteur.beginner.chapter_generation import (
    complete_chapter_generation,
    main as chapter_generation_main,
    prepare_accepted_chapter_plan_structure_projection,
    prepare_chapter_generation,
)
from auteur.beginner.chapter_planning import (
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
)
from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.drafting import accept_beginner_chapter
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.beginner.scene_realization_handoff import (
    accept_scene_realization_handoff,
    complete_scene_realization_handoff,
    prepare_scene_realization_handoff,
    project_scene_realization_handoff,
)
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.expression import ExpressionStore
from auteur.host_agent import (
    build_host_agent_response,
    load_host_agent_request,
    write_host_agent_response,
)
from auteur.narrative_realization.schema.scene_outline import SceneStatus
from auteur.provenance import ArtifactStore, Lifecycle

from tests.test_beginner_chapter_n_planning import _chapter_two_plan
from tests.test_beginner_chapter_generation_handoff import _workspace


def _json(url: str, *, method: str = "GET", payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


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


def _accepted_chapter(root: Path, server: BeginnerWorkspaceServer, app) -> tuple[dict, str]:
    base = f"http://127.0.0.1:{server.port}"
    version = app.projection().session_version
    prepared = _json(
        f"{base}/api/beginner/workspaces/{app.workspace_id}/chapter-generation/prepare",
        method="POST",
        payload={
            "expected_session_version": version,
            "command_id": "scene-realization-chapter-1",
        },
    )
    host_request = load_host_agent_request(root / prepared["request_path"])
    host_response = build_host_agent_response(
        host_request,
        "Mara copied the ledger entry before the ferry left. The earlier notation did not identify its writer.",
        runtime="test-runtime",
        model="test-model",
    )
    response_path = root / prepared["response_path"]
    write_host_agent_response(response_path, host_response)
    assert chapter_generation_main(
        [
            "--project", str(root),
            "--chapter", "1",
            "--workspace-id", app.workspace_id,
            "--expected-session-version", str(version),
            "complete",
            "--command-id", "scene-realization-chapter-1",
            "--response-file", str(response_path),
        ]
    ) == 0
    _json(
        f"{base}/api/beginner/chapters/1/accept-latest-draft",
        method="POST",
        payload={"command_id": "scene-realization-accept-chapter-1"},
    )
    return _json(
        f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization"
    ), base


def _accepted_chapter_two(root: Path) -> None:
    plan_prepared = prepare_chapter_plan(root, 2, command_id="scene-realization-chapter-2-plan")
    plan_request = load_host_agent_request(plan_prepared.request_path)
    plan_candidate = complete_chapter_plan(
        root,
        2,
        command_id="scene-realization-chapter-2-plan",
        response_payload=build_host_agent_response(
            plan_request,
            _chapter_two_plan(),
            runtime="test-runtime",
            model="test-model",
        ).model_dump(),
    )
    accept_chapter_plan(
        root,
        2,
        candidate_id=plan_candidate.candidate_id,
        command_id="scene-realization-accept-chapter-2-plan",
    )

    generation = prepare_chapter_generation(root, 2, command_id="scene-realization-chapter-2-draft")
    generation_request = load_host_agent_request(generation.request_path)
    prose = (
        "Mara tests the copied ledger entry beside the fixed datum. The references do not align, "
        "so she records the mismatch without deciding what caused it. "
        "She returns to the harbor workroom and asks that the chart and note remain together "
        "while she traces how the entries were made."
    )
    complete_chapter_generation(
        root,
        2,
        command_id="scene-realization-chapter-2-draft",
        response_payload=build_host_agent_response(
            generation_request,
            prose,
            runtime="test-runtime",
            model="test-model",
        ).model_dump(),
    )
    accept_latest_chapter(root, 2, command_id="scene-realization-accept-chapter-2")


def _chapter_one_plan() -> dict:
    return {
        "scope": "chapter",
        "chapter_index": 1,
        "chapter_summary": "Inez records an instrument disagreement and chooses a bounded comparison.",
        "scenes": [
            {
                "scene_id": "scene-01-01",
                "pov_character": "Inez Vale",
                "summary": "Inez observes the courtyard ribbon and rooftop vane pointing in different directions.",
                "key_events": ["She records both observations by location."],
            },
            {
                "scene_id": "scene-01-02",
                "pov_character": "Inez Vale",
                "summary": "Inez chooses a same-time comparison from the public walkway.",
                "key_events": ["She leaves the cause open."],
            },
        ],
        "arc_pushes": [],
        "contract_compliance": [],
        "expected_elements_touched": [],
        "forbidden_tropes_avoided": [],
    }


def test_accepted_chapter_one_plan_enters_scene_realization_without_beginner_session(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    _workspace(root)
    outline_path = root / "chapters" / "01" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    outline_path.write_text(yaml.safe_dump(_chapter_one_plan(), sort_keys=False), encoding="utf-8")
    plan_bytes = outline_path.read_bytes()
    ArtifactStore(root).accept(
        outline_path,
        "chapter_outline",
        accepted_by="author",
        rationale="Accepted Chapter 1 plan for the disposable integration project.",
    )
    plan_status = ArtifactStore(root).status(outline_path, "chapter_outline")
    assert plan_status.lifecycle is Lifecycle.ACCEPTED
    assert plan_status.health == "valid"
    assert plan_status.freshness == "fresh"

    prose = (
        "Inez sees the courtyard ribbon pull east while the rooftop vane points west. "
        "She records each observation by location and leaves the cause open.\n\n"
        "* * *\n\n"
        "A second gust repeats the disagreement. Inez chooses a same-time comparison "
        "from the public walkway without entering the maintenance area."
    )
    draft_path = root / "chapters" / "01" / "draft_v1.md"
    draft_path.write_text(prose, encoding="utf-8", newline="\n")
    owner_acceptance = accept_beginner_chapter(root, 1)
    assert owner_acceptance.is_success
    assert not list((root / ".auteur" / "beginner" / "acceptance").glob("1-*.json"))
    accepted_hash = "sha256:" + hashlib.sha256((root / "chapters" / "01" / "final.md").read_bytes()).hexdigest()
    bible = json.loads((root / "bible.json").read_text(encoding="utf-8"))
    assert any(
        event.get("chapter_index") == 1
        and event.get("deltas", {}).get("manually_accepted") is True
        and event.get("accepted_content_sha256") == accepted_hash
        for event in bible["events"]
    )

    app = BeginnerWorkspaceApplication(root, "chapter-one-without-session")
    assert not app.session_store.session_path.exists()
    projected = prepare_accepted_chapter_plan_structure_projection(root, 1)
    assert projected.scene_id_map == {
        "scene-01-01": "scene_01_01",
        "scene-01-02": "scene_01_02",
    }
    assert outline_path.read_bytes() == plan_bytes
    for scene_path in projected.scene_paths:
        scene_status = ArtifactStore(root).status(scene_path, "scene_realization")
        assert scene_status.lifecycle is Lifecycle.DRAFT
        scene = yaml.safe_load(scene_path.read_text(encoding="utf-8"))
        assert scene["status"] == "draft"
        assert "accepted_plan_content_hash" in scene["notes"]

    handoff = project_scene_realization_handoff(app, chapter_index=1)
    assert [item["scene_id"] for item in handoff["scenes"]] == [
        "scene_01_01",
        "scene_01_02",
    ]
    source_excerpt = (
        "Inez sees the courtyard ribbon pull east while the rooftop vane points west. "
        "She records each observation by location and leaves the cause open."
    )
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="realize-direct-chapter-one-scene",
        source_excerpt=source_excerpt,
    )
    request = load_host_agent_request(root / prepared["request_path"])
    candidate = _ready_scene()
    candidate["pov_character_id"] = "inez_vale"
    candidate["participants"] = ["inez_vale"]
    response = build_host_agent_response(
        request,
        json.dumps(candidate, ensure_ascii=False),
        runtime="test-runtime",
        model="test-model",
    )
    completed = complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="realize-direct-chapter-one-scene",
        response_payload=response.model_dump(),
    )
    assert completed["candidate_status"] == "awaiting_author_acceptance"
    accepted = accept_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="realize-direct-chapter-one-scene",
    )
    assert accepted["accepted"] is True
    scene_status = ArtifactStore(root).status(
        root / "chapters" / "01" / "scenes" / "scene-01-01.yaml",
        "scene_realization",
    )
    assert scene_status.lifecycle is Lifecycle.ACCEPTED
    assert scene_status.health == "valid"
    assert scene_status.freshness == "fresh"
    assert any(Path(item.path).as_posix() == "chapters/01/outline.yaml" for item in scene_status.dependencies)
    assert any(Path(item.path).as_posix() == "chapters/01/final.md" for item in scene_status.dependencies)


def test_accepted_chapter_one_plan_projection_rejects_stale_or_missing_source(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    _workspace(root)
    with pytest.raises(FileNotFoundError, match="Chapter 1 plan is missing"):
        prepare_accepted_chapter_plan_structure_projection(root, 1)

    outline_path = root / "chapters" / "01" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    outline_path.write_text(yaml.safe_dump(_chapter_one_plan(), sort_keys=False), encoding="utf-8")
    ArtifactStore(root).accept(outline_path, "chapter_outline", accepted_by="author")
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    outline["chapter_summary"] += " changed after acceptance"
    outline_path.write_text(yaml.safe_dump(outline, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="current accepted Chapter plan"):
        prepare_accepted_chapter_plan_structure_projection(root, 1)


def test_served_scene_realization_handoff_supports_accepted_chapter_n(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        _accepted_chapter(root, server, app)
        _accepted_chapter_two(root)
        base = f"http://127.0.0.1:{server.port}"
        endpoint = (
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/2/scene-realization"
        )

        browser_errors: list[str] = []
        with sync_playwright() as playwright:
            options = {"headless": True, "args": ["--no-sandbox"]}
            if os.environ.get("CHROMIUM_PATH"):
                options["executable_path"] = os.environ["CHROMIUM_PATH"]
            browser = playwright.chromium.launch(**options)
            page = browser.new_page()
            page.on("pageerror", lambda error: browser_errors.append(str(error)))
            try:
                with page.expect_request("**/scene-realization/project") as projection_request:
                    page.goto(f"{base}/beginner.html?workspace={app.workspace_id}&chapter=2")
                assert projection_request.value.method == "POST"
                page.locator("#scene-realization-handoff").wait_for(state="visible")
                assert "scene_02_02" in page.locator("#scene-realization-scenes").inner_text()
                assert page.locator("#post-draft-plan-next").is_hidden()
                assert browser_errors == []
            finally:
                page.close()
                browser.close()

        state = _json(endpoint)
        assert state["chapter_index"] == 2
        assert state["chapter_accepted"] is True
        assert [item["scene_id"] for item in state["scenes"]] == [
            "scene_02_01",
            "scene_02_02",
        ]
        assert all(item["scene_status"] == "draft" for item in state["scenes"])

        source_excerpt = (
            "Mara tests the copied ledger entry beside the fixed datum. The references do not align, "
            "so she records the mismatch without deciding what caused it."
        )
        prepared = _json(
            f"{endpoint}/prepare",
            method="POST",
            payload={
                "command_id": "realize-chapter-two-first-scene",
                "scene_id": "scene_02_01",
                "source_excerpt": source_excerpt,
            },
        )
        host_request = load_host_agent_request(root / prepared["request_path"])
        assert source_excerpt in host_request.user
        assert "Chapter: 02; canonical Scene ID: scene_02_01." in host_request.user

        candidate = _ready_scene()
        candidate["id"] = "scene_02_01"
        candidate["chapter_id"] = "chapter_02"
        response = build_host_agent_response(
            host_request,
            json.dumps(candidate, ensure_ascii=False),
            runtime="test-runtime",
            model="test-model",
        )
        completed = _json(
            f"{endpoint}/complete",
            method="POST",
            payload={
                "command_id": "realize-chapter-two-first-scene",
                "scene_id": "scene_02_01",
                "response": response.model_dump(),
            },
        )
        assert completed["candidate_status"] == "awaiting_author_acceptance"

        accepted = _json(
            f"{endpoint}/accept",
            method="POST",
            payload={
                "command_id": "realize-chapter-two-first-scene",
                "scene_id": "scene_02_01",
            },
        )
        assert accepted["accepted"] is True
        scene_path = root / "chapters" / "02" / "scenes" / "scene-02-01.yaml"
        status = ArtifactStore(root).status(scene_path, "scene_realization")
        assert status.lifecycle is Lifecycle.ACCEPTED
        assert status.health == "valid"
        assert status.freshness == "fresh"
        assert any(Path(item.path).as_posix().endswith("chapters/02/outline.yaml") for item in status.dependencies)
        assert any(Path(item.path).as_posix().endswith("chapters/02/final.md") for item in status.dependencies)

    finally:
        server.stop()
        thread.join(timeout=5)


def test_scene_realization_handoff_rejects_stale_chapter_n_plan(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        _accepted_chapter(root, server, app)
        _accepted_chapter_two(root)
        prepare_accepted_chapter_plan_structure_projection(root, 2)
        outline_path = root / "chapters" / "02" / "outline.yaml"
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
        outline["chapter_summary"] += " The accepted prior context has since changed."
        outline_path.write_text(yaml.safe_dump(outline, sort_keys=False), encoding="utf-8")

        with pytest.raises(HTTPError) as error:
            _json(
                f"http://127.0.0.1:{server.port}/api/beginner/workspaces/{app.workspace_id}/chapters/2/scene-realization"
            )
        assert error.value.code == 422
        assert "stale" in error.value.read().decode("utf-8").lower()
    finally:
        server.stop()
        thread.join(timeout=5)


def test_served_scene_realization_handoff_requires_review_and_tracks_both_sources(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        initial, base = _accepted_chapter(root, server, app)
        scene = initial["scenes"][0]
        assert scene["scene_id"] == "scene_01_01"
        assert scene["scene_status"] == "incomplete"
        assert initial["chapter_accepted"] is True

        chapter_path = root / "chapters" / "01" / "final.md"
        chapter_hash = hashlib.sha256(chapter_path.read_bytes()).hexdigest()
        outline_path = root / "chapters" / "01" / "outline.yaml"
        outline_hash = ArtifactStore(root).content_hash(outline_path)
        scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
        initial_scene_bytes = scene_path.read_bytes()

        prepared = _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/prepare",
            method="POST",
            payload={
                "command_id": "realize-first-scene",
                "scene_id": "scene_01_01",
            },
        )
        host_request = load_host_agent_request(root / prepared["request_path"])
        assert host_request.role == "scene_realization"
        assert "accepted Chapter prose" in host_request.user
        assert chapter_hash in host_request.user
        assert outline_hash in host_request.user
        assert "Mara copied the ledger entry" in host_request.user

        response = build_host_agent_response(
            host_request,
            json.dumps(_ready_scene(), ensure_ascii=False),
            runtime="test-runtime",
            model="test-model",
        )
        completed = _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/complete",
            method="POST",
            payload={"command_id": "realize-first-scene", "scene_id": "scene_01_01", "response": response.model_dump()},
        )
        assert completed["candidate"]["status"] == SceneStatus.READY.value
        assert completed["candidate_status"] == "awaiting_author_acceptance"
        assert scene_path.read_bytes() == initial_scene_bytes
        assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT

        accepted = _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/accept",
            method="POST",
            payload={"command_id": "realize-first-scene", "scene_id": "scene_01_01"},
        )
        assert accepted["accepted"] is True
        status = ArtifactStore(root).status(scene_path, "scene_realization")
        assert status.lifecycle is Lifecycle.ACCEPTED
        assert status.health == "valid"
        assert status.freshness == "fresh"
        assert any(item.path.endswith("final.md") for item in status.dependencies), status.dependencies
        assert any(item.path.endswith("outline.yaml") for item in status.dependencies), status.dependencies

        expression = ExpressionStore(root).generate(scene_path, chapter_path.read_text(encoding="utf-8"))
        assert expression.source_scene.content_hash == ArtifactStore(root).content_hash(scene_path)

        with chapter_path.open("a", encoding="utf-8") as handle:
            handle.write("\nA changed accepted Chapter passage.")
        stale = ArtifactStore(root).status(scene_path, "scene_realization")
        assert stale.freshness == "stale"
        with pytest.raises(ValueError, match="fresh"):
            ExpressionStore(root).generate(scene_path, chapter_path.read_text(encoding="utf-8"))
    finally:
        server.stop()
        thread.join(timeout=5)


def test_scene_acceptance_refuses_impossible_prior_knowledge_without_mutating_scene(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    source_outline = {
        "title": "A bounded record",
        "total_chapters": 1,
        "chapters": [
            {
                "index": 1,
                "scope": "chapter",
                "chapter_index": 1,
                "chapter_summary": "Mara checks a record, then responds to a question.",
                "scenes": [
                    {
                        "scene_id": "record-check",
                        "pov_character": "Mara",
                        "location": "chart room",
                        "summary": "Mara checks the available record.",
                        "key_events": ["Compare dated marks."],
                        "character_state_changes": [],
                        "arc_advancements": [],
                        "estimated_tension": 3,
                        "emotional_tone": "careful",
                    },
                    {
                        "scene_id": "public-question",
                        "pov_character": "Mara",
                        "location": "festival board",
                        "summary": "Mara records a question without claiming its answer.",
                        "key_events": ["Keep the question distinct from the record."],
                        "character_state_changes": [],
                        "arc_advancements": [],
                        "estimated_tension": 3,
                        "emotional_tone": "careful",
                    },
                ],
                "arc_pushes": [],
                "contract_compliance": [],
                "expected_elements_touched": [],
                "forbidden_tropes_avoided": [],
                "estimated_chapter_tension": 3,
                "thematic_reinforcement": "Questions remain distinct from evidence.",
                "conflict_report": None,
            }
        ],
    }
    app = _workspace(root, cartographer_outline=source_outline)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        _, _ = _accepted_chapter(root, server, app)
        chapter_prose = (root / "chapters" / "01" / "final.md").read_text(encoding="utf-8")

        first_request = prepare_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_01",
            command_id="accept-first-scene-before-knowledge-check",
            source_excerpt=chapter_prose,
        )
        first_host_request = load_host_agent_request(root / first_request["request_path"])
        first_response = build_host_agent_response(
            first_host_request,
            json.dumps(_ready_scene(), ensure_ascii=False),
            runtime="test-runtime",
            model="test-model",
        )
        complete_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_01",
            command_id="accept-first-scene-before-knowledge-check",
            response_payload=first_response.model_dump(),
        )
        assert accept_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_01",
            command_id="accept-first-scene-before-knowledge-check",
        )["accepted"]

        second_request = prepare_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_02",
            command_id="reject-impossible-prior-scene-knowledge",
            source_excerpt=chapter_prose,
        )
        second_host_request = load_host_agent_request(root / second_request["request_path"])
        second_candidate = _ready_scene() | {
            "id": "scene_01_02",
            "narrative_position": 2,
            "temporal_relation": {"follows_scene": "scene_01_01"},
            "entry_state": {
                "knowledge": [
                    {
                        "what": "Mara already knows an unsupported fact.",
                        "how_known": "perceived",
                        "degree": "certain",
                        "source": "chapter_position",
                    }
                ],
                "emotional": {},
            },
            "exit_state": {
                "knowledge": [
                    {
                        "what": "Mara already knows an unsupported fact.",
                        "how_known": "perceived",
                        "degree": "certain",
                        "source": "chapter_position",
                    }
                ],
                "emotional": {},
            },
        }
        second_response = build_host_agent_response(
            second_host_request,
            json.dumps(second_candidate, ensure_ascii=False),
            runtime="test-runtime",
            model="test-model",
        )
        complete_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_02",
            command_id="reject-impossible-prior-scene-knowledge",
            response_payload=second_response.model_dump(),
        )

        scene_path = root / "chapters" / "01" / "scenes" / "scene_01_02.yaml"
        original_scene = scene_path.read_bytes()
        with pytest.raises(ValueError, match="Layer 3 knowledge validation"):
            accept_scene_realization_handoff(
                app,
                chapter_index=1,
                scene_id="scene_01_02",
                command_id="reject-impossible-prior-scene-knowledge",
            )

        assert scene_path.read_bytes() == original_scene
        assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
    finally:
        server.stop()
        thread.join(timeout=5)

def test_scene_realization_handoff_rejects_stale_plan_or_chapter_sources(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        _, base = _accepted_chapter(root, server, app)
        prepared = _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/prepare",
            method="POST",
            payload={"command_id": "stale-realization", "scene_id": "scene_01_01"},
        )
        host_request = load_host_agent_request(root / prepared["request_path"])
        response = build_host_agent_response(
            host_request,
            json.dumps(_ready_scene(), ensure_ascii=False),
            runtime="test-runtime",
            model="test-model",
        )
        _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/complete",
            method="POST",
            payload={"command_id": "stale-realization", "scene_id": "scene_01_01", "response": response.model_dump()},
        )

        (root / "chapters" / "01" / "draft_v2.md").write_text(
            "Mara copied the ledger entry before the ferry left. A later correction changes the account.",
            encoding="utf-8",
        )
        _json(
            f"{base}/api/beginner/chapters/1/accept-latest-draft",
            method="POST",
            payload={"command_id": "accept-changed-chapter"},
        )

        with pytest.raises(HTTPError) as error:
            _json(
                f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/accept",
                method="POST",
                payload={"command_id": "stale-realization", "scene_id": "scene_01_01"},
            )
        assert error.value.code == 422
        assert "stale" in error.value.read().decode("utf-8").lower()

        scene_path = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
        assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is not Lifecycle.ACCEPTED
    finally:
        server.stop()
        thread.join(timeout=5)


def test_scene_realization_handoff_does_not_accept_incomplete_candidate(tmp_path: Path) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        initial, base = _accepted_chapter(root, server, app)
        scene_id = initial["scenes"][0]["scene_id"]
        scene_path = root / "chapters" / "01" / "scenes" / f"{scene_id}.yaml"
        original = scene_path.read_bytes()
        prepared = _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/prepare",
            method="POST",
            payload={"command_id": "incomplete-realization", "scene_id": scene_id},
        )
        request = load_host_agent_request(root / prepared["request_path"])
        incomplete = _ready_scene()
        incomplete["status"] = "incomplete"
        response = build_host_agent_response(
            request,
            json.dumps(incomplete, ensure_ascii=False),
            runtime="test-runtime",
            model="test-model",
        )
        completed = _json(
            f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/complete",
            method="POST",
            payload={
                "command_id": "incomplete-realization",
                "scene_id": scene_id,
                "response": response.model_dump(),
            },
        )
        assert completed["candidate_status"] == "needs_author_revision"
        with pytest.raises(HTTPError) as error:
            _json(
                f"{base}/api/beginner/workspaces/{app.workspace_id}/chapters/1/scene-realization/accept",
                method="POST",
                payload={"command_id": "incomplete-realization", "scene_id": scene_id},
            )
        assert "must be ready" in error.value.read().decode("utf-8")
        assert scene_path.read_bytes() == original
        assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
    finally:
        server.stop()
        thread.join(timeout=5)


def test_browser_surfaces_scene_realization_after_chapter_acceptance() -> None:
    html = Path("src/auteur/beginner/browser/index.html").read_text(encoding="utf-8")
    app = Path("src/auteur/beginner/browser/app.js").read_text(encoding="utf-8")

    assert 'id="scene-realization-handoff"' in html
    assert 'id="scene-realization-prepare"' in html
    assert 'id="scene-realization-accept"' in html
    assert 'sceneRealizationUrl("prepare")' in app
    assert 'sceneRealizationUrl("accept")' in app
    assert "Accept these proposed facts for" in app
    assert "window.confirm" in app


def test_served_browser_requires_fresh_accepted_scenes_before_chapter_two(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    app = _workspace(root)
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    errors: list[str] = []
    try:
        _, base = _accepted_chapter(root, server, app)
        with sync_playwright() as playwright:
            options = {"headless": True, "args": ["--no-sandbox"]}
            if os.environ.get("CHROMIUM_PATH"):
                options["executable_path"] = os.environ["CHROMIUM_PATH"]
            browser = playwright.chromium.launch(**options)
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.goto(f"{base}/beginner.html?workspace={app.workspace_id}&chapter=1")
                page.locator("#scene-realization-handoff").wait_for(state="visible")
                assert page.locator("#post-draft-plan-next").is_hidden()
                assert "incomplete" in page.locator("#scene-realization-scenes").inner_text()

                page.locator("#scene-realization-prepare").click()
                page.locator("#scene-realization-agent-handoff").wait_for(state="visible")
                message = page.locator("#scene-realization-agent-message").input_value()
                request_relative = message.split("exact request at ", 1)[1].split(". Return", 1)[0]
                host_request = load_host_agent_request(root / request_relative)
                host_response = build_host_agent_response(
                    host_request,
                    json.dumps(_ready_scene(), ensure_ascii=False),
                    runtime="browser-test",
                    model="fixture",
                )
                page.locator("#scene-realization-response").fill(
                    json.dumps(host_response.model_dump(), ensure_ascii=False)
                )
                page.locator("#scene-realization-review-response").click()
                page.locator("#scene-realization-accept").wait_for(state="visible")
                assert page.locator("#post-draft-plan-next").is_hidden()

                page.on("dialog", lambda dialog: dialog.accept())
                page.locator("#scene-realization-accept").click()
                page.wait_for_function(
                    "document.querySelector('#post-draft-plan-next').hidden === false"
                )
                assert "accepted, ready, valid, fresh" in page.locator("#scene-realization-scenes").inner_text()
                page.locator("#post-draft-plan-next").click()
                page.get_by_text("Chapter 2 context", exact=True).wait_for(state="visible")
                assert "Ask your agent to plan Chapter 2" in page.locator("#post-draft-evidence").inner_text()
                assert errors == []
            finally:
                page.close()
                browser.close()
    finally:
        server.stop()
        thread.join(timeout=5)
