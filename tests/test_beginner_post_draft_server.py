import json
import hashlib
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from auteur.beginner.server import (
    BeginnerRuntimeDependencies,
    BeginnerWorkspaceServer,
    default_runtime_dependencies,
)
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.host_agent import HostAgentRequest
from auteur.llm import LLMResponse
from auteur.llm.fake import FakeClient
from auteur.beginner.post_draft import chapter_review_upstream_fingerprint
from auteur.blueprint import StoryBlueprint
from auteur.project import Project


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


def _review_project(root: Path) -> tuple[Project, Path]:
    blueprint_path = Path(__file__).parent.parent / "examples" / "sample_blueprint.yaml"
    project = Project.init(root / "project", StoryBlueprint.from_yaml(blueprint_path))
    project.bible.save()
    project.write_outline(
        1,
        {
            "scope": "chapter",
            "chapter_index": 1,
            "chapter_summary": "Record what the clue does and does not establish.",
            "scenes": [{"scene_id": "scene-01-01", "pov_character": "Mara"}],
        },
    )
    draft = project.write_draft(1, 1, "Mara recorded the clue without claiming what it proved.")
    (project.chapter_dir(1) / "draft_v1.meta.json").write_text(
        json.dumps({
            "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "upstream_fingerprint": chapter_review_upstream_fingerprint(project.path, 1),
            "status": "working",
        }),
        encoding="utf-8",
    )
    return project, draft


def test_server_exposes_review_and_contextual_plan(tmp_path: Path) -> None:
    chapter_one = tmp_path / "chapters" / "01"
    chapter_one.mkdir(parents=True)
    (chapter_one / "draft_v1.md").write_text("candidate", encoding="utf-8")
    (chapter_one / "validation_v1.json").write_text(
        json.dumps({"findings": []}),
        encoding="utf-8",
    )

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        review = _json(f"{base}/api/beginner/chapters/1/review")
        assert review["source_draft"] == "draft_v1.md"
        assert review["draft_text"] == "candidate"
        assert review["production_status"] == "candidate_draft"
        assert review["automated_review_available"] is False

        plan = _json(f"{base}/api/beginner/chapters/2/plan")
        assert plan["plan"]["chapter_index"] == 2
        assert plan["plan"]["continuation"]["current_chapter_index"] == 2
    finally:
        server.stop()
        thread.join(timeout=5)


