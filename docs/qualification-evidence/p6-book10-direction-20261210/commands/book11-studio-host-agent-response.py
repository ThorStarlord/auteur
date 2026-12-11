"""Submit a noncanonical Book 11 response through the served Studio owner route."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    repo = Path.cwd().resolve()
    source = repo / "src"
    if not (source / "auteur" / "__init__.py").is_file():
        raise SystemExit(f"not at an Auteur source root: {repo}")
    sys.path.insert(0, str(source))

    import auteur
    from auteur.beginner.server import BeginnerWorkspaceServer
    from auteur.beginner.studio_store import CanvasStore
    from auteur.host_agent import HostAgentRequest, build_host_agent_response
    from auteur.series.working_book_architecture import book_project

    imported = Path(auteur.__file__).resolve()
    if not imported.is_relative_to(source.resolve()):
        raise SystemExit(f"source identity mismatch: imported {imported}, expected under {source}")

    canvas_id = "rooms-in-common-series"
    project = args.project.resolve()
    view = book_project(CanvasStore(project, canvas_id), 11)
    if view.get("status") != "awaiting_host_agent" or not view.get("request"):
        raise SystemExit(f"Book 11 is not awaiting its host agent: {view.get('status')}")
    request = HostAgentRequest(**view["request"])
    candidate = args.candidate.read_text(encoding="utf-8")
    response = build_host_agent_response(
        request,
        candidate,
        runtime="Codex",
        model="GPT-6",
    )

    route = f"/api/beginner/studio/canvases/{canvas_id}/books/11/host-agent-response"
    server = BeginnerWorkspaceServer(project, port=0)
    thread = server.start_in_thread()
    try:
        http_request = Request(
            f"http://127.0.0.1:{server.port}{route}",
            data=json.dumps(response.model_dump()).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=60) as http_response:
                status = http_response.status
                body = http_response.read().decode("utf-8")
        except HTTPError as error:
            status = error.code
            body = error.read().decode("utf-8")
        payload = json.loads(body)
        record = {
            "source_identity": str(imported),
            "repository_head": __import__("subprocess").check_output(
                ["git", "rev-parse", "HEAD"], cwd=repo, text=True
            ).strip(),
            "method": "POST",
            "url_path": route,
            "request_id": request.request_id,
            "request_sha256": request.request_sha256,
            "response_backend": response.backend,
            "response_runtime": response.runtime,
            "response_model": response.model,
            "http_status": status,
            "response": payload,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({
            "source_identity": str(imported),
            "request_sha256": request.request_sha256,
            "http_status": status,
            "result": payload.get("result") or payload.get("status"),
            "review_status": (payload.get("review") or {}).get("status"),
            "response_record": str(args.output),
        }, ensure_ascii=False))
        return 0 if status == 200 else 1
    finally:
        server.stop()
        thread.join(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
