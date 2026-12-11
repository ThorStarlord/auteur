"""Read-only projection for accepted Beginner Scene Realization sources."""

from __future__ import annotations

from typing import Any

import yaml

from auteur.narrative_realization.schema.scene_outline import SceneOutline
from auteur.provenance import ArtifactStore

from .application import BeginnerWorkspaceApplication
from .scene_realization_context import (
    _candidate_projection,
    _current_source,
    _project_path,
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


__all__ = ["project_scene_realization_handoff"]