def test_server_runs_current_chapter_critics_only_after_explicit_hash_bound_request(tmp_path: Path) -> None:
    project, draft = _review_project(tmp_path)
    client = FakeClient([
        LLMResponse(text="findings: []", input_tokens=3, output_tokens=2)
        for _ in range(5)
    ])
    base_dependencies = default_runtime_dependencies()
    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=base_dependencies.architecture_analyzer,
        discovery_recommender=base_dependencies.discovery_recommender,
        drafting_client=client,
    )
    server = BeginnerWorkspaceServer(project.path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        review = _json(f"{base}/api/beginner/chapters/1/review")
        assert review["automated_review_available"] is True
        assert review["draft_sha256"] == hashlib.sha256(draft.read_bytes()).hexdigest()

        payload = {
            "draft_version": 1,
            "candidate_sha256": review["draft_sha256"],
        }
        result = _json(f"{base}/api/beginner/chapters/1/review", method="POST", payload=payload)

        assert result["reused"] is False
        assert result["validation_artifact"] == "chapters/01/validation_v1.json"
        assert len(client.calls) == 5
        assert not (project.chapter_dir(1) / "final.md").exists()
        current = _json(f"{base}/api/beginner/chapters/1/review")
        assert current["review_available"] is True
        assert current["automated_review_available"] is False

        replay = _json(f"{base}/api/beginner/chapters/1/review", method="POST", payload=payload)
        assert replay["reused"] is True
        assert len(client.calls) == 5
    finally:
        server.stop()
        thread.join(timeout=5)


def test_server_requires_configured_provider_before_running_chapter_critics(tmp_path: Path) -> None:
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/chapters/1/review",
            data=json.dumps({"draft_version": 1, "candidate_sha256": "0" * 64}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        with pytest.raises(HTTPError) as error:
            urlopen(request, timeout=5)
        assert error.value.code == 503
    finally:
        server.stop()
        thread.join(timeout=5)


def test_server_exposes_host_agent_chapter_critic_handoff_without_provider(tmp_path: Path) -> None:
    project, draft = _review_project(tmp_path)
    server = BeginnerWorkspaceServer(project.path, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}/api/beginner/chapters/1"
        handoff = _json(
            f"{base}/review-host-agent-prepare",
            method="POST",
            payload={
                "draft_version": 1,
                "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            },
        )
        assert handoff["status"] == "awaiting_host_agent"
        request = HostAgentRequest(**handoff["request"])
        response = build_host_agent_response(
            request,
            json.dumps({"responses": [
                {"critic": name, "text": "findings: []"}
                for name in ("contract", "arc", "tension", "slop", "theme")
            ]}),
        )
        result = _json(
            f"{base}/review-host-agent-response",
            method="POST",
            payload={"response": response.model_dump()},
        )
        assert result["validation_artifact"] == "chapters/01/validation_v1.json"
        assert result["passed"] is True
        assert not (project.chapter_dir(1) / "final.md").exists()
    finally:
        server.stop()
        thread.join(timeout=5)


def test_server_prepares_noncanonical_revision_handoff(tmp_path: Path) -> None:
    chapter = tmp_path / "chapters" / "01"
    chapter.mkdir(parents=True)
    (chapter / "draft_v1.md").write_text("candidate", encoding="utf-8")

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        result = _json(
            f"{base}/api/beginner/chapters/1/revision-handoff",
            method="POST",
            payload={
                "command_id": "server-revision",
                "decision": "repair continuity",
                "route": "retry",
            },
        )
        assert result["route"] == "retry"
        assert not (chapter / "final.md").exists()
    finally:
        server.stop()
        thread.join(timeout=5)

def test_server_defaults_quick_draft_to_host_agent_without_provider_credentials(
    tmp_path: Path,
) -> None:
    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        waiting = _json(
            f"{base}/api/beginner/quick-draft",
            method="POST",
            payload={
                "premise": "Detective Miller investigates conflicting memories of one murder.",
                "first_scene": "Miller questions Suspect Vance about the murder.",
            },
        )
        assert waiting["draft_text"] is None
        assert waiting["draft"]["status"] == "awaiting_host_agent"
        session_id = waiting["session_id"]
        request_path = (
            tmp_path
            / ".auteur"
            / "quick_draft"
            / session_id
            / "host_agent_request.json"
        )
        request = load_host_agent_request(request_path)
        response = build_host_agent_response(
            request,
            "Detective Miller watched Vance smile.",
            runtime="coding-agent-test",
            model="test-model",
        )
        ready = _json(
            f"{base}/api/beginner/quick-draft/{session_id}/host-agent-response",
            method="POST",
            payload=response.model_dump(),
        )
        assert ready["draft"]["status"] == "draft_ready"
        assert "Miller watched Vance smile" in ready["draft_text"]
    finally:
        server.stop()
        thread.join(timeout=5)


class _QuickDraftLLM:
    def complete(self, request):
        return LLMResponse(
            text=(
                "Detective Miller watched Vance smile.\n\n"
                "\"You remember me holding the knife,\" Miller said."
            ),
            input_tokens=20,
            output_tokens=25,
        )


def test_server_exposes_two_input_quick_draft_edit_and_discovery(tmp_path: Path) -> None:
    base_dependencies = default_runtime_dependencies()
    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=base_dependencies.architecture_analyzer,
        discovery_recommender=base_dependencies.discovery_recommender,
        drafting_client=_QuickDraftLLM(),
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        created = _json(
            f"{base}/api/beginner/quick-draft",
            method="POST",
            payload={
                "premise": "Detective Miller investigates conflicting memories of one murder.",
                "first_scene": "Miller questions Suspect Vance about the murder.",
                "reader_experience": "Unease with a late turn toward wonder.",
                "backend": "direct-provider",
            },
        )
        assert created["status"] == "inferred_provisional"
        assert "Miller watched Vance smile" in created["draft_text"]
        assert created["scaffold"]["inputs"]["reader_experience"] == (
            "Unease with a late turn toward wonder."
        )
        session_id = created["session_id"]

        reopened = _json(f"{base}/api/beginner/quick-draft/{session_id}")
        assert reopened["session_id"] == session_id
        assert reopened["draft_text"] == created["draft_text"]

        edited = _json(
            f"{base}/api/beginner/quick-draft/{session_id}/save",
            method="POST",
            payload={
                "draft_text": (
                    "At the abandoned seaside convent, Sister Beatrice tells "
                    "Detective Miller that Vance slept there."
                ),
            },
        )
        assert edited["draft"]["edit_count"] == 1

        discoveries = _json(
            f"{base}/api/beginner/quick-draft/{session_id}/discoveries"
        )
        values = {item["value"] for item in discoveries["discoveries"]}
        url = f"{base}/api/beginner/quick-draft/{session_id}/readings"
        assert _json(url)["readings"] == []
        staged = _json(url, method="POST", payload={"question": "What changes with the alibi?"})
        assert len(staged["request"]["request_sha256"]) == 64
        assert _json(f"{base}/api/beginner/quick-draft/{session_id}")["draft_text"] == edited["draft_text"]
        assert "Sister Beatrice" in values
        assert any("abandoned seaside convent" in value.lower() for value in values)
    finally:
        server.stop()
        thread.join(timeout=5)


def test_server_reconcile_new_elements_can_route_revision_without_acceptance(tmp_path: Path) -> None:
    chapter = tmp_path / "chapters" / "01"
    chapter.mkdir(parents=True)
    (chapter / "draft_v1.md").write_text("unexpected draft", encoding="utf-8")

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        result = _json(
            f"{base}/api/beginner/chapters/1/reconcile-new-elements",
            method="POST",
            payload={
                "command_id": "reconcile-revise",
                "decision": "revise_to_plan",
            },
        )
        assert result["accepted"] is False
        assert result["decision"] == "revise_to_plan"
        assert not (chapter / "final.md").exists()
    finally:
        server.stop()
        thread.join(timeout=5)

def test_server_shape_workspace_retains_only_selected_quick_draft_context(tmp_path: Path) -> None:
    base_dependencies = default_runtime_dependencies()
    dependencies = BeginnerRuntimeDependencies(
        architecture_analyzer=base_dependencies.architecture_analyzer,
        discovery_recommender=base_dependencies.discovery_recommender,
        drafting_client=_QuickDraftLLM(),
    )
    server = BeginnerWorkspaceServer(tmp_path, port=0, dependencies=dependencies)
    thread = server.start_in_thread()
    try:
        base = f"http://127.0.0.1:{server.port}"
        created = _json(
            f"{base}/api/beginner/quick-draft",
            method="POST",
            payload={
                "premise": "Detective Miller investigates conflicting memories of one murder.",
                "first_scene": "Miller questions Suspect Vance about the murder.",
                "backend": "direct-provider",
            },
        )
        session_id = created["session_id"]
        _json(
            f"{base}/api/beginner/quick-draft/{session_id}/save",
            method="POST",
            payload={
                "draft_text": (
                    "At the abandoned seaside convent, Sister Beatrice tells "
                    "Detective Miller that Vance slept there."
                ),
            },
        )
        discovery_payload = _json(
            f"{base}/api/beginner/quick-draft/{session_id}/discoveries"
        )
        sister = next(
            item
            for item in discovery_payload["discoveries"]
            if item["value"] == "Sister Beatrice"
        )

        workspace = _json(
            f"{base}/api/beginner/workspaces",
            method="POST",
            payload={
                "command_id": "create-from-quick",
                "workspace_id": "workspace-quick",
                "premise": (
                    "Detective Miller investigates conflicting memories of one murder.\n\n"
                    "First scene I want: Miller questions Suspect Vance about the murder.\n\n"
                    "Ideas I discovered while drafting and explicitly want to carry forward:\n"
                    "- Sister Beatrice"
                ),
                "quick_draft_session_id": session_id,
                "quick_draft_discoveries": [sister],
            },
        )

        assert workspace["workspace"]["workspace_id"] == "workspace-quick"
        handoff = (
            tmp_path
            / ".auteur"
            / "beginner"
            / "quick_draft_handoffs"
            / "workspace-quick.yaml"
        )
        assert handoff.is_file()
        text = handoff.read_text(encoding="utf-8")
        assert "canonical: false" in text
        assert "Sister Beatrice" in text
        assert "abandoned seaside convent" not in text
    finally:
        server.stop()
        thread.join(timeout=5)

