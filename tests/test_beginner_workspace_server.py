"""Task 6: local Beginner Workspace HTTP surface tests (TDD failing first)."""

from __future__ import annotations

import json
from contextlib import contextmanager
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.contracts import AcceptedMilestoneReference, RevisionRef, SessionEnvelope
from auteur.beginner.server import BeginnerRuntimeDependencies, BeginnerWorkspaceServer
from auteur.beginner.architecture_analysis import DeterministicArchitectureAnalyzer
from auteur.beginner.discovery import UnavailableDiscoveryRecommender
from auteur.llm import LLMResponse
from auteur.llm.fake import FakeClient
from tests.fixtures.beginner_hybrid_mystery import (
    CountingDiscoveryRecommender,
    HYBRID_ANALYSIS,
    HYBRID_DISCOVERY,
    StaticArchitectureAnalyzer,
)

SEALED_ELEVATOR_PREMISE = "A sealed elevator opens on an empty shaft."


@contextmanager
def running_server(tmp_path):
    # Degraded-path coverage: the default runtime now offers deterministic
    # curated Discovery, so pin the unavailable recommender here explicitly.
    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=DeterministicArchitectureAnalyzer(),
        discovery_recommender=UnavailableDiscoveryRecommender(),
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    try:
        yield server
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


@contextmanager
def running_default_server(tmp_path):
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        yield server
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


@contextmanager
def running_rich_server(tmp_path):
    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=StaticArchitectureAnalyzer(HYBRID_ANALYSIS),
        discovery_recommender=CountingDiscoveryRecommender(HYBRID_DISCOVERY),
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    try:
        yield server
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def base(server) -> str:
    return f"http://127.0.0.1:{server.port}"


