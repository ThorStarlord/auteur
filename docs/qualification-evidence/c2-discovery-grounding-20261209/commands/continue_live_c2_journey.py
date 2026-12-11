from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

from auteur.beginner.server import BeginnerWorkspaceServer
import auteur

EVIDENCE = Path(__file__).parent
PROJECT = EVIDENCE.parent / "project"
WORKSPACE_ID = "workspace-c2-discovery-grounding"


def save_json(name: str, value: object) -> None:
    (EVIDENCE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def call(base: str, name: str, method: str, path: str, payload: dict | None = None) -> dict:
    request_bytes = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {} if payload is None else {"Content-Type": "application/json"}
    req = urllib.request.Request(base + path, data=request_bytes, headers=headers, method=method)
    save_json(name + "-request.json", {"method": method, "path": path, "payload": payload})
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            body = json.loads(response.read().decode("utf-8"))
            save_json(name + "-response.json", {"http_status": response.status, "body": body})
            return body
    except urllib.error.HTTPError as error:
        body = json.loads(error.read().decode("utf-8"))
        save_json(name + "-response.json", {"http_status": error.code, "body": body})
        raise


save_json("c2-grounding-fresh-process.json", {
    "project": str(PROJECT),
    "python": __import__("sys").version,
    "package_import": str(Path(auteur.__file__).resolve()),
})
server = BeginnerWorkspaceServer(PROJECT, port=0)
server.start_in_thread()
base = f"http://127.0.0.1:{server.port}"
try:
    current = call(
        base, "c2-grounding-fresh-reentry", "GET",
        f"/api/beginner/workspaces/{WORKSPACE_ID}",
    )
    discovery = current["discovery"]
    directions = discovery["directions"]
    chart_direction = next(item for item in directions if item["title"] == "What the chart leaves blank")
    direction = next(item for item in directions if item["title"] == "A choice about what to share")
    orientation = current["story_orientation"]["summary"]
    if "incomplete chart" not in orientation.casefold() or "relationship trust and sharing" not in orientation.casefold():
        raise RuntimeError(f"fresh Architecture did not retain the two supported components: {orientation}")
    if discovery["status"] != "needs_author_choice" or discovery["recommended_direction_id"] is not None:
        raise RuntimeError("Discovery must remain unselected until the simulated author chooses")
    if discovery["selected_direction_id"] != direction["direction_id"]:
        current = call(
            base, "c2-grounding-selected-direction", "POST",
            f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/select-direction",
            {
                "workspace_id": WORKSPACE_ID,
                "expected_session_version": current["session_version"],
                "command_id": "c2-grounding-select-trust-sharing",
                "payload": {"direction_id": direction["direction_id"]},
            },
        )
    reviewed = call(
        base, "c2-grounding-open-discovery-review", "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/open-review",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": current["session_version"],
            "command_id": f"c2-grounding-open-discovery-review-{current['session_version']}",
            "payload": {"stage": "discover"},
        },
    )
    current = call(
        base, "c2-grounding-before-acceptance", "GET",
        f"/api/beginner/workspaces/{WORKSPACE_ID}",
    )
    accepted = call(
        base, "c2-grounding-accepted-direction", "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/accept-direction",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": current["session_version"],
            "command_id": f"c2-grounding-accept-story-direction-{current['session_version']}",
            "payload": {},
        },
    )
    reopened = call(
        base, "c2-grounding-reopened-after-acceptance", "GET",
        f"/api/beginner/workspaces/{WORKSPACE_ID}",
    )
    identity_candidate = reopened.get("identity_candidate")
    if identity_candidate is None:
        raise RuntimeError("accepted Story Direction should expose its proposed Identity candidate")
    engine_text = " ".join(str(value) for value in identity_candidate["central_engine"].values()).casefold()
    if "fear" in engine_text or "self-protection" in engine_text:
        raise RuntimeError("refined Identity invented an unsupported private struggle")
    if "cause" not in engine_text or "private need" not in engine_text:
        raise RuntimeError("refined Identity did not preserve author-open cause and private needs")
    if "curiosity" not in identity_candidate["target_experience"]["primary"].casefold():
        raise RuntimeError("refined Identity lost the author's curiosity-led experience")
    session_path = PROJECT / ".auteur" / "beginner" / "workspaces" / WORKSPACE_ID / "session.json"
    session = json.loads(session_path.read_text(encoding="utf-8"))
    milestones = session.get("accepted_milestones", [])
    accepted_direction = [item for item in milestones if item.get("milestone_id") == "story_direction"]
    accepted_identity = [item for item in milestones if item.get("milestone_id") == "story_identity"]
    if not accepted_direction or accepted_identity:
        raise RuntimeError("acceptance must persist Story Direction only, leaving Story Identity proposed")
    if reopened.get("discovery", {}).get("selected_direction_id") != direction["direction_id"]:
        raise RuntimeError("fresh re-entry did not recover the selected direction")
    save_json("c2-grounding-journey.json", {
        "initial_request": "c2-genre-aligned-initial-discovery",
        "author_refinement_request": "c2-genre-aligned-refine",
        "refined_discovery_request": "c2-genre-aligned-regenerated-discovery",
        "initial_recommendation_id": (
            json.loads((EVIDENCE / "c2-genre-aligned-initial-discovery-response.json").read_text(encoding="utf-8"))
            ["body"]["discovery"]["recommendation_id"]
        ),
        "refined_recommendation_id": discovery["recommendation_id"],
        "supersedes_recommendation_id": discovery["supersedes_recommendation_id"],
        "architecture_summary": orientation,
        "directions": [
            {
                "title": item["title"],
                "summary": item["summary"],
                "tradeoffs": item["tradeoffs"],
                "risks": item["risks"],
            }
            for item in directions
        ],
        "selected_direction": direction["title"],
        "explicit_acceptance": accepted.get("acceptance"),
        "accepted_story_direction_count": len(accepted_direction),
        "accepted_story_identity_count": len(accepted_identity),
        "fresh_reentry_surface": reopened.get("primary_surface"),
        "fresh_reentry_selected_direction": reopened.get("discovery", {}).get("selected_direction_id"),
        "story_identity_candidate_remains_proposed": bool(identity_candidate),
        "proposed_identity_engine": identity_candidate["central_engine"],
        "proposed_identity_target_experience": identity_candidate["target_experience"],
        "boundary": "Actual HTTP owner journey in a disposable project; only Story Direction was accepted. Story Identity and the unresolved chart cause/private needs remain open.",
        "chart_direction_title": chart_direction["title"],
    })
    print(json.dumps({
        "fresh_orientation": orientation,
        "direction_titles": [item["title"] for item in directions],
        "selected": direction["title"],
        "accepted_story_directions": len(accepted_direction),
        "accepted_story_identities": len(accepted_identity),
        "fresh_reentry_surface": reopened.get("primary_surface"),
    }, ensure_ascii=False, indent=2))
finally:
    server.stop()
