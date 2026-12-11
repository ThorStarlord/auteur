from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
import yaml
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import HostAgentRequest, build_host_agent_response


MODE = sys.argv[1]
PROJECT = Path(sys.argv[2]).resolve()
EVIDENCE = Path(sys.argv[3]).resolve()
CANVAS_ID = "story-vision-mystery"
BASE = EVIDENCE / "commands"
BASE.mkdir(parents=True, exist_ok=True)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save(name: str, payload: object) -> None:
    (BASE / f"{name}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def dump_dataclass(value) -> str:
    return json.dumps(value.model_dump(), indent=2, ensure_ascii=False) + "\n"


def request(base: str, method: str, path: str, payload: object | None = None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(base + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=45) as response:
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
            text = raw.decode("utf-8")
            result = json.loads(text) if "json" in content_type else text
            return response.status, result, raw
    except HTTPError as error:
        raw = error.read()
        text = raw.decode("utf-8", errors="replace")
        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            result = text
        return error.code, result, raw


def run_with_server(operation):
    server = BeginnerWorkspaceServer(PROJECT, port=0)
    thread = server.start_in_thread()
    base = f"http://127.0.0.1:{server.port}"
    try:
        return operation(base)
    finally:
        server.stop()
        thread.join(timeout=3)
        if thread.is_alive():
            raise RuntimeError("served Beginner Studio did not stop")


def project_digest() -> str:
    """Hash all project files except the Studio working owner being exercised."""
    rows = []
    for path in sorted(PROJECT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(PROJECT)
        if relative.parts[:3] == (".auteur", "beginner", "studio"):
            continue
        rows.append((relative.as_posix(), digest(path.read_bytes())))
    return digest(json.dumps(rows, separators=(",", ":")).encode("utf-8"))


def architecture_path(action: str | None = None) -> str:
    base = f"/api/beginner/studio/canvases/{CANVAS_ID}/architecture"
    return base if action is None else f"{base}/{action}"


def prepare_initial(base: str) -> None:
    installed_path = Path(auteur.__file__).resolve()
    if "site-packages" not in str(installed_path).lower():
        raise RuntimeError(f"expected installed Auteur, got {installed_path}")

    identity_path = PROJECT / "story_identity.yaml"
    identity_bytes = identity_path.read_bytes()
    identity = yaml.safe_load(identity_bytes)
    vision = identity["core_answer"]
    before = project_digest()

    status, health, _ = request(base, "GET", "/api/beginner/health")
    if status != 200 or health.get("status") != "ok":
        raise RuntimeError("served Studio health check failed")
    static = {}
    for route in ("/studio.html", "/studio_full_architecture.js", "/studio_architecture_agent_bridge.js"):
        status, body, raw = request(base, "GET", route)
        static[route] = {"status": status, "bytes": len(raw), "sha256": digest(raw)}
        if status != 200:
            raise RuntimeError(f"Studio asset unavailable: {route} ({status})")

    status, empty_canvas, _ = request(
        base,
        "POST",
        "/api/beginner/studio/canvases",
        {"canvas_id": CANVAS_ID},
    )
    if status != 201:
        raise RuntimeError("Studio did not create or recover a working canvas")

    vision_command = {
        "expected_revision": empty_canvas["revision"],
        "command_id": "record-source-story-vision",
        "payload": {
            "item": {
                "id": "story-vision",
                "kind": "note",
                "title": "Story Vision",
                "group": "Story Vision",
                "content": vision,
                "architecture_role": "premise",
            },
            "position": {"x": 80, "y": 80},
        },
    }
    status, canvas, _ = request(
        base,
        "POST",
        f"/api/beginner/studio/canvases/{CANVAS_ID}/commands/create-item",
        vision_command,
    )
    if status != 200 or len(canvas["items"]) != 1 or canvas["connections"]:
        raise RuntimeError("single Story Vision was not saved as the only working canvas item")
    if canvas["items"][0]["content"] != vision:
        raise RuntimeError("Story Vision did not preserve the accepted Identity source text")

    vision_receipt = {
        "source_ref": "story_identity.yaml#core_answer",
        "authority": "accepted_story_identity_source_reused_as_working_vision",
        "identity_sha256": digest(identity_bytes),
        "content": vision,
        "canvas_id": CANVAS_ID,
        "canvas_revision": canvas["revision"],
        "item_count": len(canvas["items"]),
        "connection_count": len(canvas["connections"]),
    }
    (EVIDENCE / "story-vision.json").write_text(
        json.dumps(vision_receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    status, prepared, _ = request(base, "GET", architecture_path())
    if status != 200:
        raise RuntimeError(f"Studio architecture could not be inspected: {prepared!r}")
    if prepared["status"] == "not_started":
        status, prepared, _ = request(base, "POST", architecture_path("prepare"), {"instruction": ""})
    if status not in {200, 202} or prepared["status"] != "awaiting_host_agent" or not prepared["request"]:
        raise RuntimeError(f"Studio did not prepare a host-agent request: {prepared!r}")
    request_model = HostAgentRequest(**prepared["request"])
    request_path = EVIDENCE / "requests" / "initial.request.json"
    request_path.parent.mkdir(parents=True, exist_ok=True)
    request_path.write_text(dump_dataclass(request_model), encoding="utf-8")
    save("00-initial-request-prepared", {
        "status": status,
        "canvas": {"revision": canvas["revision"], "items": canvas["items"], "connections": canvas["connections"]},
        "studio_assets": static,
        "architecture": prepared,
        "request_sha256": request_model.request_sha256,
        "project_nonstudio_sha256_before": before,
        "project_nonstudio_sha256_after": project_digest(),
    })
    print(json.dumps({
        "mode": MODE,
        "python": sys.version,
        "auteur_import_path": str(installed_path),
        "request_sha256": request_model.request_sha256,
        "request_path": str(request_path),
        "output_contract": request_model.output_contract,
    }, indent=2, ensure_ascii=False))


def complete_initial_and_prepare_revision(base: str) -> None:
    status, pending, _ = request(base, "GET", architecture_path())
    if status != 200:
        raise RuntimeError(f"initial architecture request is unavailable: {pending!r}")
    request_model = HostAgentRequest(**json.loads(
        (EVIDENCE / "requests" / "initial.request.json").read_text(encoding="utf-8")
    ))
    candidate_path = EVIDENCE / "agent-output" / "initial-candidate.json"
    response_path = EVIDENCE / "responses" / "initial.response.json"
    response_path.parent.mkdir(parents=True, exist_ok=True)
    active_request_sha = (pending.get("request") or {}).get("request_sha256")
    if pending.get("status") == "awaiting_host_agent" and active_request_sha == request_model.request_sha256:
        candidate_text = candidate_path.read_text(encoding="utf-8")
        response = build_host_agent_response(request_model, candidate_text)
        response_path.write_text(dump_dataclass(response), encoding="utf-8")
        status, completed, _ = request(
            base,
            "POST",
            architecture_path("host-agent-response"),
            response.model_dump(),
        )
        if status != 200:
            raise RuntimeError(f"initial architecture response was not admitted: {completed!r}")
        pending = completed
    elif pending.get("status") == "awaiting_host_agent" and pending.get("candidate_request_sha256") == request_model.request_sha256:
        # A later request is already pending; the original working candidate remains current.
        pass
    elif pending.get("status") not in {"ready", "current"}:
        raise RuntimeError(f"initial architecture is in an unexpected state: {pending!r}")

    if pending.get("candidate_request_sha256") != request_model.request_sha256:
        raise RuntimeError("current architecture is not the exact initial request response")
    candidate = pending.get("candidate") or {}
    node_ids = [node["id"] for node in candidate.get("nodes", [])]
    if not candidate or len(node_ids) != len(set(node_ids)):
        raise RuntimeError("initial working architecture is missing or has duplicate nodes")
    if len(candidate.get("links", [])) < 4 or len(candidate.get("phases", [])) < 3:
        raise RuntimeError("initial architecture did not produce a connected phased proposal")
    if any(node.get("category") in {"character", "relationship"} for node in candidate["nodes"]):
        raise RuntimeError("architecture invented concrete characters or relationships")

    instruction = (
        "Clarify how the winter-ferry departure deadline changes investigative pressure over time: "
        "connect clue interpretation to narrowing chances to intervene, then to a consequential "
        "choice about acting on incomplete knowledge. Keep Mystery as the governing genre and "
        "preserve the source's uncertainty about a culprit, a dangerous choice, or a mistaken record. "
        "Do not invent concrete cast, places, events, culprit, or chart mechanics. Revise only the "
        "affected engine, structural progression, and links; preserve unrelated reader-experience "
        "and aesthetic components and keep unresolved interpretations explicit."
    )
    revision = pending
    revision_request_sha = (pending.get("request") or {}).get("request_sha256")
    if pending.get("status") == "awaiting_host_agent" and revision_request_sha != request_model.request_sha256:
        revision_model = HostAgentRequest(**pending["request"])
        instruction = json.loads(revision_model.user)["revision_instruction"]
        status = 200
    else:
        status, revision, _ = request(
            base,
            "POST",
            architecture_path("prepare"),
            {"instruction": instruction},
        )
        if status != 202 or revision.get("status") != "awaiting_host_agent" or not revision.get("request"):
            raise RuntimeError(f"natural-language revision was not prepared: {revision!r}")
        revision_model = HostAgentRequest(**revision["request"])
    revision_path = EVIDENCE / "requests" / "revision.request.json"
    revision_path.write_text(dump_dataclass(revision_model), encoding="utf-8")
    save("01-initial-architecture-and-revision-request", {
        "status": status,
        "initial_request_sha256": request_model.request_sha256,
        "initial_response_envelope_sha256": digest(response_path.read_bytes()),
        "initial_candidate": candidate,
        "revision_instruction": instruction,
        "revision_request_sha256": revision_model.request_sha256,
        "revision_request": revision_model.model_dump(),
        "candidate_before_revision": candidate,
    })
    print(json.dumps({
        "initial_request_sha256": request_model.request_sha256,
        "initial_response_envelope_sha256": digest(response_path.read_bytes()),
        "initial_node_count": len(candidate["nodes"]),
        "initial_link_count": len(candidate["links"]),
        "initial_phase_count": len(candidate["phases"]),
        "revision_request_sha256": revision_model.request_sha256,
        "revision_request_path": str(revision_path),
    }, indent=2))


def complete_revision_apply_and_reopen(base: str) -> None:
    status, pending, _ = request(base, "GET", architecture_path())
    if status != 200 or pending.get("status") != "awaiting_host_agent":
        raise RuntimeError(f"revision request is not awaiting its agent: {pending!r}")
    request_model = HostAgentRequest(**pending["request"])
    candidate_path = EVIDENCE / "agent-output" / "revision-candidate.json"
    candidate_text = candidate_path.read_text(encoding="utf-8")
    response = build_host_agent_response(request_model, candidate_text)
    response_path = EVIDENCE / "responses" / "revision.response.json"
    response_path.write_text(dump_dataclass(response), encoding="utf-8")
    status, review_ready, _ = request(
        base,
        "POST",
        architecture_path("host-agent-response"),
        response.model_dump(),
    )
    if status != 200 or review_ready.get("status") != "review_ready":
        raise RuntimeError(f"revision was not staged for review: {review_ready!r}")
    initial_record = json.loads((BASE / "01-initial-architecture-and-revision-request.json").read_text(encoding="utf-8"))
    if review_ready.get("candidate_request_sha256") != initial_record.get("initial_request_sha256"):
        raise RuntimeError("staging a revision replaced the current working architecture before review")
    save("02-revision-staged", {
        "status": status,
        "request_sha256": request_model.request_sha256,
        "response_envelope_sha256": digest(response_path.read_bytes()),
        "current_candidate_request_sha256": review_ready.get("candidate_request_sha256"),
        "review": review_ready.get("review"),
        "proposed_candidate": (review_ready.get("review") or {}).get("candidate"),
    })

    status, applied, _ = request(
        base,
        "POST",
        architecture_path("apply"),
        {"request_sha256": request_model.request_sha256},
    )
    if status != 200 or applied.get("candidate_request_sha256") != request_model.request_sha256:
        raise RuntimeError(f"explicit working review apply failed: {applied!r}")
    candidate = applied.get("candidate") or {}
    stable = set(node["id"] for node in candidate.get("nodes", []))
    if not stable:
        raise RuntimeError("applied architecture contains no nodes")
    save("03-revision-applied", {
        "status": status,
        "request_sha256": request_model.request_sha256,
        "current_candidate_request_sha256": applied.get("candidate_request_sha256"),
        "candidate": candidate,
        "question_changes": applied.get("question_changes"),
        "working_interpretations": applied.get("working_interpretations"),
    })

    identity_sha = digest((PROJECT / "story_identity.yaml").read_bytes())
    blueprint_sha = digest((PROJECT / "blueprint.yaml").read_bytes())
    state_sha = project_digest()
    initial_record = json.loads((BASE / "00-initial-request-prepared.json").read_text(encoding="utf-8"))
    expected_state_sha = initial_record["project_nonstudio_sha256_before"]
    if state_sha != expected_state_sha:
        raise RuntimeError("Studio architecture journey changed project state outside its working canvas")
    vision_receipt = json.loads((EVIDENCE / "story-vision.json").read_text(encoding="utf-8"))
    if identity_sha != vision_receipt["identity_sha256"]:
        raise RuntimeError("accepted Story Identity changed during Studio architecture work")

    save("04-accepted-source-state", {
        "story_identity_sha256": identity_sha,
        "blueprint_sha256": blueprint_sha,
        "nonstudio_project_sha256": state_sha,
    })


def reopen_fresh_process() -> None:
    def inspect(base: str):
        status, projection, _ = request(base, "GET", architecture_path())
        if status != 200 or projection.get("status") not in {"current", "ready"}:
            raise RuntimeError(f"fresh-process Studio resume failed: {projection!r}")
        canvas_status, canvas, _ = request(
            base, "GET", f"/api/beginner/studio/canvases/{CANVAS_ID}"
        )
        if canvas_status != 200 or len(canvas.get("items", [])) != 1 or canvas.get("connections"):
            raise RuntimeError("fresh-process canvas recovery changed the single Story Vision")
        if canvas["items"][0]["content"] != json.loads(
            (EVIDENCE / "story-vision.json").read_text(encoding="utf-8")
        )["content"]:
            raise RuntimeError("fresh-process recovery changed Story Vision text")
        return {
            "status": status,
            "architecture": projection,
            "canvas_revision": canvas["revision"],
            "canvas_item_count": len(canvas["items"]),
            "canvas_connection_count": len(canvas["connections"]),
        }

    recovered = run_with_server(inspect)
    save("05-fresh-process-reopen", recovered)
    print(json.dumps({
        "architecture_status": recovered["architecture"]["status"],
        "candidate_request_sha256": recovered["architecture"]["candidate_request_sha256"],
        "node_count": len(recovered["architecture"]["candidate"]["nodes"]),
        "link_count": len(recovered["architecture"]["candidate"]["links"]),
        "phase_count": len(recovered["architecture"]["candidate"]["phases"]),
        "canvas_revision": recovered["canvas_revision"],
    }, indent=2))


if __name__ == "__main__":
    if MODE == "prepare":
        run_with_server(prepare_initial)
    elif MODE == "complete-initial":
        run_with_server(complete_initial_and_prepare_revision)
    elif MODE == "complete-revision":
        run_with_server(complete_revision_apply_and_reopen)
    elif MODE == "reopen":
        reopen_fresh_process()
    else:
        raise SystemExit(f"unsupported mode: {MODE}")
