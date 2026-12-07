from __future__ import annotations
import hashlib
import json
import subprocess
import sys
import threading
from pathlib import Path
from urllib.request import Request, urlopen
from auteur.beginner.server import BeginnerWorkspaceServer

ROOT = Path(sys.argv[2])
ARTIFACTS = Path(sys.argv[3])
COMMANDS = ARTIFACTS / "commands"
COMMANDS.mkdir(parents=True, exist_ok=True)


def save(name, payload):
    (COMMANDS / f"{name}.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def call(base, name, method, path, payload=None, *, summarize=False):
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(base + path, data=data, headers={"Content-Type": "application/json"} if data is not None else {}, method=method)
    with urlopen(request) as response:
        raw = response.read()
        content_type = response.headers.get("Content-Type", "")
        text = raw.decode("utf-8")
        try:
            body = json.loads(text) if "json" in content_type else text
        except json.JSONDecodeError:
            body = text
        if summarize:
            body = {"length": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "markers": {"title": "<title>Auteur</title>" in text, "structure_choices_visible": "Accepted Structure choices" in text}}
        result = {"status": response.status, "content_type": content_type, "body": body}
    save(name, {"request": {"method": method, "path": path, "payload": payload}, "response": result})
    return result["status"], result["body"]


def start(project):
    server = BeginnerWorkspaceServer(project, port=0)
    thread = server.start_in_thread()
    return server, thread, f"http://127.0.0.1:{server.port}"


def command(base, workspace_id, slug, projection, payload):
    request = {
        "workspace_id": workspace_id,
        "expected_session_version": projection["session_version"],
        "command_id": f"installed-structure-{slug}-{projection['session_version']}",
        "payload": payload,
    }
    status, result = call(base, f"{projection['session_version']:02d}-{slug}", "POST", f"/api/beginner/workspaces/{workspace_id}/commands/{slug}", request)
    if status != 200:
        raise RuntimeError(f"{slug} returned HTTP {status}: {result}")
    return result


def journey():
    server, thread, base = start(ROOT)
    try:
        status, health = call(base, "00-health", "GET", "/api/beginner/health")
        assert status == 200 and health["status"] == "ok"
        status, browser = call(base, "00a-beginner-html", "GET", "/beginner.html", summarize=True)
        assert status == 200 and browser["markers"]["title"]
        status, app = call(base, "00b-browser-app", "GET", "/app.js", summarize=True)
        assert status == 200 and app["markers"]["structure_choices_visible"]

        premise = ("Before the winter ferry launches, Lysa must discover how the harbor wind chart was altered "
                   "and who changed it. I want the truth to matter, but I am not sure whether the story is about "
                   "a culprit, a dangerous choice, or a mistaken record.")
        status, projection = call(base, "01-create", "POST", "/api/beginner/workspaces", {
            "command_id": "installed-structure-create", "workspace_id": "workspace-installed-structure",
            "project_id": "project-installed-structure", "guidance_genre": "mystery", "premise": premise,
        })
        assert status == 201
        workspace_id = projection["workspace"]["workspace_id"]
        projection = command(base, workspace_id, "continue-architecture", projection, {})
        direction = projection["discovery"]["directions"][1]
        projection = command(base, workspace_id, "select-direction", projection, {"direction_id": direction["direction_id"]})
        projection = command(base, workspace_id, "accept-direction", projection, {})
        projection = command(base, workspace_id, "accept-identity", projection, {})
        assert projection["identity_candidate"]["story_type"]["genre"] == "mystery"

        choices = {
            "structure.investigation-disruption": "Forward progress with setbacks",
            "structure.clue-distribution": "Even clue distribution",
            "structure.final-revelation": "Solution is one of several reasonable readings",
        }
        while not projection["navigator"][2]["review_available"]:
            card = projection["decision_card"]
            projection = command(base, workspace_id, "select", projection, {"card_id": card["card_id"], "option": choices[card["card_id"]]})
            projection = command(base, workspace_id, "continue", projection, {"card_id": card["card_id"]})
        projection = command(base, workspace_id, "open-review", projection, {"stage": "story_structure"})
        projection = command(base, workspace_id, "accept-structure", projection, {})
        projection = command(base, workspace_id, "propose-outline", projection, {})
        structure_constraints = projection["continuation"]["outline_proposal"]["structure_constraints"]
        assert all(value in " ".join(structure_constraints) for value in choices.values()), structure_constraints
        projection = command(base, workspace_id, "accept-outline", projection, {})
        projection = command(base, workspace_id, "propose-chapter-plan", projection, {})
        projection = command(base, workspace_id, "accept-chapter-plan", projection, {})
        projection = command(base, workspace_id, "propose-scene-plans", projection, {})
        scene_constraints = projection["continuation"]["scene_plans"][0]["continuity_constraints"]
        assert all(value in " ".join(scene_constraints) for value in choices.values()), scene_constraints
        projection = command(base, workspace_id, "accept-scene-plans", projection, {})
        projection = command(base, workspace_id, "prepare-draft-handoff", projection, {})
        assert projection["continuation"]["draft_handoff"]["status"] == "ready"
        milestones = [ref["milestone_id"] for ref in projection["canonical_refs"]]
        state = {
            "workspace_id": workspace_id,
            "session_version": projection["session_version"],
            "identity_genre": projection["identity_candidate"]["story_type"]["genre"],
            "accepted_milestones": milestones,
            "structure_choices": choices,
            "structure_constraints": structure_constraints,
            "scene_constraints": scene_constraints,
            "draft_handoff": projection["continuation"]["draft_handoff"],
            "next_action": "draft Chapter 1",
            "chapter_prose_created": (ROOT / "chapters" / "01" / "draft_v1.md").exists(),
            "book_acceptance_created": (ROOT / "book" / "expression" / "accepted.yaml").exists(),
        }
        (ARTIFACTS / "journey-state.json").write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


def recover():
    state = json.loads((ARTIFACTS / "journey-state.json").read_text(encoding="utf-8"))
    server, thread, base = start(ROOT)
    try:
        status, projection = call(base, "99-fresh-process-recovery", "GET", f"/api/beginner/workspaces/{state['workspace_id']}")
        assert status == 200
        assert projection["session_version"] == state["session_version"]
        assert projection["continuation"]["outline_proposal"]["structure_constraints"] == state["structure_constraints"]
        assert projection["continuation"]["scene_plans"][0]["continuity_constraints"] == state["scene_constraints"]
        assert [ref["milestone_id"] for ref in projection["canonical_refs"]] == state["accepted_milestones"]
        save("recovery-summary", {"fresh_server_process": True, "session_version": projection["session_version"], "accepted_milestones": state["accepted_milestones"], "structure_constraints_recovered": True, "scene_constraints_recovered": True})
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()


if sys.argv[1] == "all":
    subprocess.run([sys.executable, __file__, "journey", str(ROOT), str(ARTIFACTS)], check=True, cwd=ARTIFACTS)
    subprocess.run([sys.executable, __file__, "recover", str(ROOT), str(ARTIFACTS)], check=True, cwd=ARTIFACTS)
    print((ARTIFACTS / "journey-state.json").read_text(encoding="utf-8"))
elif sys.argv[1] == "journey":
    journey()
elif sys.argv[1] == "recover":
    recover()
else:
    raise SystemExit("expected all, journey, or recover")