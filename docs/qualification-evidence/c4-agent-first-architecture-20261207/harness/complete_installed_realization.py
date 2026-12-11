from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import HostAgentRequest, build_host_agent_response


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
CANVAS_ID = "story-vision-mystery"
EXPECTED_REQUEST_SHA = "be0a014fc2a8243635975e8b5078be00ddc6cbe33c8a802d802e5382890fe4d5"
COMMANDS = EVIDENCE / "commands"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def project_digest() -> str:
    rows = []
    for path in sorted(PROJECT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(PROJECT)
        if relative.parts[:3] == (".auteur", "beginner", "studio"):
            continue
        rows.append((relative.as_posix(), digest(path.read_bytes())))
    return digest(json.dumps(rows, separators=(",", ":")).encode("utf-8"))


def request(base: str, method: str, path: str, payload: object | None = None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(base + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=45) as response:
            raw = response.read()
            return response.status, json.loads(raw.decode("utf-8")), raw
    except HTTPError as error:
        raw = error.read()
        try:
            result = json.loads(raw.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            result = raw.decode("utf-8", errors="replace")
        return error.code, result, raw


def main() -> None:
    import_path = Path(auteur.__file__).resolve()
    if "site-packages" not in str(import_path).lower():
        raise RuntimeError(f"expected installed Auteur, got {import_path}")

    candidate_path = EVIDENCE / "agent-output" / "realization-candidate.json"
    request_path = EVIDENCE / "requests" / "realization.request.json"
    response_path = EVIDENCE / "responses" / "realization.response.json"
    response_path.parent.mkdir(parents=True, exist_ok=True)
    request_path.parent.mkdir(parents=True, exist_ok=True)
    candidate_text = candidate_path.read_text(encoding="utf-8")
    candidate = json.loads(candidate_text)
    before = project_digest()
    if before != "5eb63c072529c176bb298c4a3248d9d49caeb2513b3f78c3d05ca6c0217fa882":
        raise RuntimeError(f"non-Studio project changed before realization: {before}")

    server = BeginnerWorkspaceServer(PROJECT, port=0)
    thread = server.start_in_thread()
    base = f"http://127.0.0.1:{server.port}"
    try:
        path = f"/api/beginner/studio/canvases/{CANVAS_ID}/realization"
        status, pending, _ = request(base, "GET", path)
        if status != 200:
            raise RuntimeError(f"served Story Realization request is unavailable: {pending!r}")
        if pending.get("status") == "awaiting_host_agent":
            host_request = HostAgentRequest(**pending["request"])
            if host_request.role != "studio_realization" or host_request.request_sha256 != EXPECTED_REQUEST_SHA:
                raise RuntimeError("served Story Realization request identity does not match the prepared request")
            request_path.write_text(
                json.dumps(host_request.model_dump(), indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            response = build_host_agent_response(host_request, candidate_text)
            response_path.write_text(
                json.dumps(response.model_dump(), indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            completion_status, completed, _ = request(
                base,
                "POST",
                f"/api/beginner/studio/canvases/{CANVAS_ID}/realization/host-agent-response",
                response.model_dump(),
            )
            if completion_status != 200 or completed.get("status") != "ready":
                raise RuntimeError(f"served Story Realization response was not accepted as a working proposal: {completed!r}")
        elif pending.get("status") == "ready" and pending.get("candidate_request_sha256") == EXPECTED_REQUEST_SHA:
            host_request = HostAgentRequest(**json.loads(request_path.read_text(encoding="utf-8")))
            completed = pending
            completion_status = 200
        else:
            raise RuntimeError(f"served Story Realization request is not pending or already complete: {pending!r}")
        if completed.get("candidate_request_sha256") != EXPECTED_REQUEST_SHA:
            raise RuntimeError("working realization is not bound to the exact request")
        if completed.get("candidate_architecture_request_sha256") != "0698fd1fb341666c0dce6e366ad56e0630c5a33a879aa9dc2e6a99e929bb4aa6":
            raise RuntimeError("working realization is not bound to the applied architecture revision")
        if completed.get("review") is not None:
            raise RuntimeError("first realization unexpectedly created a revision review")
        if len(completed["candidate"]["elements"]) != len(candidate["elements"]):
            raise RuntimeError("owner projection does not contain the submitted realization elements")
        after = project_digest()
        if after != before:
            raise RuntimeError(f"non-Studio project changed during realization: {before} -> {after}")
        result = {
            "status": completion_status,
            "installed_auteur": str(import_path),
            "python": sys.version,
            "request_sha256": host_request.request_sha256,
            "response_envelope_sha256": digest(response_path.read_bytes()),
            "candidate_sha256": digest(candidate_text.encode("utf-8")),
            "candidate_request_sha256": completed["candidate_request_sha256"],
            "candidate_architecture_request_sha256": completed["candidate_architecture_request_sha256"],
            "element_count": len(completed["candidate"]["elements"]),
            "link_count": len(completed["candidate"]["links"]),
            "all_elements_source_linked": all(item["architecture_refs"] for item in completed["candidate"]["elements"]),
            "focused_nodes_covered": all(
                focus in {ref for item in completed["candidate"]["elements"] for ref in item["architecture_refs"]}
                for focus in ("engine_investigation", "engine_departure_deadline")
            ),
            "proposal_authority": "noncanonical_working_story_realization",
            "accepted_identity_sha256": "ff22b2427c9f66346464217ccf7305a873b6542ac6cf542b51953b0b9c7a40b1",
            "accepted_blueprint_sha256": "7d99f64ca6381c6d8794786ff2f32eefdf8ac6affa406a04e6adb187023a143d",
            "nonstudio_project_sha256_before": before,
            "nonstudio_project_sha256_after": after,
        }
        (COMMANDS / "07-realization-served-completion.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
    finally:
        server.stop()
        thread.join(timeout=3)
        if thread.is_alive():
            raise RuntimeError("served Beginner Studio did not stop")


if __name__ == "__main__":
    main()
