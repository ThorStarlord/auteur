from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from urllib.request import Request, urlopen

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.discovery_models import LiterarySourceClaim, LiterarySourceReading
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, CanvasStore
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.identity import HighLevelCentralEngine, StoryIdentity


@contextmanager
def running_server(tmp_path: Path):
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        yield server
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def _base(server: BeginnerWorkspaceServer) -> str:
    return f"http://127.0.0.1:{server.port}"


def _get_json(server: BeginnerWorkspaceServer, path: str) -> dict:
    with urlopen(_base(server) + path) as response:
        assert response.status == 200
        return json.loads(response.read().decode("utf-8"))


def _post_json(server: BeginnerWorkspaceServer, path: str, payload: dict) -> tuple[int, dict]:
    request = Request(
        _base(server) + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urlopen(request) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def test_home_to_new_story_to_story_architecture_round_trip(tmp_path: Path) -> None:
    premise = (
        "A young superhero begins noticing impossible inconsistencies around the "
        "people closest to him and starts investigating what they are hiding."
    )
    with running_server(tmp_path) as server:
        # Studio is the development default at /; keep checking the retained
        # Beginner home at its explicit route.
        with urlopen(_base(server) + "/beginner.html") as response:
            html = response.read().decode("utf-8")
            assert response.status == 200
            assert "<title>Auteur</title>" in html
            assert "What story do you want to tell?" in html
            assert 'id="new-story-form"' in html
            assert "Workspace ID" in html  # retained only in the advanced disclosure

        health = _get_json(server, "/api/beginner/health")
        assert {key: health[key] for key in ("app", "surface", "status")} == {
            "app": "auteur",
            "surface": "beginner",
            "status": "ok",
        }
        assert len(health["project"]) == 16
        assert _get_json(server, "/api/beginner/workspaces") == {"workspaces": []}

        status, created = _post_json(
            server,
            "/api/beginner/workspaces",
            {
                "command_id": "home-create-1",
                "premise": premise,
            },
        )

        assert status == 201
        workspace_id = created["workspace"]["workspace_id"]
        assert workspace_id.startswith("workspace-")
        assert created["primary_surface"] == "architecture"
        assert created["canonical_refs"] == []

        recent = _get_json(server, "/api/beginner/workspaces")["workspaces"]
        assert len(recent) == 1
        assert recent[0]["workspace_id"] == workspace_id
        assert recent[0]["project_id"] == workspace_id
        assert recent[0]["title"].startswith("A young superhero")
        assert recent[0]["accepted_milestones"] == []

        reopened = _get_json(server, f"/api/beginner/workspaces/{workspace_id}")
        assert reopened["workspace"]["workspace_id"] == workspace_id
        assert reopened["primary_surface"] == "architecture"


def test_recent_story_index_skips_damaged_workspace_without_blocking_home(tmp_path: Path) -> None:
    with running_server(tmp_path) as server:
        _, created = _post_json(
            server,
            "/api/beginner/workspaces",
            {"command_id": "healthy", "premise": "A courier finds a map that changes each night."},
        )
        healthy_id = created["workspace"]["workspace_id"]

        damaged = tmp_path / ".auteur" / "beginner" / "workspaces" / "damaged"
        damaged.mkdir(parents=True)
        (damaged / "session.json").write_text("{not-json", encoding="utf-8")

        recent = _get_json(server, "/api/beginner/workspaces")["workspaces"]
        assert [item["workspace_id"] for item in recent] == [healthy_id]


def test_source_discovery_host_agent_route_prepares_bound_request(tmp_path: Path) -> None:
    with running_server(tmp_path) as server:
        store = CanvasStore(tmp_path, "source-project")
        store.create()
        canvas = store.apply(
            "create-item",
            expected_revision=0,
            command_id="seed-source",
            payload={
                "item": CanvasItem(
                    id="vision", kind="note", title="Vision", content="A fair mystery about the folding screen."
                ).model_dump(mode="json"),
                "position": CanvasPosition(x=0, y=0).model_dump(mode="json"),
            },
        )
        status, created = _post_json(
            server,
            "/api/beginner/workspaces",
            {
                "command_id": "create-source-workspace",
                "workspace_id": "source-project",
                "project_id": "source-project",
                "premise": "A fair mystery about the folding screen.",
                "studio_source": {
                    "canvas_id": "source-project",
                    "expected_revision": canvas.revision,
                    "item_ids": ["vision"],
                    "scope": "book",
                },
            },
        )
        assert status == 201
        _, continued = _post_json(
            server,
            "/api/beginner/workspaces/source-project/commands/continue-architecture",
            {
                "workspace_id": "source-project",
                "expected_session_version": created["session_version"],
                "command_id": "continue-source-architecture",
                "payload": {},
            },
        )
        status, handoff = _post_json(
            server,
            "/api/beginner/workspaces/source-project/discovery/host-agent/prepare",
            {
                "expected_session_version": continued["session_version"],
                "command_id": "prepare-source-discovery",
            },
        )
        assert status == 202
        assert handoff["workspace_id"] == "source-project"
        assert handoff["request_id"].startswith(handoff["candidate_id"] + ":")
        assert (tmp_path / handoff["request_path"]).is_file()
        request = load_host_agent_request(tmp_path / handoff["request_path"])
        output = {
            "source_manifest_sha256": request.settings["source_manifest_sha256"],
            "literary_source_reading": LiterarySourceReading(
                source_manifest_sha256=request.settings["source_manifest_sha256"],
                explicit_meanings=(
                    LiterarySourceClaim(
                        statement="The selected source establishes a folding-screen mystery.",
                        evidence="A fair mystery about the folding screen.",
                        source_item_ids=("vision",),
                    ),
                ),
            ).model_dump(mode="json"),
            "identity_candidate": StoryIdentity(
                title="A Fair Screen Mystery",
                core_answer="A fair mystery follows the folding screen's physical evidence.",
                central_engine=HighLevelCentralEngine(
                    want="Understand the screen's changed arrangement.",
                    resistance="Its traces are incomplete.",
                    conflict="Inquiry must not outrun evidence.",
                    stakes="A fair account depends on what the evidence can establish.",
                    change="The investigator learns to distinguish observation from inference.",
                ),
            ).model_dump(mode="json"),
        }
        response = build_host_agent_response(request, json.dumps(output)).model_dump()
        status, completed = _post_json(
            server,
            "/api/beginner/workspaces/source-project/discovery/host-agent/complete",
            {
                "expected_session_version": handoff["expected_session_version"],
                "command_id": "complete-source-discovery",
                "response": response,
            },
        )
        assert status == 200
        assert completed["discovery"]["status"] == "needs_author_choice"
        assert completed["discovery"]["selected_direction_id"] is None
        assert completed["identity_candidate"] is None
