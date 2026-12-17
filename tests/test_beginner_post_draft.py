import hashlib
import json
from pathlib import Path

import pytest

from auteur.blueprint import StoryBlueprint
from auteur.beginner.post_draft import (
    ChapterProductionStatus,
    accept_latest_chapter,
    chapter_review_upstream_fingerprint,
    prepare_creative_divergence_resolution,
    prepare_revision_handoff,
    project_draft_review,
)
from auteur.project import Project
from auteur.provenance import ArtifactStore


def _chapter(root: Path, index: int = 1) -> Path:
    chapter = root / "chapters" / f"{index:02d}"
    chapter.mkdir(parents=True, exist_ok=True)
    return chapter


def test_review_selects_latest_matching_evidence_and_preserves_candidate_authority(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("old", encoding="utf-8")
    (chapter / "draft_v2.md").write_text("new", encoding="utf-8")
    (chapter / "validation_v2.json").write_text(
        json.dumps({"findings": [{"severity": "WARNING", "message": "check continuity"}]}),
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 1)

    assert review.production_status is ChapterProductionStatus.CANDIDATE_DRAFT
    assert review.source_draft == "draft_v2.md"
    assert review.draft_text == "new"
    assert review.review_artifact == "validation_v2.json"
    assert review.warnings == ["check continuity"]
    assert not (chapter / "final.md").exists()


def test_plan_alignment_does_not_infer_scene_count_from_unheaded_prose(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path, 2)
    (chapter / "outline.yaml").write_text(
        "scope: chapter\nscenes:\n  - scene_id: scene_02_01\n  - scene_id: scene_02_02\n",
        encoding="utf-8",
    )
    (chapter / "draft_v1.md").write_text(
        "Mara checked the copied mark against the fixed datum.\n",
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 2)

    assert review.plan_alignment == {
        "status": "unobservable",
        "planned_scene_count": 2,
        "reason": (
            "The prose has no explicit Scene headings or recognized scene breaks, "
            "so its scene count cannot be inferred."
        ),
    }


def test_plan_alignment_counts_explicit_scene_headings(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path, 2)
    (chapter / "outline.yaml").write_text(
        "scope: chapter\nscenes:\n  - scene_id: scene_02_01\n  - scene_id: scene_02_02\n",
        encoding="utf-8",
    )
    (chapter / "draft_v1.md").write_text(
        "## Scene 1\nMara checked the copied mark.\n\n## Scene 2\nShe recorded the uncertainty.\n",
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 2)

    assert review.plan_alignment["status"] == "observed"
    assert review.plan_alignment["planned_scene_count"] == 2
    assert review.plan_alignment["observed_scene_count"] == 2
    assert review.plan_alignment["scene_count_matches"] is True


def test_plan_alignment_counts_explicit_scene_breaks(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path, 2)
    (chapter / "outline.yaml").write_text(
        "scope: chapter\nscenes:\n  - scene_id: scene_02_01\n  - scene_id: scene_02_02\n",
        encoding="utf-8",
    )
    (chapter / "draft_v1.md").write_text(
        "Mara checked the copied mark.\n\n* * *\n\nShe recorded the uncertainty.\n",
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 2)

    assert review.plan_alignment["status"] == "observed"
    assert review.plan_alignment["planned_scene_count"] == 2
    assert review.plan_alignment["observed_scene_count"] == 2
    assert review.plan_alignment["scene_count_matches"] is True


def test_review_marks_blocking_findings_as_revision_required(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("candidate", encoding="utf-8")
    (chapter / "validation_v1.json").write_text(
        json.dumps({"findings": [{"severity": "ERROR", "message": "continuity break"}]}),
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 1)

    assert review.production_status is ChapterProductionStatus.REVISION_REQUIRED
    assert review.blocking_findings == ["continuity break"]


def test_review_projects_the_actual_critic_finding_schema(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("revised candidate", encoding="utf-8")
    (chapter / "validation_v1.json").write_text(
        json.dumps({
            "passed": False,
            "findings": [
                {
                    "critic": "tension",
                    "severity": "error",
                    "rule": "tension:drift",
                    "evidence": "The outline targets climactic tension at 9.",
                    "requested_change": "Lower the target or support it with established stakes.",
                },
                {
                    "critic": "slop",
                    "severity": "warning",
                    "rule": "slop:repeated_explanation",
                    "evidence": "Several paragraphs restate the same distinction.",
                    "requested_change": "Compress one later summary.",
                },
            ],
        }),
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 1)

    assert review.review_available is True
    assert review.production_status is ChapterProductionStatus.REVISION_REQUIRED
    assert review.blocking_findings == [
        "tension (tension:drift): The outline targets climactic tension at 9. "
        "Requested change: Lower the target or support it with established stakes."
    ]
    assert review.warnings == [
        "slop (slop:repeated_explanation): Several paragraphs restate the same distinction. "
        "Requested change: Compress one later summary."
    ]


def test_acceptance_delegates_once_and_reconciles_replay(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("candidate", encoding="utf-8")
    calls: list[int] = []

    def owner(root: Path, index: int) -> object:
        calls.append(index)
        (root / "chapters" / "01" / "final.md").write_text("candidate", encoding="utf-8")
        return {"accepted": True}

    first = accept_latest_chapter(tmp_path, 1, command_id="cmd-1", owner=owner)
    replay = accept_latest_chapter(tmp_path, 1, command_id="cmd-1", owner=owner)

    assert first.reconciled is False
    assert replay.reconciled is True
    assert calls == [1]


def test_first_acceptance_keeps_accepted_draft_fresh_after_bible_event(tmp_path: Path) -> None:
    root = tmp_path / "project"
    blueprint_path = Path(__file__).resolve().parents[1] / "examples" / "sample_blueprint.yaml"
    project = Project.init(root, StoryBlueprint.from_yaml(blueprint_path))
    prose = "The watchkeeper records what the chart proves and what remains open."
    draft = project.write_draft(1, 1, prose)
    draft.with_suffix(".meta.json").write_text(
        json.dumps({
            "chapter_index": 1,
            "draft_version": 1,
            "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "upstream_fingerprint": chapter_review_upstream_fingerprint(root, 1),
        }),
        encoding="utf-8",
    )

    accept_latest_chapter(root, 1, command_id="keep-first-draft")

    review = project_draft_review(root, 1)
    metadata = json.loads(draft.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert review.accepted is True
    assert review.stale is False
    assert metadata["upstream_fingerprint"] == chapter_review_upstream_fingerprint(root, 1)


def test_current_chapter_scene_realization_does_not_stale_accepted_prose(tmp_path: Path) -> None:
    root = tmp_path / "project"
    blueprint_path = Path(__file__).resolve().parents[1] / "examples" / "sample_blueprint.yaml"
    project = Project.init(root, StoryBlueprint.from_yaml(blueprint_path))
    draft = project.write_draft(1, 1, "The watchkeeper records the unresolved crossing window.")
    draft.with_suffix(".meta.json").write_text(
        json.dumps({
            "chapter_index": 1,
            "draft_version": 1,
            "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "upstream_fingerprint": chapter_review_upstream_fingerprint(root, 1),
        }),
        encoding="utf-8",
    )

    accept_latest_chapter(root, 1, command_id="keep-before-scenes")
    scene = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(
        """
id: scene_01_01
chapter_id: chapter_01
participants: [watchkeeper]
pov_character_id: watchkeeper
outcome: The watchkeeper preserves the unresolved crossing window.
""".strip(),
        encoding="utf-8",
    )
    ArtifactStore(root).accept(scene, "scene_realization", accepted_by="simulated-author")

    review = project_draft_review(root, 1)

    assert review.accepted is True
    assert review.stale is False


def test_accepted_chapter_with_older_plan_basis_keeps_an_actionable_next_step(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path, 4)
    prose = b"The accepted Chapter remains unchanged."
    (chapter / "draft_v1.md").write_bytes(prose)
    (chapter / "final.md").write_bytes(prose)
    (chapter / "draft_v1.meta.json").write_text(
        json.dumps({
            "candidate_sha256": hashlib.sha256(prose).hexdigest(),
            "upstream_fingerprint": "0" * 64,
        }),
        encoding="utf-8",
    )
    (chapter / "validation_v1.json").write_text(
        json.dumps({"findings": []}),
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 4)

    assert review.accepted is True
    assert review.stale is True
    assert review.review_available is False
    assert "older story plan" in (review.review_error or "")
    assert review.revision_options == []
    assert review.recommended_next_action == "Re-orient the story and plan Chapter 5."


def test_prior_chapter_bible_event_stales_current_draft(tmp_path: Path) -> None:
    root = tmp_path / "project"
    blueprint_path = Path(__file__).resolve().parents[1] / "examples" / "sample_blueprint.yaml"
    project = Project.init(root, StoryBlueprint.from_yaml(blueprint_path))
    draft = project.write_draft(2, 1, "The record remains unresolved.")
    draft.with_suffix(".meta.json").write_text(
        json.dumps({
            "chapter_index": 2,
            "draft_version": 1,
            "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "upstream_fingerprint": chapter_review_upstream_fingerprint(root, 2),
        }),
        encoding="utf-8",
    )

    project.bible.record_event(1, "The earlier chapter adds accepted story context.")
    project.bible.save()

    assert project_draft_review(root, 2).stale is True


def test_acceptance_reconciles_owner_crash_without_replaying_authority(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("candidate", encoding="utf-8")
    calls = 0

    def owner(root: Path, index: int) -> object:
        nonlocal calls
        calls += 1
        (root / "chapters" / "01" / "final.md").write_text("candidate", encoding="utf-8")
        raise RuntimeError("crash after authority")

    with pytest.raises(RuntimeError):
        accept_latest_chapter(tmp_path, 1, command_id="cmd-crash", owner=owner)

    replay = accept_latest_chapter(tmp_path, 1, command_id="cmd-crash", owner=owner)

    assert replay.reconciled is True
    assert calls == 1


def test_revision_handoff_is_noncanonical_and_routes_only(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("candidate", encoding="utf-8")

    handoff = prepare_revision_handoff(
        tmp_path,
        1,
        command_id="revise-1",
        decision="repair continuity",
        route="retry",
    )

    payload = json.loads(handoff.path.read_text(encoding="utf-8"))
    assert payload["canonical"] is False
    assert payload["source_draft"] == "draft_v1.md"
    assert not (chapter / "final.md").exists()


def test_newer_candidate_after_prior_acceptance_is_not_projected_as_accepted(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "final.md").write_text("accepted v1", encoding="utf-8")
    (chapter / "draft_v1.md").write_text("accepted v1", encoding="utf-8")
    (chapter / "draft_v2.md").write_text("new candidate", encoding="utf-8")
    (chapter / "validation_v2.json").write_text(json.dumps({"findings": []}), encoding="utf-8")

    review = project_draft_review(tmp_path, 1)

    assert review.accepted is False
    assert review.production_status is ChapterProductionStatus.CANDIDATE_DRAFT
    assert review.source_draft == "draft_v2.md"

def test_review_marks_validation_stale_when_draft_bytes_change(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    draft = chapter / "draft_v1.md"
    draft.write_text("original draft", encoding="utf-8")
    (chapter / "validation_v1.json").write_text(
        json.dumps({"findings": []}),
        encoding="utf-8",
    )
    (chapter / "draft_v1.meta.json").write_text(
        json.dumps({"candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest()}),
        encoding="utf-8",
    )

    draft.write_text("author changed the draft after review", encoding="utf-8")
    review = project_draft_review(tmp_path, 1)

    assert review.review_stale is True
    assert review.review_available is False
    assert review.reconciliation_available is True
    assert "changed after this review" in (review.review_error or "").lower()


def test_review_surfaces_unplanned_character_place_and_scene_change(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "outline.yaml").write_text(
        """
scope: chapter
scenes:
  - scene_id: scene_01
    pov_character: Detective Miller
    location: police precinct
    summary: Detective Miller questions Suspect Vance at the police precinct.
""".strip(),
        encoding="utf-8",
    )
    (chapter / "draft_v1.md").write_text(
        """
# Scene 1
Detective Miller followed Suspect Vance out of the precinct.

# Scene 2
At the abandoned seaside convent, Sister Beatrice unlocked a salt-stained chapel door.
""".strip(),
        encoding="utf-8",
    )
    (chapter / "validation_v1.json").write_text(
        json.dumps({"findings": []}),
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 1)
    values = {item["value"] for item in review.creative_discoveries}

    assert "Sister Beatrice" in values
    assert any("abandoned seaside convent" in value.lower() for value in values)
    assert any(item["classification"] == "plan_divergence" for item in review.creative_discoveries)
    assert review.reconciliation_available is True
    assert review.revision_options == [
        "keep_and_reconcile",
        "accept_deliberate_divergence",
        "revise",
    ]


def test_review_does_not_call_a_prior_accepted_place_new(tmp_path: Path) -> None:
    prior_chapter = _chapter(tmp_path, 1)
    (prior_chapter / "final.md").write_text(
        "Mara returned to the records room to compare the ledger.",
        encoding="utf-8",
    )
    chapter = _chapter(tmp_path, 2)
    (chapter / "outline.yaml").write_text(
        "scope: chapter\nscenes:\n  - scene_id: scene_02_01\n",
        encoding="utf-8",
    )
    (chapter / "draft_v1.md").write_text(
        "Mara went back to the records room and checked the ledger.",
        encoding="utf-8",
    )

    review = project_draft_review(tmp_path, 2)

    assert not any(
        item["kind"] == "place" and item["value"] == "records room"
        for item in review.creative_discoveries
    )


def test_keep_and_reconcile_accepts_prose_but_only_proposes_upstream_changes(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "outline.yaml").write_text(
        """
scope: chapter
scenes:
  - scene_id: scene_01
    pov_character: Detective Miller
    location: police precinct
    summary: Detective Miller questions Suspect Vance.
""".strip(),
        encoding="utf-8",
    )
    prose = "At the abandoned seaside convent, Sister Beatrice waved Detective Miller inside."
    (chapter / "draft_v1.md").write_text(prose, encoding="utf-8")
    (chapter / "validation_v1.json").write_text(json.dumps({"findings": []}), encoding="utf-8")

    def owner(root: Path, index: int) -> object:
        (root / "chapters" / "01" / "final.md").write_text(prose, encoding="utf-8")
        return {"accepted": True}

    result = prepare_creative_divergence_resolution(
        tmp_path,
        1,
        command_id="creative-1",
        decision="keep_and_reconcile",
        owner=owner,
    )

    payload = json.loads(result.path.read_text(encoding="utf-8"))
    assert result.accepted is True
    assert (chapter / "final.md").read_text(encoding="utf-8") == prose
    assert payload["canonical"] is False
    assert payload["status"] == "proposal_ready"
    assert payload["proposal_items"]
    assert all(item["canonical"] is False for item in payload["proposal_items"])
    assert {item["target_owner"] for item in payload["proposal_items"]} & {
        "realized_state",
        "realization_or_structure",
    }


def test_intentional_divergence_keeps_prose_without_upstream_proposals(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    prose = "Sister Beatrice appeared where the plan never expected her."
    (chapter / "draft_v1.md").write_text(prose, encoding="utf-8")
    (chapter / "validation_v1.json").write_text(
        json.dumps({"findings": [{"severity": "ERROR", "message": "unplanned character"}]}),
        encoding="utf-8",
    )

    def owner(root: Path, index: int) -> object:
        (root / "chapters" / "01" / "final.md").write_text(prose, encoding="utf-8")
        return {"accepted": True}

    result = prepare_creative_divergence_resolution(
        tmp_path,
        1,
        command_id="creative-2",
        decision="keep_intentional_divergence",
        owner=owner,
    )
    payload = json.loads(result.path.read_text(encoding="utf-8"))

    assert result.accepted is True
    assert payload["status"] == "acknowledged_intentional_divergence"
    assert payload["proposal_items"] == []


def test_revise_to_plan_preserves_candidate_and_does_not_accept(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "draft_v1.md").write_text("unexpected version", encoding="utf-8")

    result = prepare_creative_divergence_resolution(
        tmp_path,
        1,
        command_id="creative-3",
        decision="revise_to_plan",
    )

    assert result.accepted is False
    assert not (chapter / "final.md").exists()
    payload = json.loads(result.path.read_text(encoding="utf-8"))
    assert payload["canonical"] is False
    assert payload["route"] == "retry"

def test_plain_prose_without_scene_headings_is_not_misclassified_as_plan_divergence(tmp_path: Path) -> None:
    chapter = _chapter(tmp_path)
    (chapter / "outline.yaml").write_text(
        """
scope: chapter
scenes:
  - scene_id: scene_01
    pov_character: Detective Miller
    location: precinct
    summary: Miller questions Vance.
  - scene_id: scene_02
    pov_character: Detective Miller
    location: street
    summary: Miller follows a clue.
""".strip(),
        encoding="utf-8",
    )
    (chapter / "draft_v1.md").write_text(
        "Detective Miller questioned Suspect Vance, then followed the clue outside.",
        encoding="utf-8",
    )
    (chapter / "validation_v1.json").write_text(json.dumps({"findings": []}), encoding="utf-8")

    review = project_draft_review(tmp_path, 1)

    assert not any(
        item["classification"] == "plan_divergence"
        for item in review.creative_discoveries
    )

