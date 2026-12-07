"""Accept the reviewed Chapter outline through ArtifactStore."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys


def main() -> int:
    evidence = Path(__file__).resolve().parent
    repository = evidence.parents[2]
    sys.path.insert(0, str(repository / "src"))

    import auteur
    from auteur.provenance import ArtifactStore

    project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
    outline = project / "chapters" / "01" / "outline.yaml"
    store = ArtifactStore(project)
    before = store.status(outline, "chapter_outline")
    metadata = store.accept(
        outline,
        "chapter_outline",
        accepted_by="Delegated simulated author",
        rationale="Accept the four-scene outline under the Book 7 Identity and whole-story Structure.",
        record_accepted_at=True,
    )
    if metadata is None:
        raise ValueError("ArtifactStore did not accept the Chapter outline")
    after = store.status(outline, "chapter_outline")
    result = {
        "source_module": auteur.__file__,
        "project": str(project),
        "artifact_path": str(outline),
        "artifact_id": metadata.artifact_id,
        "artifact_type": metadata.artifact_type,
        "revision": metadata.revision,
        "lifecycle": metadata.lifecycle.value,
        "authority": metadata.authority,
        "accepted_by": metadata.accepted_by,
        "accepted_at": metadata.accepted_at,
        "dependencies": [item.model_dump(mode="json") for item in metadata.dependencies],
        "health": after.health,
        "freshness": after.freshness,
        "prior_lifecycle": before.lifecycle.value,
    }
    (evidence / "book7-outline-acceptance.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if after.health != "valid" or after.freshness != "fresh":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
