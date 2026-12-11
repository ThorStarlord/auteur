from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO_ROOT / "src"))

from auteur.beginner.server import BeginnerWorkspaceServer
import auteur

EVIDENCE = Path(__file__).parent
PROJECT = EVIDENCE.parent / "project"
WORKSPACE_ID = "workspace-c2-discovery-grounding-source-qualified"
INITIAL_PREMISE = (
    "I want a mystery about two former ferry partners and a wind chart that is no longer complete. "
    "I want curiosity and a hopeful turn, but I have not decided why the chart changed or what either "
    "person needs from it."
)
REFINEMENT = (
    "After seeing the options, I want the wind chart and old ferry partnership to matter together. "
    "Keep the story focused on how they decide what to trust and share, not on identifying a culprit. "
    "Let the ending be hopeful without settling why the chart is incomplete or what each partner privately needs."
)


def save_json(name: str, value: object) -> None:
    (EVIDENCE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def call(base: str, name: str, method: str, path: str, payload: dict | None = None) -> dict:
    request_bytes = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {} if payload is None else {"Content-Type": "application/json"}
    req = urllib.request.Request(base + path, data=request_bytes, headers=headers, method=method)
    save_json(name + "-request.json", {"method": method, "path": path, "payload": payload})
    with urllib.request.urlopen(req, timeout=20) as response:
        body = json.loads(response.read().decode("utf-8"))
        save_json(name + "-response.json", {"http_status": response.status, "body": body})
        return body


save_json("c2-genre-aligned-project.json", {
    "repository_root": str(REPO_ROOT),
    "project_root": str(PROJECT),
    "workspace_id": WORKSPACE_ID,
    "python": __import__("sys").version,
    "package_import": str(Path(auteur.__file__).resolve()),
})
if REPO_ROOT not in Path(auteur.__file__).resolve().parents:
    raise RuntimeError(f"import escaped the worktree source tree: {auteur.__file__}")
if PROJECT.exists() and any(PROJECT.iterdir()):
    raise RuntimeError(f"disposable evidence project already contains data: {PROJECT}")
PROJECT.mkdir(parents=True, exist_ok=True)
server = BeginnerWorkspaceServer(PROJECT, port=0)
server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    call(base, "c2-genre-aligned-health", "GET", "/api/beginner/health")
    created = call(
        base,
        "c2-genre-aligned-create",
        "POST",
        "/api/beginner/workspaces",
        {
            "command_id": "c2-genre-aligned-create",
            "workspace_id": WORKSPACE_ID,
            "project_id": "project-c2-discovery-grounding-source-qualified",
            "premise": INITIAL_PREMISE,
            "guidance_genre": "mystery",
        },
    )
    initial = call(
        base,
        "c2-genre-aligned-initial-discovery",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/continue-architecture",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": created["session_version"],
            "command_id": "c2-genre-aligned-initial-directions",
            "payload": {},
        },
    )
    initial_id = initial["discovery"]["recommendation_id"]
    refined = call(
        base,
        "c2-genre-aligned-refine",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/reanalyze-premise",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": initial["session_version"],
            "command_id": "c2-genre-aligned-author-refinement",
            "payload": {"premise": REFINEMENT},
        },
    )
    regenerated = call(
        base,
        "c2-genre-aligned-regenerated-discovery",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/continue-architecture",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": refined["session_version"],
            "command_id": "c2-genre-aligned-regenerated-directions",
            "payload": {},
        },
    )
    directions = regenerated["discovery"]["directions"]
    chart_direction = next(item for item in directions if item["title"] == "What the chart leaves blank")
    direction = next(item for item in directions if item["title"] == "A choice about what to share")
    selected = call(
        base,
        "c2-genre-aligned-selected-direction",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/select-direction",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": regenerated["session_version"],
            "command_id": "c2-genre-aligned-select-direction",
            "payload": {"direction_id": direction["direction_id"]},
        },
    )
    reviewed = call(
        base,
        "c2-genre-aligned-open-discovery-review",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/open-review",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": selected["session_version"],
            "command_id": "c2-genre-aligned-open-discovery-review",
            "payload": {"stage": "discover"},
        },
    )
    before_acceptance = call(
        base,
        "c2-genre-aligned-before-acceptance",
        "GET",
        f"/api/beginner/workspaces/{WORKSPACE_ID}",
    )
    if not before_acceptance["reviews"]["discover"]["opened"] or not before_acceptance["reviews"]["discover"]["ready_to_accept"]:
        raise RuntimeError("Story Direction acceptance requires an opened, ready Discovery review")
    accepted = call(
        base,
        "c2-genre-aligned-accepted-direction",
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/accept-direction",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": before_acceptance["session_version"],
            "command_id": "c2-genre-aligned-accept-direction",
            "payload": {},
        },
    )
    server.stop()
    server = BeginnerWorkspaceServer(PROJECT, port=0)
    server.start_in_thread()
    base = f"http://127.0.0.1:{server.port}"
    reopened = call(
        base,
        "c2-genre-aligned-fresh-reentry",
        "GET",
        f"/api/beginner/workspaces/{WORKSPACE_ID}",
    )
    session_path = PROJECT / ".auteur" / "beginner" / "workspaces" / WORKSPACE_ID / "session.json"
    session = json.loads(session_path.read_text(encoding="utf-8"))
    milestones = session.get("accepted_milestones", [])
    accepted_story_direction = [item for item in milestones if item.get("milestone_id") == "story_direction"]
    accepted_identity = [item for item in milestones if item.get("milestone_id") == "story_identity"]
    identity_candidate = reopened.get("identity_candidate")
    if identity_candidate is None:
        raise RuntimeError("fresh process did not recover the proposed Story Identity")
    engine_text = " ".join(str(value) for value in identity_candidate["central_engine"].values()).casefold()
    if "fear" in engine_text or "self-protection" in engine_text:
        raise RuntimeError("refined Identity invented an unsupported private struggle")
    if "cause" not in engine_text or "private need" not in engine_text:
        raise RuntimeError("refined Identity did not preserve author-open cause and private needs")
    if "curiosity" not in identity_candidate["target_experience"]["primary"].casefold():
        raise RuntimeError("refined Identity lost the author's curiosity-led experience")
    if regenerated["discovery"]["supersedes_recommendation_id"] != initial_id:
        raise RuntimeError("refined Discovery did not preserve supersession lineage")
    if selected["discovery"]["selected_direction_id"] != direction["direction_id"]:
        raise RuntimeError("selected direction was not persisted")
    if not accepted_story_direction or accepted_identity:
        raise RuntimeError("explicit direction acceptance crossed or missed its intended authority boundary")
    save_json("c2-genre-aligned-summary.json", {
        "initial_premise": INITIAL_PREMISE,
        "author_refinement": REFINEMENT,
        "initial_recommendation_id": initial_id,
        "initial_directions": initial["discovery"]["directions"],
        "refined_recommendation_id": regenerated["discovery"]["recommendation_id"],
        "supersedes_recommendation_id": regenerated["discovery"]["supersedes_recommendation_id"],
        "refined_directions": regenerated["discovery"]["directions"],
        "selected_direction": direction,
        "direction_acceptance": accepted.get("acceptance"),
        "accepted_story_direction_milestones": accepted_story_direction,
        "accepted_story_identity_milestones": accepted_identity,
        "fresh_reentry_primary_surface": reopened.get("primary_surface"),
        "fresh_reentry_identity_candidate": reopened.get("identity_candidate"),
        "fresh_reentry_canonical_refs": reopened.get("canonical_refs"),
    })
    print(json.dumps({
        "project_root": str(PROJECT),
        "initial_recommendation_id": initial_id,
        "initial_direction_titles": [x["title"] for x in initial["discovery"]["directions"]],
        "refined_recommendation_id": regenerated["discovery"]["recommendation_id"],
        "supersedes_recommendation_id": regenerated["discovery"]["supersedes_recommendation_id"],
        "refined_direction_titles": [x["title"] for x in regenerated["discovery"]["directions"]],
        "selected_direction": direction["title"],
        "accepted_story_direction_count": len(accepted_story_direction),
        "accepted_identity_count": len(accepted_identity),
        "fresh_reentry_primary_surface": reopened.get("primary_surface"),
        "fresh_reentry_canonical_refs": reopened.get("canonical_refs"),
    }, ensure_ascii=False, indent=2))
finally:
    server.stop()
