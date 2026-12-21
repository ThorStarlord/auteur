"""Read-only projection for accepted Beginner Scene Realization sources."""

from __future__ import annotations

import json
import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

import yaml

from auteur.host_agent import (
    HostAgentResponse,
    build_host_agent_request,
    load_host_agent_request,
    model_output_contract,
    validate_host_agent_response,
    write_host_agent_request,
    write_host_agent_response,
)
from auteur.narrative_realization.schema.scene_outline import SceneOutline, SceneStatus
from auteur.narrative_realization.validator.knowledge_validator import KnowledgeValidator
from auteur.provenance import (
    ArtifactMetadata,
    ArtifactStore,
    DependencyKind,
    DependencySource,
    DependencySpec,
    Lifecycle,
)

from .application import BeginnerWorkspaceApplication
from .scene_realization_context import (
    _artifact_paths,
    _candidate_projection,
    _current_source,
    _json_hash,
    _load_candidate,
    _load_receipt,
    _operation_dir,
    _project_path,
    _safe_command_id,
    _safe_scene_id,
    _write_bytes_atomic,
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
            source["chapter_dir"] / "scenes" / f"{item['projection_scene_id']}.yaml",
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
        user_parts = [
            f"Chapter: {chapter_index:02d}; canonical Scene ID: {scene_id}.",
            f"Accepted Scene Plan SHA-256: {source['outline_hash']}",
            f"Accepted Chapter prose SHA-256: {source['prose_hash']}",
            "Accepted Scene Plan (planning intent):\n"
            + json.dumps(source["selected"]["plan"], ensure_ascii=False, indent=2),
        ]
        planning_source = source.get("planning_source")
        studio_source_context = (
            planning_source.get("studio_source_context")
            if isinstance(planning_source, dict)
            else None
        )
        if isinstance(studio_source_context, dict):
            system += (
                " The source-bound Studio material and its reviewed working Outline, when supplied, "
                "are interpretive source material rather than accepted Chapter events or facts. "
                "Use them to preserve relevant literary organization and intent, while the accepted "
                "native Scene Plan and prose remain authoritative for this Scene."
            )
            user_parts.append(
                "Selected source material and reviewed working Outline "
                "(not accepted native Chapter content):\n"
                + json.dumps(studio_source_context, ensure_ascii=False, indent=2)
            )
        user_parts.extend(
            [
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
        user = "\n\n".join(user_parts)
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


def complete_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str,
    command_id: str,
    response_payload: HostAgentResponse | dict[str, Any],
) -> dict[str, Any]:
    command_id = _safe_command_id(command_id)
    scene_id = _safe_scene_id(scene_id)
    root = app.session_store.workspace_root.resolve()
    receipt_path = _artifact_paths(
        root / ".auteur" / "beginner" / "scene_realization" / f"chapter-{chapter_index:02d}" / scene_id,
        command_id,
    )["receipt"]
    receipt = _load_receipt(receipt_path)
    source = _current_source(
        app,
        chapter_index=chapter_index,
        scene_id=scene_id,
        source_excerpt=receipt.get("source_excerpt"),
    )
    paths = _artifact_paths(_operation_dir(source, scene_id), command_id)
    if (
        receipt.get("outline_sha256") != source["outline_hash"]
        or receipt.get("chapter_sha256") != source["prose_hash"]
        or receipt.get("excerpt_sha256") != source["source_excerpt_hash"]
    ):
        raise ValueError("accepted Scene Plan or Chapter prose changed; Scene Realization response is stale")
    request = load_host_agent_request(paths["request"])
    response = validate_host_agent_response(request, response_payload)
    candidate = SceneOutline.model_validate_json(response.text)
    if candidate.id != scene_id or candidate.chapter_id != f"chapter_{chapter_index:02d}":
        raise ValueError("Scene Realization response belongs to a different Scene or Chapter")
    if candidate.status not in {SceneStatus.INCOMPLETE, SceneStatus.READY}:
        raise ValueError("Scene Realization response must be incomplete or ready")

    response_sha256 = _json_hash(response.model_dump())
    candidate_content = yaml.safe_dump(
        candidate.model_dump(mode="json", exclude_none=False),
        sort_keys=False,
        allow_unicode=True,
    ).encode("utf-8")
    candidate_sha256 = hashlib.sha256(candidate_content).hexdigest()
    replaceable = (
        receipt.get("status") == "completed"
        and receipt.get("candidate_status") != SceneStatus.READY.value
    )
    if receipt.get("status") in {"completed", "accepted"} and not replaceable:
        if (
            receipt.get("candidate_sha256") != candidate_sha256
            or receipt.get("response_sha256") != response_sha256
        ):
            raise ValueError(
                "Scene Realization request already completed with a different response; "
                "prepare a new request to replace an acceptable proposal"
            )
        return {
            "chapter_index": chapter_index,
            "scene_id": scene_id,
            "command_id": command_id,
            "candidate": candidate.model_dump(mode="json"),
            "candidate_status": (
                "accepted"
                if receipt.get("status") == "accepted"
                else "awaiting_author_acceptance"
                if candidate.status is SceneStatus.READY
                else "needs_author_revision"
            ),
            "candidate_sha256": candidate_sha256,
            "replayed": True,
        }

    if candidate.status is SceneStatus.READY:
        # Validate at submission, not only at Accept, so an agent can correct
        # the same request instead of producing an unacceptable candidate.
        reasons = _knowledge_violations(candidate)
        if not reasons:
            _, reasons = _preflight(
                source,
                scene_id=scene_id,
                chapter_index=chapter_index,
                candidate_content=candidate_content,
            )
        if reasons:
            raise ValueError(_validation_message(reasons))

    write_host_agent_response(paths["response"], response)
    _write_bytes_atomic(paths["candidate"], candidate_content)
    receipt.update(
        {
            "status": "completed",
            "response_sha256": response_sha256,
            "candidate_sha256": candidate_sha256,
            "candidate_status": candidate.status.value,
        }
    )
    _write_json_atomic(paths["receipt"], receipt)
    return {
        "chapter_index": chapter_index,
        "scene_id": scene_id,
        "command_id": command_id,
        "candidate": candidate.model_dump(mode="json"),
        "candidate_status": (
            "awaiting_author_acceptance"
            if candidate.status is SceneStatus.READY
            else "needs_author_revision"
        ),
        "candidate_sha256": candidate_sha256,
        "replayed": False,
    }



def _knowledge_violations(candidate: SceneOutline) -> list[str]:
    """Layer 3 knowledge violations, each with its fix, in author language."""
    validation = KnowledgeValidator().validate_scene(candidate)
    return [
        (f"Fact \"{violation.fact_what}\": " if violation.fact_what else "")
        + violation.message
        + (f" Fix: {violation.suggestion}" if violation.suggestion else "")
        for violation in validation.violations
    ]


def _validation_message(reasons: list[str]) -> str:
    return (
        "Scene Realization failed Layer 3 knowledge validation. Correct the response and "
        "submit it again to the same request: " + "; ".join(reasons)
    )


def _preflight(
    source: dict[str, Any],
    *,
    scene_id: str,
    chapter_index: int,
    candidate_content: bytes,
) -> tuple[list[DependencySpec], list[str]]:
    """Run the provenance-level continuity check the accepted Scene must pass."""
    scene_path = source["scene_path"]
    if scene_path is None:
        raise ValueError("Scene Realization target is missing")
    store = ArtifactStore(source["root"])
    scene_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{scene_id}-preflight-",
        suffix=".yaml",
        dir=scene_path.parent,
    )
    os.close(descriptor)
    preflight_path = Path(temporary_name)
    try:
        preflight_path.write_bytes(candidate_content)
        dependencies = [
            dependency
            for dependency in store._infer_dependencies(preflight_path, "scene_realization")
            if dependency.artifact_type != "chapter_outline"
        ]
        dependencies.append(
            DependencySpec(
                artifact_id=store.artifact_id_for(source["outline_path"]),
                artifact_type="chapter_outline",
                path=source["outline_path"],
                kind=DependencyKind.STRUCTURAL,
                source=DependencySource.DECLARED,
            )
        )
        dependencies.append(
            DependencySpec(
                artifact_id=f"chapter_{chapter_index:02d}_accepted_prose",
                artifact_type="accepted_chapter_prose",
                path=source["final_path"],
                kind=DependencyKind.SEMANTIC,
                source=DependencySource.DECLARED,
            )
        )
        preflight = ArtifactMetadata(
            artifact_id=store.artifact_id_for(scene_path),
            artifact_type="scene_realization",
            content_hash=store.content_hash(preflight_path),
            dependencies=store._records(dependencies),
        )
        return dependencies, store._knowledge_invalid(preflight_path, preflight)
    finally:
        preflight_path.unlink(missing_ok=True)


def accept_scene_realization_handoff(
    app: BeginnerWorkspaceApplication,
    *,
    chapter_index: int,
    scene_id: str,
    command_id: str,
) -> dict[str, Any]:
    command_id = _safe_command_id(command_id)
    scene_id = _safe_scene_id(scene_id)
    root = app.session_store.workspace_root.resolve()
    receipt_path = _artifact_paths(
        root / ".auteur" / "beginner" / "scene_realization" / f"chapter-{chapter_index:02d}" / scene_id,
        command_id,
    )["receipt"]
    receipt = _load_receipt(receipt_path)
    source = _current_source(
        app,
        chapter_index=chapter_index,
        scene_id=scene_id,
        source_excerpt=receipt.get("source_excerpt"),
    )
    paths = _artifact_paths(_operation_dir(source, scene_id), command_id)
    if receipt.get("status") == "accepted":
        current = ArtifactStore(source["root"]).status(source["scene_path"], "scene_realization")
        if (
            current.lifecycle is Lifecycle.ACCEPTED
            and current.content_hash == receipt.get("accepted_content_hash")
            and current.freshness == "fresh"
        ):
            return {
                "chapter_index": chapter_index,
                "scene_id": scene_id,
                "accepted": True,
                "replayed": True,
                "revision": current.revision,
                "content_hash": current.content_hash,
                "freshness": current.freshness,
            }
    if (
        receipt.get("status") != "completed"
        or receipt.get("outline_sha256") != source["outline_hash"]
        or receipt.get("chapter_sha256") != source["prose_hash"]
        or receipt.get("excerpt_sha256") != source["source_excerpt_hash"]
    ):
        raise ValueError("Scene Realization candidate is missing, stale, or not ready for author review")
    candidate = _load_candidate(paths["candidate"])
    if candidate.id != scene_id or candidate.chapter_id != f"chapter_{chapter_index:02d}":
        raise ValueError("Scene Realization candidate belongs to a different Scene or Chapter")
    if candidate.status is not SceneStatus.READY:
        raise ValueError("Scene Realization must be ready before the author can accept it")
    candidate_content = paths["candidate"].read_bytes()
    candidate_hash = hashlib.sha256(candidate_content).hexdigest()
    if candidate_hash != receipt.get("candidate_sha256"):
        raise ValueError("Scene Realization candidate changed after author review")
    violations = _knowledge_violations(candidate)
    if violations:
        raise ValueError(_validation_message(violations))
    scene_path = source["scene_path"]
    if scene_path is None:
        raise ValueError("Scene Realization target is missing")
    store = ArtifactStore(source["root"])
    dependencies, invalid_reasons = _preflight(
        source, scene_id=scene_id, chapter_index=chapter_index, candidate_content=candidate_content
    )
    if invalid_reasons:
        raise ValueError(_validation_message(invalid_reasons))

    _write_bytes_atomic(scene_path, candidate_content)
    metadata = store.accept(
        scene_path,
        "scene_realization",
        dependencies=dependencies,
        accepted_by="author",
        rationale="Accepted after review in the Beginner Scene Realization handoff.",
        record_accepted_at=True,
    )
    if metadata is None:
        raise ValueError("archived Scene Realization cannot be accepted")
    status = store.status(scene_path, "scene_realization")
    if status.health != "valid" or status.freshness != "fresh":
        raise ValueError("accepted Scene Realization did not retain valid, fresh source state")
    receipt.update(
        {
            "status": "accepted",
            "accepted_content_hash": status.content_hash,
            "accepted_revision": status.revision,
        }
    )
    _write_json_atomic(paths["receipt"], receipt)
    return {
        "chapter_index": chapter_index,
        "scene_id": scene_id,
        "accepted": True,
        "replayed": False,
        "revision": status.revision,
        "content_hash": status.content_hash,
        "health": status.health,
        "freshness": status.freshness,
    }


__all__ = [
    "accept_scene_realization_handoff",
    "complete_scene_realization_handoff",
    "prepare_scene_realization_handoff",
    "project_scene_realization_handoff",
]
