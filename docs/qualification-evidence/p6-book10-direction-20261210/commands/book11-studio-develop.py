"""Exercise Book 11's actual served Studio development route on a disposable project."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from auteur.beginner.server import BeginnerWorkspaceServer


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("context_record", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    view = json.loads(args.context_record.read_text(encoding="utf-8"))
    expected = view["develop_context"]["expected_context"]
    canvas_id = "rooms-in-common-series"
    route = f"/api/beginner/studio/canvases/{canvas_id}/books/11/develop"
    request_body = {"expected_context": expected}
    server = BeginnerWorkspaceServer(args.project, port=0)
    thread = server.start_in_thread()
    try:
        request = Request(
            f"http://127.0.0.1:{server.port}{route}",
            data=json.dumps(request_body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=30) as response:
                status = response.status
                body = response.read().decode("utf-8")
        except HTTPError as error:
            status = error.code
            body = error.read().decode("utf-8")

        response = json.loads(body)
        result = {
            "method": "POST",
            "url_path": route,
            "request": request_body,
            "http_status": status,
            "response": response,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(
            json.dumps(
                {
                    "http_status": status,
                    "state": response.get("state"),
                    "phase": response.get("phase"),
                    "book_number": response.get("book_number"),
                    "request_sha256": (response.get("request") or {}).get(
                        "request_sha256"
                    ),
                    "accepted_history_state": (
                        response.get("accepted_series_history") or {}
                    ).get("state"),
                },
                ensure_ascii=False,
            )
        )
        return 0 if status == 202 else 1
    finally:
        server.stop()
        thread.join(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