def post_json(server, path: str, payload: dict):
    request = Request(
        f"{base(server)}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def get_json(server, path: str):
    with urlopen(f"{base(server)}{path}") as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def command_json(server, workspace_id: str, slug: str, projection: dict, payload: dict):
    body = {
        "workspace_id": workspace_id,
        "expected_session_version": projection["session_version"],
        "command_id": f"http-{slug}-{projection['session_version']}",
        "payload": payload,
    }
    _, result = post_json(server, f"/api/beginner/workspaces/{workspace_id}/commands/{slug}", body)
    return result


def create_payload(command_id="create-1", workspace_id="workspace-1"):
    return {
        "command_id": command_id,
        "workspace_id": workspace_id,
        "project_id": "project-1",
        "guidance_genre": "mystery",
        "premise": SEALED_ELEVATOR_PREMISE,
    }


def create_degraded_workspace(server, payload=None):
    status, projection = post_json(
        server,
        "/api/beginner/workspaces",
        payload or create_payload(),
    )
    workspace_id = projection["workspace"]["workspace_id"]
    projection = command_json(
        server,
        workspace_id,
        "continue-architecture",
        projection,
        {},
    )
    assert projection["discovery"]["status"] == "unavailable"
    return status, projection


def test_studio_project_creation_refuses_source_changed_after_inspection(tmp_path):
    from auteur.beginner.studio_store import CanvasItem, CanvasPosition, CanvasStore

    canvas_store = CanvasStore(tmp_path, "formalize-canvas")
    canvas = canvas_store.create()
    canvas = canvas_store.apply(
        "create-item",
        expected_revision=canvas.revision,
        command_id="add-vision",
        payload={
            "item": CanvasItem(
                id="story-vision", kind="note", title="Story Vision", content="A finite story."
            ).model_dump(mode="json"),
            "position": CanvasPosition(x=0, y=0).model_dump(mode="json"),
        },
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        canvas_store.apply(
            "update-item",
            expected_revision=canvas.revision,
            command_id="change-vision",
            payload={
                "item": CanvasItem(
                    id="story-vision", kind="note", title="Story Vision", content="A materially changed story."
                ).model_dump(mode="json"),
            },
        )
        with pytest.raises(HTTPError) as error:
            post_json(server, "/api/beginner/workspaces", {
                "command_id": "formalize-stale",
                "workspace_id": "formalize-canvas",
                "project_id": "formalize-canvas",
                "premise": "A finite story.",
                "studio_source": {
                    "canvas_id": "formalize-canvas",
                    "expected_revision": canvas.revision,
                    "item_ids": ["story-vision"],
                    "scope": "book",
                },
            })
        assert error.value.code == 409
        assert "changed after inspection" in error.value.read().decode("utf-8")
        _, workspaces = get_json(server, "/api/beginner/workspaces")
        assert workspaces["workspaces"] == []
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def test_create_and_read_beginner_workspace(tmp_path):
    with running_server(tmp_path) as server:
        status, body = create_degraded_workspace(server)
        assert status == 201
        assert body["decision_card"]["stage"] == "discover"
        workspace_id = body["workspace"]["workspace_id"]
        assert workspace_id == "workspace-1"

        read_status, read_body = get_json(server, f"/api/beginner/workspaces/{workspace_id}")
        assert read_status == 200
        assert read_body["workspace"]["session_version"] == body["workspace"]["session_version"]
        assert read_body["decision_card"]["card_id"] == body["decision_card"]["card_id"]


def test_default_server_offers_deterministic_curated_discovery(tmp_path):
    premise = (
        "Before the winter ferry launches, Lysa must discover how the harbor wind "
        "chart was altered and who changed it."
    )
    with running_default_server(tmp_path) as server:
        status, projection = post_json(
            server,
            "/api/beginner/workspaces",
            {**create_payload(), "premise": premise},
        )
        assert status == 201
        workspace_id = projection["workspace"]["workspace_id"]
        projection = command_json(server, workspace_id, "continue-architecture", projection, {})
        assert projection["discovery"]["status"] == "needs_author_choice"
        directions = projection["discovery"]["directions"]
        assert len(directions) >= 2
        assert all(premise in item["summary"] for item in directions)
        assert len({item["summary"] for item in directions}) == len(directions)
        assert projection["canonical_refs"] == []

        selected = command_json(
            server,
            workspace_id,
            "select-direction",
            projection,
            {"direction_id": directions[0]["direction_id"]},
        )
        assert selected["canonical_refs"] == []
        accepted = command_json(server, workspace_id, "accept-direction", selected, {})
        assert [item["milestone_id"] for item in accepted["canonical_refs"]] == ["story_direction"]
        assert accepted["identity_candidate"]["core_answer"] == premise
        assert not (tmp_path / "story_identity.yaml").exists()


def test_default_curated_discovery_with_no_dimensions_can_promote_identity(tmp_path):
    premise = (
        "Before the winter ferry launches, Lysa must discover how the harbor wind chart was altered "
        "and who changed it. I want the truth to matter, but I am not sure whether the story is about "
        "a culprit, a dangerous choice, or a mistaken record."
    )
    with running_default_server(tmp_path) as server:
        _, projection = post_json(
            server,
            "/api/beginner/workspaces",
            {
                **create_payload("create-empty-composition", "workspace-empty-composition"),
                "premise": premise,
            },
        )
        workspace_id = projection["workspace"]["workspace_id"]
        projection = command_json(server, workspace_id, "continue-architecture", projection, {})
        direction = projection["discovery"]["directions"][1]
        projection = command_json(
            server,
            workspace_id,
            "select-direction",
            projection,
            {"direction_id": direction["direction_id"]},
        )
        projection = command_json(server, workspace_id, "accept-direction", projection, {})

        assert not (tmp_path / "story_identity.yaml").exists()
        assert projection["mapping_preview"] is not None
        assert projection["mapping_preview"]["ready_to_accept"] is True
        assert projection["mapping_preview"]["candidate_identity"]["title"] == direction["title"]
        assert projection["mapping_preview"]["candidate_identity"]["story_type"]["genre"] == "mystery"

        projection = command_json(server, workspace_id, "accept-identity", projection, {})

        assert {ref["milestone_id"] for ref in projection["canonical_refs"]} == {
            "story_direction",
            "story_identity",
        }
        assert (tmp_path / "story_identity.yaml").exists()


def test_default_server_carries_accepted_structure_into_chapter_scene_plan(tmp_path):
    premise = (
        "Before the winter ferry launches, Lysa must discover how the harbor wind chart was altered "
        "and who changed it. I want the truth to matter, but I am not sure whether the story is about "
        "a culprit, a dangerous choice, or a mistaken record."
    )
    structure_choices = {
        "structure.investigation-disruption": "Forward progress with setbacks",
        "structure.clue-distribution": "Even clue distribution",
        "structure.final-revelation": "Solution is one of several reasonable readings",
    }
    with running_default_server(tmp_path) as server:
        _, projection = post_json(
            server,
            "/api/beginner/workspaces",
            {
                **create_payload("create-structure-continuation", "workspace-structure-continuation"),
                "premise": premise,
            },
        )
        workspace_id = projection["workspace"]["workspace_id"]
        projection = command_json(server, workspace_id, "continue-architecture", projection, {})
        direction = projection["discovery"]["directions"][1]
        projection = command_json(
            server,
            workspace_id,
            "select-direction",
            projection,
            {"direction_id": direction["direction_id"]},
        )
        projection = command_json(server, workspace_id, "accept-direction", projection, {})
        projection = command_json(server, workspace_id, "accept-identity", projection, {})
        assert projection["identity_candidate"]["story_type"]["genre"] == "mystery"

        while not projection["navigator"][2]["review_available"]:
            card = projection["decision_card"]
            option = structure_choices[card["card_id"]]
            projection = command_json(
                server,
                workspace_id,
                "select",
                projection,
                {"card_id": card["card_id"], "option": option},
            )
            projection = command_json(
                server,
                workspace_id,
                "continue",
                projection,
                {"card_id": card["card_id"]},
            )

        projection = command_json(
            server,
            workspace_id,
            "open-review",
            projection,
            {"stage": "story_structure"},
        )
        projection = command_json(server, workspace_id, "accept-structure", projection, {})
        assert "whole_story_structure" in {
            reference["milestone_id"] for reference in projection["canonical_refs"]
        }

        projection = command_json(server, workspace_id, "propose-outline", projection, {})
        constraints = projection["continuation"]["outline_proposal"]["structure_constraints"]
        assert all(value in " ".join(constraints) for value in structure_choices.values())

        projection = command_json(server, workspace_id, "accept-outline", projection, {})
        projection = command_json(server, workspace_id, "propose-chapter-plan", projection, {})
        projection = command_json(server, workspace_id, "accept-chapter-plan", projection, {})
        projection = command_json(server, workspace_id, "propose-scene-plans", projection, {})
        scene_constraints = projection["continuation"]["scene_plans"][0]["continuity_constraints"]
        assert all(value in " ".join(scene_constraints) for value in structure_choices.values())
        projection = command_json(server, workspace_id, "accept-scene-plans", projection, {})

        from auteur.beginner.continuation import ContinuationState
        from auteur.beginner.drafting import outline_from_accepted_continuation

        draft_outline = outline_from_accepted_continuation(
            ContinuationState.model_validate(projection["continuation"])
        )
        draft_constraints = draft_outline["scenes"][0]["continuity_constraints"]
        assert all(value in " ".join(draft_constraints) for value in structure_choices.values())


def test_http_projection_exposes_composed_decision_and_inspector_views(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        card = created["decision_card"]
        status, body = post_json(
            server,
            f"/api/beginner/workspaces/{workspace_id}/commands/select",
            {
                "workspace_id": workspace_id,
                "expected_session_version": created["session_version"],
                "command_id": "select-composed-http-1",
                "payload": {"card_id": card["card_id"], "option": card["options"][0]},
            },
        )

        assert status == 200
        assert body["decision_workspace"]["current_focus"]["question"] == card["question"]
        assert body["decision_workspace"]["options"][0]["selected"] is True
        assert body["guidance_inspector"]["authority_status"] == "DERIVED / NOT CANON"
        assert body["guidance_inspector"]["context_guidance"]["reader_experience"]
        assert body["guidance_inspector"]["option_comparisons"]
        assert body["guidance_inspector"]["narrative_consequences"]
        assert body["guidance_inspector"]["narrative_consequences"][0]["semantic_area"] in {
            "Identity", "Structure", "Realization", "Expression"
        }


def test_http_boundary_creates_and_confirms_hybrid_dimensions(tmp_path):
    premise = "A respected superhero investigates a betrayal in his marriage as small inconsistencies suggest a hidden conspiracy."
    with running_rich_server(tmp_path) as server:
        _, projection = post_json(
            server,
            "/api/beginner/workspaces",
            {**create_payload("create-hybrid-http", "hybrid-http"), "premise": premise},
        )
        workspace_id = "hybrid-http"
        dimensions = projection["working_composition"]["dimensions"]
        assert {item["category"] for item in dimensions} == {
            "PRIMARY_ENGINE", "GENRE_SUBGENRE", "SETTING_WORLD", "RELATIONSHIP_THEMATIC"
        }
        for dimension in dimensions:
            projection = command_json(
                server,
                workspace_id,
                "confirm-dimension",
                projection,
                {"dimension_id": dimension["dimension_id"], "rationale": "Confirmed for this story."},
            )
        assert projection["mapping_preview"] is not None
        assert projection["mapping_preview"]["mapping_records"]


def test_http_projection_reads_and_selection_do_not_promote_canon(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        _, reread = get_json(server, f"/api/beginner/workspaces/{workspace_id}")
        assert reread["session_version"] == created["session_version"]
        assert reread["canonical_refs"] == []
        assert "working_composition" in reread
        assert "mapping_preview" in reread
        assert reread["guidance_inspector"]["authority_status"] == "DERIVED / NOT CANON"

        card = reread["decision_card"]
        selected = command_json(
            server, workspace_id, "select", reread,
            {"card_id": card["card_id"], "option": card["options"][0]},
        )
        assert selected["canonical_refs"] == []
        assert selected["decision_card"]["selected_option"] == card["options"][0]


def test_root_serves_beginner_browser_entrypoint(tmp_path):
    with running_server(tmp_path) as server:
        with urlopen(f"{base(server)}/") as response:
            assert response.status == 200
            assert "Living Story Studio" in response.read().decode("utf-8")

        with urlopen(f"{base(server)}/beginner.html") as response:
            body = response.read().decode("utf-8")
            assert response.status == 200
            assert response.headers["Content-Type"].startswith("text/html")
            assert "<title>Auteur</title>" in body

        with urlopen(f"{base(server)}/app.js") as response:
            assert response.status == 200
            assert response.headers["Content-Type"].startswith("text/javascript")


def test_stale_command_returns_conflict(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        version = created["workspace"]["session_version"]
        card_id = created["decision_card"]["card_id"]
        option = created["decision_card"]["options"][0]

        with _assert_http_error(409):
            post_json(
                server,
                f"/api/beginner/workspaces/{workspace_id}/commands/select",
                {
                    "workspace_id": workspace_id,
                    "expected_session_version": version - 1,
                    "command_id": "stale-1",
                    "payload": {"card_id": card_id, "option": option},
                },
            )


def test_http_surface_completes_beginner_milestones_in_order(tmp_path):
    with running_server(tmp_path) as server:
        _, projection = create_degraded_workspace(server)
        workspace_id = projection["workspace"]["workspace_id"]
        for stage, accept_slug in (("discover", "accept-direction"), ("story_identity", "accept-identity"), ("story_structure", "accept-structure")):
            if stage == "story_identity":
                for dimension in projection["working_composition"]["dimensions"]:
                    if dimension["status"] != "CONFIRMED":
                        projection = command_json(
                            server,
                            workspace_id,
                            "confirm-dimension",
                            projection,
                            {"dimension_id": dimension["dimension_id"], "rationale": "Confirmed for the HTTP journey."},
                        )
            while True:
                card = projection["decision_card"]
                if card is None or card["stage"] != stage:
                    break
                stage_entry = next(item for item in projection["navigator"] if item["stage"] == stage)
                if stage_entry["review_available"]:
                    break
                projection = command_json(server, workspace_id, "select", projection, {"card_id": card["card_id"], "option": card["options"][0]})
                projection = command_json(server, workspace_id, "continue", projection, {"card_id": card["card_id"]})
            projection = command_json(server, workspace_id, "open-review", projection, {"stage": stage})
            for summary in projection["reviews"][stage]["card_summaries"]:
                assert summary["label"]
                assert summary["label"] != summary["card_id"]
            assert f"{accept_slug}" in projection["available_actions"]
            projection = command_json(server, workspace_id, accept_slug, projection, {})
        assert {ref["milestone_id"] for ref in projection["canonical_refs"]} == {
            "story_direction", "story_identity", "whole_story_structure"
        }



def test_http_draft_chapter_one_executes_candidate_generation_without_accepting(tmp_path):
    client = FakeClient([
        LLMResponse(text="Chapter 1 candidate prose.", input_tokens=8, output_tokens=6),
        *[LLMResponse(text="findings: []", input_tokens=2, output_tokens=2) for _ in range(5)],
    ])
    workspace_id = "draft-http"
    app = BeginnerWorkspaceApplication(tmp_path, workspace_id, drafting_client=client)
    session = SessionEnvelope.new("project", "mystery", "A locked room")
    session = session.model_copy(
        update={
            "accepted_milestones": [
                AcceptedMilestoneReference(
                    milestone_id="whole_story_structure",
                    revision=RevisionRef(artifact_id="blueprint", revision=1),
                )
            ]
        }
    )
    app.session_store.create(session)
    app._default_identity().to_yaml(tmp_path / "story_identity.yaml")

    projection = app.projection()
    for method, command_id in (
        (app.propose_outline, "http-draft-outline"),
        (app.accept_outline, "http-draft-accept-outline"),
        (app.propose_chapter_plan, "http-draft-chapter"),
        (app.accept_chapter_plan, "http-draft-accept-chapter"),
        (app.propose_scene_plans, "http-draft-scenes"),
        (app.accept_scene_plans, "http-draft-accept-scenes"),
        (app.prepare_draft_handoff, "http-draft-handoff"),
    ):
        projection = method(
            expected_session_version=projection.session_version,
            command_id=command_id,
        )

    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=DeterministicArchitectureAnalyzer(),
        discovery_recommender=UnavailableDiscoveryRecommender(),
        drafting_client=client,
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    try:
        result = command_json(server, workspace_id, "draft-chapter-1", {
            "session_version": projection.session_version,
        }, {})
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()

    assert result["continuation"]["draft_status"] == "drafted"
    assert (tmp_path / "chapters" / "01" / "draft_v1.md").is_file()
    assert (tmp_path / "chapters" / "01" / "validation_v1.json").is_file()
    assert not (tmp_path / "chapters" / "01" / "final.md").exists()



def test_select_command_round_trip_autosaves_without_advancing(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        version = created["workspace"]["session_version"]
        card_id = created["decision_card"]["card_id"]
        option = created["decision_card"]["options"][0]

        status, body = post_json(
            server,
            f"/api/beginner/workspaces/{workspace_id}/commands/select",
            {
                "workspace_id": workspace_id,
                "expected_session_version": version,
                "command_id": "select-1",
                "payload": {"card_id": card_id, "option": option},
            },
        )
        assert status == 200
        assert body["workspace"]["session_version"] == version + 1
        assert body["decision_card"]["card_id"] == card_id
        assert body["decision_card"]["selected_option"] == option


def test_http_revision_select_is_exploratory_and_focuses_target_stage(tmp_path):
    with running_server(tmp_path) as server:
        _, projection = create_degraded_workspace(server)
        workspace_id = projection["workspace"]["workspace_id"]
        # Complete Discover through the real HTTP boundary.
        while projection["navigator"][0]["review_available"] is False:
            card = projection["decision_card"]
            projection = command_json(
                server, workspace_id, "select", projection,
                {"card_id": card["card_id"], "option": card["options"][0]},
            )
            projection = command_json(
                server, workspace_id, "continue", projection, {"card_id": card["card_id"]},
            )
        projection = command_json(server, workspace_id, "open-review", projection, {"stage": "discover"})
        projection = command_json(server, workspace_id, "accept-direction", projection, {})
        canonical = projection["canonical_refs"]
        discover_card = projection["decision_card"]
        projection = command_json(
            server, workspace_id, "open-revision", projection,
            {"revision_id": "http-revision-focus", "stage": "discover"},
        )
        assert projection["revision"]["target_stage"] == "discover"
        assert projection["decision_card"]["stage"] == "discover"
        alternate = next(option for option in discover_card["options"] if option != discover_card["selected_option"])
        projection = command_json(
            server, workspace_id, "select", projection,
            {"card_id": discover_card["card_id"], "option": alternate},
        )
        assert projection["decision_card"]["is_exploratory"] is True
        assert projection["canonical_refs"] == canonical


def test_malformed_envelope_returns_400(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        with _assert_http_error(400):
            post_json(
                server,
                f"/api/beginner/workspaces/{workspace_id}/commands/select",
                {
                    "workspace_id": workspace_id,
                    # missing expected_session_version and command_id
                    "payload": {"card_id": "discover.story-experience"},
                },
            )


def test_domain_rejection_returns_422(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        version = created["workspace"]["session_version"]
        # Review cannot open before every card is answered.
        with _assert_http_error(422) as payload:
            post_json(
                server,
                f"/api/beginner/workspaces/{workspace_id}/commands/open-review",
                {
                    "workspace_id": workspace_id,
                    "expected_session_version": version,
                    "command_id": "review-early",
                    "payload": {"stage": "discover"},
                },
            )
        assert "error" in payload


def test_idempotency_conflict_returns_409(tmp_path):
    with running_server(tmp_path) as server:
        _, created = create_degraded_workspace(server)
        workspace_id = created["workspace"]["workspace_id"]
        version = created["workspace"]["session_version"]
        card_id = created["decision_card"]["card_id"]
        option = created["decision_card"]["options"][0]

        status, _ = post_json(
            server,
            f"/api/beginner/workspaces/{workspace_id}/commands/select",
            {
                "workspace_id": workspace_id,
                "expected_session_version": version,
                "command_id": "dup-1",
                "payload": {"card_id": card_id, "option": option},
            },
        )
        assert status == 200
        # Reusing the same command_id for a different command kind is a receipt mismatch.
        with _assert_http_error(409):
            post_json(
                server,
                f"/api/beginner/workspaces/{workspace_id}/commands/continue",
                {
                    "workspace_id": workspace_id,
                    "expected_session_version": version + 1,
                    "command_id": "dup-1",
                    "payload": {"card_id": card_id},
                },
            )


@contextmanager
def _assert_http_error(expected_status: int):
    payload: dict = {}
    try:
        yield payload
    except HTTPError as exc:
        assert exc.code == expected_status, f"expected {expected_status}, got {exc.code}"
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:
            body = {}
        if isinstance(body, dict):
            payload.update(body)
        return
    raise AssertionError(f"expected HTTP {expected_status}, request succeeded")
