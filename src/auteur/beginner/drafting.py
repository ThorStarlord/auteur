"""Candidate-only Chapter drafting for the Beginner product journey."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

import yaml

from auteur.bard import draft_chapter as bard_draft
from auteur.bible import StoryBible
from auteur.cli_handlers import handle_accept
from auteur.critic import ValidationReport
from auteur.identity import StoryIdentity, compile_to_blueprint
from auteur.llm import LLMClient
from auteur.pipeline.runner import _run_critics_via_runtime
from auteur.project import Project
from auteur.critic.base import parse_findings_yaml
from auteur.host_agent import (
    UNAVAILABLE,
    build_host_agent_request,
    load_host_agent_request,
    model_output_contract,
    validate_host_agent_response,
    write_host_agent_request,
    write_host_agent_response,
)

from .continuation import ContinuationState
from .literary_formalization import LiterarySourceManifest
from .persistence import _FilesystemLock


@dataclass(frozen=True)
class CandidateDraftResult:
    chapter_index: int
    draft_path: Path
    validation_path: Path
    validation_passed: bool


@dataclass(frozen=True)
class CandidateReviewResult:
    chapter_index: int
    draft_version: int
    draft_path: Path
    validation_path: Path
    candidate_sha256: str
    report: ValidationReport
    reused: bool


class _ChapterCriticResponseItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    critic: Literal["contract", "arc", "tension", "slop", "theme"]
    text: str


class _ChapterCriticResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    responses: list[_ChapterCriticResponseItem] = Field(min_length=5, max_length=5)

    @model_validator(mode="after")
    def require_each_critic_once(self) -> "_ChapterCriticResponse":
        names = [row.critic for row in self.responses]
        if len(set(names)) != 5:
            raise ValueError("response must contain each requested critic exactly once")
        return self


def _draft_version(path: Path) -> int:
    return int(path.stem.removeprefix("draft_v"))


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def outline_from_accepted_continuation(continuation: ContinuationState) -> dict[str, Any]:
    plan = continuation.chapter_plan
    if plan is None or not continuation.chapter_plan_accepted:
        raise ValueError("accept the Chapter 1 plan before drafting")
    if not continuation.scene_plans or not continuation.scene_plans_accepted:
        raise ValueError("accept the Chapter 1 scene plans before drafting")
    assert continuation.outline_proposal is not None
    outline_chapter = continuation.outline_proposal.chapters[0]
    source_outline = outline_chapter.source_cartographer_outline or {}
    scenes = []
    selected_source_contexts = []
    if continuation.outline_proposal.source_manifest_sha256 is not None:
        if (
            not outline_chapter.source_item_id
            or not outline_chapter.source_evidence
        ):
            raise ValueError("the accepted source-bound Outline has no selected source evidence")
        selected_source_contexts.append({
            "source_manifest_sha256": continuation.outline_proposal.source_manifest_sha256,
            "source_item_id": outline_chapter.source_item_id,
            "source_section_sha256": outline_chapter.source_section_sha256,
            "source_heading": outline_chapter.source_heading,
            "source_evidence": outline_chapter.source_evidence,
            "source_interpretation": outline_chapter.source_interpretation,
            "source_uncertainties": list(outline_chapter.source_uncertainties),
            "proposed_developments": list(outline_chapter.proposed_developments),
        })
    for scene in continuation.scene_plans:
        source_scene = scene.source_cartographer_scene or {}
        source_events = source_scene.get("key_events", [])
        key_events = list(scene.key_events)
        if not key_events and isinstance(source_events, list) and not scene.key_events_overridden:
            key_events = [event for event in source_events if isinstance(event, str)]
        if not key_events and not scene.key_events_overridden:
            key_events = [scene.important_change]
        scene_outline = {
                **source_scene,
                "scene_id": scene.scene_id,
                "pov_character": scene.pov,
                "location": scene.location or source_scene.get("location") or "",
                "summary": scene.purpose,
                "key_events": key_events,
                "character_state_changes": source_scene.get("character_state_changes", []),
                "arc_advancements": source_scene.get("arc_advancements", []),
                "estimated_tension": source_scene.get("estimated_tension"),
                "emotional_tone": scene.ending_state,
                "entry_state": scene.entry_state,
                "immediate_goal": scene.immediate_goal,
                "conflict": scene.conflict,
                "continuity_constraints": list(scene.continuity_constraints),
            }
        if scene.source_item_id is not None:
            source_context = {
                "source_manifest_sha256": scene.source_manifest_sha256,
                "source_item_id": scene.source_item_id,
                "source_section_sha256": scene.source_section_sha256,
                "source_heading": scene.source_heading,
                "source_evidence": scene.source_evidence,
                "source_interpretation": scene.source_interpretation,
                "source_uncertainties": list(scene.source_uncertainties),
                "proposed_developments": list(scene.proposed_developments),
            }
            scene_outline["studio_source_context"] = source_context
            source_key = (
                source_context["source_item_id"],
                source_context["source_heading"],
                source_context["source_section_sha256"],
            )
            if not any(
                (
                    selected["source_item_id"],
                    selected["source_heading"],
                    selected["source_section_sha256"],
                ) == source_key
                for selected in selected_source_contexts
            ):
                selected_source_contexts.append(source_context)
        scenes.append(scene_outline)
    result = {
        **source_outline,
        "scope": "chapter",
        "chapter_index": 1,
        "chapter_summary": plan.what_changes,
        "scenes": scenes,
        "arc_pushes": source_outline.get("arc_pushes", []),
        "contract_compliance": source_outline.get("contract_compliance", []),
        "expected_elements_touched": source_outline.get("expected_elements_touched", []),
        "forbidden_tropes_avoided": source_outline.get("forbidden_tropes_avoided", []),
        "estimated_chapter_tension": source_outline.get("estimated_chapter_tension"),
        "thematic_reinforcement": source_outline.get("thematic_reinforcement") or plan.reader_feels,
        "conflict_report": source_outline.get("conflict_report"),
    }
    if continuation.outline_proposal.source_manifest_sha256 is not None:
        result["studio_source_context"] = {
            "source_manifest_sha256": continuation.outline_proposal.source_manifest_sha256,
            "selected_sources": selected_source_contexts,
        }
    return result


def _project_for_candidate(project_root: Path) -> Project:
    identity_path = project_root / "story_identity.yaml"
    if not identity_path.is_file():
        raise FileNotFoundError("accepted Story Identity is required before Chapter 1 drafting")
    blueprint = compile_to_blueprint(StoryIdentity.from_yaml(identity_path))
    scratch_bible = StoryBible(project_root / ".auteur" / "beginner" / "draft_bible.json")
    return Project(project_root, blueprint, scratch_bible)


def _completed_result(project: Project, version: int) -> CandidateDraftResult | None:
    chapter_dir = project.chapter_dir(1)
    draft_path = chapter_dir / f"draft_v{version}.md"
    validation_path = chapter_dir / f"validation_v{version}.json"
    if not (draft_path.is_file() and validation_path.is_file()):
        return None
    meta_path = chapter_dir / f"{draft_path.stem}.meta.json"
    if meta_path.is_file():
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        expected = metadata.get("candidate_sha256")
        current = hashlib.sha256(draft_path.read_bytes()).hexdigest()
        if expected == current and metadata.get("status") != "validated":
            _write_json_atomic(
                meta_path,
                {
                    **metadata,
                    "status": "validated",
                    "validation_artifact": validation_path.name,
                },
            )
    report = ValidationReport.model_validate_json(validation_path.read_text(encoding="utf-8"))
    return CandidateDraftResult(1, draft_path, validation_path, report.passed)


def _draft_candidate_chapter_locked(
    project_root: Path,
    continuation: ContinuationState | None,
    *,
    llm: LLMClient,
    command_id: str,
) -> CandidateDraftResult:
    """Write one reviewable candidate and validation report, never accepted canon."""
    if not command_id or any(char in command_id for char in "/\\"):
        raise ValueError("command_id must be a non-empty path-safe identifier")
    if continuation is None or continuation.draft_handoff is None:
        raise ValueError("prepare the Chapter 1 draft before drafting")
    if continuation.stale:
        raise ValueError(continuation.stale_reason or "review stale continuation before drafting")

    project_root = Path(project_root)
    project = _project_for_candidate(project_root)
    outline = outline_from_accepted_continuation(continuation)
    with _FilesystemLock(project_root / ".auteur" / "beginner" / "chapter-review.lock"):
        project.write_outline(1, outline)

    receipt_path = project_root / ".auteur" / "beginner" / "drafting" / f"{command_id}.json"
    receipt: dict[str, Any] | None = None
    if receipt_path.is_file():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        version = int(receipt["draft_version"])
        completed = _completed_result(project, version)
        if completed is not None:
            if receipt.get("status") != "complete":
                _write_json_atomic(receipt_path, {**receipt, "status": "complete"})
            return completed
    else:
        version = project.next_draft_version(1)
        receipt = {
            "status": "started",
            "command_id": command_id,
            "chapter_index": 1,
            "draft_version": version,
            "source_fingerprint": continuation.draft_handoff.source_fingerprint,
        }
        _write_json_atomic(receipt_path, receipt)

    chapter_dir = project.chapter_dir(1)
    draft_path = chapter_dir / f"draft_v{version}.md"
    validation_path = chapter_dir / f"validation_v{version}.json"

    previous = sorted(
        (path for path in chapter_dir.glob("draft_v*.md") if _draft_version(path) < version),
        key=_draft_version,
    )
    prior_draft = previous[-1].read_text(encoding="utf-8") if previous else None
    prior_findings = None
    if previous:
        previous_version = _draft_version(previous[-1])
        previous_validation = chapter_dir / f"validation_v{previous_version}.json"
        if not previous_validation.is_file():
            raise RuntimeError(f"matching validation is missing for {previous[-1].name}")
        prior_findings = ValidationReport.model_validate_json(
            previous_validation.read_text(encoding="utf-8")
        ).findings

    if draft_path.is_file():
        prose = draft_path.read_text(encoding="utf-8")
    else:
        prose = bard_draft(
            outline=outline,
            bible=project.bible,
            blueprint=project.blueprint,
            chapter_index=1,
            llm=llm,
            prior_draft=prior_draft,
            findings=prior_findings,
        )
    with _FilesystemLock(project_root / ".auteur" / "beginner" / "chapter-review.lock"):
        if not draft_path.is_file():
            project.write_draft(1, version, prose)

        meta_path = chapter_dir / f"{draft_path.stem}.meta.json"
        from .post_draft import chapter_review_upstream_fingerprint

        upstream_fingerprint = chapter_review_upstream_fingerprint(project_root, 1)
        _write_json_atomic(
            meta_path,
            {
                "candidate_sha256": hashlib.sha256(draft_path.read_bytes()).hexdigest(),
                "upstream_fingerprint": upstream_fingerprint,
                "planning_fingerprint": continuation.draft_handoff.source_fingerprint,
                "status": "validation_pending",
            },
        )

    reviewed_bytes = draft_path.read_bytes()
    reviewed_sha256 = hashlib.sha256(reviewed_bytes).hexdigest()
    report = _run_critics_via_runtime(
        draft=reviewed_bytes.decode("utf-8"),
        outline=outline,
        blueprint=project.blueprint,
        bible=project.bible,
        chapter_index=1,
        iteration=version,
        llm=llm,
        report_dir=project_root / ".auteur" / "reasoning",
    )
    if draft_path.read_bytes() != reviewed_bytes:
        raise RuntimeError("Chapter draft changed while its critics were running; no review was saved")
    project.write_validation(1, version, report)
    _write_json_atomic(
        meta_path,
        {
            "candidate_sha256": reviewed_sha256,
            "upstream_fingerprint": upstream_fingerprint,
            "validation_artifact": validation_path.name,
            "reviewed_candidate_sha256": reviewed_sha256,
            "reviewed_upstream_fingerprint": upstream_fingerprint,
            "planning_fingerprint": continuation.draft_handoff.source_fingerprint,
            "status": "validated",
        },
    )
    _write_json_atomic(receipt_path, {**receipt, "status": "complete", "validation_passed": report.passed})
    return CandidateDraftResult(1, draft_path, validation_path, report.passed)


def _review_candidate_chapter_locked(
    project_root: Path,
    chapter_index: int,
    *,
    draft_version: int,
    candidate_sha256: str,
    llm: LLMClient,
) -> CandidateReviewResult:
    """Run the existing Chapter critics on the exact current Working draft."""
    if type(chapter_index) is not int or chapter_index < 1:
        raise ValueError("chapter_index must be positive")
    if type(draft_version) is not int or draft_version < 1:
        raise ValueError("draft_version must be positive")
    if not isinstance(candidate_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", candidate_sha256):
        raise ValueError("candidate_sha256 must be a lowercase SHA-256 digest")

    from .post_draft import chapter_review_upstream_fingerprint

    root = Path(project_root).resolve()
    project = Project.load(root)
    chapter_dir = project.chapter_dir(chapter_index)
    draft_path = chapter_dir / f"draft_v{draft_version}.md"
    if not draft_path.is_file():
        raise FileNotFoundError(f"Chapter draft does not exist: {draft_path.name}")
    drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version)
    if not drafts or drafts[-1] != draft_path:
        raise ValueError("only the latest Working Chapter draft can be reviewed")

    draft_bytes = draft_path.read_bytes()
    current_candidate_sha = hashlib.sha256(draft_bytes).hexdigest()
    if current_candidate_sha != candidate_sha256:
        raise ValueError("Chapter draft candidate changed; reload its current review before retrying")
    final_path = chapter_dir / "final.md"
    initial_final_bytes = final_path.read_bytes() if final_path.is_file() else None
    if initial_final_bytes == draft_bytes:
        raise ValueError("the latest Chapter draft is already accepted")

    metadata_path = draft_path.with_suffix(".meta.json")
    if not metadata_path.is_file():
        raise ValueError("Chapter draft has no source freshness metadata; prepare a fresh draft before review")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        raise ValueError("Chapter draft metadata is invalid")
    if metadata.get("status") == "validation_pending":
        raise ValueError("Chapter draft review is unavailable while its draft checks are running")
    if metadata.get("candidate_sha256") != current_candidate_sha:
        raise ValueError("Chapter draft metadata does not match its current bytes")
    import_source = metadata.get("import_source")
    if import_source is not None:
        from .chapter_generation import assert_import_source_current

        assert_import_source_current(root, import_source, current_candidate_sha)
    upstream_fingerprint = chapter_review_upstream_fingerprint(root, chapter_index)
    if metadata.get("upstream_fingerprint") != upstream_fingerprint:
        raise ValueError("Chapter draft is stale against the current story context")

    validation_path = chapter_dir / f"validation_v{draft_version}.json"
    if validation_path.is_file():
        if metadata.get("reviewed_candidate_sha256") == current_candidate_sha and (
            metadata.get("reviewed_upstream_fingerprint") == upstream_fingerprint
        ):
            report = ValidationReport.model_validate_json(validation_path.read_text(encoding="utf-8"))
            return CandidateReviewResult(
                chapter_index, draft_version, draft_path, validation_path,
                current_candidate_sha, report, True,
            )
        if metadata.get("reviewed_candidate_sha256") or metadata.get("reviewed_upstream_fingerprint"):
            raise ValueError("a different or stale review already exists for this draft version")
        # A report without its metadata commit marker is an interrupted write.
        # Re-run and replace it after currentness checks instead of trapping the author.

    outline_path = chapter_dir / "outline.yaml"
    if not outline_path.is_file():
        raise FileNotFoundError(f"Chapter outline does not exist: {outline_path}")
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    if not isinstance(outline, dict):
        raise ValueError("Chapter outline is invalid")

    report = _run_critics_via_runtime(
        draft=draft_bytes.decode("utf-8"),
        outline=outline,
        blueprint=project.blueprint,
        bible=project.bible,
        chapter_index=chapter_index,
        iteration=draft_version,
        llm=llm,
        report_dir=root / ".auteur" / "reasoning",
    )

    with _FilesystemLock(root / ".auteur" / "beginner" / "chapter-review.lock"):
        latest_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        latest_drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version)
        current_final_bytes = final_path.read_bytes() if final_path.is_file() else None
        if (
            hashlib.sha256(draft_path.read_bytes()).hexdigest() != current_candidate_sha
            or not latest_drafts
            or latest_drafts[-1] != draft_path
            or current_final_bytes != initial_final_bytes
            or current_final_bytes == draft_bytes
            or chapter_review_upstream_fingerprint(root, chapter_index) != upstream_fingerprint
            or not isinstance(latest_metadata, dict)
            or latest_metadata.get("candidate_sha256") != current_candidate_sha
            or latest_metadata.get("upstream_fingerprint") != upstream_fingerprint
            or latest_metadata.get("import_source") != import_source
        ):
            raise RuntimeError("Chapter or story context changed while its review was running")
        if import_source is not None:
            assert_import_source_current(root, import_source, current_candidate_sha)

        if (
            latest_metadata.get("reviewed_candidate_sha256") == current_candidate_sha
            and latest_metadata.get("reviewed_upstream_fingerprint") == upstream_fingerprint
            and validation_path.is_file()
        ):
            existing_report = ValidationReport.model_validate_json(
                validation_path.read_text(encoding="utf-8")
            )
            return CandidateReviewResult(
                chapter_index, draft_version, draft_path, validation_path,
                current_candidate_sha, existing_report, True,
            )

        _write_json_atomic(
            validation_path,
            report.model_dump(mode="json") if hasattr(report, "model_dump") else report,
        )
        _write_json_atomic(
            metadata_path,
            {
                **latest_metadata,
                "candidate_sha256": current_candidate_sha,
                "upstream_fingerprint": upstream_fingerprint,
                "validation_artifact": validation_path.name,
                "reviewed_candidate_sha256": current_candidate_sha,
                "reviewed_upstream_fingerprint": upstream_fingerprint,
                "status": "validated",
            },
        )
        if chapter_review_upstream_fingerprint(root, chapter_index) != upstream_fingerprint:
            raise RuntimeError("Chapter or story context changed while its review was being saved")
    return CandidateReviewResult(
        chapter_index, draft_version, draft_path, validation_path,
        current_candidate_sha, report, False,
    )


def review_candidate_chapter(project_root, chapter_index, *, draft_version, candidate_sha256, llm):
    root = Path(project_root).resolve()
    review_lock = root / ".auteur" / "beginner" / f"chapter-review-{chapter_index}-{draft_version}.lock"
    with _FilesystemLock(review_lock):
        return _review_candidate_chapter_locked(
            root, chapter_index, draft_version=draft_version,
            candidate_sha256=candidate_sha256, llm=llm,
        )


def prepare_candidate_chapter_review_host_agent(
    project_root, chapter_index, *, draft_version, candidate_sha256
) -> dict[str, Any]:
    """Prepare the existing five Chapter critics for an active host agent."""
    root = Path(project_root).resolve()
    if type(chapter_index) is not int or chapter_index < 1:
        raise ValueError("chapter_index must be positive")
    if type(draft_version) is not int or draft_version < 1:
        raise ValueError("draft_version must be positive")
    if not isinstance(candidate_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", candidate_sha256):
        raise ValueError("candidate_sha256 must be a lowercase SHA-256 digest")

    from .post_draft import chapter_review_upstream_fingerprint

    review_lock = root / ".auteur" / "beginner" / f"chapter-review-{chapter_index}-{draft_version}.lock"
    with (
        _FilesystemLock(review_lock),
        _FilesystemLock(root / ".auteur" / "beginner" / "chapter-review.lock"),
    ):
        project = Project.load(root)
        chapter_dir = project.chapter_dir(chapter_index)
        draft_path = chapter_dir / f"draft_v{draft_version}.md"
        if not draft_path.is_file():
            raise FileNotFoundError(f"Chapter draft does not exist: {draft_path.name}")
        drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version)
        if not drafts or drafts[-1] != draft_path:
            raise ValueError("only the latest Working Chapter draft can be reviewed")
        draft_bytes = draft_path.read_bytes()
        current_candidate_sha = hashlib.sha256(draft_bytes).hexdigest()
        if current_candidate_sha != candidate_sha256:
            raise ValueError("Chapter draft candidate changed; reload its current review before retrying")
        final_path = chapter_dir / "final.md"
        final_bytes = final_path.read_bytes() if final_path.is_file() else None
        if final_bytes == draft_bytes:
            raise ValueError("the latest Chapter draft is already accepted")
        metadata_path = draft_path.with_suffix(".meta.json")
        if not metadata_path.is_file():
            raise ValueError("Chapter draft has no source freshness metadata; prepare a fresh draft before review")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (not isinstance(metadata, dict) or metadata.get("status") == "validation_pending"
                or metadata.get("candidate_sha256") != current_candidate_sha):
            raise ValueError("Chapter draft metadata is invalid or its checks are still running")
        import_source = metadata.get("import_source")
        if import_source is not None:
            from .chapter_generation import assert_import_source_current

            assert_import_source_current(root, import_source, current_candidate_sha)
        upstream_fingerprint = chapter_review_upstream_fingerprint(root, chapter_index)
        if metadata.get("upstream_fingerprint") != upstream_fingerprint:
            raise ValueError("Chapter draft is stale against the current story context")
        if metadata.get("reviewed_candidate_sha256") or metadata.get("reviewed_upstream_fingerprint"):
            raise ValueError("a review already exists for this draft version")

        outline_path = chapter_dir / "outline.yaml"
        if not outline_path.is_file():
            raise FileNotFoundError(f"Chapter outline does not exist: {outline_path}")
        outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
        if not isinstance(outline, dict):
            raise ValueError("Chapter outline is invalid")

        from auteur.critic import arc, contract, slop, tension, theme

        kwargs = {
            "draft": draft_bytes.decode("utf-8"),
            "outline": outline,
            "blueprint": project.blueprint,
            "bible": project.bible,
            "chapter_index": chapter_index,
        }
        critics = []
        for name, module in (
            ("contract", contract), ("arc", arc), ("tension", tension),
            ("slop", slop), ("theme", theme),
        ):
            system, user = module.render(**kwargs)
            critics.append({
                "critic": name,
                "system": system,
                "user": user,
                "temperature": module.TEMPERATURE,
                "max_tokens": module.MAX_TOKENS,
            })

        request_payload = {
            "chapter_index": chapter_index,
            "draft_version": draft_version,
            "candidate_sha256": current_candidate_sha,
            "upstream_fingerprint": upstream_fingerprint,
            "accepted_final_sha256": hashlib.sha256(final_bytes).hexdigest() if final_bytes is not None else None,
            **({
                "import_source": import_source,
                "import_source_sha256": import_source["source_sha256"],
            } if import_source is not None else {}),
            "critics": critics,
        }
        request = build_host_agent_request(
            candidate_id=f"chapter-review:{chapter_index}:{draft_version}:{current_candidate_sha}:{upstream_fingerprint}",
            role="chapter-critic-review",
            system=(
                "Run each named Chapter critic independently using its supplied system and user prompt. "
                "Return one JSON object with a responses array containing exactly one object per critic, "
                "each with critic and text fields. Each text must be that critic's raw YAML output, "
                "including its top-level findings field. Do not combine or omit critics."
            ),
            user=json.dumps(request_payload, ensure_ascii=False),
            settings={"temperature": 0, "response_format": "json_object"},
            output_contract=model_output_contract(
                _ChapterCriticResponse, title="Auteur Chapter Critic Bundle"
            ),
        )
        folder = root / ".auteur" / "beginner" / "chapter-reviews" / request.request_sha256
        request_path = folder / "request.json"
        if not request_path.exists():
            write_host_agent_request(request_path, request)
        return {
            "status": "awaiting_host_agent",
            "request": load_host_agent_request(request_path).model_dump(),
            "candidate_sha256": current_candidate_sha,
            "upstream_fingerprint": upstream_fingerprint,
        }


def complete_candidate_chapter_review_host_agent(project_root, response_payload) -> CandidateReviewResult:
    """Validate an actual host-agent critic response and persist through Chapter review ownership."""
    root = Path(project_root).resolve()
    if not isinstance(response_payload, dict):
        raise ValueError("response must be a host-agent response object")
    request_sha = response_payload.get("request_sha256")
    if not isinstance(request_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", request_sha):
        raise ValueError("host-agent response has no valid request fingerprint")
    folder = root / ".auteur" / "beginner" / "chapter-reviews" / request_sha
    request_path = folder / "request.json"
    if not request_path.is_file():
        raise FileNotFoundError("Chapter critic request was not prepared for this Project")
    request = load_host_agent_request(request_path)
    response = validate_host_agent_response(request, response_payload)
    try:
        request_data = json.loads(request.user)
        chapter_index = request_data["chapter_index"]
        draft_version = request_data["draft_version"]
        candidate_sha256 = request_data["candidate_sha256"]
        upstream_fingerprint = request_data["upstream_fingerprint"]
        accepted_final_sha256 = request_data["accepted_final_sha256"]
        import_source = request_data.get("import_source")
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Chapter critic request contents are invalid") from exc
    try:
        answer = _ChapterCriticResponse.model_validate_json(response.text, strict=True)
    except ValueError as exc:
        raise ValueError("host-agent critic response does not satisfy the Chapter critic contract") from exc

    review_lock = root / ".auteur" / "beginner" / f"chapter-review-{chapter_index}-{draft_version}.lock"
    with (
        _FilesystemLock(review_lock),
        _FilesystemLock(root / ".auteur" / "beginner" / "chapter-review.lock"),
    ):
        from .post_draft import chapter_review_upstream_fingerprint

        project = Project.load(root)
        chapter_dir = project.chapter_dir(chapter_index)
        draft_path = chapter_dir / f"draft_v{draft_version}.md"
        metadata_path = draft_path.with_suffix(".meta.json")
        validation_path = chapter_dir / f"validation_v{draft_version}.json"
        if not draft_path.is_file() or not metadata_path.is_file():
            raise RuntimeError("Chapter or story context changed while its review was running")
        draft_bytes = draft_path.read_bytes()
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        latest_drafts = sorted(chapter_dir.glob("draft_v*.md"), key=_draft_version)
        final_path = chapter_dir / "final.md"
        final_bytes = final_path.read_bytes() if final_path.is_file() else None
        current_final_sha256 = hashlib.sha256(final_bytes).hexdigest() if final_bytes is not None else None
        current_upstream = chapter_review_upstream_fingerprint(root, chapter_index)
        if (not latest_drafts or latest_drafts[-1] != draft_path
                or hashlib.sha256(draft_bytes).hexdigest() != candidate_sha256
                or current_upstream != upstream_fingerprint
                or not isinstance(metadata, dict)
                or metadata.get("candidate_sha256") != candidate_sha256
                or metadata.get("upstream_fingerprint") != upstream_fingerprint
                or current_final_sha256 != accepted_final_sha256
                or metadata.get("import_source") != import_source
                or final_bytes == draft_bytes):
            raise RuntimeError("Chapter or story context changed while its review was running")
        if import_source is not None:
            from .chapter_generation import assert_import_source_current

            assert_import_source_current(root, import_source, candidate_sha256)

        if (validation_path.is_file()
                and metadata.get("reviewed_candidate_sha256") == candidate_sha256
                and metadata.get("reviewed_upstream_fingerprint") == upstream_fingerprint):
            report = ValidationReport.model_validate_json(validation_path.read_text(encoding="utf-8"))
            return CandidateReviewResult(
                chapter_index, draft_version, draft_path, validation_path,
                candidate_sha256, report, True,
            )

        response_path = folder / "response.json"
        if response_path.exists():
            saved = json.loads(response_path.read_text(encoding="utf-8"))
            if saved != response.model_dump():
                raise ValueError("a different host-agent response is already recorded for this request")
        else:
            write_host_agent_response(response_path, response)

        findings = []
        for row in answer.responses:
            findings.extend(parse_findings_yaml(row.text, critic_name=row.critic))
        if import_source is not None:
            assert_import_source_current(root, import_source, candidate_sha256)
        report = ValidationReport(
            chapter_index=chapter_index,
            iteration=draft_version,
            findings=findings,
            passed=not any(finding.severity == "error" for finding in findings),
        )
        _write_json_atomic(validation_path, report.model_dump(mode="json"))
        _write_json_atomic(
            metadata_path,
            {
                **metadata,
                "candidate_sha256": candidate_sha256,
                "upstream_fingerprint": upstream_fingerprint,
                "validation_artifact": validation_path.name,
                "reviewed_candidate_sha256": candidate_sha256,
                "reviewed_upstream_fingerprint": upstream_fingerprint,
                "review_executor": {
                    "backend": response.backend,
                    "runtime": response.runtime or UNAVAILABLE,
                    "model": response.model or UNAVAILABLE,
                    "request_sha256": request.request_sha256,
                },
                "status": "validated",
            },
        )
        if chapter_review_upstream_fingerprint(root, chapter_index) != upstream_fingerprint:
            raise RuntimeError("Chapter or story context changed while its review was being saved")
    return CandidateReviewResult(
        chapter_index, draft_version, draft_path, validation_path,
        candidate_sha256, report, False,
    )


def draft_candidate_chapter(project_root, continuation, *, llm, command_id):
    root = Path(project_root).resolve()
    command_fingerprint = hashlib.sha256(str(command_id).encode("utf-8")).hexdigest()
    lock = root / ".auteur" / "beginner" / f"chapter-generation-{command_fingerprint}.lock"
    with _FilesystemLock(lock):
        return _draft_candidate_chapter_locked(
            root, continuation, llm=llm, command_id=command_id
        )


def stage_studio_working_prose_draft(
    project_root: Path,
    outline: dict[str, Any],
    *,
    manifest: LiterarySourceManifest,
    source_manifest_path: Path,
    source_item_id: str,
    planning_fingerprint: str,
) -> Path:
    """Stage one Studio scene's exact working prose as a Chapter 1 draft candidate.

    The selected source is the Project's immutable Studio source-manifest sidecar. The
    imported-draft path records the manifest, item, scope and planning identity; acceptance
    remains with the existing Chapter owner and its acceptance checks.
    """
    root = Path(project_root).resolve()
    if manifest.scope != "book":
        raise ValueError("Studio working prose can be staged as a Chapter 1 draft only from a book-scope source snapshot")
    if not isinstance(planning_fingerprint, str) or not planning_fingerprint:
        raise ValueError("the accepted Chapter 1 planning identity is missing")
    if not (root / "blueprint.yaml").is_file():
        raise ValueError("create the Blueprint from accepted Story Identity before staging Studio working prose as a draft")
    item = next((candidate for candidate in manifest.items if candidate.item_id == source_item_id), None)
    if item is None:
        raise ValueError("the selected Studio working prose is no longer in the source snapshot")
    if item.canvas_item.kind != "scene":
        raise ValueError("only a Studio scene's working prose can be staged as a Chapter 1 draft")
    if not item.canvas_item.content.strip():
        raise ValueError("the selected Studio working prose is empty")
    manifest_path = Path(source_manifest_path)
    if manifest_path.is_symlink():
        raise ValueError("Studio source manifest must not be a symbolic link")
    resolved_manifest = manifest_path.resolve()
    if not resolved_manifest.is_relative_to(root) or not resolved_manifest.is_file():
        raise FileNotFoundError("Studio source manifest is missing or outside the Project")
    source_sha256 = hashlib.sha256(resolved_manifest.read_bytes()).hexdigest()
    project = Project.load(root)
    with _FilesystemLock(root / ".auteur" / "beginner" / "chapter-review.lock"):
        project.write_outline(1, outline)
    from .chapter_generation import stage_imported_chapter_revision

    return stage_imported_chapter_revision(
        root,
        1,
        item.canvas_item.content,
        import_run_id=f"studio-{manifest.manifest_sha256[:16]}-{item.item_id}",
        source_ref=resolved_manifest.relative_to(root).as_posix(),
        source_sha256=source_sha256,
        imported_content_sha256=item.content_sha256,
        extra_import_source={
            "source_kind": "studio_working_prose",
            "manifest_sha256": manifest.manifest_sha256,
            "canvas_id": manifest.canvas_id,
            "canvas_revision": manifest.canvas_revision,
            "scope": manifest.scope,
            "item_id": item.item_id,
            "item_title": item.canvas_item.title,
            "item_kind": item.canvas_item.kind,
            "item_content_sha256": item.content_sha256,
            "planning_fingerprint": planning_fingerprint,
        },
        planning_fingerprint=planning_fingerprint,
    )


def accept_beginner_chapter(project_root: Path, chapter_index: int) -> Any:
    """Delegate explicit acceptance through the existing chapter owner."""
    root = Path(project_root).resolve()
    lock = root / ".auteur" / "beginner" / "chapter-review.lock"
    with _FilesystemLock(lock):
        return _accept_beginner_chapter_locked(root, chapter_index)


def _accept_beginner_chapter_locked(project_root: Path, chapter_index: int) -> Any:
    identity_path = Path(project_root) / "story_identity.yaml"
    if not identity_path.is_file():
        raise FileNotFoundError("accepted Story Identity is required before Chapter acceptance")
    blueprint = compile_to_blueprint(StoryIdentity.from_yaml(identity_path))
    project = Project(Path(project_root), blueprint, StoryBible(Path(project_root) / "bible.json"))
    return handle_accept(project, chapter_index)
