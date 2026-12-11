"""Read-only projection for accepted Beginner Scene Realization sources."""

from __future__ import annotations

import json
from typing import Any

import yaml

from auteur.host_agent import (
    build_host_agent_request,
    load_host_agent_request,
    model_output_contract,
    write_host_agent_request,
)
from auteur.narrative_realization.schema.scene_outline import SceneOutline
from auteur.provenance import ArtifactStore

from .application import BeginnerWorkspaceApplication
from .scene_realization_context import (
    _artifact_paths,
    _candidate_projection,
    _current_source,
    _load_receipt,
    _operation_dir,
    _project_path,
    _safe_command_id,
    _safe_scene_id,
    _write_json_atomic,
)


def project_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
) -> dict[str, Any]:
    source = _current_source(app, chapter_index=chapter_index)
    store = ArtifactStore(source["root"])
    scenes = []
    for item in source["plans"]:
        scene_path = _project_path(
            source["root"],
            source["chapter_dir"] / "scenes" / f"{item['scene_id']}.yaml",
            "projected Scene Realization",
        )
        scene_status = store.status(scene_path, "scene_realization")
        scene_model = SceneOutline.model_validate(
            yaml.safe_load(scene_path.read_text(encoding="utf-8"))
        )
        scenes.append(
            {
                **item,
                "status": scene_status.lifecycle.value,
                "scene_status": scene_model.status.value,
                "health": scene_status.health,
                "freshness": scene_status.freshness,
                "candidate": _candidate_projection(source, item["scene_id"]),
            }
        )
    return {
        "chapter_index": chapter_index,
        "chapter_accepted": True,
        "outline_sha256": source["outline_hash"],
        "chapter_sha256": source["prose_hash"],
        "scenes": scenes,
        "author_acceptance_required": True,
    }


def prepare_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str,
    command_id: str,
    source_excerpt: str | None = None,
    instruction: str = "",
) -> dict[str, Any]:
    command_id = _safe_command_id(command_id)
    scene_id = _safe_scene_id(scene_id)
    if not isinstance(instruction, str) or len(instruction) > 4000:
        raise ValueError("instruction must be text no longer than 4000 characters")
    source = _current_source(
        app,
        chapter_index=chapter_index,
        scene_id=scene_id,
        source_excerpt=source_excerpt,
    )
    directory = _operation_dir(source, scene_id)
    paths = _artifact_paths(directory, command_id)
    if paths["receipt"].exists():
        receipt = _load_receipt(paths["receipt"])
        if (
            receipt.get("scene_id") != scene_id
            or receipt.get("outline_sha256") != source["outline_hash"]
            or receipt.get("chapter_sha256") != source["prose_hash"]
            or receipt.get("excerpt_sha256") != source["source_excerpt_hash"]
        ):
            raise ValueError("Scene Realization request sources changed; prepare a new request")
        request = load_host_agent_request(paths["request"])
    else:
        previous = _candidate_projection(source, scene_id)
        if previous is not None and previous["candidate_status"] == "stale":
            previous = None
        previous_candidate = previous["candidate"] if previous else None
        system = (
            "You propose one Chapter-scoped Layer 3 Scene Realization for author review. "
            "The accepted Scene Plan is structural intention; the accepted prose is evidence of what happened. "
            "Do not let prose silently revise the plan or invent unsupported times, choices, turns, knowledge, "
            "or state changes. Preserve uncertainty in notes. Return a SceneOutline JSON object matching the "
            "provided output contract. Use status 'ready' only when the prose supports every required field; "
            "otherwise return a structurally valid 'incomplete' SceneOutline. This is a working proposal and "
            "must not be treated as accepted canon."
        )
        user = "\n\n".join(
            [
                f"Chapter: {chapter_index:02d}; canonical Scene ID: {scene_id}.",
                f"Accepted Scene Plan SHA-256: {source['outline_hash']}",
                f"Accepted Chapter prose SHA-256: {source['prose_hash']}",
                "Accepted Scene Plan (planning intent):\n"
                + json.dumps(source["selected"]["plan"], ensure_ascii=False, indent=2),
                "Exact passage selected from accepted Chapter prose:\n" + source["source_excerpt"],
                (
                    "Author's revision instruction:\n" + instruction
                    if instruction
                    else "No additional revision instruction was supplied."
                ),
                (
                    "Previous unaccepted Scene Realization candidate:\n"
                    + json.dumps(previous_candidate, ensure_ascii=False, indent=2)
                    if previous_candidate is not None
                    else "There is no previous Scene Realization candidate."
                ),
                "Return the SceneOutline JSON object only. Do not return prose or a second Scene.",
            ]
        )
        request = build_host_agent_request(
            candidate_id=f"{scene_id}-{command_id}",
            role="scene_realization",
            system=system,
            user=user,
            settings={"temperature": 0.2, "max_tokens": 6000},
            output_contract=model_output_contract(SceneOutline, title="Layer 3 Scene Realization"),
        )
        write_host_agent_request(paths["request"], request)
        _write_json_atomic(
            paths["receipt"],
            {
                "schema": "auteur_beginner_scene_realization_handoff_v1",
                "status": "awaiting_host_agent",
                "workspace_id": app.workspace_id,
                "chapter_index": chapter_index,
                "scene_id": scene_id,
                "command_id": command_id,
                "request_id": request.request_id,
                "request_sha256": request.request_sha256,
                "outline_sha256": source["outline_hash"],
                "chapter_sha256": source["prose_hash"],
                "excerpt_sha256": source["source_excerpt_hash"],
                "source_excerpt": source["source_excerpt"],
                "request_file": paths["request"].name,
                "response_file": paths["response"].name,
                "candidate_file": paths["candidate"].name,
            },
        )
    _write_json_atomic(paths["latest"], {"command_id": command_id})
    relative_request = paths["request"].resolve().relative_to(source["root"]).as_posix()
    return {
        "chapter_index": chapter_index,
        "scene_id": scene_id,
        "command_id": command_id,
        "request_id": request.request_id,
        "request_sha256": request.request_sha256,
        "request_path": relative_request,
        "response_path": paths["response"].resolve().relative_to(source["root"]).as_posix(),
        "agent_message": (
            f"Develop a reviewable Layer 3 Scene Realization for {scene_id} from the exact request at "
            f"{relative_request}. Return one HostAgentResponse bound to the request id and SHA. "
            "Do not accept the Scene; Auteur will show the candidate for author review."
        ),
    }


__all__ = [
    "prepare_scene_realization_handoff",
    "project_scene_realization_handoff",
]
