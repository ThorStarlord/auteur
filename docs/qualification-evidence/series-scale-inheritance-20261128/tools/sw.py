"""Owner-mediated steps for the Series-scale inheritance study (a disposable study project outside the repository).

The coding agent answers each prepared request in a fresh context; this script only moves requests and answers through the
owners. It never writes a Book's answer itself.

Commands:
  prepare-synthesis <project> <spec.json> <prep.json>
  complete-synthesis <project> <prep.json> <answer.json>
  project-synthesis <project>
  record-creative <project> <set.json> <refs.json>
      records one construction's creative proposal set (noncanonical) and writes its refs.
  add-book-source <project> <book_number> <title> <content-file> [--placeholder]
      records a Book's source item in group book-N. --placeholder declares it an operator construction placeholder.
  prepare-book <project> <book_number> <prep.json> [--synthesis SHA]... [--creative REF]... [--prior N]...
      develop a Book from the Series architecture, its source, and the named proposals and predecessor Books.
  prepare-revision <project> <book_number> <prep.json> <instruction-file> [--target ID]... [--creative REF]...
      revise an existing working Book; names the elements to change and any creative proposals newly engaged.
  complete-book <project> <book_number> <prep.json> <answer.json>
  apply-review <project> <book_number> <request_sha256>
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
from auteur.series.creative_proposals import record_creative_proposals
from auteur.series.working_book_architecture import (
    book_apply_review, book_complete, book_prepare, book_project,
)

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
    return build_host_agent_response(HostAgentRequest(**request), text, runtime="series-scale-inheritance-fresh-agent").model_dump()


def flags(args: list[str], *names: str) -> tuple[list[str], dict[str, list[str]]]:
    """Split repeatable flags (--name value) from positional arguments."""
    positional: list[str] = []
    named: dict[str, list[str]] = {name: [] for name in names}
    index = 0
    while index < len(args):
        if args[index] in (f"--{name}" for name in names):
            key = args[index][2:]
            named[key].append(args[index + 1])
            index += 2
        else:
            positional.append(args[index])
            index += 1
    return positional, named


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
    elif cmd == "record-creative":
        project, set_path, refs_path = rest
        payload = json.loads(Path(set_path).read_text(encoding="utf-8"))
        recorded = record_creative_proposals(store_for(project), payload)
        Path(refs_path).write_text(json.dumps(recorded, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"set_sha256": recorded["set_sha256"], "proposals": len(recorded["refs"]),
                          "refs_file": refs_path}, indent=2))
    elif cmd == "add-book-source":
        positional, named = flags(rest, "placeholder")
        project, number, title, content_path = positional
        store = store_for(project)
        canvas = store.load()
        content = Path(content_path).read_text(encoding="utf-8").strip()
        item = {"id": f"book-{number}-source", "kind": "note", "title": title, "content": content, "group": f"book-{number}"}
        if "placeholder" in named and named["placeholder"] == ["true"]:
            item["source_authority"] = "operator_placeholder"
        store.apply("create-item", expected_revision=canvas.revision, command_id=f"sw-book-{number}-source",
                    payload={"item": item, "position": {"x": 40 + 20 * int(number), "y": 240}})
        print(json.dumps({"recorded": item["id"], "group": item["group"],
                          "source_authority": item.get("source_authority", "author")}, indent=2))
    elif cmd == "prepare-book":
        positional, named = flags(rest, "synthesis", "creative", "prior")
        project, number, prep = positional
        waiting = book_prepare(store_for(project), int(number), proposals=tuple(named["synthesis"]),
                               creative=tuple(named["creative"]), prior=tuple(int(item) for item in named["prior"]))
        request = waiting["request"]
        save_prep(prep, request, {"book_number": int(number), "synthesis": named["synthesis"], "creative": named["creative"],
                                  "prior": named["prior"]})
        print(json.dumps({"request_sha256": request["request_sha256"], "prep": prep}, indent=2))
    elif cmd == "prepare-revision":
        holistic = "--holistic" in rest
        positional, named = flags([arg for arg in rest if arg != "--holistic"], "target", "creative", "prior")
        project, number, prep, instruction_path = positional
        instruction = Path(instruction_path).read_text(encoding="utf-8").strip()
        waiting = book_prepare(store_for(project), int(number), instruction=instruction, targets=tuple(named["target"]),
                               holistic=holistic, creative=tuple(named["creative"]),
                               prior=tuple(int(item) for item in named["prior"]))
        request = waiting["request"]
        save_prep(prep, request, {"book_number": int(number), "targets": named["target"], "creative": named["creative"],
                                  "prior": named["prior"], "holistic": holistic})
        print(json.dumps({"request_sha256": request["request_sha256"], "prep": prep}, indent=2))
    elif cmd == "complete-book":
        project, number, prep, answer = rest
        view = book_complete(store_for(project), int(number), reply_for(load_prep(prep)["request"], answer))
        print(json.dumps({"status": view["status"], "review": bool(view.get("review")),
                          "applicable": (view.get("review") or {}).get("applicable")}, indent=2))
    elif cmd == "apply-review":
        project, number, request_sha = rest
        view = book_apply_review(store_for(project), int(number), request_sha)
        print(json.dumps({"result": view.get("result"), "status": view.get("status")}, indent=2))
    elif cmd == "project-book":
        project, number = rest
        view = book_project(store_for(project), int(number))
        print(json.dumps({"status": view["status"], "pending_request_sha256": view["pending_request_sha256"],
                          "request_sha256": view["request_sha256"]}, indent=2))
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
