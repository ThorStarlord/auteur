from __future__ import annotations

import json
from pathlib import Path
from urllib.request import urlopen

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_realization import (
    literary_context,
    literary_source_fingerprints,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.quick_draft import (
    complete_quick_draft_host_agent_response,
    prepare_quick_draft_host_agent_request,
    project_quick_draft_session,
)


def test_copying_linked_quick_draft_is_not_a_stale_source_warning(tmp_path: Path) -> None:
    store = CanvasStore(tmp_path, "scene-source")
    store.create()
    store.apply(
        "create-item",
        expected_revision=0,
        command_id="create-scene",
        payload={
            "item": {
                "id": "scene-one",
                "kind": "scene",
                "title": "A working scene",
                "scene_premise": "A screen has changed its use.",
                "scene_intent": "Notice one physical clue.",
            },
            "position": {"x": 100, "y": 100},
        },
    )
    context = literary_context(store, "scene-one", store.load().revision)
    prepared = prepare_quick_draft_host_agent_request(
        "A screen has changed its use.",
        "Notice one physical clue.",
        literary_context=context,
        literary_source=literary_source_fingerprints(context),
        project_root=tmp_path,
    )
    request = load_host_agent_request(prepared.request_path)
    complete_quick_draft_host_agent_response(
        tmp_path,
        prepared.session_id,
        build_host_agent_response(
            request,
            "The hinge held a crescent of pale wood beneath the blue paint.",
            runtime="test-host",
            model="fixture",
        ),
    )
    projection = project_quick_draft_session(tmp_path, prepared.session_id)
    draft_text = projection["draft_text"]

    current = store.load()
    scene = next(item for item in current.items if item.id == "scene-one")
    store.apply(
        "update-item",
        expected_revision=current.revision,
        command_id="copy-linked-draft",
        payload={
            "item": scene.model_copy(
                update={
                    "content": draft_text,
                    "quick_draft_session_id": prepared.session_id,
                }
            ).model_dump(mode="json")
        },
    )

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    endpoint = f"http://127.0.0.1:{server.port}/api/beginner/quick-draft/{prepared.session_id}"
    try:
        with urlopen(endpoint, timeout=5) as response:
            assert json.load(response)["historical_sources"] == []

        # A changed draft file with stale scaffold metadata is not the exact
        # candidate that was copied into the Studio scene.
        draft_path = prepared.session_dir / "scene_draft.md"
        draft_path.write_text("A different candidate.\n", encoding="utf-8")
        with urlopen(endpoint, timeout=5) as response:
            assert json.load(response)["historical_sources"] == ["saved prose"]
        draft_path.write_text(draft_text, encoding="utf-8")
        with urlopen(endpoint, timeout=5) as response:
            assert json.load(response)["historical_sources"] == []

        current = store.load()
        scene = next(item for item in current.items if item.id == "scene-one")
        store.apply(
            "update-item",
            expected_revision=current.revision,
            command_id="edit-after-draft-copy",
            payload={
                "item": scene.model_copy(update={"content": draft_text + "\nA later edit."})
                .model_dump(mode="json")
            },
        )

        with urlopen(endpoint, timeout=5) as response:
            assert json.load(response)["historical_sources"] == ["saved prose"]
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()
