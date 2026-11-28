"""Owner-mediated steps for the Series-scale Wandering Islands study (a disposable study project outside the repository).

The coding agent answers each prepared request in a fresh context; this script only moves requests and answers through the owners.

Commands:
  prepare-synthesis <project> <spec.json> <prep.json>
      spec.json: {"question": str, "developments": [{"kind","ref"}...], "culmination": str|null,
                  "culmination_origin": "author"|"auteur_proposed"|"collaborative"|null, "horizon_books": int|null,
                  "prior": sha|null, "criticism": [str]|null, "handoffs": [sha]|null}
  complete-synthesis <project> <prep.json> <answer.json>
  project-synthesis <project>
  add-book-source <project> <book_number> <title> <content-file>
      records a Book's source item in group book-N (the Working Book owner requires one before it develops a Book).
  prepare-book <project> <book_number> <prep.json> [synthesis_request_sha ...]
      develop a Book from the Series architecture, the Book's source record and the named completed Series syntheses (proposals).
  complete-book <project> <book_number> <prep.json> <answer.json>
  project-book <project> <book_number>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from auteur.beginner.studio_architecture_synthesis import (
    complete_architecture_synthesis, prepare_architecture_synthesis, project_architecture_synthesis,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response
from auteur.series.working_book_architecture import book_complete, book_prepare, book_project

CANVAS = "wandering-islands"


def store_for(project: str) -> CanvasStore:
    return CanvasStore(Path(project), CANVAS)


def save_prep(path: str, request: dict, extra: dict | None = None) -> None:
    Path(path).write_text(json.dumps({"request": request, **(extra or {})}, ensure_ascii=False, indent=2), encoding="utf-8")


def load_prep(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def reply_for(request: dict, answer_path: str) -> dict:
    text = Path(answer_path).read_text(encoding="utf-8")
    json.loads(text)  # refuse answers that are not JSON before the owner sees them
    return build_host_agent_response(HostAgentRequest(**request), text, runtime="series-scale-fresh-agent").model_dump()


def main(argv: list[str]) -> None:
    cmd, rest = argv[0], argv[1:]
    if cmd == "prepare-synthesis":
        project, spec_path, prep = rest
        spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
        store = store_for(project)
        kwargs = {key: spec[key] for key in ("culmination", "culmination_origin", "horizon_books", "criticism", "handoffs")
                  if spec.get(key) is not None}
        if spec.get("prior"):
            kwargs["prior_request_sha256"] = spec["prior"]
        waiting = prepare_architecture_synthesis(store, question=spec["question"], developments=spec["developments"], **kwargs)
        save_prep(prep, waiting["request"], {"spec": spec})
        print(json.dumps({"request_sha256": waiting["request"]["request_sha256"], "prep": prep}, indent=2))
    elif cmd == "complete-synthesis":
        project, prep, answer = rest
        view = complete_architecture_synthesis(store_for(project), reply_for(load_prep(prep)["request"], answer))
        print(json.dumps({"completed": True, "status": view["status"], "standing": view["standing"],
                          "refused_attempts": view["refused_attempts"]}, indent=2))
    elif cmd == "project-synthesis":
        view = project_architecture_synthesis(store_for(rest[0]))
        print(json.dumps({"status": view["status"], "standing": view["standing"], "request_sha256": view.get("request_sha256"),
                          "result": view.get("result")}, ensure_ascii=False, indent=2))
    elif cmd == "add-book-source":
        project, number, title, content_path = rest
        store = store_for(project)
        canvas = store.load()
        content = Path(content_path).read_text(encoding="utf-8").strip()
        store.apply("create-item", expected_revision=canvas.revision, command_id=f"sw-book-{number}-source",
                    payload={"item": {"id": f"book-{number}-source", "kind": "note", "title": title, "content": content,
                                      "group": f"book-{number}"},
                             "position": {"x": 40 + 20 * int(number), "y": 240}})
        print(json.dumps({"recorded": f"book-{number}-source", "group": f"book-{number}"}, indent=2))
    elif cmd == "prepare-book":
        project, number, prep, *proposals = rest
        waiting = book_prepare(store_for(project), int(number), proposals=tuple(proposals))
        request = waiting["request"]
        save_prep(prep, request, {"book_number": int(number), "proposals": proposals})
        print(json.dumps({"request_sha256": request["request_sha256"], "prep": prep}, indent=2))
    elif cmd == "complete-book":
        project, number, prep, answer = rest
        view = book_complete(store_for(project), int(number), reply_for(load_prep(prep)["request"], answer))
        print(json.dumps({"status": view["status"], "review": bool(view.get("review"))}, indent=2))
    elif cmd == "project-book":
        project, number = rest
        view = book_project(store_for(project), int(number))
        print(json.dumps({"status": view["status"], "pending_request_sha256": view["pending_request_sha256"],
                          "request_sha256": view["request_sha256"]}, indent=2))
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
