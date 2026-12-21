from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import yaml

from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.chapter_generation import prepare_accepted_chapter_plan_structure_projection
from auteur.beginner.drafting import accept_beginner_chapter
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.beginner.scene_realization_handoff import (
    accept_scene_realization_handoff,
    complete_scene_realization_handoff,
    prepare_scene_realization_handoff,
    project_scene_realization_handoff,
)
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.provenance import ArtifactStore, Lifecycle
from tests.test_beginner_chapter_generation_handoff import _workspace
from tests.test_beginner_scene_realization_handoff import _ready_scene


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


def test_direct_accepted_chapter_one_plan_enters_scene_realization_without_session(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    _workspace(root)
    outline_path = root / "chapters" / "01" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    outline_path.write_text(yaml.safe_dump(_chapter_one_plan(), sort_keys=False), encoding="utf-8")
    original_plan = outline_path.read_bytes()
    ArtifactStore(root).accept(
        outline_path,
        "chapter_outline",
        accepted_by="author",
        rationale="Accepted Chapter plan for a disposable integration project.",
    )

    prose = (
        "Inez sees the courtyard ribbon pull east while the rooftop vane points west. "
        "She records each observation by location and leaves the cause open.\n\n"
        "* * *\n\n"
        "A second gust repeats the disagreement. Inez chooses a same-time comparison "
        "from the public walkway without entering the maintenance area."
    )
    (root / "chapters" / "01" / "draft_v1.md").write_text(prose, encoding="utf-8", newline="\n")
    assert accept_beginner_chapter(root, 1).is_success

    accepted_hash = "sha256:" + hashlib.sha256(
        (root / "chapters" / "01" / "final.md").read_bytes()
    ).hexdigest()
    bible = json.loads((root / "bible.json").read_text(encoding="utf-8"))
    assert any(
        event.get("chapter_index") == 1
        and event.get("deltas", {}).get("manually_accepted") is True
        and event.get("accepted_content_sha256") == accepted_hash
        for event in bible["events"]
    )

    app = BeginnerWorkspaceApplication(root, "direct-chapter-one")
    assert not app.session_store.session_path.exists()
    projection = prepare_accepted_chapter_plan_structure_projection(root, 1)
    assert projection.scene_id_map == {
        "scene-01-01": "scene_01_01",
        "scene-01-02": "scene_01_02",
    }
    assert outline_path.read_bytes() == original_plan
    assert all(
        ArtifactStore(root).status(path, "scene_realization").lifecycle is Lifecycle.DRAFT
        for path in projection.scene_paths
    )

    handoff = project_scene_realization_handoff(app, chapter_index=1)
    assert [item["scene_id"] for item in handoff["scenes"]] == ["scene_01_01", "scene_01_02"]
    source_excerpt = (
        "Inez sees the courtyard ribbon pull east while the rooftop vane points west. "
        "She records each observation by location and leaves the cause open."
    )
    prepared = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="direct-chapter-one-scene",
        source_excerpt=source_excerpt,
    )
    request = load_host_agent_request(root / prepared["request_path"])
    candidate = _ready_scene() | {
        "pov_character_id": "inez_vale",
        "participants": ["inez_vale"],
    }
    response = build_host_agent_response(
        request,
        json.dumps(candidate, ensure_ascii=False),
        runtime="test-runtime",
        model="test-model",
    )
    complete_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="direct-chapter-one-scene",
        response_payload=response.model_dump(),
    )

    accepted = accept_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="direct-chapter-one-scene",
    )
    assert accepted["accepted"] is True
    scene_path = root / "chapters" / "01" / "scenes" / "scene-01-01.yaml"
    scene_status = ArtifactStore(root).status(scene_path, "scene_realization")
    assert scene_status.lifecycle is Lifecycle.ACCEPTED
    assert scene_status.health == "valid"
    assert scene_status.freshness == "fresh"
    assert any(Path(item.path).as_posix() == "chapters/01/outline.yaml" for item in scene_status.dependencies)
    assert any(Path(item.path).as_posix() == "chapters/01/final.md" for item in scene_status.dependencies)


def test_rejected_scene_knowledge_does_not_mutate_the_projected_scene(tmp_path: Path) -> None:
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
    session_version = app.projection().session_version
    prepared_chapter = app.prepare_host_agent_chapter_drafting(
        expected_session_version=session_version,
        command_id="accept-two-scene-chapter",
    )
    request = load_host_agent_request(prepared_chapter.request_path)
    prose = (
        "Mara compares the dated marks in the record and leaves their author unresolved.\n\n"
        "* * *\n\n"
        "At the festival board, Mara records the question without claiming what the record cannot prove."
    )
    response = build_host_agent_response(request, prose, runtime="test-runtime", model="test-model")
    app.complete_host_agent_chapter_generation(
        expected_session_version=session_version,
        command_id="accept-two-scene-chapter",
        response_payload=response.model_dump(),
    )
    accept_latest_chapter(
        root,
        1,
        command_id="accept-two-scene-chapter",
        owner=accept_beginner_chapter,
    )
    chapter_prose = (root / "chapters" / "01" / "final.md").read_text(encoding="utf-8")

    first_request = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="accept-first-scene",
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
        command_id="accept-first-scene",
        response_payload=first_response.model_dump(),
    )
    assert accept_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_01",
        command_id="accept-first-scene",
    )["accepted"]

    second_request = prepare_scene_realization_handoff(
        app,
        chapter_index=1,
        scene_id="scene_01_02",
        command_id="reject-impossible-knowledge",
        source_excerpt=chapter_prose,
    )
    second_host_request = load_host_agent_request(root / second_request["request_path"])
    impossible_scene = _ready_scene() | {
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
        json.dumps(impossible_scene, ensure_ascii=False),
        runtime="test-runtime",
        model="test-model",
    )
    scene_path = root / "chapters" / "01" / "scenes" / "scene_01_02.yaml"
    original_scene = scene_path.read_bytes()
    # The knowledge check now runs when the response is submitted, naming the fact.
    with pytest.raises(ValueError, match="Layer 3 knowledge validation") as refused:
        complete_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_02",
            command_id="reject-impossible-knowledge",
            response_payload=second_response.model_dump(),
        )
    assert "Mara already knows an unsupported fact." in str(refused.value)
    with pytest.raises(ValueError, match="not ready for author review"):
        accept_scene_realization_handoff(
            app,
            chapter_index=1,
            scene_id="scene_01_02",
            command_id="reject-impossible-knowledge",
        )

    assert scene_path.read_bytes() == original_scene
    assert ArtifactStore(root).status(scene_path, "scene_realization").lifecycle is Lifecycle.DRAFT
