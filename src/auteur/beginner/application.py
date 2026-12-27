"""Beginner journey orchestration for the vertical slice (Task 5).

BeginnerWorkspaceApplication coordinates the Task 1-3 building blocks: the
SessionEnvelope contract, the BeginnerSessionStore/CommandReceiptStore
durability layer, and the deterministic Mystery adapter behind the guidance
registry. It owns explicit journey commands plus milestone acceptance:

- select_working_option: autosave a selection without advancing the card.
  Selecting an already-answered card in an available stage renavigates to it
  and replaces the active working projection.
- continue_decision: advance to the next card once the current one is answered.
- open_milestone_review: open a whole-first review once every card in the
  stage is answered.
- reassess_guidance: recompute guidance from the current snapshot and refresh
  the recorded assumption basis (global digest plus a per-card digest map).
- acknowledge_tension: mark a recorded contradiction as acknowledged.
- open_revision / cancel_revision: explore inside an isolated revision
  snapshot; cancelling leaves the parent session unchanged and removes the
  orphaned revision snapshot.
- request_acceptance: stage-specific readiness validation that DEFERS the
  actual canonical mutation (kept for Task 4 compatibility; prefer accept_*).
- accept_story_direction: create the authoritative accepted direction record;
  never creates canonical StoryIdentity and never unlocks more than the next
  stage.
- accept_story_identity / accept_whole_story_structure: delegate the canonical
  promotion to the acceptance authority with same-command_id idempotency.
- accept_revised_*: accept an exploratory revision overlay as the new canonical
  milestone revision, preserving the previous version in provenance and
  staling downstream through the existing digest freshness propagation.

Authority-crossing flow (identity/structure/direction alike): the command
requires a caller-supplied ``command_id``; the receipt is begun BEFORE the
authority boundary is crossed; the domain promotion runs through
``AcceptanceRegistry.accept(..., command_id=...)`` so a completed command
replays its recorded result without re-invoking the owner; the session is
reconciled (acceptance reference appended, downstream unlocked, lifecycle to
COMPLETE); then the receipt completes with the domain result reference. A
failed promotion completes the receipt with a failure record and leaves the
previous canon untouched, so no partial write is possible. A retry that finds
an in-progress receipt but a completed authority record reconciles the session
without promoting twice (crash recovery).

Command envelope and idempotency: every existing-workspace journey command
accepts the common ``MutationCommand`` envelope (``workspace_id``,
``expected_session_version``, ``command_id``, ``payload``) either as a
``command=`` envelope or as individual keyword arguments (``command_id=`` plus
the usual fields, preserved for backward compatibility). When a ``command_id``
is supplied, the command runs through ``CommandReceiptStore``
begin/complete/replay: a retried ``command_id`` returns the recorded result
without double-apply, and a command already in progress is rejected. NOTE: the
persistence layer only whitelists ``create_workspace``/``promote_milestone``
receipt types and lives outside this task's edit scope, so journey commands
reuse the generic (durable, crash-safe) receipt mechanism with the
``create_workspace`` type label; direction acceptance (a session record, not a
canonical promotion) reuses the same label, while identity/structure
promotions use the whitelisted ``promote_milestone`` type with the matching
target milestone.

Lifecycle per stage is Working -> Review available -> Ready to accept, with
Canonical represented as COMPLETE plus a recorded acceptance reference for the
stage. The persisted session lifecycle mapping is ``WORKING`` (still
answering), ``BLOCKED`` (all answered but acceptance gated), ``COMPLETE``
(review available and ready to accept, or canonically accepted); locked stages
keep ``NOT_STARTED``. Availability (``AVAILABLE``/``LOCKED``) is never derived
from or mixed into lifecycle. Future stages stay availability-locked until
canonical work lands; ordinary navigation never blocks on tensions or stale
assumptions; only milestone acceptance readiness is gated by unresolved
blocking contradictions or materially stale assumptions.

Tension kinds: a non-recommended selection records a *blocking contradiction*
against guidance (must be acknowledged before acceptance); exploratory
divergence inside a revision records a *nonblocking authorial tension* (never
gates readiness, discarded with the revision on accept or cancel).

Application-owned journey state (answers, tensions, open reviews, the active
revision overlay, per-card digests, the acceptance log, cursor) lives in memory
and is mirrored to a ``journey.json`` sidecar next to ``session.json`` for
best-effort durability. The session envelope stays authoritative for
concurrency: every mutating command validates ``expected_session_version`` and
persists through ``BeginnerSessionStore.update``, so journey-sidecar writes
also advance ``session_version`` atomically and concurrent actors cannot
lost-update.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, cast

from ..acceptance import AcceptanceRegistry
from ..blueprint import Genre, LengthClass, StoryBlueprint
from ..identity import StoryIdentity
from ..llm import LLMClient
from ..story_design_packs.registry import get_design_pack_registry
from .architecture_analysis import (
    ArchitectureAnalyzer,
    DeterministicArchitectureAnalyzer,
    analysis_basis_fingerprint,
    add_author_component,
    choose_component_alternative,
    confirm_component,
    premise_fingerprint,
    reconcile_author_adjustments,
    rename_component,
    restore_component,
    set_component_role,
    suppress_component,
)
from .architecture_models import (
    ArchitectureActivation,
    ArchitectureCertainty,
    ArchitectureFacet,
    ArchitectureRole,
    NarrativeArchitectureAnalysis,
)
from .architecture_projection import build_story_orientation
from .composition import compose_mappings, reconcile_review_state
from .continuation import OutlineChapter, ScenePlan, accepted_milestone_fingerprint
from .continuation_workflow import (
    ContinuationTransitionError,
    accept_chapter_plan as accept_chapter_plan_transition,
    accept_outline as accept_outline_transition,
    accept_scene_plans as accept_scene_plans_transition,
    prepare_draft_handoff as prepare_draft_handoff_transition,
    propose_chapter_plan as propose_chapter_plan_transition,
    propose_outline as propose_outline_transition,
    prepare_source_derived_outline_request,
    propose_source_derived_outline,
    propose_scene_plans as propose_scene_plans_transition,
    revise_scene_plans as revise_scene_plans_transition,
    revise_outline as revise_outline_transition,
    reject_outline as reject_outline_transition,
    reopen_outline as reopen_outline_transition,
)
from .contracts import (
    AcceptedMilestoneReference,
    DecisionStage,
    LifecycleStatus,
    MutationCommand,
    RevisionRef,
    SessionEnvelope,
    StageAvailability,
    WorkingDecision,
    WorkingComposition,
    AuthorOverride,
    MappingReviewStatus,
    DimensionCategory,
    MappingDomainContext,
)
from .discovery import (
    DiscoveryRecommender,
    UnavailableDiscoveryRecommender,
    discovery_basis_fingerprint,
    host_agent_source_discovery_recommendation,
    prepare_host_agent_source_discovery_request,
)
from .discovery_models import DiscoveryRecommendationStatus
from .drafting import draft_candidate_chapter, outline_from_accepted_continuation
from .decision_inventory import structure_inventory_for
from .dimensions import (
    active_dimensions,
    add_author_dimension,
    composition_from_analysis,
    confirm_dimension,
    propose_dimensions,
    reject_dimension,
)
from .guidance import (
    BeginnerGuidance,
    QualificationStage,
    SemanticArea,
    _adapter_for,
    guidance_for,
    guidance_source_fingerprints,
    validate_inventory_for,
)
from .mapping import map_dimension, validate_author_override
from .persistence import (
    BeginnerConcurrencyError,
    BeginnerPersistenceError,
    BeginnerSessionStore,
    CommandReceipt,
    CommandReceiptStore,
    JsonObject,
    JsonValue,
    ReceiptAcquisition,
    _FilesystemLock,
    _atomic_write,
)
from .literary_formalization import (
    LiterarySourceManifest,
    load_literary_source,
    persist_literary_source,
    propose_source_organization,
    source_chapter_sections,
)
from .promotion import PromotionPreview, build_promotion_preview
from ..story_design_packs.models import PackProvenance
from .projections import (
    STAGE_ORDER,
    ReviewCardSummary,
    ReviewProjection,
    RevisionProjection,
    TensionView,
    WorkspaceProjection,
    build_workspace_projection,
    cards_for_stage,
    resolve_stage_lifecycle,
)


class BeginnerWorkspaceError(RuntimeError):
    """Raised when a journey command is invalid for the current workspace state."""


class LockedStageError(BeginnerWorkspaceError):
    """Raised when a command targets an availability-locked stage."""


@dataclass(frozen=True)
class SelectResult:
    """Outcome of select_working_option: saved in place, never advanced."""

    card_id: str
    selected_option: str
    saved: bool = True
    advanced: bool = False
    exploratory: bool = False
    session_version: int = 0


@dataclass(frozen=True)
class ContinueResult:
    """Outcome of continue_decision: advance or rest on review availability."""

    card_id: str
    advanced: bool
    review_available: bool
    session_version: int = 0


@dataclass(frozen=True)
class AcceptanceResult:
    """Readiness validation only; canonical mutation is deferred to Task 5."""

    stage: DecisionStage
    ready: bool
    accepted: bool = False
    deferred_to_task_5: bool = True
    review_available: bool = False
    blockers: tuple[str, ...] = ()


@dataclass(frozen=True)
class AcceptResult:
    """Outcome of an authority-crossing milestone acceptance.

    ``accepted`` is True only after the authority promotion succeeded AND the
    session was reconciled (acceptance reference persisted, downstream
    unlocked, receipt completed). A recorded failure carries ``accepted=False``
    with the domain error text; replaying it returns the same record without
    re-invoking the authority owner.
    """

    stage: DecisionStage
    accepted: bool
    revision: int = 0
    result_reference: dict[str, Any] | None = None
    session_version: int = 0
    error: str | None = None


# -- milestone authority mapping ------------------------------------------------
#
# Direction acceptance is a session record (never a canonical promotion), so it
# carries no receipt target milestone. Identity/structure acceptance delegates
# to the acceptance authority as a whitelisted ``promote_milestone`` receipt.

_MILESTONE_BY_STAGE: dict[DecisionStage, tuple[str, str | None]] = {
    DecisionStage.DISCOVER: ("story_direction", None),
    DecisionStage.STORY_IDENTITY: ("story_identity", "identity-accepted"),
    DecisionStage.STORY_STRUCTURE: ("whole_story_structure", "structure-accepted"),
}

_NEXT_STAGE: dict[DecisionStage, DecisionStage | None] = {
    DecisionStage.DISCOVER: DecisionStage.STORY_IDENTITY,
    DecisionStage.STORY_IDENTITY: DecisionStage.STORY_STRUCTURE,
    DecisionStage.STORY_STRUCTURE: None,
}

_ACCEPTABLE_MILESTONES = {"story_direction", "story_identity", "whole_story_structure"}


def _milestone_target(workspace_id: str, milestone_id: str) -> str:
    return f"beginner:{workspace_id}:{milestone_id}"


def _milestone_fingerprint(stage_answers: Mapping[str, str]) -> str:
    canonical = json.dumps(dict(sorted(stage_answers.items())), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _milestone_candidate(workspace_id: str, milestone_id: str, revision: int, fingerprint: str) -> str:
    return f"{workspace_id}:{milestone_id}:rev{revision}:{fingerprint[:16]}"


def _accepted_milestone_ids(session: SessionEnvelope) -> set[str]:
    return {reference.milestone_id for reference in session.accepted_milestones}


def _revision_from_candidate(candidate_id: str) -> int:
    for part in candidate_id.split(":"):
        if part.startswith("rev"):
            try:
                return max(1, int(part[3:]))
            except ValueError:
                continue
    return 1


class _BeginnerMilestoneOwner:
    """Pure in-slice acceptance owner for beginner milestone targets.

    Computes the acceptance result reference deterministically from the
    target/candidate pair without side effects, so a retried promotion that
    races a crash can never duplicate canonical state: the durable writes
    happen exactly once in the session reconcile and receipt completion steps.
    """

    def __init__(self, project_root: Path) -> None:
        self.project_root = Path(project_root)

    def can_accept(self, target_artifact_id: str) -> bool:
        return target_artifact_id.startswith("beginner:") and target_artifact_id.rsplit(":", 1)[-1] in (
            _ACCEPTABLE_MILESTONES
        )

    def recover(self, target_artifact_id: str, candidate_id: str) -> dict[str, Any] | None:
        """Reconstruct a completed composed acceptance without rewriting canon."""
        if not (target_artifact_id.endswith("story_identity") and candidate_id.startswith("composed:")):
            return None
        from ..provenance import ArtifactStore

        digest = candidate_id.split(":", 1)[1]
        candidate_path = self.project_root / ".auteur" / "beginner" / "candidates" / f"{digest}.yaml"
        canonical_path = self.project_root / "story_identity.yaml"
        if not candidate_path.is_file() or not canonical_path.is_file():
            return None
        if candidate_path.read_bytes() != canonical_path.read_bytes():
            return None
        metadata = ArtifactStore(self.project_root).status(canonical_path, "story_identity")
        if metadata.lifecycle.value != "accepted" or metadata.content_hash != ArtifactStore(self.project_root).content_hash(canonical_path):
            return None
        return {
            "artifact_id": target_artifact_id,
            "milestone": "story_identity",
            "revision": metadata.revision,
            "fingerprint": metadata.content_hash,
            "accepted": True,
            "canonical_artifact_id": metadata.artifact_id,
        }

    def accept(self, target_artifact_id: str, candidate_id: str, *, confirm: bool) -> dict[str, Any]:
        if not confirm:
            raise ValueError("beginner milestone acceptance requires explicit confirm")
        milestone = target_artifact_id.rsplit(":", 1)[-1]
        if milestone == "story_identity" and candidate_id.startswith("composed:"):
            from ..provenance import ArtifactStore

            candidate_path = self.project_root / ".auteur" / "beginner" / "candidates" / f"{candidate_id.split(':', 1)[1]}.yaml"
            if not candidate_path.is_file():
                raise ValueError("composed StoryIdentity candidate is missing")
            identity = StoryIdentity.from_yaml(candidate_path)
            diagnostics = identity.validate_identity()
            if any(getattr(item, "severity", None).value == "error" for item in diagnostics):
                raise ValueError("composed StoryIdentity failed domain validation")
            canonical_path = self.project_root / "story_identity.yaml"
            artifact_store = ArtifactStore(self.project_root)
            sidecar_path = artifact_store.sidecar_path("story_identity")
            previous_canon = canonical_path.read_bytes() if canonical_path.exists() else None
            previous_sidecar = sidecar_path.read_bytes() if sidecar_path.exists() else None
            temporary = canonical_path.with_suffix(".tmp")
            try:
                temporary.write_text(candidate_path.read_text(encoding="utf-8"), encoding="utf-8")
                temporary.replace(canonical_path)
                metadata = artifact_store.accept(
                    canonical_path,
                    "story_identity",
                    accepted_by="beginner-workspace",
                    rationale="Accepted composed Beginner Workspace StoryIdentity",
                    record_accepted_at=True,
                )
                if metadata is None:
                    raise ValueError("canonical StoryIdentity is archived")
            except Exception:
                if previous_canon is None:
                    canonical_path.unlink(missing_ok=True)
                else:
                    canonical_path.write_bytes(previous_canon)
                if previous_sidecar is None:
                    sidecar_path.unlink(missing_ok=True)
                else:
                    sidecar_path.parent.mkdir(parents=True, exist_ok=True)
                    sidecar_path.write_bytes(previous_sidecar)
                temporary.unlink(missing_ok=True)
                raise
            return {
                "artifact_id": target_artifact_id,
                "milestone": milestone,
                "revision": metadata.revision,
                "fingerprint": metadata.content_hash,
                "accepted": True,
                "canonical_artifact_id": metadata.artifact_id,
            }
        parts = candidate_id.split(":")
        fingerprint = parts[-1] if parts else ""
        return {
            "artifact_id": target_artifact_id,
            "milestone": milestone,
            "revision": _revision_from_candidate(candidate_id),
            "fingerprint": fingerprint,
            "accepted": True,
        }


_JOURNEY_FILENAME = "journey.json"


def _tension_id_for(card_id: str) -> str:
    return f"{card_id}:non-recommended-selection"


def _exploratory_tension_id_for(card_id: str) -> str:
    return f"{card_id}:exploratory-divergence"


# -- receipt record freeze/thaw -------------------------------------------------
#
# Records are JSON-safe dicts stored via CommandReceiptStore so a retried
# command_id replays the recorded result without double-apply.


def _freeze_select_result(result: SelectResult) -> dict[str, Any]:
    return {
        "kind": "select",
        "data": {
            "card_id": result.card_id,
            "selected_option": result.selected_option,
            "saved": result.saved,
            "advanced": result.advanced,
            "exploratory": result.exploratory,
            "session_version": result.session_version,
        },
    }


def _thaw_select_result(data: Mapping[str, Any]) -> SelectResult:
    return SelectResult(
        card_id=str(data["card_id"]),
        selected_option=str(data["selected_option"]),
        saved=bool(data["saved"]),
        advanced=bool(data["advanced"]),
        exploratory=bool(data["exploratory"]),
        session_version=int(data["session_version"]),
    )


def _freeze_continue_result(result: ContinueResult) -> dict[str, Any]:
    return {
        "kind": "continue",
        "data": {
            "card_id": result.card_id,
            "advanced": result.advanced,
            "review_available": result.review_available,
            "session_version": result.session_version,
        },
    }


def _thaw_continue_result(data: Mapping[str, Any]) -> ContinueResult:
    return ContinueResult(
        card_id=str(data["card_id"]),
        advanced=bool(data["advanced"]),
        review_available=bool(data["review_available"]),
        session_version=int(data["session_version"]),
    )


def _freeze_review(review: ReviewProjection) -> dict[str, Any]:
    return {
        "kind": "open_review",
        "data": {
            "stage": review.stage.value,
            "opened": review.opened,
            "review_available": review.review_available,
            "ready_to_accept": review.ready_to_accept,
            "blockers": list(review.blockers),
            "synthesis": review.synthesis,
            "card_summaries": [
                {
                    "card_id": summary.card_id,
                    "label": summary.label,
                    "question": summary.question,
                    "selected_option": summary.selected_option,
                    "recommendation": summary.recommendation,
                    "guidance_alignment": summary.guidance_alignment,
                    "evidence": list(summary.evidence),
                }
                for summary in review.card_summaries
            ],
        },
    }


def _thaw_review(data: Mapping[str, Any]) -> ReviewProjection:
    raw_summaries = data["card_summaries"]
    assert isinstance(raw_summaries, list)
    summaries = tuple(
        ReviewCardSummary(
            card_id=str(item["card_id"]),
            label=str(item["label"]),
            question=str(item["question"]),
            selected_option=None if item["selected_option"] is None else str(item["selected_option"]),
            recommendation=str(item["recommendation"]),
            guidance_alignment=str(item.get("guidance_alignment", "unanswered")),
            evidence=tuple(str(entry) for entry in item["evidence"]),
        )
        for item in raw_summaries
        if isinstance(item, dict)
    )
    raw_blockers = data["blockers"]
    assert isinstance(raw_blockers, list)
    return ReviewProjection(
        stage=DecisionStage(str(data["stage"])),
        opened=bool(data["opened"]),
        review_available=bool(data["review_available"]),
        ready_to_accept=bool(data["ready_to_accept"]),
        blockers=tuple(str(blocker) for blocker in raw_blockers),
        synthesis=str(data["synthesis"]),
        card_summaries=summaries,
    )


def _freeze_guidance(guidance: BeginnerGuidance) -> dict[str, Any]:
    return {"kind": "reassess", "data": guidance.model_dump(mode="json")}


def _thaw_guidance(data: Mapping[str, Any]) -> BeginnerGuidance:
    payload = cast(dict[str, Any], _restore_tuples(data))
    stage = payload["stage"]
    assert isinstance(stage, str)
    payload["stage"] = QualificationStage(stage)
    option_impacts = payload.get("option_impacts", {})
    assert isinstance(option_impacts, dict)
    for impact in option_impacts.values():
        assert isinstance(impact, dict)
        consequences = impact.get("narrative_consequences", ())
        assert isinstance(consequences, tuple)
        for consequence in consequences:
            assert isinstance(consequence, dict)
            semantic_area = consequence.get("semantic_area")
            assert isinstance(semantic_area, str)
            consequence["semantic_area"] = SemanticArea(semantic_area)
    return BeginnerGuidance.model_validate(payload)


def _restore_tuples(value: Any) -> Any:
    """Restore strict-model tuples from a JSON round-trip (lists back to tuples).

    Safe for the BeginnerGuidance tree, which has no genuine list fields:
    every list produced by ``model_dump(mode="json")`` was a tuple.
    """
    if isinstance(value, list):
        return tuple(_restore_tuples(item) for item in value)
    if isinstance(value, dict):
        return {key: _restore_tuples(item) for key, item in value.items()}
    return value


def _freeze_tension(view: TensionView) -> dict[str, Any]:
    return {
        "kind": "acknowledge",
        "data": {
            "tension_id": view.tension_id,
            "card_id": view.card_id,
            "detail": view.detail,
            "blocking": view.blocking,
            "acknowledged": view.acknowledged,
        },
    }


def _thaw_tension(data: Mapping[str, Any]) -> TensionView:
    return TensionView(
        tension_id=str(data["tension_id"]),
        card_id=str(data["card_id"]),
        detail=str(data["detail"]),
        blocking=bool(data["blocking"]),
        acknowledged=bool(data["acknowledged"]),
    )


def _freeze_revision(kind: str, revision: RevisionProjection) -> dict[str, Any]:
    return {
        "kind": kind,
        "data": {
            "active_revision_id": revision.active_revision_id,
            "is_exploration": revision.is_exploration,
            "at_risk_stages": [stage.value for stage in revision.at_risk_stages],
            "base_session_version": revision.base_session_version,
            "target_stage": revision.target_stage.value if revision.target_stage is not None else None,
        },
    }


def _thaw_revision(data: Mapping[str, Any]) -> RevisionProjection:
    raw_stages = data["at_risk_stages"]
    assert isinstance(raw_stages, list)
    raw_base = data["base_session_version"]
    raw_active = data["active_revision_id"]
    raw_target = data.get("target_stage")
    return RevisionProjection(
        active_revision_id=None if raw_active is None else str(raw_active),
        is_exploration=bool(data["is_exploration"]),
        at_risk_stages=tuple(DecisionStage(str(stage)) for stage in raw_stages),
        base_session_version=None if raw_base is None else int(raw_base),
        target_stage=None if raw_target is None else DecisionStage(str(raw_target)),
    )


def _freeze_acceptance(result: AcceptanceResult) -> dict[str, Any]:
    return {
        "kind": "request_acceptance",
        "data": {
            "stage": result.stage.value,
            "ready": result.ready,
            "accepted": result.accepted,
            "deferred_to_task_5": result.deferred_to_task_5,
            "review_available": result.review_available,
            "blockers": list(result.blockers),
        },
    }


def _thaw_acceptance(data: Mapping[str, Any]) -> AcceptanceResult:
    raw_blockers = data["blockers"]
    assert isinstance(raw_blockers, list)
    return AcceptanceResult(
        stage=DecisionStage(str(data["stage"])),
        ready=bool(data["ready"]),
        accepted=bool(data["accepted"]),
        deferred_to_task_5=bool(data["deferred_to_task_5"]),
        review_available=bool(data["review_available"]),
        blockers=tuple(str(blocker) for blocker in raw_blockers),
    )


def _freeze_accept(result: AcceptResult) -> dict[str, Any]:
    return {
        "kind": "accept",
        "data": {
            "stage": result.stage.value,
            "accepted": result.accepted,
            "revision": result.revision,
            "result_reference": result.result_reference,
            "session_version": result.session_version,
            "error": result.error,
        },
    }


def _thaw_accept(data: Mapping[str, Any]) -> AcceptResult:
    raw_reference = data.get("result_reference")
    if raw_reference is not None and not isinstance(raw_reference, dict):
        raise BeginnerWorkspaceError("command receipt mismatch for accept")
    raw_error = data.get("error")
    if raw_error is not None and not isinstance(raw_error, str):
        raise BeginnerWorkspaceError("command receipt mismatch for accept")
    return AcceptResult(
        stage=DecisionStage(str(data["stage"])),
        accepted=bool(data["accepted"]),
        revision=int(data["revision"]),
        result_reference=dict(raw_reference) if isinstance(raw_reference, dict) else None,
        session_version=int(data["session_version"]),
        error=raw_error,
    )


def _freeze_composition(composition: WorkingComposition) -> dict[str, Any]:
    return {"kind": "composition", "data": composition.model_dump(mode="json")}


def _thaw_composition(data: Mapping[str, Any]) -> WorkingComposition:
    return WorkingComposition.model_validate(data)


class BeginnerWorkspaceApplication:
    """Explicit journey commands over the beginner session and its stores."""

    def __init__(
        self,
        project_root: Path | str,
        workspace_id: str,
        *,
        authority_registry: AcceptanceRegistry | None = None,
        architecture_analyzer: ArchitectureAnalyzer | None = None,
        discovery_recommender: DiscoveryRecommender | None = None,
        drafting_client: LLMClient | None = None,
    ) -> None:
        self.session_store = BeginnerSessionStore(Path(project_root), workspace_id)
        self.receipt_store = CommandReceiptStore(Path(project_root), workspace_id)
        self.workspace_id = workspace_id
        self.architecture_analyzer = architecture_analyzer or DeterministicArchitectureAnalyzer()
        self.discovery_recommender = discovery_recommender or UnavailableDiscoveryRecommender()
        self.drafting_client = drafting_client
        if authority_registry is None:
            authority_registry = AcceptanceRegistry(Path(project_root))
            authority_registry.register(_BeginnerMilestoneOwner(Path(project_root)))
        self.authority = authority_registry
        self._journey_path = self.session_store.session_path.parent / _JOURNEY_FILENAME
        self._journey: dict[str, Any] = self._load_journey()

    # -- workspace lifecycle -------------------------------------------------

    def create_workspace(
        self,
        *,
        command_id: str,
        project_id: str,
        premise: str,
        guidance_genre: str = "mystery",
        literary_source: dict[str, Any] | None = None,
    ) -> SessionEnvelope:
        """Create a working session and recover only an exact interrupted intent."""
        _adapter_for(guidance_genre)
        source = (
            LiterarySourceManifest.model_validate_json(
                json.dumps(literary_source, ensure_ascii=False), strict=True
            )
            if literary_source is not None else None
        )
        operation_intent: JsonObject | None = (
            {
                "operation": "create_workspace",
                "project_id": project_id,
                "guidance_genre": guidance_genre,
                "premise_sha256": hashlib.sha256(premise.encode("utf-8")).hexdigest(),
                "literary_source_sha256": source.manifest_sha256,
            }
            if source is not None else None
        )
        creation_lock = self.session_store.session_path.parent / ".create-workspace.lock"
        with _FilesystemLock(creation_lock):
            receipt_path = self.receipt_store.receipt_path(command_id)
            if self.session_store.session_path.exists() and not receipt_path.exists():
                raise BeginnerPersistenceError(
                    f"session already exists at {self.session_store.session_path}"
                )
            acquisition = self.receipt_store.begin(
                command_id,
                command_type="create_workspace",
                operation_intent=operation_intent,
            )
            if acquisition.outcome == "completed_replay":
                return self.session_store.load()
            if acquisition.outcome == "existing_in_progress":
                existing = (
                    self.session_store.load()
                    if self.session_store.session_path.exists() else None
                )
                if existing is not None:
                    if (existing.project_id, existing.guidance_genre, existing.premise) != (
                        project_id, guidance_genre, premise
                    ):
                        raise BeginnerWorkspaceError("interrupted Project creation does not match this request")
                    stored_source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
                    expected_source_sha = (
                        operation_intent.get("literary_source_sha256")
                        if operation_intent is not None else None
                    )
                    if (stored_source.manifest_sha256 if stored_source else None) != expected_source_sha:
                        raise BeginnerWorkspaceError("interrupted Project source snapshot does not match this request")
                    self.receipt_store.recover_complete(
                        command_id,
                        command_type="create_workspace",
                        operation_intent=operation_intent,
                        result={"workspace_id": self.workspace_id, "session_version": existing.session_version},
                    )
                    return existing
                if source is None and operation_intent is not None:
                    raise BeginnerWorkspaceError("interrupted Project creation requires its original Studio snapshot")
                if source is not None:
                    persist_literary_source(self.session_store.workspace_root, self.workspace_id, source)
                session = SessionEnvelope.new(
                    project_id=project_id,
                    guidance_genre=guidance_genre,
                    premise=premise,
                )
                analysis = self.architecture_analyzer.analyze(
                    premise=premise,
                    source_provenance=self._available_dimension_sources(session),
                )
                session = session.model_copy(update={"architecture_analysis": analysis})
                session = session.model_copy(update={"working_composition": self._initial_composition(session)})
                saved = self.session_store.create(session)
                self._journey["basis_digest"] = self._current_digest(saved)
                self._save_journey()
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=operation_intent,
                    result={"workspace_id": self.workspace_id, "session_version": saved.session_version},
                )
                return saved
            if acquisition.outcome != "owner_claim":
                raise BeginnerWorkspaceError(f"command already in progress: {command_id}")
            try:
                if source is not None:
                    if source.canvas_id != self.workspace_id:
                        raise ValueError("Studio Canvas identity must match the working Project identity")
                    persist_literary_source(self.session_store.workspace_root, self.workspace_id, source)
                session = SessionEnvelope.new(
                    project_id=project_id,
                    guidance_genre=guidance_genre,
                    premise=premise,
                )
                analysis = self.architecture_analyzer.analyze(
                    premise=premise,
                    source_provenance=self._available_dimension_sources(session),
                )
                session = session.model_copy(update={"architecture_analysis": analysis})
                session = session.model_copy(update={"working_composition": self._initial_composition(session)})
                saved = self.session_store.create(session)
            except (BeginnerPersistenceError, ValueError):
                raise
            self._journey["basis_digest"] = self._current_digest(saved)
            self._save_journey()
            self.receipt_store.complete(
                acquisition,
                {"workspace_id": self.workspace_id, "session_version": saved.session_version},
            )
            return saved

    def continue_from_architecture(
        self,
        *,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        """Generate and persist Discovery from the current derived interpretation."""
        try:
            existing_receipt = self.receipt_store.load(command_id)
        except BeginnerPersistenceError:
            existing_receipt = None

        if existing_receipt is not None:
            if existing_receipt.status == "complete":
                return self.projection()
            intent = existing_receipt.operation_intent or {}
            session = self.session_store.load()
            recommendation = session.discovery_recommendation
            recovered_source = load_literary_source(
                self.session_store.workspace_root, self.workspace_id
            )
            recovered_source_digest = (
                recovered_source.manifest_sha256 if recovered_source is not None else None
            )
            if (
                intent.get("operation") == "continue_from_architecture"
                and recommendation is not None
                and recommendation.source_analysis_id == intent.get("source_analysis_id")
                and recommendation.source_basis_fingerprint == intent.get("discovery_basis_fingerprint")
                and intent.get("literary_source_sha256") == recovered_source_digest
            ):
                result = cast(
                    JsonValue,
                    {
                        "kind": "continue_architecture",
                        "data": {
                            "recommendation_id": recommendation.recommendation_id,
                        },
                    },
                )
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=existing_receipt.operation_intent,
                    result=result,
                )
                self._record_architecture_seen(
                    analysis_id=str(intent.get("source_analysis_id") or ""),
                    command_id=command_id,
                )
                return self.projection()
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        analysis = self._architecture_analysis(session)
        if analysis is None:
            raise BeginnerWorkspaceError("no narrative interpretation exists")
        if analysis.stale or not self._analysis_is_current(session):
            raise BeginnerWorkspaceError(
                "architecture analysis is stale; reanalyze the premise before continuing"
            )
        literary_source = None
        try:
            literary_source = load_literary_source(
                self.session_store.workspace_root, self.workspace_id
            )
        except (OSError, ValueError):
            raise BeginnerWorkspaceError(
                "the saved literary source could not be verified; restore a valid source snapshot before continuing"
            )
        source_digest = literary_source.manifest_sha256 if literary_source else None
        basis = discovery_basis_fingerprint(
            analysis,
            session.working_composition,
            session.guidance_genre,
            source_digest,
        )
        operation_payload = {
            "operation": "continue_from_architecture",
            "premise_fingerprint": premise_fingerprint(session.premise),
            "source_analysis_id": analysis.analysis_id,
            "analysis_basis_fingerprint": analysis_basis_fingerprint(analysis),
            "discovery_basis_fingerprint": basis,
            "literary_source_sha256": source_digest,
            "expected_session_version": expected_session_version,
        }
        encoded_operation = json.dumps(
            operation_payload,
            sort_keys=True,
            separators=(",", ":"),
        )
        operation_intent: JsonObject = {
            **operation_payload,
            "operation_fingerprint": hashlib.sha256(
                encoded_operation.encode("utf-8")
            ).hexdigest(),
        }
        acquisition = self.receipt_store.begin(
            command_id,
            command_type="create_workspace",
            operation_intent=operation_intent,
        )
        if acquisition.outcome == "completed_replay":
            return self.projection()
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        if session.discovery_recommendation is not None:
            recommendation = session.discovery_recommendation
        else:
            source_recommender = getattr(
                self.discovery_recommender, "recommend_from_literary_source", None
            )
            if literary_source is not None:
                if source_recommender is None:
                    recommendation = UnavailableDiscoveryRecommender(
                        "This configured Discovery provider cannot yet interpret selected literary sources."
                    ).recommend(
                        premise=session.premise,
                        analysis=analysis,
                        guidance_genre=session.guidance_genre,
                    )
                else:
                    recommendation = source_recommender(
                        premise=session.premise,
                        analysis=analysis,
                        source=literary_source,
                        composition=session.working_composition,
                        guidance_genre=session.guidance_genre,
                    )
            else:
                recommendation = self.discovery_recommender.recommend(
                    premise=session.premise,
                    analysis=analysis,
                    guidance_genre=session.guidance_genre,
                )
            recommendation = recommendation.model_copy(
                update={
                    "source_basis_fingerprint": basis,
                    "literary_source_manifest_sha256": source_digest,
                }
            )
            pending_supersedes = self._journey.get("pending_discovery_supersedes")
            if isinstance(pending_supersedes, str) and pending_supersedes:
                recommendation = recommendation.model_copy(
                    update={"supersedes_recommendation_id": pending_supersedes}
                )
            self.session_store.update(
                expected_session_version,
                lambda current: current.model_copy(
                    update={"discovery_recommendation": recommendation}
                ),
            )
        self._record_architecture_seen(
            analysis_id=analysis.analysis_id,
            command_id=command_id,
        )
        self.receipt_store.complete(
            acquisition,
            cast(
                JsonValue,
                {
                    "kind": "continue_architecture",
                    "data": {
                        "recommendation_id": recommendation.recommendation_id,
                    },
                },
            ),
        )
        return self.projection()

    def prepare_host_agent_source_discovery(
        self, *, expected_session_version: int, command_id: str
    ) -> dict[str, Any]:
        """Prepare an exact host-agent request when source Discovery has no configured executor."""
        from auteur.host_agent import write_host_agent_request

        if not isinstance(command_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", command_id):
            raise BeginnerWorkspaceError("command_id must be a non-empty path-safe identifier")
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        active = self._journey.get("active_revision")
        revision_discovery = (
            isinstance(active, dict)
            and active.get("target_stage") == DecisionStage.STORY_IDENTITY.value
        )
        recommendation = self._active_discovery_recommendation(session)
        if revision_discovery:
            if recommendation is not None and recommendation.status is not DiscoveryRecommendationStatus.UNAVAILABLE:
                raise BeginnerWorkspaceError(
                    "revision Discovery is available only before a working recommendation is prepared"
                )
        elif (
            recommendation is None
            or recommendation.status is not DiscoveryRecommendationStatus.UNAVAILABLE
        ):
            raise BeginnerWorkspaceError(
                "host-agent source Discovery is available only while the current source recommendation is unavailable"
            )
        analysis = self._active_architecture_analysis(session)
        premise = self._active_premise(session)
        if analysis is None or analysis.stale or not self._analysis_value_is_current(session, analysis, premise):
            raise BeginnerWorkspaceError(
                "architecture analysis is stale; reanalyze before preparing source Discovery"
            )
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            raise BeginnerWorkspaceError("the saved literary source could not be verified") from exc
        if source is None:
            raise BeginnerWorkspaceError("a selected literary source is required for this Discovery handoff")

        request = prepare_host_agent_source_discovery_request(
            workspace_id=self.workspace_id,
            command_id=command_id,
            expected_session_version=expected_session_version,
            premise=premise,
            analysis=analysis,
            source=source,
            composition=self._active_working_composition(session),
            guidance_genre=session.guidance_genre,
        )
        base = self.session_store.session_path.parent / "discovery" / "host_agent"
        request_folder = base / "requests" / request.request_sha256
        with _FilesystemLock(base / ".latest_request.lock"):
            request_path = request_folder / "request.json"
            if request_path.exists():
                from auteur.host_agent import load_host_agent_request

                existing = load_host_agent_request(request_path)
                if existing != request:
                    raise BeginnerPersistenceError(
                        "host-agent Discovery request identity conflicts with its persisted packet"
                    )
            else:
                write_host_agent_request(request_path, request)
            _atomic_write(
                base / "latest_request.json",
                json.dumps({"request_sha256": request.request_sha256}, indent=2) + "\n",
            )
        project_root = self.session_store.workspace_root.resolve()
        response_path = request_folder / "response.json"
        return {
            "workspace_id": self.workspace_id,
            "command_id": command_id,
            "expected_session_version": expected_session_version,
            "request_id": request.request_id,
            "candidate_id": request.candidate_id,
            "request_sha256": request.request_sha256,
            "request_path": request_path.resolve().relative_to(project_root).as_posix(),
            "response_path": response_path.resolve().relative_to(project_root).as_posix(),
        }

    def complete_host_agent_source_discovery(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        response_payload: dict[str, Any],
    ) -> WorkspaceProjection:
        """Serialize latest-request validation with competing host-agent Discovery requests."""
        base = self.session_store.session_path.parent / "discovery" / "host_agent"
        with _FilesystemLock(base / ".latest_request.lock"):
            return self._complete_host_agent_source_discovery_locked(
                expected_session_version=expected_session_version,
                command_id=command_id,
                response_payload=response_payload,
            )

    def _complete_host_agent_source_discovery_locked(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        response_payload: dict[str, Any],
    ) -> WorkspaceProjection:
        """Validate and persist a host-agent reading through the existing Discovery owner state."""
        from auteur.host_agent import (
            load_host_agent_request,
            validate_host_agent_response,
            write_host_agent_response,
        )

        if not isinstance(command_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", command_id):
            raise BeginnerWorkspaceError("command_id must be a non-empty path-safe identifier")
        if not isinstance(response_payload, dict):
            raise BeginnerWorkspaceError("host-agent response must be an object")
        base = self.session_store.session_path.parent / "discovery" / "host_agent"
        pointer_path = base / "latest_request.json"
        try:
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            request_sha256 = pointer["request_sha256"]
            if not isinstance(request_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", request_sha256):
                raise ValueError("invalid latest request pointer")
            request_folder = base / "requests" / request_sha256
            request = load_host_agent_request(request_folder / "request.json")
            response = validate_host_agent_response(request, response_payload)
        except (OSError, KeyError, TypeError, ValueError) as exc:
            supplied_sha = response_payload.get("request_sha256")
            target = (
                base / "requests" / supplied_sha
                if isinstance(supplied_sha, str) and re.fullmatch(r"[a-f0-9]{64}", supplied_sha)
                else base
            )
            _atomic_write(
                target / "rejected_response.json",
                json.dumps({"response": response_payload, "rejection": str(exc)}, ensure_ascii=False, indent=2) + "\n",
            )
            raise BeginnerWorkspaceError(str(exc)) from exc

        stale_response_path = request_folder / "stale_response.json"
        if request.role != "beginner_source_grounded_discovery":
            raise BeginnerWorkspaceError("the latest request is not a source-grounded Discovery request")
        if stale_response_path.is_file():
            raise BeginnerConcurrencyError("host-agent response was already refused as stale")
        settings = request.settings
        if (
            settings.get("workspace_id") != self.workspace_id
            or settings.get("expected_session_version") != expected_session_version
        ):
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("host-agent response belongs to a superseded Discovery request")

        session = self.session_store.load()
        active = self._journey.get("active_revision")
        revision_discovery = (
            isinstance(active, dict)
            and active.get("target_stage") == DecisionStage.STORY_IDENTITY.value
        )
        if session.session_version not in {
            expected_session_version,
            expected_session_version + 1,
        }:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("Project changed after source Discovery was prepared")
        analysis = self._active_architecture_analysis(session)
        premise = self._active_premise(session)
        composition = self._active_working_composition(session)
        if analysis is None or analysis.stale or not self._analysis_value_is_current(session, analysis, premise):
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("architecture analysis changed after source Discovery was prepared")
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("saved literary source changed after source Discovery was prepared") from exc
        if source is None:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("saved literary source is no longer available")
        basis = discovery_basis_fingerprint(
            analysis, composition, session.guidance_genre, source.manifest_sha256
        )
        if (
            source.manifest_sha256 != settings.get("source_manifest_sha256")
            or analysis.analysis_id != settings.get("source_analysis_id")
            or analysis_basis_fingerprint(analysis) != settings.get("analysis_basis_fingerprint")
            or basis != settings.get("discovery_basis_fingerprint")
        ):
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("source or Discovery basis changed after the request was prepared")
        try:
            recommendation = host_agent_source_discovery_recommendation(
                response_text=response.text,
                analysis=analysis,
                source=source,
                composition=composition,
                guidance_genre=session.guidance_genre,
            )
        except (TypeError, ValueError) as exc:
            _atomic_write(
                request_folder / "rejected_response.json",
                json.dumps({"response": response.model_dump(), "rejection": str(exc)}, ensure_ascii=False, indent=2) + "\n",
            )
            raise BeginnerWorkspaceError(str(exc)) from exc
        prior = self._active_discovery_recommendation(session)
        if prior is not None and prior.status is DiscoveryRecommendationStatus.UNAVAILABLE:
            recommendation = recommendation.model_copy(
                update={"supersedes_recommendation_id": prior.recommendation_id}
            )
        operation_intent: JsonObject = {
            "operation": "complete_host_agent_source_discovery",
            "request_sha256": request.request_sha256,
            "source_manifest_sha256": source.manifest_sha256,
            "discovery_basis_fingerprint": basis,
            "expected_session_version": expected_session_version,
        }
        response_digest = hashlib.sha256(
            json.dumps(response.model_dump(), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        operation_intent["response_sha256"] = response_digest
        try:
            prior_receipt = self.receipt_store.load(command_id)
        except BeginnerPersistenceError:
            prior_receipt = None
        if prior_receipt is not None and prior_receipt.status == "in_progress" and prior_receipt.operation_intent != operation_intent:
            raise BeginnerWorkspaceError(
                f"operation intent conflict for source Discovery command: {command_id}"
            )
        acquisition = self.receipt_store.begin(
            command_id,
            command_type="create_workspace",
            operation_intent=operation_intent,
        )
        if acquisition.outcome == "completed_replay":
            return self.projection()
        if acquisition.outcome == "existing_in_progress":
            if acquisition.operation_intent != operation_intent:
                raise BeginnerWorkspaceError(
                    f"operation intent conflict for source Discovery command: {command_id}"
                )
            active_recommendation = self._active_discovery_recommendation(session)
            if (
                active_recommendation is not None
                and active_recommendation.recommendation_id == recommendation.recommendation_id
                and session.session_version in {expected_session_version, expected_session_version + 1}
            ):
                if session.session_version == expected_session_version:
                    self.session_store.update(expected_session_version, lambda current: current)
                write_host_agent_response(request_folder / "response.json", response)
                _atomic_write(
                    request_folder / "result.json",
                    json.dumps(recommendation.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
                )
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=operation_intent,
                    result=cast(JsonValue, {"kind": "host_agent_source_discovery", "data": {"recommendation_id": recommendation.recommendation_id}}),
                )
                return self.projection()
            if (
                revision_discovery
                and active_recommendation is None
                and session.session_version == expected_session_version + 1
            ):
                assert isinstance(active, dict)
                active["discovery_recommendation"] = recommendation.model_dump(mode="json")
                self._journey["active_revision"] = active
                self._save_journey()
                write_host_agent_response(request_folder / "response.json", response)
                _atomic_write(
                    request_folder / "result.json",
                    json.dumps(recommendation.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
                )
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=operation_intent,
                    result=cast(JsonValue, {"kind": "host_agent_source_discovery", "data": {"recommendation_id": recommendation.recommendation_id}}),
                )
                return self.projection()
            raise BeginnerWorkspaceError(f"source Discovery command is already in progress: {command_id}")
        if session.session_version != expected_session_version:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("Project changed after source Discovery was prepared")
        if revision_discovery:
            if prior is not None and prior.status is not DiscoveryRecommendationStatus.UNAVAILABLE:
                _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
                raise BeginnerConcurrencyError("another Discovery result superseded this request")
        elif prior is None or prior.status is not DiscoveryRecommendationStatus.UNAVAILABLE:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("another Discovery result superseded this request")
        try:
            if revision_discovery:
                assert isinstance(active, dict)
                self.session_store.update(expected_session_version, lambda current: current)
                active["discovery_recommendation"] = recommendation.model_dump(mode="json")
                self._journey["active_revision"] = active
                self._save_journey()
            else:
                self.session_store.update(
                    expected_session_version,
                    lambda current: current.model_copy(update={"discovery_recommendation": recommendation}),
                )
        except BeginnerConcurrencyError:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise
        write_host_agent_response(request_folder / "response.json", response)
        _atomic_write(
            request_folder / "result.json",
            json.dumps(recommendation.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        )
        self.receipt_store.complete(
            acquisition,
            cast(JsonValue, {"kind": "host_agent_source_discovery", "data": {"recommendation_id": recommendation.recommendation_id}}),
        )
        return self.projection()

    # -- beginner story development continuation ----------------------------

    def _begin_continuation(self, command_id: str) -> ReceiptAcquisition | None:
        acquisition = self.receipt_store.begin(command_id, command_type="continuation")
        if acquisition.outcome == "completed_replay":
            return None
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")
        return acquisition

    def _complete_continuation(self, acquisition: ReceiptAcquisition, kind: str) -> None:
        self.receipt_store.complete(acquisition, cast(JsonValue, {"kind": kind, "data": {}}))

    def _run_continuation_transition(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        kind: str,
        transition,
    ) -> WorkspaceProjection:
        """Persist one pure continuation transition behind the existing command facade."""
        acquisition = self._begin_continuation(command_id)
        if acquisition is None:
            return self.projection()
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        if kind == "reopen_outline":
            chapter_dir = self.session_store.workspace_root / "chapters" / "01"
            if (chapter_dir / "final.md").is_file() or (
                chapter_dir.is_dir() and any(chapter_dir.glob("draft_v*.md"))
            ):
                raise BeginnerWorkspaceError(
                    "resolve the current Chapter 1 draft before reopening the accepted Outline"
                )
        current_outline = (
            session.continuation.outline_proposal
            if session.continuation is not None else None
        )
        if current_outline is not None and kind not in {"propose_outline", "reject_outline"}:
            try:
                source = load_literary_source(
                    self.session_store.workspace_root, self.workspace_id
                )
            except (OSError, ValueError) as exc:
                raise BeginnerWorkspaceError(
                    "the selected literary source snapshot could not be verified"
                ) from exc
            accepted_source_inputs = current_outline.accepted_inputs_fingerprint or (
                current_outline.source_fingerprint
                if current_outline.source_manifest_sha256 is None
                else ""
            )
            if (
                accepted_source_inputs
                != accepted_milestone_fingerprint(session.accepted_milestones)
                or (
                    current_outline.source_manifest_sha256 is not None
                    and (
                        source is None
                        or current_outline.source_manifest_sha256 != source.manifest_sha256
                    )
                )
            ):
                raise BeginnerWorkspaceError(
                    "the working Outline is stale; review a fresh proposal before continuing"
                )
        try:
            updated = transition(session)
        except (ContinuationTransitionError, OSError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc
        if updated != session.continuation:
            self.session_store.update(
                expected_session_version,
                lambda current: current.model_copy(update={"continuation": updated}),
            )
        self._complete_continuation(acquisition, kind)
        return self.projection()

    def propose_outline(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        """Prepare a derived whole-story outline proposal from accepted Structure."""
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="propose_outline",
            transition=lambda session: propose_outline_transition(
                session,
                workspace_id=self.workspace_id,
                identity_title=self._canonical_identity().title,
                project_root=self.session_store.workspace_root,
                source_manifest=load_literary_source(
                    self.session_store.workspace_root, self.workspace_id
                ),
                source_reading=(
                    session.discovery_recommendation.literary_source_reading
                    if session.discovery_recommendation is not None else None
                ),
            ),
        )

    def prepare_host_agent_source_outline(
        self, *, expected_session_version: int, command_id: str
    ) -> dict[str, Any]:
        """Prepare an optional Outline request for selected Book sources without Chapter divisions."""
        from auteur.host_agent import load_host_agent_request, write_host_agent_request

        if not isinstance(command_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", command_id):
            raise BeginnerWorkspaceError("command_id must be a non-empty path-safe identifier")
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        accepted_ids = {item.milestone_id for item in session.accepted_milestones}
        if not {"story_identity", "whole_story_structure"}.issubset(accepted_ids):
            raise BeginnerWorkspaceError("accept Story Identity and whole-story Structure before developing an Outline")
        if session.continuation is not None and session.continuation.outline_accepted:
            raise BeginnerWorkspaceError("reopen the accepted Outline before preparing a new proposal")
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            raise BeginnerWorkspaceError("the saved literary source could not be verified") from exc
        if source is None:
            raise BeginnerWorkspaceError("a selected literary source is required for this Outline handoff")
        if source.scope != "book":
            raise BeginnerWorkspaceError("source-derived Chapter organization requires a selected Book")
        if source_chapter_sections(source):
            raise BeginnerWorkspaceError(
                "use the existing source-division Outline path when the manuscript already has Chapter divisions"
            )
        recommendation = session.discovery_recommendation
        source_reading = recommendation.literary_source_reading if recommendation is not None else None
        if source_reading is not None and recommendation.literary_source_manifest_sha256 != source.manifest_sha256:
            raise BeginnerConcurrencyError("the source reading changed after the selected manuscript was saved")
        from .continuation_workflow import _accepted_structure_constraints

        request = prepare_source_derived_outline_request(
            workspace_id=self.workspace_id,
            command_id=command_id,
            expected_session_version=expected_session_version,
            author_intention=session.premise,
            identity=self._canonical_identity(),
            structure_constraints=_accepted_structure_constraints(session),
            accepted_inputs_fingerprint=accepted_milestone_fingerprint(session.accepted_milestones),
            source_manifest=source,
            source_reading=source_reading,
        )
        base = self.session_store.session_path.parent / "outline" / "host_agent"
        request_folder = base / "requests" / request.request_sha256
        with _FilesystemLock(base / ".latest_request.lock"):
            request_path = request_folder / "request.json"
            if request_path.exists():
                existing = load_host_agent_request(request_path)
                existing_identity = dict(existing.__dict__)
                proposed_identity = dict(request.__dict__)
                # Request timestamps are descriptive metadata, not identity. Reuse
                # the exact persisted packet when a browser/process retries the
                # same command after losing its local handoff state.
                existing_identity.pop("created_at", None)
                proposed_identity.pop("created_at", None)
                if existing_identity != proposed_identity:
                    raise BeginnerPersistenceError("source Outline request identity conflicts with its persisted packet")
                request = existing
            else:
                write_host_agent_request(request_path, request)
            _atomic_write(
                base / "latest_request.json",
                json.dumps({"request_sha256": request.request_sha256}, indent=2) + "\n",
            )
        project_root = self.session_store.workspace_root.resolve()
        return {
            "workspace_id": self.workspace_id,
            "command_id": command_id,
            "expected_session_version": expected_session_version,
            "request_id": request.request_id,
            "candidate_id": request.candidate_id,
            "request_sha256": request.request_sha256,
            "request_path": request_path.resolve().relative_to(project_root).as_posix(),
            "response_path": (request_folder / "response.json").resolve().relative_to(project_root).as_posix(),
        }

    def complete_host_agent_source_outline(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        response_payload: dict[str, Any],
    ) -> WorkspaceProjection:
        """Validate a staged source Outline and persist it through the existing Outline state owner."""
        base = self.session_store.session_path.parent / "outline" / "host_agent"
        with _FilesystemLock(base / ".latest_request.lock"):
            return self._complete_host_agent_source_outline_locked(
                expected_session_version=expected_session_version,
                command_id=command_id,
                response_payload=response_payload,
            )

    def _complete_host_agent_source_outline_locked(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        response_payload: dict[str, Any],
    ) -> WorkspaceProjection:
        from auteur.host_agent import (
            load_host_agent_request,
            validate_host_agent_response,
            write_host_agent_response,
        )
        from .continuation import HostAgentOutlineOutput

        if not isinstance(command_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", command_id):
            raise BeginnerWorkspaceError("command_id must be a non-empty path-safe identifier")
        if not isinstance(response_payload, dict):
            raise BeginnerWorkspaceError("host-agent response must be an object")
        base = self.session_store.session_path.parent / "outline" / "host_agent"
        try:
            pointer = json.loads((base / "latest_request.json").read_text(encoding="utf-8"))
            request_sha = pointer["request_sha256"]
            if not isinstance(request_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", request_sha):
                raise ValueError("invalid latest Outline request pointer")
            request_folder = base / "requests" / request_sha
            request = load_host_agent_request(request_folder / "request.json")
            response = validate_host_agent_response(request, response_payload)
        except (OSError, KeyError, TypeError, ValueError) as exc:
            supplied_sha = response_payload.get("request_sha256")
            target = (
                base / "requests" / supplied_sha
                if isinstance(supplied_sha, str) and re.fullmatch(r"[a-f0-9]{64}", supplied_sha)
                else base
            )
            _atomic_write(
                target / "rejected_response.json",
                json.dumps({"response": response_payload, "rejection": str(exc)}, ensure_ascii=False, indent=2) + "\n",
            )
            raise BeginnerWorkspaceError(str(exc)) from exc
        settings = request.settings
        if request.role != "beginner_source_derived_outline" or (
            settings.get("workspace_id") != self.workspace_id
            or settings.get("expected_session_version") != expected_session_version
        ):
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("host-agent response belongs to a superseded Outline request")
        session = self.session_store.load()
        if session.session_version not in {expected_session_version, expected_session_version + 1}:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("Project changed after source Outline was prepared")
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            raise BeginnerConcurrencyError("saved literary source changed after Outline preparation") from exc
        if source is None or source.manifest_sha256 != settings.get("source_manifest_sha256"):
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("saved literary source changed after Outline preparation")
        accepted_fingerprint = accepted_milestone_fingerprint(session.accepted_milestones)
        if accepted_fingerprint != settings.get("accepted_inputs_fingerprint"):
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("accepted Identity or Structure changed after Outline preparation")
        try:
            output = HostAgentOutlineOutput.model_validate_json(response.text)
            source_reading = (
                session.discovery_recommendation.literary_source_reading
                if session.discovery_recommendation is not None else None
            )
            next_continuation = propose_source_derived_outline(
                session,
                workspace_id=self.workspace_id,
                identity_title=self._canonical_identity().title,
                source_manifest=source,
                source_reading=source_reading,
                output=output,
            )
        except (ContinuationTransitionError, TypeError, ValueError) as exc:
            _atomic_write(
                request_folder / "rejected_response.json",
                json.dumps({"response": response.model_dump(), "rejection": str(exc)}, ensure_ascii=False, indent=2) + "\n",
            )
            raise BeginnerWorkspaceError(str(exc)) from exc
        proposal = next_continuation.outline_proposal
        assert proposal is not None
        response_digest = hashlib.sha256(
            json.dumps(response.model_dump(), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        operation_intent: JsonObject = {
            "operation": "complete_host_agent_source_outline",
            "request_sha256": request.request_sha256,
            "response_sha256": response_digest,
            "source_manifest_sha256": source.manifest_sha256,
            "accepted_inputs_fingerprint": accepted_fingerprint,
            "expected_session_version": expected_session_version,
        }
        acquisition = self.receipt_store.begin(
            command_id, command_type="create_workspace", operation_intent=operation_intent
        )
        if acquisition.outcome == "completed_replay":
            return self.projection()
        if acquisition.outcome == "existing_in_progress":
            current = session.continuation.outline_proposal if session.continuation else None
            if (
                current is not None
                and current.source_manifest_sha256 == source.manifest_sha256
                and current.accepted_inputs_fingerprint == accepted_fingerprint
                and current.chapters == output.chapters
                and current.proposal_rationale == output.proposal_rationale
                and session.session_version == expected_session_version + 1
            ):
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=operation_intent,
                    result=cast(JsonValue, {"kind": "host_agent_source_outline", "data": {"proposal_id": current.proposal_id}}),
                )
                return self.projection()
            raise BeginnerWorkspaceError(f"source Outline command is already in progress: {command_id}")
        if session.session_version != expected_session_version:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise BeginnerConcurrencyError("Project changed after source Outline was prepared")
        write_host_agent_response(request_folder / "response.json", response)
        _atomic_write(
            request_folder / "result.json",
            json.dumps(proposal.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        )
        try:
            self.session_store.update(
                expected_session_version,
                lambda current_session: current_session.model_copy(update={"continuation": next_continuation}),
            )
        except BeginnerConcurrencyError:
            _atomic_write(request_folder / "stale_response.json", json.dumps(response.model_dump(), ensure_ascii=False, indent=2) + "\n")
            raise
        self.receipt_store.complete(
            acquisition,
            cast(JsonValue, {"kind": "host_agent_source_outline", "data": {"proposal_id": proposal.proposal_id}}),
        )
        return self.projection()

    def accept_outline(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="accept_outline",
            transition=lambda session: accept_outline_transition(
                session.continuation,
                accepted_inputs_fingerprint=accepted_milestone_fingerprint(session.accepted_milestones),
                source_manifest=load_literary_source(
                    self.session_store.workspace_root, self.workspace_id
                ),
            ),
        )

    def revise_outline(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        chapters: list[dict[str, Any]],
    ) -> WorkspaceProjection:
        try:
            validated = tuple(OutlineChapter.model_validate(item) for item in chapters)
        except (TypeError, ValueError) as exc:
            raise BeginnerWorkspaceError(f"invalid Outline chapter edits: {exc}") from exc
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="revise_outline",
            transition=lambda session: revise_outline_transition(
                session.continuation,
                chapters=validated,
                source_manifest=load_literary_source(
                    self.session_store.workspace_root, self.workspace_id
                ),
                accepted_inputs_fingerprint=accepted_milestone_fingerprint(
                    session.accepted_milestones
                ),
            ),
        )

    def reject_outline(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="reject_outline",
            transition=lambda session: reject_outline_transition(session.continuation),
        )

    def reopen_outline(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="reopen_outline",
            transition=lambda session: reopen_outline_transition(session.continuation),
        )

    def propose_chapter_plan(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="propose_chapter_plan",
            transition=lambda session: propose_chapter_plan_transition(session.continuation),
        )

    def accept_chapter_plan(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="accept_chapter_plan",
            transition=lambda session: accept_chapter_plan_transition(session.continuation),
        )

    def propose_scene_plans(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="propose_scene_plans",
            transition=lambda session: propose_scene_plans_transition(session.continuation),
        )

    def accept_scene_plans(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="accept_scene_plans",
            transition=lambda session: accept_scene_plans_transition(session.continuation),
        )

    def revise_scene_plans(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        scene_plans: list[dict[str, Any]],
    ) -> WorkspaceProjection:
        try:
            proposals = tuple(ScenePlan.model_validate(scene) for scene in scene_plans)
        except (TypeError, ValueError) as exc:
            raise BeginnerWorkspaceError(f"invalid Scene proposal: {exc}") from exc
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="revise_scene_plans",
            transition=lambda session: revise_scene_plans_transition(
                session.continuation,
                scene_plans=proposals,
            ),
        )

    def prepare_draft_handoff(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        return self._run_continuation_transition(
            expected_session_version=expected_session_version,
            command_id=command_id,
            kind="prepare_draft_handoff",
            transition=lambda session: prepare_draft_handoff_transition(session.continuation),
        )

    def _chapter_generation_inputs(
        self, session: SessionEnvelope
    ) -> tuple[int, dict[str, Any], dict[str, Any]]:
        if not (self.session_store.workspace_root / "blueprint.yaml").is_file():
            raise BeginnerWorkspaceError(
                "create the Blueprint from accepted Story Identity before Chapter work; "
                "run `auteur blueprint seed story_identity.yaml --output blueprint.yaml`"
            )
        continuation = session.continuation
        if (
            continuation is None
            or continuation.stale
            or not continuation.outline_accepted
            or not continuation.chapter_plan_accepted
            or not continuation.scene_plans_accepted
            or continuation.draft_handoff is None
            or continuation.draft_handoff.status != "ready"
        ):
            raise BeginnerWorkspaceError(
                "accept the Chapter and Scene plans and prepare a current draft handoff first"
            )
        handoff = continuation.draft_handoff
        if handoff.chapter_index != 1:
            raise BeginnerWorkspaceError("the Beginner continuation currently hands off Chapter 1")
        if (
            continuation.chapter_plan is None
            or continuation.chapter_plan.chapter_index != handoff.chapter_index
            or continuation.outline_proposal is None
            or not continuation.outline_proposal.chapters
            or continuation.outline_proposal.chapters[0].chapter_index != handoff.chapter_index
        ):
            raise BeginnerWorkspaceError("accepted Chapter planning does not match the draft handoff")
        handoff_inputs = handoff.accepted_inputs_fingerprint or (
            handoff.source_fingerprint if handoff.source_manifest_sha256 is None else ""
        )
        if handoff_inputs != accepted_milestone_fingerprint(session.accepted_milestones):
            raise BeginnerWorkspaceError(
                "Accepted upstream inputs changed after the drafting handoff; review continuation before drafting."
            )
        if handoff.source_manifest_sha256 is not None:
            try:
                source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
            except (OSError, ValueError) as exc:
                raise BeginnerWorkspaceError("The selected literary source could not be verified.") from exc
            if source is None or source.manifest_sha256 != handoff.source_manifest_sha256:
                raise BeginnerWorkspaceError("The selected literary source changed after the drafting handoff.")
        required_inputs = {
            "story_identity",
            "whole_story_structure",
            "outline",
            "chapter_plan",
            "scene_plan",
        }
        if not required_inputs.issubset(handoff.accepted_inputs):
            raise BeginnerWorkspaceError("the draft handoff is missing accepted Chapter planning inputs")
        milestone_ids = {reference.milestone_id for reference in session.accepted_milestones}
        if not {"story_identity", "whole_story_structure"}.issubset(milestone_ids):
            raise BeginnerWorkspaceError(
                "accepted Story Identity and whole-story Structure are required before Chapter drafting"
            )
        try:
            outline = outline_from_accepted_continuation(continuation)
        except ValueError as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc
        source = {
            "kind": "beginner_accepted_continuation",
            "workspace_id": self.workspace_id,
            "handoff_source_fingerprint": handoff.source_fingerprint,
            "continuation_fingerprint": accepted_milestone_fingerprint(
                [
                    self.workspace_id,
                    handoff.source_fingerprint,
                    continuation.model_dump(mode="json"),
                ]
            ),
            "accepted_inputs": list(handoff.accepted_inputs),
            "accepted_milestones": [
                reference.model_dump(mode="json")
                for reference in session.accepted_milestones
            ],
            "source_cartographer_outline": (
                continuation.outline_proposal.chapters[0].source_cartographer_outline
                if continuation.outline_proposal.chapters
                else None
            ),
        }
        return handoff.chapter_index, outline, source

    def seed_blueprint(
        self, *, expected_session_version: int, command_id: str
    ) -> WorkspaceProjection:
        """Create the missing derived Blueprint through Auteur's existing CLI owner."""
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        accepted = {item.milestone_id for item in session.accepted_milestones}
        if not {"story_identity", "whole_story_structure"}.issubset(accepted):
            raise BeginnerWorkspaceError(
                "accept Story Identity and Whole-Story Structure before creating the Blueprint"
            )

        root = self.session_store.workspace_root
        identity_path = root / "story_identity.yaml"
        blueprint_path = root / "blueprint.yaml"
        if blueprint_path.exists():
            raise BeginnerWorkspaceError(
                "blueprint.yaml already exists; the existing Blueprint was preserved"
            )
        if not identity_path.is_file():
            raise BeginnerWorkspaceError("accepted Story Identity file is missing")

        from ..provenance import ArtifactStore

        artifacts = ArtifactStore(root)
        identity_status = artifacts.status(identity_path, "story_identity")
        if (
            identity_status.lifecycle.value != "accepted"
            or identity_status.content_hash != artifacts.content_hash(identity_path)
        ):
            raise BeginnerWorkspaceError(
                "Story Identity is not current accepted content; review it before creating the Blueprint"
            )

        acquisition = self._begin_continuation(command_id)
        if acquisition is None:
            return self.projection()
        temporary_path: Path | None = None
        linked_by_us = False
        try:
            with tempfile.NamedTemporaryFile(
                prefix=".blueprint-seed-",
                suffix=".yaml",
                dir=root,
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)

            source_hash = hashlib.sha256(identity_path.read_bytes()).hexdigest()
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "auteur.cli",
                    "blueprint",
                    "seed",
                    str(identity_path),
                    "--output",
                    str(temporary_path),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            if result.returncode != 0 or not temporary_path.is_file():
                detail = (result.stderr or result.stdout or "Blueprint seeding failed").strip()
                raise BeginnerWorkspaceError(detail)
            if hashlib.sha256(identity_path.read_bytes()).hexdigest() != source_hash:
                raise BeginnerWorkspaceError(
                    "accepted Story Identity changed during Blueprint creation; retry from current content"
                )

            try:
                os.link(temporary_path, blueprint_path)
                linked_by_us = True
            except FileExistsError:
                if blueprint_path.read_bytes() != temporary_path.read_bytes():
                    raise BeginnerWorkspaceError(
                        "blueprint.yaml was created concurrently with different content; existing Blueprint preserved"
                    )
            StoryBlueprint.from_yaml(blueprint_path)
        except Exception as exc:
            if linked_by_us:
                blueprint_path.unlink(missing_ok=True)
            self.receipt_store.complete(
                acquisition,
                cast(
                    JsonValue,
                    {"kind": "seed_blueprint", "data": {"error": str(exc)}},
                ),
            )
            if isinstance(exc, BeginnerWorkspaceError):
                raise
            raise BeginnerWorkspaceError(f"could not create Blueprint: {exc}") from exc
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        self.receipt_store.complete(
            acquisition,
            cast(
                JsonValue,
                {
                    "kind": "seed_blueprint",
                    "data": {
                        "identity_sha256": source_hash,
                        "blueprint_sha256": hashlib.sha256(blueprint_path.read_bytes()).hexdigest(),
                    },
                },
            ),
        )
        return self.projection()

    def prepare_host_agent_chapter_generation(
        self, *, expected_session_version: int, command_id: str
    ) -> Any:
        """Prepare the existing Chapter owner's request from accepted continuation state."""
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        chapter_index, outline, source = self._chapter_generation_inputs(session)
        from .chapter_generation import prepare_chapter_generation

        try:
            return prepare_chapter_generation(
                self.session_store.workspace_root,
                chapter_index,
                command_id=command_id,
                planning_outline=outline,
                planning_source=source,
                allow_empty_initial_bible=True,
            )
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc

    def prepare_host_agent_chapter_structure(
        self, *, expected_session_version: int
    ) -> Any:
        """Project current accepted Beginner plans as unaccepted owner artifacts."""
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        chapter_index, outline, source = self._chapter_generation_inputs(session)
        from .chapter_generation import prepare_chapter_structure_projection

        try:
            return prepare_chapter_structure_projection(
                self.session_store.workspace_root,
                chapter_index,
                planning_outline=outline,
                planning_source=source,
            )
        except (FileExistsError, OSError, RuntimeError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc

    def prepare_host_agent_chapter_drafting(
        self, *, expected_session_version: int, command_id: str
    ) -> Any:
        """Prepare Chapter-owner inputs and its exact host-agent request together."""
        from .chapter_generation import _safe_command_id

        try:
            command_id = _safe_command_id(command_id)
        except ValueError as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        chapter_index, outline, source = self._chapter_generation_inputs(session)
        from .chapter_generation import (
            prepare_chapter_generation,
            prepare_chapter_structure_projection,
        )
        try:
            literary_source = load_literary_source(
                self.session_store.workspace_root, self.workspace_id
            )
            prepare_chapter_structure_projection(
                self.session_store.workspace_root,
                chapter_index,
                planning_outline=outline,
                planning_source=source,
            )
            return prepare_chapter_generation(
                self.session_store.workspace_root,
                chapter_index,
                command_id=command_id,
                planning_outline=outline,
                planning_source=source,
                allow_empty_initial_bible=True,
                literary_source=(
                    literary_source.model_dump(mode="json") if literary_source else None
                ),
            )
        except (FileExistsError, FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc

    def complete_host_agent_chapter_generation(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        response_payload: dict[str, Any],
    ) -> Any:
        """Submit the actual Chapter owner's response against current accepted planning."""
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        from .chapter_generation import (
            complete_chapter_generation,
            replay_completed_chapter_generation,
        )
        try:
            literary_source = load_literary_source(
                self.session_store.workspace_root, self.workspace_id
            )
            literary_source_data = (
                literary_source.model_dump(mode="json") if literary_source else None
            )
            replay = replay_completed_chapter_generation(
                self.session_store.workspace_root,
                1,
                command_id=command_id,
                response_payload=response_payload,
                literary_source=literary_source_data,
            )
            if replay is not None:
                return replay
            chapter_index, outline, source = self._chapter_generation_inputs(session)
            return complete_chapter_generation(
                self.session_store.workspace_root,
                chapter_index,
                command_id=command_id,
                response_payload=response_payload,
                planning_outline=outline,
                planning_source=source,
                literary_source=literary_source_data,
            )
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc

    def draft_chapter_one(self, *, expected_session_version: int, command_id: str) -> WorkspaceProjection:
        """Generate one reviewable Chapter 1 candidate without accepting it."""
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        if self.drafting_client is None:
            raise BeginnerWorkspaceError(
                "Chapter drafting needs an LLM provider. Restart Auteur with a configured provider."
            )
        continuation = session.continuation
        if continuation is not None and continuation.draft_handoff is not None:
            current_fingerprint = accepted_milestone_fingerprint(session.accepted_milestones)
            handoff = continuation.draft_handoff
            handoff_inputs = handoff.accepted_inputs_fingerprint or (
                handoff.source_fingerprint if handoff.source_manifest_sha256 is None else ""
            )
            if handoff_inputs != current_fingerprint:
                raise BeginnerWorkspaceError(
                    "Accepted upstream inputs changed after the drafting handoff; review continuation before drafting."
                )
            if continuation.draft_handoff.source_manifest_sha256 is not None:
                try:
                    source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
                except (OSError, ValueError) as exc:
                    raise BeginnerWorkspaceError("The selected literary source could not be verified.") from exc
                if source is None or source.manifest_sha256 != continuation.draft_handoff.source_manifest_sha256:
                    raise BeginnerWorkspaceError("The selected literary source changed after the drafting handoff.")
        try:
            draft_candidate_chapter(
                self.session_store.workspace_root,
                session.continuation,
                llm=self.drafting_client,
                command_id=command_id,
            )
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc
        return self.projection()

    def stage_studio_working_prose_draft(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        source_item_id: str,
    ) -> WorkspaceProjection:
        """Stage selected Studio working prose as a Chapter 1 working draft.

        This uses the existing accepted Chapter 1 planning handoff and imported-draft
        owner. It never accepts the draft and leaves the acceptance decision to the
        existing Chapter acceptance path.
        """
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        if not isinstance(source_item_id, str) or not source_item_id:
            raise BeginnerWorkspaceError("source_item_id must be a non-empty string")
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            raise BeginnerWorkspaceError("The selected Studio source snapshot could not be verified.") from exc
        if source is None:
            raise BeginnerWorkspaceError("This Project has no Studio source snapshot to carry into a draft.")
        if source.canvas_id != self.workspace_id:
            raise BeginnerWorkspaceError("The Studio source snapshot does not belong to this Project.")
        if source.scope != "book":
            raise BeginnerWorkspaceError(
                "Studio working prose can be staged as a Chapter 1 draft only from a book-scope source snapshot."
            )
        chapter_index, outline, source_handoff = self._chapter_generation_inputs(session)
        if chapter_index != 1:
            raise BeginnerWorkspaceError("Studio working prose staging currently supports Chapter 1 only.")
        root = self.session_store.workspace_root
        if (root / "chapters" / "01" / "final.md").is_file() or (
            session.continuation is not None and session.continuation.draft_status == "accepted"
        ):
            raise BeginnerWorkspaceError(
                "Chapter 1 is already accepted; use the existing revision path for accepted prose."
            )
        source_path = (
            root / ".auteur" / "beginner" / "workspaces" / self.workspace_id / "literary-source.json"
        )
        try:
            from .drafting import stage_studio_working_prose_draft

            stage_studio_working_prose_draft(
                root,
                outline,
                manifest=source,
                source_manifest_path=source_path,
                source_item_id=source_item_id,
                planning_fingerprint=source_handoff["handoff_source_fingerprint"],
            )
        except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc
        return self.projection()

    def _record_architecture_seen(self, *, analysis_id: str, command_id: str) -> None:
        seen = list(self._journey.get("architecture_seen") or [])
        if not any(
            isinstance(entry, dict)
            and entry.get("analysis_id") == analysis_id
            and entry.get("command_id") == command_id
            for entry in seen
        ):
            seen.append(
                {
                    "analysis_id": analysis_id,
                    "command_id": command_id,
                }
            )
            self._journey["architecture_seen"] = seen
        self._journey["pending_discovery_supersedes"] = None
        self._save_journey()

    def select_story_direction(
        self,
        *,
        direction_id: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        """Select one current Discovery direction without crossing the Identity boundary."""
        session = self.session_store.load()
        active = self._journey.get("active_revision")
        revision_discovery = (
            isinstance(active, dict)
            and active.get("target_stage") == DecisionStage.STORY_IDENTITY.value
        )
        in_progress = None
        try:
            in_progress = self.receipt_store.load(command_id)
        except BeginnerPersistenceError:
            pass
        if in_progress is None or in_progress.status != "in_progress":
            self._check_version(session, expected_session_version)
        elif not revision_discovery or session.session_version not in {
            expected_session_version,
            expected_session_version + 1,
        }:
            raise BeginnerConcurrencyError("Project changed during Story Direction selection")
        recommendation = self._active_discovery_recommendation(session)
        if recommendation is None or recommendation.status is DiscoveryRecommendationStatus.UNAVAILABLE:
            raise BeginnerWorkspaceError("no current rich Discovery direction is available")
        analysis = self._active_architecture_analysis(session)
        premise = self._active_premise(session)
        if (
            analysis is None
            or recommendation.source_analysis_id != analysis.analysis_id
            or not self._analysis_value_is_current(session, analysis, premise)
        ):
            raise BeginnerWorkspaceError("cannot select a direction from stale narrative interpretation")
        if recommendation.source_basis_fingerprint != discovery_basis_fingerprint(
            analysis,
            self._active_working_composition(session),
            session.guidance_genre,
            self._current_source_digest(),
        ):
            raise BeginnerWorkspaceError("Discovery recommendation is stale; regenerate it before selection")
        current_source = load_literary_source(
            self.session_store.workspace_root, self.workspace_id
        )
        if current_source is not None:
            self._validate_source_reading(recommendation, current_source)
        try:
            recommendation.direction(direction_id)
        except KeyError as exc:
            raise BeginnerWorkspaceError(f"unknown Discovery direction: {direction_id}") from exc

        operation_intent: JsonObject = {
            "operation": "select_story_direction",
            "direction_id": direction_id,
            "recommendation_id": recommendation.recommendation_id,
            "revision_id": active.get("revision_id") if revision_discovery and isinstance(active, dict) else None,
            "expected_session_version": expected_session_version,
        }
        acquisition = self.receipt_store.begin(
            command_id,
            command_type="create_workspace",
            operation_intent=operation_intent,
        )
        if acquisition.outcome == "completed_replay":
            return self.projection()
        if acquisition.outcome == "existing_in_progress":
            if acquisition.operation_intent != operation_intent:
                raise BeginnerWorkspaceError(f"operation intent conflict for selection command: {command_id}")
            if revision_discovery:
                if recommendation.selected_direction_id != direction_id:
                    assert isinstance(active, dict)
                    active["discovery_recommendation"] = recommendation.model_copy(
                        update={"selected_direction_id": direction_id}
                    ).model_dump(mode="json")
                    self._journey["active_revision"] = active
                    self._save_journey()
                if session.session_version == expected_session_version:
                    session = self.session_store.update(expected_session_version, lambda current: current)
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=operation_intent,
                    result=cast(JsonValue, {"kind": "story_direction_selection", "direction_id": direction_id}),
                )
                return self.projection()
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        updated = recommendation.model_copy(update={"selected_direction_id": direction_id})
        if revision_discovery:
            assert isinstance(active, dict)
            self.session_store.update(expected_session_version, lambda current: current)
            active["discovery_recommendation"] = updated.model_dump(mode="json")
            self._journey["active_revision"] = active
            self._save_journey()
        else:
            self.session_store.update(
                expected_session_version,
                lambda current: current.model_copy(
                    update={"discovery_recommendation": updated}
                ),
            )
        if (
            recommendation.recommended_direction_id is not None
            and direction_id != recommendation.recommended_direction_id
        ):
            tensions = dict(self._journey.get("tensions") or {})
            tension_id = f"discovery-direction-divergence:{recommendation.recommendation_id}"
            tensions[tension_id] = {
                "tension_id": tension_id,
                "card_id": f"discovery:{recommendation.recommendation_id}",
                "detail": (
                    "The author selected a viable Discovery direction other than Auteur's advisory preference."
                ),
                "blocking": False,
                "acknowledged": True,
                "source": "discovery-selection",
            }
            self._journey["tensions"] = tensions
            self._save_journey()
        self.receipt_store.complete(
            acquisition,
            cast(
                JsonValue,
                {
                    "kind": "select_story_direction",
                    "data": {"direction_id": direction_id},
                },
            ),
        )
        return self.projection()

    def _refine_architecture(
        self,
        *,
        expected_session_version: int,
        command_id: str,
        updater,
    ) -> WorkspaceProjection:
        acquisition = self.receipt_store.begin(command_id, command_type="create_workspace")
        if acquisition.outcome == "completed_replay":
            return self.projection()
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")
        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        if any(
            reference.milestone_id == "story_direction"
            for reference in session.accepted_milestones
        ):
            raise BeginnerWorkspaceError(
                "accepted Story Direction must be revised through the revision flow"
            )
        analysis = self._architecture_analysis(session)
        if analysis is None or analysis.stale:
            raise BeginnerWorkspaceError("current narrative interpretation is unavailable")
        invalidated = (
            session.discovery_recommendation.recommendation_id
            if session.discovery_recommendation is not None
            else None
        )
        updated = updater(analysis)
        if invalidated is not None and updated.adjustments:
            last = updated.adjustments[-1].model_copy(
                update={"invalidated_discovery_recommendation_id": invalidated}
            )
            updated = updated.model_copy(
                update={"adjustments": (*updated.adjustments[:-1], last)}
            )
        composition = composition_from_analysis(
            workspace_id=self.workspace_id,
            analysis=updated,
            prior=session.working_composition,
        )
        self.session_store.update(
            expected_session_version,
            lambda current: current.model_copy(
                update={
                    "architecture_analysis": updated,
                    "working_composition": composition,
                    "discovery_recommendation": None,
                }
            ),
        )
        if invalidated is not None:
            self._journey["pending_discovery_supersedes"] = invalidated
            self._save_journey()
        self.receipt_store.complete(
            acquisition,
            cast(
                JsonValue,
                {
                    "kind": "refine_architecture",
                    "data": {"analysis_id": updated.analysis_id},
                },
            ),
        )
        return self.projection()

    def confirm_architecture_component(
        self,
        *,
        component_id: str,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: confirm_component(
                analysis, component_id, rationale
            ),
        )

    def suppress_architecture_component(
        self,
        *,
        component_id: str,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: suppress_component(
                analysis, component_id, rationale
            ),
        )

    def restore_architecture_component(
        self,
        *,
        component_id: str,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: restore_component(
                analysis, component_id, rationale
            ),
        )

    def rename_architecture_component(
        self,
        *,
        component_id: str,
        label: str,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: rename_component(
                analysis, component_id, label, rationale
            ),
        )

    def choose_architecture_alternative(
        self,
        *,
        component_id: str,
        alternative_label: str,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: choose_component_alternative(
                analysis, component_id, alternative_label, rationale
            ),
        )

    def set_architecture_component_role(
        self,
        *,
        component_id: str,
        role: ArchitectureRole,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: set_component_role(
                analysis, component_id, role, rationale
            ),
        )

    def add_architecture_component(
        self,
        *,
        facet: ArchitectureFacet,
        label: str,
        role: ArchitectureRole,
        rationale: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        return self._refine_architecture(
            expected_session_version=expected_session_version,
            command_id=command_id,
            updater=lambda analysis: add_author_component(
                analysis,
                facet=facet,
                label=label,
                role=role,
                rationale=rationale,
            ),
        )

    def reanalyze_premise(
        self,
        *,
        premise: str,
        expected_session_version: int,
        command_id: str,
    ) -> WorkspaceProjection:
        try:
            existing_receipt = self.receipt_store.load(command_id)
        except BeginnerPersistenceError:
            existing_receipt = None

        if existing_receipt is not None:
            if existing_receipt.status == "complete":
                return self.projection()
            intent = existing_receipt.operation_intent or {}
            target_fingerprint = intent.get("target_premise_fingerprint")
            session = self.session_store.load()
            active = self._journey.get("active_revision")
            if isinstance(active, dict) and active.get("architecture_analysis") is not None:
                durable_premise = str(active.get("premise") or "")
                durable_analysis = NarrativeArchitectureAnalysis.model_validate_json(
                    json.dumps(active["architecture_analysis"])
                )
            else:
                durable_premise = session.premise
                durable_analysis = session.architecture_analysis
            if (
                intent.get("operation") == "reanalyze_premise"
                and target_fingerprint == premise_fingerprint(durable_premise)
                and durable_analysis is not None
                and durable_analysis.premise_fingerprint == target_fingerprint
            ):
                self.receipt_store.recover_complete(
                    command_id,
                    command_type="create_workspace",
                    operation_intent=existing_receipt.operation_intent,
                    result=cast(
                        JsonValue,
                        {
                            "kind": "reanalyze_premise",
                            "data": {"analysis_id": durable_analysis.analysis_id},
                        },
                    ),
                )
                return self.projection()
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        active = self._journey.get("active_revision")
        accepted_identity = any(
            reference.milestone_id == "story_identity"
            for reference in session.accepted_milestones
        )
        accepted_direction = any(
            reference.milestone_id == "story_direction"
            for reference in session.accepted_milestones
        )
        revision_identity = (
            accepted_identity
            and isinstance(active, dict)
            and active.get("target_stage") == DecisionStage.STORY_IDENTITY.value
        )
        if (accepted_identity or accepted_direction) and not revision_identity:
            raise BeginnerWorkspaceError(
                "accepted direction/Identity requires revision-overlay reanalysis"
            )

        source_premise = self._active_premise(session)
        old_analysis = self._active_architecture_analysis(session)
        operation_payload = {
            "operation": "reanalyze_premise",
            "premise_fingerprint": premise_fingerprint(source_premise),
            "source_analysis_id": (
                old_analysis.analysis_id if old_analysis is not None else None
            ),
            "analysis_basis_fingerprint": (
                analysis_basis_fingerprint(old_analysis)
                if old_analysis is not None
                else None
            ),
            "target_premise_fingerprint": premise_fingerprint(premise),
            "expected_session_version": expected_session_version,
        }
        encoded_operation = json.dumps(
            operation_payload,
            sort_keys=True,
            separators=(",", ":"),
        )
        operation_intent: JsonObject = {
            **operation_payload,
            "operation_fingerprint": hashlib.sha256(
                encoded_operation.encode("utf-8")
            ).hexdigest(),
        }
        acquisition = self.receipt_store.begin(
            command_id,
            command_type="create_workspace",
            operation_intent=operation_intent,
        )
        if acquisition.outcome == "completed_replay":
            return self.projection()
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        invalidated = (
            session.discovery_recommendation.recommendation_id
            if session.discovery_recommendation is not None
            else None
        )
        source_session = session.model_copy(update={"premise": premise})
        refreshed = self.architecture_analyzer.analyze(
            premise=premise,
            source_provenance=self._available_dimension_sources(source_session),
        )
        if old_analysis is not None:
            refreshed = reconcile_author_adjustments(old_analysis, refreshed)
        prior_composition = self._active_working_composition(session)
        composition = composition_from_analysis(
            workspace_id=self.workspace_id,
            analysis=refreshed,
            prior=prior_composition,
        )

        if revision_identity:
            # Advance optimistic concurrency while keeping revised story state
            # entirely inside the revision overlay until authority accepts it.
            self.session_store.update(
                expected_session_version,
                lambda current: current,
            )
            assert isinstance(active, dict)
            active["premise"] = premise
            active["architecture_analysis"] = refreshed.model_dump(mode="json")
            active["working_composition"] = composition.model_dump(mode="json")
            active["discovery_recommendation"] = None
            self._journey["active_revision"] = active
        else:
            stages = dict(session.stages)
            stages[DecisionStage.DISCOVER] = stages[DecisionStage.DISCOVER].model_copy(
                update={
                    "availability": StageAvailability.AVAILABLE,
                    "lifecycle": LifecycleStatus.WORKING,
                }
            )
            stages[DecisionStage.STORY_IDENTITY] = stages[
                DecisionStage.STORY_IDENTITY
            ].model_copy(
                update={
                    "availability": StageAvailability.LOCKED,
                    "lifecycle": LifecycleStatus.NOT_STARTED,
                }
            )
            stages[DecisionStage.STORY_STRUCTURE] = stages[
                DecisionStage.STORY_STRUCTURE
            ].model_copy(
                update={
                    "availability": StageAvailability.LOCKED,
                    "lifecycle": LifecycleStatus.NOT_STARTED,
                }
            )
            self.session_store.update(
                expected_session_version,
                lambda current: current.model_copy(
                    update={
                        "premise": premise,
                        "architecture_analysis": refreshed,
                        "working_composition": composition,
                        "discovery_recommendation": None,
                        "stages": stages,
                    }
                ),
            )
        if invalidated is not None:
            self._journey["pending_discovery_supersedes"] = invalidated
        self._journey["cursor_override"] = None
        self._save_journey()
        self.receipt_store.complete(
            acquisition,
            cast(
                JsonValue,
                {
                    "kind": "reanalyze_premise",
                    "data": {"analysis_id": refreshed.analysis_id},
                },
            ),
        )
        return self.projection()

    def confirm_dimension(
        self,
        *,
        dimension_id: str | None = None,
        rationale: str | None = None,
        label: str | None = None,
        expected_session_version: int | None = None,
        command: MutationCommand | None = None,
    ) -> WorkingComposition:
        expected, resolved_command_id, payload = self._envelope_args(
            command=command, workspace_id=None, expected_session_version=expected_session_version, command_id=None
        )
        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "composition")
            if replayed is not None:
                return cast(WorkingComposition, replayed)
        resolved = dimension_id if dimension_id is not None else payload.get("dimension_id")
        if not isinstance(resolved, str):
            raise BeginnerWorkspaceError("dimension_id is required")
        session = self.session_store.load()
        composition = self._active_working_composition(session)
        if composition is None:
            raise BeginnerWorkspaceError("no working composition exists")
        updated = confirm_dimension(
            composition,
            resolved,
            label=label if label is not None else payload.get("label"),
            rationale=rationale if rationale is not None else payload.get("rationale"),
        )
        return self._store_working_composition(expected, resolved_command_id, updated, session)

    def reject_dimension(
        self,
        *,
        dimension_id: str | None = None,
        rationale: str | None = None,
        expected_session_version: int | None = None,
        command: MutationCommand | None = None,
    ) -> WorkingComposition:
        expected, resolved_command_id, payload = self._envelope_args(
            command=command, workspace_id=None, expected_session_version=expected_session_version, command_id=None
        )
        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "composition")
            if replayed is not None:
                return cast(WorkingComposition, replayed)
        resolved = dimension_id if dimension_id is not None else payload.get("dimension_id")
        if not isinstance(resolved, str):
            raise BeginnerWorkspaceError("dimension_id is required")
        session = self.session_store.load()
        composition = self._active_working_composition(session)
        if composition is None:
            raise BeginnerWorkspaceError("no working composition exists")
        updated = reject_dimension(
            composition,
            resolved,
            rationale=rationale if rationale is not None else payload.get("rationale"),
        )
        return self._store_working_composition(expected, resolved_command_id, updated, session)

    def add_author_dimension(
        self,
        *,
        category: DimensionCategory | str | None = None,
        label: str | None = None,
        rationale: str | None = None,
        expected_session_version: int | None = None,
        command: MutationCommand | None = None,
    ) -> WorkingComposition:
        expected, resolved_command_id, payload = self._envelope_args(
            command=command, workspace_id=None, expected_session_version=expected_session_version, command_id=None
        )
        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "composition")
            if replayed is not None:
                return cast(WorkingComposition, replayed)
        raw_category = category if category is not None else payload.get("category")
        resolved_label = label if label is not None else payload.get("label")
        resolved_rationale = rationale if rationale is not None else payload.get("rationale")
        if not isinstance(raw_category, (str, DimensionCategory)) or not isinstance(resolved_label, str) or not isinstance(resolved_rationale, str):
            raise BeginnerWorkspaceError("category, label, and rationale are required")
        session = self.session_store.load()
        composition = self._active_working_composition(session)
        if composition is None:
            raise BeginnerWorkspaceError("no working composition exists")
        updated = add_author_dimension(composition, category=DimensionCategory(raw_category), label=resolved_label, rationale=resolved_rationale)
        return self._store_working_composition(expected, resolved_command_id, updated, session)

    def override_mapping(
        self,
        *,
        mapping_id: str | None = None,
        replacement_value: str | None = None,
        rationale: str | None = None,
        expected_session_version: int | None = None,
        command: MutationCommand | None = None,
    ) -> WorkingComposition:
        """Record an author-reviewed mapping override without mutating canon."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command, workspace_id=None, expected_session_version=expected_session_version, command_id=None
        )
        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "composition")
            if replayed is not None:
                return cast(WorkingComposition, replayed)
        resolved_id = mapping_id if mapping_id is not None else payload.get("mapping_id")
        replacement = replacement_value if replacement_value is not None else payload.get("replacement_value")
        reason = rationale if rationale is not None else payload.get("rationale")
        if not all(isinstance(value, str) and value for value in (resolved_id, replacement, reason)):
            raise BeginnerWorkspaceError("mapping_id, replacement_value, and rationale are required")
        session = self.session_store.load()
        composition = self._active_working_composition(session)
        if composition is None:
            raise BeginnerWorkspaceError("no working composition exists")
        composition = self._refresh_composition(
            composition,
            session,
            candidate_identity=self._selected_discovery_identity(session),
        )
        mapping = next((item for item in composition.mapping_records if item.mapping_id == resolved_id), None)
        if mapping is None:
            raise BeginnerWorkspaceError(f"unknown mapping: {resolved_id}")
        validation = validate_author_override(mapping, replacement, self._mapping_context(session).vocabulary)
        if not validation.valid:
            raise BeginnerWorkspaceError(validation.diagnostic or "invalid mapping override")
        override = AuthorOverride(
            original_value=mapping.proposed_value or "",
            replacement_value=replacement,
            rationale=reason,
            affected_dimension_ids=(mapping.source_dimension_id,),
            validation=validation,
        )
        updated = composition.model_copy(
            update={
                "mapping_records": tuple(
                    item.model_copy(
                        update={
                            "proposed_value": replacement,
                            "review_status": MappingReviewStatus.OVERRIDDEN,
                            "author_override": override,
                        }
                    )
                    if item.mapping_id == resolved_id else item
                    for item in composition.mapping_records
                )
            }
        )
        return self._store_working_composition(expected, resolved_command_id, updated, session)

    # -- journey commands ----------------------------------------------------

    def select_working_option(
        self,
        *,
        card_id: str | None = None,
        option: str | None = None,
        expected_session_version: int | None = None,
        exploratory: bool = False,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> SelectResult:
        """Autosave one selection without advancing the current card.

        Accepts the common MutationCommand envelope (as ``command=``) or the
        individual fields. Selecting an already-answered card in an available
        stage renavigates to it and replaces the active working projection.
        """
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_card_id = card_id if card_id is not None else payload.get("card_id")
        resolved_option = option if option is not None else payload.get("option")
        resolved_exploratory = (
            exploratory
            or bool(payload.get("exploratory", False))
            or self._journey.get("active_revision") is not None
        )
        if not isinstance(resolved_card_id, str) or not resolved_card_id:
            raise BeginnerWorkspaceError("card_id is required")
        if not isinstance(resolved_option, str) or not resolved_option:
            raise BeginnerWorkspaceError("option is required")

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "select")
            if replayed is not None:
                return cast(SelectResult, replayed)

        if resolved_exploratory:
            result = self._select_exploratory(
                card_id=resolved_card_id,
                option=resolved_option,
                expected_session_version=expected,
            )
        else:
            result = self._select_working(
                card_id=resolved_card_id,
                option=resolved_option,
                expected_session_version=expected,
            )
        self._complete_command(resolved_command_id, "select", _freeze_select_result(result))
        return result

    def _select_working(self, *, card_id: str, option: str, expected_session_version: int) -> SelectResult:
        """Persist a working selection; renavigation to answered cards allowed."""
        session = self.session_store.load()
        inventory = self._inventory_for(session)
        card = self._require_card(inventory, card_id)
        stage = self._stage_of(inventory, card_id)
        self._require_available(session, stage)
        if option not in card.options:
            raise BeginnerWorkspaceError(f"unknown option for {card_id}: {option!r}")

        answers = dict(self._journey.get("answers") or {})
        cursor = self._cursor_card(session, inventory)
        accepted_ids = {reference.milestone_id for reference in session.accepted_milestones}
        recommendation = session.discovery_recommendation
        if (
            session.architecture_analysis is not None
            and "story_identity" not in accepted_ids
            and (
                recommendation is None
                or recommendation.status is not DiscoveryRecommendationStatus.UNAVAILABLE
            )
        ):
            cursor = None
        is_current = cursor is not None and cursor.card_id == card_id
        if not (is_current or card_id in answers):
            raise BeginnerWorkspaceError(f"not the current card: {card_id}")

        new_answers = dict(answers)
        new_answers[card_id] = option
        new_tensions = dict(self._journey.get("tensions") or {})
        if option == card.recommendation:
            # Revising back to guidance clears the now-stale contradiction.
            new_tensions.pop(_tension_id_for(card_id), None)
        else:
            tension_id = _tension_id_for(card_id)
            detail = f"Selected {option!r} instead of the guided recommendation {card.recommendation!r} for {card_id}."
            existing = new_tensions.get(tension_id)
            if not isinstance(existing, dict) or existing.get("detail") != detail:
                new_tensions[tension_id] = {
                    "tension_id": tension_id,
                    "card_id": card_id,
                    "detail": detail,
                    "blocking": False,
                    "acknowledged": True,
                    "source": "guidance-divergence",
                }
        basis = self._journey.get("basis_digest")
        if basis is None:
            basis = self._current_digest(session)
        targets = self._lifecycle_targets(
            session, inventory, answers=new_answers, tensions=new_tensions, basis_digest=basis
        )

        def mutate(current: SessionEnvelope) -> SessionEnvelope:
            self._require_available(current, stage)
            status = current.stages[stage]
            working = WorkingDecision(
                stage=stage,
                question=card.question,
                options=list(card.options),
                selected_option=option,
            )
            updated = status.model_copy(
                update={
                    "lifecycle": targets.get(stage, LifecycleStatus.WORKING),
                    "working_decision": working,
                }
            )
            stages = dict(current.stages)
            stages[stage] = updated
            return self._with_lifecycles(current.model_copy(update={"stages": stages}), targets, exclude={stage})

        saved = self.session_store.update(expected_session_version, mutate)
        self._journey["answers"] = new_answers
        self._journey["tensions"] = new_tensions
        # Autosave pins the cursor: the current card does not advance on select.
        self._journey["cursor_override"] = card_id
        self._journey["basis_digest"] = basis
        self._save_journey()
        return SelectResult(card_id=card_id, selected_option=option, session_version=saved.session_version)

    def _select_exploratory(self, *, card_id: str, option: str, expected_session_version: int) -> SelectResult:
        """Record an exploratory selection inside the active revision overlay."""
        session = self.session_store.load()
        inventory = self._inventory_for(session)
        card = self._require_card(inventory, card_id)
        stage = self._stage_of(inventory, card_id)
        self._require_available(session, stage)
        if option not in card.options:
            raise BeginnerWorkspaceError(f"unknown option for {card_id}: {option!r}")
        active = self._journey.get("active_revision")
        if active is None:
            raise BeginnerWorkspaceError("exploratory selection requires an active revision")

        answers = dict(self._journey.get("answers") or {})
        overlay = dict(active.get("overlay") or {})
        overlay[card_id] = option
        new_tensions = dict(self._journey.get("tensions") or {})
        baseline = answers.get(card_id, card.recommendation)
        exploratory_id = _exploratory_tension_id_for(card_id)
        if option != baseline:
            detail = (
                f"Exploratory alternative {option!r} differs from the recorded answer "
                f"for {card_id}; the parent session is unchanged."
            )
            existing = new_tensions.get(exploratory_id)
            if not isinstance(existing, dict) or existing.get("detail") != detail:
                new_tensions[exploratory_id] = {
                    "tension_id": exploratory_id,
                    "card_id": card_id,
                    "detail": detail,
                    "blocking": False,
                    "acknowledged": False,
                    "source": "exploratory",
                }
        else:
            new_tensions.pop(exploratory_id, None)
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=answers,
            tensions=new_tensions,
            basis_digest=self._journey.get("basis_digest"),
        )

        saved = self.session_store.update(
            expected_session_version, lambda current: self._with_lifecycles(current, targets)
        )
        active["overlay"] = overlay
        self._journey["active_revision"] = active
        self._journey["cursor_override"] = card_id
        self._journey["tensions"] = new_tensions
        self._save_journey()
        return SelectResult(
            card_id=card_id,
            selected_option=option,
            exploratory=True,
            session_version=saved.session_version,
        )

    def continue_decision(
        self,
        *,
        card_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> ContinueResult:
        """Advance past an answered card; ordinary navigation never blocks."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_card_id = card_id if card_id is not None else payload.get("card_id")
        if not isinstance(resolved_card_id, str) or not resolved_card_id:
            raise BeginnerWorkspaceError("card_id is required")

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "continue")
            if replayed is not None:
                return cast(ContinueResult, replayed)

        session = self.session_store.load()
        inventory = self._inventory_for(session)
        card = self._require_card(inventory, resolved_card_id)
        stage = self._stage_of(inventory, resolved_card_id)
        self._require_available(session, stage)
        cursor = self._cursor_card(session, inventory)
        if cursor is None or cursor.card_id != resolved_card_id:
            raise BeginnerWorkspaceError(f"not the current card: {resolved_card_id}")
        answers = dict(self._journey.get("answers") or {})
        if card.card_id not in answers:
            raise BeginnerWorkspaceError(f"answer the current card before continuing: {resolved_card_id}")

        stage_cards = cards_for_stage(inventory, stage)
        card_ids = [candidate.card_id for candidate in stage_cards]
        position = card_ids.index(resolved_card_id)
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=answers,
            tensions=dict(self._journey.get("tensions") or {}),
            basis_digest=self._journey.get("basis_digest"),
        )
        if position + 1 >= len(card_ids):

            def rest(current: SessionEnvelope) -> SessionEnvelope:
                return self._with_lifecycles(current, targets)

            saved = self.session_store.update(expected, rest)
            self._journey["cursor_override"] = None
            self._save_journey()
            result = ContinueResult(
                card_id=resolved_card_id,
                advanced=False,
                review_available=True,
                session_version=saved.session_version,
            )
            self._complete_command(resolved_command_id, "continue", _freeze_continue_result(result))
            return result
        next_card = stage_cards[position + 1]

        def mutate(current: SessionEnvelope) -> SessionEnvelope:
            self._require_available(current, stage)
            status = current.stages[stage]
            working = WorkingDecision(
                stage=stage,
                question=next_card.question,
                options=list(next_card.options),
                selected_option=None,
            )
            updated = status.model_copy(
                update={
                    "lifecycle": targets.get(stage, LifecycleStatus.WORKING),
                    "working_decision": working,
                }
            )
            stages = dict(current.stages)
            stages[stage] = updated
            return self._with_lifecycles(current.model_copy(update={"stages": stages}), targets, exclude={stage})

        saved = self.session_store.update(expected, mutate)
        self._journey["cursor_override"] = next_card.card_id
        self._save_journey()
        result = ContinueResult(
            card_id=next_card.card_id,
            advanced=True,
            review_available=False,
            session_version=saved.session_version,
        )
        self._complete_command(resolved_command_id, "continue", _freeze_continue_result(result))
        return result

    def open_milestone_review(
        self,
        *,
        stage: DecisionStage | str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> ReviewProjection:
        """Open the whole-first review once every card in the stage is answered."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        raw_stage = stage if stage is not None else payload.get("stage")
        if raw_stage is None:
            raise BeginnerWorkspaceError("stage is required")
        resolved = self._coerce_stage(cast(DecisionStage | str, raw_stage))

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "open_review")
            if replayed is not None:
                return cast(ReviewProjection, replayed)

        session = self.session_store.load()
        inventory = self._inventory_for(session)
        self._require_available(session, resolved)
        projection = self.projection()
        review = projection.reviews[resolved]
        if not review.review_available:
            raise BeginnerWorkspaceError(f"review not available for {resolved.value}: answer every card first")
        opened = list(self._journey.get("reviews_open") or [])
        if resolved.value not in opened:
            opened.append(resolved.value)
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=dict(self._journey.get("answers") or {}),
            tensions=dict(self._journey.get("tensions") or {}),
            basis_digest=self._journey.get("basis_digest"),
        )
        self.session_store.update(expected, lambda current: self._with_lifecycles(current, targets))
        self._journey["reviews_open"] = opened
        self._save_journey()
        result = self.projection().reviews[resolved]
        self._complete_command(resolved_command_id, "open_review", _freeze_review(result))
        return result

    def reassess_guidance(
        self,
        *,
        card_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> BeginnerGuidance:
        """Recompute guidance from the current snapshot and refresh assumptions."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_card_id = card_id if card_id is not None else payload.get("card_id")
        if not isinstance(resolved_card_id, str) or not resolved_card_id:
            raise BeginnerWorkspaceError("card_id is required")

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "reassess")
            if replayed is not None:
                return cast(BeginnerGuidance, replayed)

        session = self.session_store.load()
        inventory = self._inventory_for(session)
        self._require_card(inventory, resolved_card_id)
        self._require_available(session, self._stage_of(inventory, resolved_card_id))
        guidance = guidance_for(resolved_card_id, session)
        refreshed_digest = self._current_digest(session)
        reassessed = list(self._journey.get("reassessed_cards") or [])
        if resolved_card_id not in reassessed:
            reassessed.append(resolved_card_id)
        per_card = dict(self._journey.get("basis_digests") or {})
        per_card[resolved_card_id] = refreshed_digest
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=dict(self._journey.get("answers") or {}),
            tensions=dict(self._journey.get("tensions") or {}),
            basis_digest=refreshed_digest,
        )
        self.session_store.update(expected, lambda current: self._with_lifecycles(current, targets))
        self._journey["basis_digest"] = refreshed_digest
        self._journey["basis_digests"] = per_card
        self._journey["reassessed_cards"] = reassessed
        self._save_journey()
        self._complete_command(resolved_command_id, "reassess", _freeze_guidance(guidance))
        return guidance

    def acknowledge_tension(
        self,
        *,
        tension_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> TensionView:
        """Mark a recorded tension as acknowledged; never rewrites history."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_tension_id = tension_id if tension_id is not None else payload.get("tension_id")
        if not isinstance(resolved_tension_id, str) or not resolved_tension_id:
            raise BeginnerWorkspaceError("tension_id is required")

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "acknowledge")
            if replayed is not None:
                return cast(TensionView, replayed)

        session = self.session_store.load()
        inventory = self._inventory_for(session)
        tensions = dict(self._journey.get("tensions") or {})
        active_composition = self._active_working_composition(session)
        # Tensions can exist only in the refreshed projection basis rather than in
        # the persisted composition. Resolve against that same basis so any
        # projected blocking tension has a valid acknowledgement path.
        refreshed_composition = (
            self._refresh_composition(active_composition, session)
            if active_composition is not None
            else None
        )
        composition_tension = next(
            (
                item
                for item in (refreshed_composition.tensions if refreshed_composition else ())
                if item.tension_id == resolved_tension_id
            ),
            None,
        )
        if resolved_tension_id not in tensions and composition_tension is None:
            raise BeginnerWorkspaceError(f"unknown tension: {resolved_tension_id}")
        composition_only = resolved_tension_id not in tensions and composition_tension is not None
        new_tensions = dict(tensions)
        if resolved_tension_id in new_tensions:
            new_tensions[resolved_tension_id] = {**new_tensions[resolved_tension_id], "acknowledged": True}
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=dict(self._journey.get("answers") or {}),
            tensions=new_tensions,
            basis_digest=self._journey.get("basis_digest"),
        )
        def _mark_acknowledged(composition: WorkingComposition) -> WorkingComposition:
            return composition.model_copy(
                update={
                    "tensions": tuple(
                        tension.model_copy(update={"acknowledged": True})
                        if tension.tension_id == resolved_tension_id
                        else tension
                        for tension in composition.tensions
                    )
                }
            )

        def persist_acknowledgement(current: SessionEnvelope) -> SessionEnvelope:
            updated = self._with_lifecycles(current, targets)
            composition = refreshed_composition or current.working_composition
            if composition is not None:
                updated = updated.model_copy(
                    update={"working_composition": _mark_acknowledged(composition)}
                )
            return updated

        if composition_only and isinstance(self._journey.get("active_revision"), dict):
            updated_composition = refreshed_composition or active_composition
            if updated_composition is not None:
                active = dict(self._journey["active_revision"])
                active["working_composition"] = _mark_acknowledged(updated_composition).model_dump(mode="json")
                self._journey["active_revision"] = active
                self._save_journey()
            self.session_store.update(expected, lambda current: current)
        else:
            self.session_store.update(expected, persist_acknowledgement)
        if not composition_only:
            self._journey["tensions"] = new_tensions
            self._save_journey()
            result = self._tension_view(new_tensions[resolved_tension_id])
        else:
            result = TensionView(
                tension_id=composition_tension.tension_id,
                card_id=composition_tension.affected_decision_or_contract,
                detail=composition_tension.explanation,
                blocking=composition_tension.blocks_acceptance,
                acknowledged=True,
            )
        self._complete_command(resolved_command_id, "acknowledge", _freeze_tension(result))
        return result

    def acknowledge_unmapped_remainder(
        self,
        *,
        remainder_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> WorkingComposition:
        """Persist acknowledgement of one nonrepresentable composition remainder."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_id = remainder_id if remainder_id is not None else payload.get("remainder_id")
        if not isinstance(resolved_id, str) or not resolved_id:
            raise BeginnerWorkspaceError("remainder_id is required")
        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "composition")
            if replayed is not None:
                return cast(WorkingComposition, replayed)
        session = self.session_store.load()
        composition = self._active_working_composition(session)
        if composition is None:
            raise BeginnerWorkspaceError("no working composition exists")
        if not any(item.remainder_id == resolved_id for item in composition.unmapped_remainders):
            raise BeginnerWorkspaceError(f"unknown unmapped remainder: {resolved_id}")
        updated_composition = composition.model_copy(
            update={
                "unmapped_remainders": tuple(
                    item.model_copy(update={"acknowledged": True})
                    if item.remainder_id == resolved_id
                    else item
                    for item in composition.unmapped_remainders
                )
            }
        )
        return self._store_working_composition(expected, resolved_command_id, updated_composition, session)

    def open_revision(
        self,
        *,
        revision_id: str | None = None,
        stage: DecisionStage | str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> RevisionProjection:
        """Snapshot the session for isolated exploration; parent stays canonical."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_revision_id = revision_id if revision_id is not None else payload.get("revision_id")
        if not isinstance(resolved_revision_id, str) or not resolved_revision_id:
            raise BeginnerWorkspaceError("revision_id is required")

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "open_revision")
            if replayed is not None:
                return cast(RevisionProjection, replayed)

        session = self.session_store.load()
        inventory = self._inventory_for(session)
        raw_stage = stage if stage is not None else payload.get("stage")
        target_stage = None if raw_stage is None else self._coerce_stage(cast(DecisionStage | str, raw_stage))
        if target_stage is not None:
            milestone_id = _MILESTONE_BY_STAGE[target_stage][0]
            if not any(ref.milestone_id == milestone_id for ref in session.accepted_milestones):
                raise BeginnerWorkspaceError(f"cannot revise unaccepted milestone: {target_stage.value}")
        if self.session_store.revision_session_path(resolved_revision_id).exists():
            raise BeginnerWorkspaceError(f"revision already exists: {resolved_revision_id}")
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=dict(self._journey.get("answers") or {}),
            tensions=dict(self._journey.get("tensions") or {}),
            basis_digest=self._journey.get("basis_digest"),
        )
        saved = self.session_store.update(expected, lambda current: self._with_lifecycles(current, targets))
        try:
            self.session_store.save_revision(resolved_revision_id, saved)
        except ValueError:
            raise
        except BeginnerPersistenceError as exc:
            raise BeginnerWorkspaceError(str(exc)) from exc
        self._journey["active_revision"] = {
            "revision_id": resolved_revision_id,
            "base_session_version": saved.session_version,
            "overlay": {},
            "premise": saved.premise,
            "architecture_analysis": (
                saved.architecture_analysis.model_dump(mode="json")
                if saved.architecture_analysis is not None
                else None
            ),
            "working_composition": (
                saved.working_composition.model_dump(mode="json")
                if saved.working_composition is not None
                else None
            ),
            "target_stage": target_stage.value if target_stage is not None else None,
        }
        if target_stage is not None:
            target_cards = cards_for_stage(inventory, target_stage)
            self._journey["cursor_override"] = target_cards[0].card_id if target_cards else None
        self._save_journey()
        result = self.projection().revision
        self._complete_command(resolved_command_id, "open_revision", _freeze_revision("open_revision", result))
        return result

    def cancel_revision(
        self,
        *,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> RevisionProjection:
        """Drop the exploration overlay; the parent session is left unchanged."""
        expected, resolved_command_id, _payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "cancel_revision")
            if replayed is not None:
                return cast(RevisionProjection, replayed)

        session = self.session_store.load()
        inventory = self._inventory_for(session)
        active = self._journey.get("active_revision")
        if active is None:
            raise BeginnerWorkspaceError("no active revision to cancel")
        revision_id = active.get("revision_id")
        tensions = dict(self._journey.get("tensions") or {})
        new_tensions = {
            tension_id: raw
            for tension_id, raw in tensions.items()
            if not (isinstance(raw, dict) and raw.get("source") == "exploratory")
        }
        targets = self._lifecycle_targets(
            session,
            inventory,
            answers=dict(self._journey.get("answers") or {}),
            tensions=new_tensions,
            basis_digest=self._journey.get("basis_digest"),
        )
        self.session_store.update(expected, lambda current: self._with_lifecycles(current, targets))
        self._journey["active_revision"] = None
        self._journey["tensions"] = new_tensions
        self._save_journey()
        # Best-effort orphan cleanup: the revision snapshot is no longer reachable.
        if isinstance(revision_id, str) and revision_id:
            try:
                snapshot_path = self.session_store.revision_session_path(revision_id)
            except ValueError:
                snapshot_path = None
            if snapshot_path is not None:
                try:
                    snapshot_path.unlink(missing_ok=True)
                    try:
                        snapshot_path.parent.rmdir()
                    except OSError:
                        pass
                except OSError:
                    pass
        result = self.projection().revision
        self._complete_command(resolved_command_id, "cancel_revision", _freeze_revision("cancel_revision", result))
        return result

    def request_acceptance(
        self,
        *,
        stage: DecisionStage | str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptanceResult:
        """Validate readiness without mutating canonical artifacts (Task 5 owns that)."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        raw_stage = stage if stage is not None else payload.get("stage")
        if raw_stage is None:
            raise BeginnerWorkspaceError("stage is required")
        resolved = self._coerce_stage(cast(DecisionStage | str, raw_stage))

        if resolved_command_id is not None:
            replayed = self._replay_completed(resolved_command_id, "request_acceptance")
            if replayed is not None:
                return cast(AcceptanceResult, replayed)

        session = self.session_store.load()
        self._require_available(session, resolved)
        self._check_version(session, expected)
        projection = self.projection()
        review = projection.reviews[resolved]
        if not review.opened:
            raise BeginnerWorkspaceError(f"open a milestone review for {resolved.value} before requesting acceptance")
        result = AcceptanceResult(
            stage=resolved,
            ready=review.ready_to_accept,
            accepted=False,
            deferred_to_task_5=True,
            review_available=review.review_available,
            blockers=review.blockers,
        )
        self._complete_command(resolved_command_id, "request_acceptance", _freeze_acceptance(result))
        return result

    # -- milestone acceptance (authority-crossing) ---------------------------------

    def accept_story_direction(
        self,
        *,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptResult:
        """Accept the selected rich direction as a session milestone, never StoryIdentity canon."""
        expected, resolved_command_id, _payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        session = self.session_store.load()
        recommendation = session.discovery_recommendation
        if (
            recommendation is None
            or recommendation.status is DiscoveryRecommendationStatus.UNAVAILABLE
        ):
            return self._accept_milestone(
                DecisionStage.DISCOVER,
                revision_id=None,
                expected_session_version=expected,
                command_id=resolved_command_id,
            )
        if resolved_command_id is None or not resolved_command_id:
            raise BeginnerWorkspaceError("command_id is required for milestone acceptance")
        replayed = self._replay_accept(resolved_command_id)
        if replayed is not None:
            return replayed

        self._check_version(session, expected)
        self._require_available(session, DecisionStage.DISCOVER)
        analysis = self._architecture_analysis(session)
        if analysis is None or analysis.stale or not self._analysis_is_current(session):
            raise BeginnerWorkspaceError("cannot accept a direction from stale narrative interpretation")
        if recommendation.source_analysis_id != analysis.analysis_id:
            raise BeginnerWorkspaceError(
                "Discovery recommendation does not match the current interpretation"
            )
        literary_source = None
        try:
            literary_source = load_literary_source(
                self.session_store.workspace_root, self.workspace_id
            )
        except (OSError, ValueError):
            raise BeginnerWorkspaceError(
                "the saved literary source could not be verified; restore a valid source snapshot before accepting a direction"
            )
        source_digest = literary_source.manifest_sha256 if literary_source else None
        current_discovery_basis = discovery_basis_fingerprint(
            analysis,
            session.working_composition,
            session.guidance_genre,
            source_digest,
        )
        if recommendation.source_basis_fingerprint != current_discovery_basis:
            raise BeginnerWorkspaceError(
                "discovery recommendation is stale; regenerate Discovery before accepting"
            )
        reading = recommendation.literary_source_reading
        if literary_source is not None:
            self._validate_source_reading(recommendation, literary_source)
        if recommendation.selected_direction_id is None:
            raise BeginnerWorkspaceError("select a Story Discovery direction before accepting it")
        try:
            direction = recommendation.direction(recommendation.selected_direction_id)
        except KeyError as exc:
            raise BeginnerWorkspaceError("selected Story Discovery direction is no longer available") from exc

        if any(
            reference.milestone_id == "story_direction"
            for reference in session.accepted_milestones
        ):
            raise BeginnerWorkspaceError("story_direction is already accepted; open a revision to revise it")

        content = json.dumps(
            {
                "direction_id": direction.direction_id,
                "source_analysis_id": analysis.analysis_id,
                "source_manifest_sha256": source_digest,
                "literary_source_reading": (
                    reading.model_dump(mode="json") if reading is not None else None
                ),
                "identity_candidate": direction.identity_candidate.model_dump(mode="json"),
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        fingerprint = hashlib.sha256(content.encode("utf-8")).hexdigest()
        target = _milestone_target(self.workspace_id, "story_direction")
        acquisition = self.receipt_store.begin(
            resolved_command_id,
            command_type="create_workspace",
        )
        if acquisition.outcome == "completed_replay":
            thawed = self._thaw_accept_record(acquisition.result)
            if thawed is not None:
                return thawed
            raise BeginnerWorkspaceError(
                f"command receipt mismatch for accept: {resolved_command_id}"
            )
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {resolved_command_id}")

        new_ref = AcceptedMilestoneReference(
            milestone_id="story_direction",
            revision=RevisionRef(artifact_id=target, revision=1),
            accepted_content=content,
            fingerprint=fingerprint,
            selected_option=direction.direction_id,
        )

        def mutate(current: SessionEnvelope) -> SessionEnvelope:
            stages = dict(current.stages)
            stages[DecisionStage.DISCOVER] = stages[DecisionStage.DISCOVER].model_copy(
                update={"lifecycle": LifecycleStatus.COMPLETE}
            )
            stages[DecisionStage.STORY_IDENTITY] = stages[DecisionStage.STORY_IDENTITY].model_copy(
                update={
                    "availability": StageAvailability.AVAILABLE,
                    "lifecycle": LifecycleStatus.WORKING,
                }
            )
            return current.model_copy(
                update={
                    "accepted_milestones": [*current.accepted_milestones, new_ref],
                    "stages": stages,
                }
            )

        saved = self.session_store.update(expected, mutate)
        acceptance_log = list(self._journey.get("acceptance_log") or [])
        acceptance_log.append(
            {
                "milestone": "story_direction",
                "revision": 1,
                "fingerprint": fingerprint,
                "command_id": resolved_command_id,
                "direction_id": direction.direction_id,
            }
        )
        self._journey["acceptance_log"] = acceptance_log
        self._journey["cursor_override"] = None
        self._save_journey()

        reference = {
            "artifact_id": target,
            "milestone": "story_direction",
            "revision": 1,
            "fingerprint": fingerprint,
            "direction_id": direction.direction_id,
            "source_analysis_id": analysis.analysis_id,
        }
        result = AcceptResult(
            stage=DecisionStage.DISCOVER,
            accepted=True,
            revision=1,
            result_reference=reference,
            session_version=saved.session_version,
        )
        self.receipt_store.complete(
            acquisition,
            cast(JsonValue, _freeze_accept(result)),
            domain_result_reference=cast(JsonObject, reference),
        )
        return result

    def accept_story_identity(
        self,
        *,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptResult:
        """Promote canonical StoryIdentity through the acceptance authority."""
        composed_preview = self.projection().mapping_preview
        if not isinstance(composed_preview, PromotionPreview):
            raise BeginnerWorkspaceError(
                "Story Identity cannot be accepted until the confirmed composition has a mapping preview"
            )
        if not composed_preview.ready_to_accept:
            raise BeginnerWorkspaceError(
                "composed Identity is not ready to accept: "
                + "; ".join(composed_preview.blocking_items or ("unknown blocker",))
            )
        return self.accept_composed_identity(
            preview=composed_preview,
            expected_session_version=expected_session_version,
            command_id=command_id,
            workspace_id=workspace_id,
            command=command,
        )

    def accept_composed_identity(
        self,
        *,
        preview: "PromotionPreview",
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
        revision_id: str | None = None,
    ) -> AcceptResult:
        """Accept a validated composition through the existing Identity boundary.

        The preview remains noncanonical.  This adapter only gates the
        authority-crossing command and records the mapping evidence alongside
        the normal accepted milestone reference.
        """
        from .promotion import PromotionPreview

        if not isinstance(preview, PromotionPreview):
            raise BeginnerWorkspaceError("preview must be a PromotionPreview")
        if not preview.ready_to_accept:
            raise BeginnerWorkspaceError(
                "composed Identity is not ready to accept: "
                + "; ".join(preview.blocking_items or ("unknown blocker",))
            )
        expected, resolved_command_id, _payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        acceptance_session = self.session_store.load()
        literary_source = load_literary_source(
            self.session_store.workspace_root, self.workspace_id
        )
        source_reading = (
            acceptance_session.discovery_recommendation.literary_source_reading
            if acceptance_session.discovery_recommendation is not None else None
        )
        source_bound_digest = (
            acceptance_session.discovery_recommendation.literary_source_manifest_sha256
            if acceptance_session.discovery_recommendation is not None else None
        )
        if source_bound_digest is not None and literary_source is None:
            raise BeginnerWorkspaceError(
                "cannot accept Story Identity because its source snapshot is unavailable"
            )
        if literary_source is not None:
            if acceptance_session.discovery_recommendation is None:
                raise BeginnerWorkspaceError(
                    "cannot accept Story Identity without its source-grounded Discovery"
                )
            self._validate_source_reading(
                acceptance_session.discovery_recommendation, literary_source
            )
        active_composition = self._active_working_composition(acceptance_session)
        accepted_mappings = []
        for mapping in preview.mapping_records:
            record = mapping.model_dump(mode="json")
            override = record.get("author_override")
            if isinstance(override, dict) and isinstance(override.get("validation"), dict):
                override["validation"]["final_result"] = "accepted"
            accepted_mappings.append(record)
        provenance = {
            "mapping_ids": [mapping.mapping_id for mapping in preview.mapping_records],
            "mapping_records": accepted_mappings,
            "source_dimensions": [
                {
                    "dimension_id": dimension.dimension_id,
                    "category": dimension.category.value,
                    "origin": dimension.origin.value,
                    "source_provenance": [item.model_dump(mode="json") for item in dimension.source_provenance],
                }
                for dimension in (active_composition.dimensions if active_composition is not None else ())
            ],
            "tensions": [item.model_dump(mode="json") for item in preview.tensions],
            "unmapped_remainders": [
                item.model_dump(mode="json")
                for item in (active_composition.unmapped_remainders if active_composition is not None else ())
            ],
            "semantic_changes": [change.model_dump(mode="json") for change in preview.semantic_changes],
            "literary_source": (
                {
                    "manifest_sha256": literary_source.manifest_sha256,
                    "canvas_id": literary_source.canvas_id,
                    "canvas_revision": literary_source.canvas_revision,
                    "scope": literary_source.scope,
                    "reading": source_reading.model_dump(mode="json"),
                }
                if literary_source is not None and source_reading is not None else None
            ),
        }
        candidate_digest = hashlib.sha256(
            preview.candidate_identity.model_dump_json().encode("utf-8")
        ).hexdigest()
        candidate_dir = self.session_store.workspace_root / ".auteur" / "beginner" / "candidates"
        candidate_dir.mkdir(parents=True, exist_ok=True)
        candidate_path = candidate_dir / f"{candidate_digest}.yaml"
        preview.candidate_identity.to_yaml(candidate_path)
        return self._accept_milestone(
            DecisionStage.STORY_IDENTITY,
            revision_id=revision_id,
            expected_session_version=expected,
            command_id=resolved_command_id,
            promotion_metadata={"composition_mapping_provenance": provenance},
            candidate_override=f"composed:{candidate_digest}",
            composition_ready=True,
            semantic_change=bool(preview.semantic_changes),
        )

    def accept_whole_story_structure(
        self,
        *,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptResult:
        """Promote canonical whole-story Structure through the authority."""
        expected, resolved_command_id, _payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        return self._accept_milestone(
            DecisionStage.STORY_STRUCTURE,
            revision_id=None,
            expected_session_version=expected,
            command_id=resolved_command_id,
        )

    def accept_revised_story_direction(
        self,
        *,
        revision_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptResult:
        """Accept the selected exploratory direction as a new session milestone."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_revision_id = self._required_revision_id(revision_id, payload)
        if resolved_command_id is None or not resolved_command_id:
            raise BeginnerWorkspaceError("command_id is required for revised direction acceptance")
        replayed = self._replay_accept(resolved_command_id)
        if replayed is not None:
            return replayed

        session = self.session_store.load()
        try:
            in_progress = self.receipt_store.load(resolved_command_id)
        except BeginnerPersistenceError:
            in_progress = None
        if in_progress is not None and in_progress.status == "in_progress":
            intent = in_progress.operation_intent or {}
            committed = next(
                (
                    ref for ref in reversed(session.accepted_milestones)
                    if ref.milestone_id == "story_direction"
                    and ref.fingerprint == intent.get("fingerprint")
                    and ref.selected_option == intent.get("direction_id")
                ),
                None,
            )
            if committed is not None:
                active = self._journey.get("active_revision")
                if isinstance(active, dict) and active.get("revision_id") == intent.get("revision_id"):
                    self._journey["active_revision"] = None
                    self._journey["cursor_override"] = None
                    self._journey["reviews_open"] = [
                        name for name in (self._journey.get("reviews_open") or [])
                        if name != DecisionStage.DISCOVER.value
                    ]
                    log = list(self._journey.get("acceptance_log") or [])
                    if not any(
                        isinstance(entry, dict) and entry.get("command_id") == resolved_command_id
                        for entry in log
                    ):
                        log.append({
                            "milestone": "story_direction",
                            "revision": committed.revision.revision,
                            "fingerprint": committed.fingerprint,
                            "command_id": resolved_command_id,
                            "direction_id": committed.selected_option,
                        })
                        self._journey["acceptance_log"] = log
                    self._save_journey()
                accepted_content = json.loads(committed.accepted_content)
                reference = {
                    "artifact_id": committed.revision.artifact_id,
                    "milestone": committed.milestone_id,
                    "revision": committed.revision.revision,
                    "fingerprint": committed.fingerprint,
                    "direction_id": committed.selected_option,
                    "source_analysis_id": accepted_content.get("source_analysis_id"),
                }
                result = AcceptResult(
                    stage=DecisionStage.DISCOVER,
                    accepted=True,
                    revision=committed.revision.revision,
                    result_reference=reference,
                    session_version=session.session_version,
                )
                self.receipt_store.recover_complete(
                    resolved_command_id,
                    command_type="create_workspace",
                    operation_intent=in_progress.operation_intent,
                    result=cast(JsonValue, _freeze_accept(result)),
                    domain_result_reference=cast(JsonObject, reference),
                )
                return result
        self._check_version(session, expected)
        active = self._journey.get("active_revision")
        if (
            not isinstance(active, dict)
            or active.get("revision_id") != resolved_revision_id
            or active.get("target_stage") != DecisionStage.STORY_IDENTITY.value
        ):
            raise BeginnerWorkspaceError(f"no active Story Direction revision to accept: {resolved_revision_id}")
        recommendation = self._active_discovery_recommendation(session)
        if recommendation is None or recommendation.status is DiscoveryRecommendationStatus.UNAVAILABLE:
            raise BeginnerWorkspaceError("complete revised Story Discovery before accepting its direction")
        if recommendation.selected_direction_id is None:
            raise BeginnerWorkspaceError("select a Story Discovery direction before accepting its revision")
        if DecisionStage.DISCOVER.value not in (self._journey.get("reviews_open") or []):
            raise BeginnerWorkspaceError("open a Story Direction review before accepting its revision")

        analysis = self._active_architecture_analysis(session)
        premise = self._active_premise(session)
        composition = self._active_working_composition(session)
        if analysis is None or analysis.stale or not self._analysis_value_is_current(session, analysis, premise):
            raise BeginnerWorkspaceError("cannot accept a direction from stale narrative interpretation")
        if recommendation.source_analysis_id != analysis.analysis_id:
            raise BeginnerWorkspaceError("Discovery recommendation does not match the current interpretation")
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            raise BeginnerWorkspaceError("the saved literary source could not be verified") from exc
        source_digest = source.manifest_sha256 if source is not None else None
        basis = discovery_basis_fingerprint(
            analysis, composition, session.guidance_genre, source_digest
        )
        if recommendation.source_basis_fingerprint != basis:
            raise BeginnerWorkspaceError("Discovery recommendation is stale; regenerate it before acceptance")
        if source is not None:
            self._validate_source_reading(recommendation, source)
        try:
            direction = recommendation.direction(recommendation.selected_direction_id)
        except KeyError as exc:
            raise BeginnerWorkspaceError("selected Story Discovery direction is no longer available") from exc

        content = json.dumps(
            {
                "direction_id": direction.direction_id,
                "source_analysis_id": analysis.analysis_id,
                "source_manifest_sha256": source_digest,
                "literary_source_reading": (
                    recommendation.literary_source_reading.model_dump(mode="json")
                    if recommendation.literary_source_reading is not None else None
                ),
                "identity_candidate": direction.identity_candidate.model_dump(mode="json"),
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        fingerprint = hashlib.sha256(content.encode("utf-8")).hexdigest()
        prior = next(
            (ref for ref in reversed(session.accepted_milestones) if ref.milestone_id == "story_direction"),
            None,
        )
        if prior is None:
            raise BeginnerWorkspaceError("there is no accepted Story Direction to revise")
        if prior.fingerprint == fingerprint:
            raise BeginnerWorkspaceError(f"revision {resolved_revision_id} has no Story Direction divergence to accept")
        revision = sum(
            1 for ref in session.accepted_milestones if ref.milestone_id == "story_direction"
        ) + 1
        target = _milestone_target(self.workspace_id, "story_direction")
        reference = {
            "artifact_id": target,
            "milestone": "story_direction",
            "revision": revision,
            "fingerprint": fingerprint,
            "direction_id": direction.direction_id,
            "source_analysis_id": analysis.analysis_id,
        }
        result = AcceptResult(
            stage=DecisionStage.DISCOVER,
            accepted=True,
            revision=revision,
            result_reference=reference,
            session_version=expected + 1,
        )

        operation_intent: JsonObject = {
            "operation": "accept_revised_story_direction",
            "revision_id": resolved_revision_id,
            "direction_id": direction.direction_id,
            "fingerprint": fingerprint,
            "expected_session_version": expected,
        }
        acquisition = None
        if in_progress is not None and in_progress.status == "in_progress":
            if in_progress.operation_intent != operation_intent:
                raise BeginnerWorkspaceError(
                    f"operation intent conflict for revised direction command: {resolved_command_id}"
                )
        else:
            acquisition = self.receipt_store.begin(
                resolved_command_id,
                command_type="create_workspace",
                operation_intent=operation_intent,
            )
            if acquisition.outcome == "completed_replay":
                thawed = self._thaw_accept_record(acquisition.result)
                if thawed is not None:
                    return thawed
                raise BeginnerWorkspaceError(f"command receipt mismatch for accept: {resolved_command_id}")
            if acquisition.outcome != "owner_claim":
                raise BeginnerWorkspaceError(f"command already in progress: {resolved_command_id}")

        new_ref = AcceptedMilestoneReference(
            milestone_id="story_direction",
            revision=RevisionRef(artifact_id=target, revision=revision),
            accepted_content=content,
            fingerprint=fingerprint,
            selected_option=direction.direction_id,
        )

        def mutate(current: SessionEnvelope) -> SessionEnvelope:
            stages = dict(current.stages)
            stages[DecisionStage.DISCOVER] = stages[DecisionStage.DISCOVER].model_copy(
                update={"lifecycle": LifecycleStatus.COMPLETE}
            )
            if any(ref.milestone_id == "story_identity" for ref in current.accepted_milestones):
                stages[DecisionStage.STORY_IDENTITY] = stages[DecisionStage.STORY_IDENTITY].model_copy(
                    update={"lifecycle": LifecycleStatus.WORKING}
                )
            if any(ref.milestone_id == "whole_story_structure" for ref in current.accepted_milestones):
                stages[DecisionStage.STORY_STRUCTURE] = stages[DecisionStage.STORY_STRUCTURE].model_copy(
                    update={"lifecycle": LifecycleStatus.WORKING}
                )
            return current.model_copy(
                update={
                    "premise": premise,
                    "architecture_analysis": analysis,
                    "working_composition": composition,
                    "discovery_recommendation": recommendation,
                    "accepted_milestones": [*current.accepted_milestones, new_ref],
                    "stages": stages,
                }
            )

        saved = self.session_store.update(expected, mutate)
        acceptance_log = list(self._journey.get("acceptance_log") or [])
        acceptance_log.append(
            {
                "milestone": "story_direction",
                "revision": revision,
                "fingerprint": fingerprint,
                "command_id": resolved_command_id,
                "direction_id": direction.direction_id,
            }
        )
        self._journey["acceptance_log"] = acceptance_log
        self._journey["active_revision"] = None
        self._journey["cursor_override"] = None
        self._journey["reviews_open"] = [
            name for name in (self._journey.get("reviews_open") or [])
            if name != DecisionStage.DISCOVER.value
        ]
        self._journey["basis_digest"] = self._acceptance_basis(
            is_revision=True,
            milestone_id="story_direction",
            revision=revision,
        )
        self._save_journey()
        result = AcceptResult(
            stage=DecisionStage.DISCOVER,
            accepted=True,
            revision=revision,
            result_reference=reference,
            session_version=saved.session_version,
        )
        if acquisition is None:
            self.receipt_store.recover_complete(
                resolved_command_id,
                command_type="create_workspace",
                operation_intent=operation_intent,
                result=cast(JsonValue, _freeze_accept(result)),
                domain_result_reference=cast(JsonObject, reference),
            )
        else:
            self.receipt_store.complete(
                acquisition,
                cast(JsonValue, _freeze_accept(result)),
                domain_result_reference=cast(JsonObject, reference),
            )
        return result

    def accept_revised_story_identity(
        self,
        *,
        revision_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptResult:
        """Accept the exploratory identity revision as the new canonical revision."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        resolved_revision_id = self._required_revision_id(revision_id, payload)
        preview = self.projection().mapping_preview
        if not isinstance(preview, PromotionPreview) or not preview.ready_to_accept:
            blockers = preview.blocking_items if isinstance(preview, PromotionPreview) else ("missing composition preview",)
            raise BeginnerWorkspaceError("revised Identity is not ready to accept: " + "; ".join(blockers))
        return self.accept_composed_identity(
            preview=preview,
            revision_id=resolved_revision_id,
            expected_session_version=expected,
            command_id=resolved_command_id,
        )

    def accept_revised_whole_story_structure(
        self,
        *,
        revision_id: str | None = None,
        expected_session_version: int | None = None,
        command_id: str | None = None,
        workspace_id: str | None = None,
        command: MutationCommand | None = None,
    ) -> AcceptResult:
        """Accept the exploratory structure revision as the new canonical revision."""
        expected, resolved_command_id, payload = self._envelope_args(
            command=command,
            workspace_id=workspace_id,
            expected_session_version=expected_session_version,
            command_id=command_id,
        )
        return self._accept_milestone(
            DecisionStage.STORY_STRUCTURE,
            revision_id=self._required_revision_id(revision_id, payload),
            expected_session_version=expected,
            command_id=resolved_command_id,
        )

    @staticmethod
    def _required_revision_id(revision_id: str | None, payload: dict[str, Any]) -> str:
        resolved = revision_id if revision_id is not None else payload.get("revision_id")
        if not isinstance(resolved, str) or not resolved:
            raise BeginnerWorkspaceError("revision_id is required")
        return resolved

    def _accept_milestone(
        self,
        stage: DecisionStage,
        *,
        revision_id: str | None,
        expected_session_version: int,
        command_id: str | None,
        promotion_metadata: Mapping[str, Any] | None = None,
        candidate_override: str | None = None,
        composition_ready: bool = False,
        semantic_change: bool | None = None,
    ) -> AcceptResult:
        """Run the receipt-guarded authority flow for one milestone acceptance."""
        milestone_id, receipt_target = _MILESTONE_BY_STAGE[stage]
        if command_id is None or not command_id:
            raise BeginnerWorkspaceError("command_id is required for milestone acceptance")
        replayed = self._replay_accept(command_id)
        if replayed is not None:
            return replayed

        session = self.session_store.load()
        self._check_version(session, expected_session_version)
        self._require_available(session, stage)
        inventory = self._inventory_for(session)
        stage_cards = cards_for_stage(inventory, stage)
        stage_card_ids = [card.card_id for card in stage_cards]
        answers = dict(self._journey.get("answers") or {})
        tensions = dict(self._journey.get("tensions") or {})
        is_revision = revision_id is not None

        merged = self._acceptance_answers(
            session=session,
            milestone_id=milestone_id,
            revision_id=revision_id,
            answers=answers,
        )
        revision = sum(1 for ref in session.accepted_milestones if ref.milestone_id == milestone_id) + 1
        if not is_revision and revision > 1:
            raise BeginnerWorkspaceError(
                f"{milestone_id} is already accepted; open a revision to revise it"
            )
        if is_revision and revision == 1:
            raise BeginnerWorkspaceError(f"no accepted {milestone_id} to revise; accept it first")

        if composition_ready and stage is DecisionStage.STORY_IDENTITY and candidate_override is not None:
            fingerprint = hashlib.sha256(candidate_override.encode("utf-8")).hexdigest()
        else:
            fingerprint = _milestone_fingerprint(
                {card_id: merged[card_id] for card_id in stage_card_ids}
            )
        target = _milestone_target(self.workspace_id, milestone_id)
        candidate = candidate_override or _milestone_candidate(self.workspace_id, milestone_id, revision, fingerprint)
        if semantic_change is None:
            semantic_change = True
        if semantic_change is True and is_revision and milestone_id == "story_identity":
            if promotion_metadata is not None and "semantic_changes" in promotion_metadata:
                semantic_change = bool(promotion_metadata.get("semantic_changes"))
        promotion_intent: JsonObject | None = None
        if receipt_target is not None:
            promotion_intent = {
                "workspace_id": self.workspace_id,
                "milestone": milestone_id,
                "content_fingerprint": fingerprint,
                "candidate_id": candidate,
                "semantic_change": bool(semantic_change),
                "expected_artifact_revision": self._canonical_artifact_revision(
                    milestone_id, candidate_id=candidate
                ),
            }

        # Crash-recovery probe BEFORE gating: a retry that finds an in-progress
        # receipt plus a completed authority record must reconcile without
        # re-promoting, and must not be gated by post-crash staleness.
        try:
            existing = self.receipt_store.load(command_id)
        except BeginnerPersistenceError:
            existing = None
        if existing is not None:
            if existing.status == "complete":
                thawed = self._thaw_accept_record(existing.result)
                if thawed is not None:
                    return thawed
                raise BeginnerWorkspaceError(f"command receipt mismatch for accept: {command_id}")
            recovered = self._try_recover(
                existing,
                command_id=command_id,
                stage=stage,
                milestone_id=milestone_id,
                revision=revision,
                fingerprint=fingerprint,
                target=target,
                candidate=candidate,
                merged=merged,
                is_revision=is_revision,
                revision_id=revision_id,
                promotion_intent=promotion_intent,
                semantic_change=semantic_change,
            )
            if recovered is not None:
                return recovered
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        if not is_revision:
            self._require_ready_for_accept(stage, composition_ready=composition_ready)
        else:
            self._require_ready_for_revised_accept(
                session=session,
                stage=stage,
                merged=merged,
                tensions=tensions,
                composition_ready=composition_ready,
            )

        if receipt_target is None:
            acquisition = self.receipt_store.begin(command_id, command_type="create_workspace")
        else:
            acquisition = self.receipt_store.begin(
                command_id,
                command_type="promote_milestone",
                target_milestone=cast(Any, receipt_target),
                promotion_intent=promotion_intent,
            )
        if acquisition.outcome == "completed_replay":
            thawed = self._thaw_accept_record(acquisition.result)
            if thawed is not None:
                return thawed
            raise BeginnerWorkspaceError(f"command receipt mismatch for accept: {command_id}")
        if acquisition.outcome == "existing_in_progress":
            # A concurrent actor claimed between our probe and begin.
            raced = self.receipt_store.load(command_id)
            recovered = self._try_recover(
                raced,
                command_id=command_id,
                stage=stage,
                milestone_id=milestone_id,
                revision=revision,
                fingerprint=fingerprint,
                target=target,
                candidate=candidate,
                merged=merged,
                is_revision=is_revision,
                revision_id=revision_id,
                promotion_intent=promotion_intent,
                semantic_change=semantic_change,
            )
            if recovered is not None:
                return recovered
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")

        try:
            domain_result = self.authority.accept(target, candidate, confirm=True, command_id=command_id)
        except Exception as exc:
            started = getattr(self.authority, "journal", None)
            recoverable = (
                started.find_started(command_id, target, candidate)
                if started is not None and hasattr(started, "find_started")
                else None
            )
            can_recover = (
                recoverable is not None
                and callable(getattr(self.authority, "can_recover", None))
                and self.authority.can_recover(target)
            )
            if can_recover:
                try:
                    domain_result = self.authority.accept(target, candidate, confirm=True, command_id=command_id)
                except Exception:
                    failure = AcceptResult(
                        stage=stage,
                        accepted=False,
                        revision=revision,
                        result_reference=None,
                        session_version=session.session_version,
                        error=f"{type(exc).__name__}: {exc}",
                    )
                    self.receipt_store.complete(acquisition, cast(JsonValue, _freeze_accept(failure)))
                    raise
            else:
                failure = AcceptResult(
                    stage=stage,
                    accepted=False,
                    revision=revision,
                    result_reference=None,
                    session_version=session.session_version,
                    error=f"{type(exc).__name__}: {exc}",
                )
                self.receipt_store.complete(acquisition, cast(JsonValue, _freeze_accept(failure)))
                raise
        reference = self._domain_reference(
            domain_result, target=target, milestone_id=milestone_id, revision=revision, fingerprint=fingerprint
        )
        if promotion_metadata:
            reference["promotion_metadata"] = dict(promotion_metadata)
        saved = self._reconcile_accepted_session(
            stage=stage,
            milestone_id=milestone_id,
            revision=revision,
            fingerprint=fingerprint,
            target=target,
            merged=merged,
            is_revision=is_revision,
            revision_id=revision_id,
            command_id=command_id,
            expected_session_version=expected_session_version,
            semantic_change=bool(semantic_change),
        )
        result = AcceptResult(
            stage=stage,
            accepted=True,
            revision=revision,
            result_reference=reference,
            session_version=saved.session_version,
            error=None,
        )
        self.receipt_store.complete(
            acquisition,
            cast(JsonValue, _freeze_accept(result)),
            domain_result_reference=cast(JsonObject, dict(reference)),
        )
        return result

    def _acceptance_answers(
        self,
        *,
        session: SessionEnvelope,
        milestone_id: str,
        revision_id: str | None,
        answers: dict[str, str],
    ) -> dict[str, str]:
        """Resolve the answer view under acceptance: parent or revision overlay."""
        active = self._journey.get("active_revision")
        already = any(ref.milestone_id == milestone_id for ref in session.accepted_milestones)
        if revision_id is None:
            if not already and active is not None:
                raise BeginnerWorkspaceError(
                    "close the active revision before accepting the parent milestone"
                )
            return dict(answers)
        if already:
            overlay = dict(active.get("overlay") or {}) if isinstance(active, dict) else {}
            if active is None or active.get("revision_id") != revision_id:
                # The overlay was already merged by an earlier attempt (crash
                # after journey persistence); the parent answers hold the merge.
                return dict(answers)
            composition_changed = (
                milestone_id == "story_identity"
                and active.get("working_composition") is not None
                and active.get("working_composition") != (
                    session.working_composition.model_dump(mode="json")
                    if session.working_composition is not None
                    else None
                )
            )
            if not overlay and not composition_changed:
                raise BeginnerWorkspaceError(f"revision {revision_id} has no exploratory divergence to accept")
            if not overlay:
                return dict(answers)
            return {**answers, **overlay}
        if active is None or not isinstance(active, dict) or active.get("revision_id") != revision_id:
            raise BeginnerWorkspaceError(f"no active revision to accept: {revision_id}")
        overlay = dict(active.get("overlay") or {})
        composition_changed = (
            milestone_id == "story_identity"
            and active.get("working_composition") is not None
            and active.get("working_composition") != (
                session.working_composition.model_dump(mode="json")
                if session.working_composition is not None
                else None
            )
        )
        if not overlay and not composition_changed:
            raise BeginnerWorkspaceError(f"revision {revision_id} has no exploratory divergence to accept")
        if not overlay:
            return dict(answers)
        return {**answers, **overlay}

    def _require_ready_for_accept(self, stage: DecisionStage, *, composition_ready: bool = False) -> None:
        """Gate first-time acceptance while allowing rich Identity review to replace legacy cards."""
        if composition_ready and stage is DecisionStage.STORY_IDENTITY:
            session = self.session_store.load()
            if any(
                reference.milestone_id == "story_direction"
                for reference in session.accepted_milestones
            ) and session.discovery_recommendation is not None:
                return
        review = self.projection().reviews[stage]
        if not review.opened:
            raise BeginnerWorkspaceError(
                f"open a milestone review for {stage.value} before accepting it"
            )
        blockers = tuple(review.blockers)
        if composition_ready and stage is DecisionStage.STORY_IDENTITY:
            blockers = tuple(item for item in blockers if item != "composition_mapping_required")
        if not review.ready_to_accept and blockers:
            raise BeginnerWorkspaceError(
                f"{stage.value} is not ready to accept: {'; '.join(blockers) or 'unknown blocker'}"
            )

    def _require_ready_for_revised_accept(
        self,
        *,
        session: SessionEnvelope,
        stage: DecisionStage,
        merged: Mapping[str, str],
        tensions: Mapping[str, Any],
        composition_ready: bool = False,
    ) -> None:
        """Gate revised acceptance on the merged overlay view being blocker-free."""
        from .projections import _blockers_for_stage

        if stage.value not in (self._journey.get("reviews_open") or []):
            raise BeginnerWorkspaceError(
                f"open a milestone review for {stage.value} before accepting its revision"
            )
        if composition_ready and stage is DecisionStage.STORY_IDENTITY:
            if any(
                reference.milestone_id == "story_direction"
                for reference in session.accepted_milestones
            ) and session.discovery_recommendation is not None:
                return
        inventory = self._inventory_for(session)
        stage_cards = cards_for_stage(inventory, stage)
        views = tuple(self._tension_view(raw) for raw in tensions.values() if isinstance(raw, dict))
        merged_answers = dict(merged)
        basis = self._journey.get("basis_digest")
        stale = bool(merged_answers) and basis is not None and basis != self._current_digest(session)
        review_available = bool(stage_cards) and all(card.card_id in merged_answers for card in stage_cards)
        blockers = _blockers_for_stage(stage, stage_cards, merged_answers, views, stale, review_available)
        if blockers:
            raise BeginnerWorkspaceError(
                f"revised {stage.value} is not ready to accept: {'; '.join(blockers)}"
            )

    def _domain_reference(
        self,
        domain_result: Any,
        *,
        target: str,
        milestone_id: str,
        revision: int,
        fingerprint: str,
    ) -> dict[str, Any]:
        """Normalize the authority result to a JSON-safe canonical reference."""
        if not isinstance(domain_result, Mapping):
            raise BeginnerWorkspaceError(
                f"authority result for {milestone_id} must be a mapping, got {type(domain_result).__name__}"
            )
        try:
            normalized = cast(
                dict[str, Any],
                json.loads(json.dumps(dict(domain_result), allow_nan=False, sort_keys=True, separators=(",", ":"))),
            )
        except (TypeError, ValueError) as exc:
            raise BeginnerWorkspaceError(f"authority result for {milestone_id} must be JSON-compatible") from exc
        normalized["artifact_id"] = target
        normalized["milestone"] = milestone_id
        normalized["revision"] = revision
        normalized["fingerprint"] = fingerprint
        return normalized

    def _reconcile_accepted_session(
        self,
        *,
        stage: DecisionStage,
        milestone_id: str,
        revision: int,
        fingerprint: str,
        target: str,
        merged: Mapping[str, str],
        is_revision: bool,
        revision_id: str | None,
        command_id: str,
        expected_session_version: int,
        semantic_change: bool = True,
    ) -> SessionEnvelope:
        """Persist the acceptance reference, unlock downstream, sync the sidecar."""
        inventory = self._inventory_for(self.session_store.load())
        stage_cards = cards_for_stage(inventory, stage)
        stage_card_ids = [card.card_id for card in stage_cards]
        merged_answers = dict(merged)
        if stage_card_ids and all(card_id in merged_answers for card_id in stage_card_ids):
            accepted_payload: dict[str, Any] = {
                card_id: merged_answers[card_id] for card_id in stage_card_ids
            }
        elif milestone_id == "story_identity":
            accepted_payload = {"source": "selected_discovery_candidate"}
        else:
            accepted_payload = {}
        content = json.dumps(
            accepted_payload,
            sort_keys=True,
            separators=(",", ":"),
        )
        previous = [ref for ref in self.session_store.load().accepted_milestones if ref.milestone_id == milestone_id]
        previous_fingerprint = previous[-1].fingerprint if previous else None
        new_ref = AcceptedMilestoneReference(
            milestone_id=milestone_id,
            revision=RevisionRef(artifact_id=target, revision=revision),
            accepted_content=content,
            fingerprint=fingerprint,
            selected_option=None,
        )
        pruned_tensions = self._tensions_without_exploratory() if is_revision else None
        basis = self._acceptance_basis(
            is_revision=is_revision,
            milestone_id=milestone_id,
            revision=revision,
            semantic_change=semantic_change,
        )

        def mutate(current: SessionEnvelope) -> SessionEnvelope:
            refs = list(current.accepted_milestones)
            if not any(
                ref.milestone_id == milestone_id
                and ref.revision.revision == revision
                and ref.fingerprint == fingerprint
                for ref in refs
            ):
                refs.append(new_ref)
            targets = self._lifecycle_targets(
                current,
                inventory,
                answers=merged_answers,
                tensions=pruned_tensions if pruned_tensions is not None else dict(self._journey.get("tensions") or {}),
                basis_digest=basis if is_revision else self._journey.get("basis_digest"),
            )
            stages = dict(current.stages)
            for locked_stage, lifecycle in targets.items():
                if locked_stage is stage:
                    continue
                stages[locked_stage] = stages[locked_stage].model_copy(update={"lifecycle": lifecycle})
            stages[stage] = stages[stage].model_copy(update={"lifecycle": LifecycleStatus.COMPLETE})
            next_stage = _NEXT_STAGE[stage]
            if next_stage is not None and stages[next_stage].availability is StageAvailability.LOCKED:
                stages[next_stage] = stages[next_stage].model_copy(
                    update={"availability": StageAvailability.AVAILABLE, "lifecycle": LifecycleStatus.WORKING}
                )
            updates: dict[str, Any] = {"stages": stages, "accepted_milestones": refs}
            if is_revision and milestone_id == "story_identity":
                active = self._journey.get("active_revision")
                if isinstance(active, dict):
                    if active.get("working_composition") is not None:
                        updates["working_composition"] = WorkingComposition.model_validate(
                            active["working_composition"]
                        )
                    if isinstance(active.get("premise"), str):
                        updates["premise"] = active["premise"]
                    if active.get("architecture_analysis") is not None:
                        updates["architecture_analysis"] = (
                            NarrativeArchitectureAnalysis.model_validate_json(
                                json.dumps(active["architecture_analysis"])
                            )
                        )
                    updates["discovery_recommendation"] = None
            return current.model_copy(update=updates)

        saved = self.session_store.update(expected_session_version, mutate)
        self._sync_journey_after_accept(
            merged=merged_answers,
            is_revision=is_revision,
            revision_id=revision_id,
            milestone_id=milestone_id,
            revision=revision,
            fingerprint=fingerprint,
            previous_fingerprint=previous_fingerprint,
            command_id=command_id,
            semantic_change=semantic_change,
        )
        return saved

    def _tensions_without_exploratory(self) -> dict[str, Any]:
        return {
            tension_id: raw
            for tension_id, raw in (dict(self._journey.get("tensions") or {}).items())
            if not (isinstance(raw, dict) and raw.get("source") == "exploratory")
        }

    def _acceptance_basis(
        self,
        *,
        is_revision: bool,
        milestone_id: str,
        revision: int,
        semantic_change: bool = True,
    ) -> str | None:
        """Return the post-accept assumption basis.

        First-time accepts keep the recorded basis (nothing downstream is
        answered yet, so nothing can go stale). Revised accepts invalidate the
        basis through the existing digest comparison, which marks answered
        downstream stages stale in the combined projection; a later
        reassessment re-baselines.
        """
        if not is_revision or not semantic_change:
            basis = self._journey.get("basis_digest")
            return None if basis is None else str(basis)
        previous_basis = self._journey.get("basis_digest") or "none"
        return f"accepted-revision:{milestone_id}:rev{revision}:{previous_basis}"

    def _sync_journey_after_accept(
        self,
        *,
        merged: dict[str, str],
        is_revision: bool,
        revision_id: str | None,
        milestone_id: str,
        revision: int,
        fingerprint: str,
        previous_fingerprint: str | None,
        command_id: str,
        semantic_change: bool = True,
    ) -> None:
        """Mirror acceptance into the journey sidecar (idempotent on retry)."""
        changed = False
        if self._journey.get("cursor_override") is not None:
            # Release the autosave pin so the Decision Card advances to the
            # next stage frontier ("Begin next stage"); the pin is an
            # exploration affordance, not canonical state.
            self._journey["cursor_override"] = None
            changed = True
        if is_revision:
            if self._journey.get("answers") != merged:
                self._journey["answers"] = dict(merged)
                changed = True
            pruned = self._tensions_without_exploratory()
            if pruned != dict(self._journey.get("tensions") or {}):
                self._journey["tensions"] = pruned
                changed = True
            if self._journey.get("active_revision") is not None:
                self._journey["active_revision"] = None
                changed = True
                self._remove_revision_snapshot(revision_id)
            if semantic_change:
                prefix = f"accepted-revision:{milestone_id}:rev{revision}:"
                if not str(self._journey.get("basis_digest") or "").startswith(prefix):
                    self._journey["basis_digest"] = prefix + str(self._journey.get("basis_digest") or "none")
                    changed = True
        log = list(self._journey.get("acceptance_log") or [])
        if not any(isinstance(entry, dict) and entry.get("command_id") == command_id for entry in log):
            log.append(
                {
                    "milestone": milestone_id,
                    "revision": revision,
                    "fingerprint": fingerprint,
                    "supersedes": previous_fingerprint,
                    "command_id": command_id,
                    "stage": milestone_id,
                }
            )
            self._journey["acceptance_log"] = log
            changed = True
        if changed:
            self._save_journey()

    def _remove_revision_snapshot(self, revision_id: str | None) -> None:
        """Best-effort orphan cleanup for an accepted revision snapshot."""
        if not isinstance(revision_id, str) or not revision_id:
            return
        try:
            snapshot_path = self.session_store.revision_session_path(revision_id)
        except ValueError:
            return
        try:
            snapshot_path.unlink(missing_ok=True)
            try:
                snapshot_path.parent.rmdir()
            except OSError:
                pass
        except OSError:
            pass

    def _try_recover(
        self,
        existing: CommandReceipt,
        *,
        command_id: str,
        stage: DecisionStage,
        milestone_id: str,
        revision: int,
        fingerprint: str,
        target: str,
        candidate: str,
        merged: Mapping[str, str],
        is_revision: bool,
        revision_id: str | None,
        promotion_intent: JsonObject | None,
        semantic_change: bool,
    ) -> AcceptResult | None:
        """Reconcile after a crash between promotion and receipt completion.

        Returns None when the authority holds no completed record for this
        command (a genuine in-progress collision the caller must reject), so a
        duplicate promotion is impossible: the owner is never invoked here.
        """
        if existing.status != "in_progress":
            return None
        stored_intent = existing.promotion_intent or {}
        if promotion_intent is not None:
            stable_intent_keys = (
                "workspace_id",
                "milestone",
                "content_fingerprint",
                "candidate_id",
            )
            if any(
                stored_intent.get(key) != promotion_intent.get(key)
                for key in stable_intent_keys
            ):
                raise BeginnerPersistenceError(f"command intent conflict for existing command_id {command_id}")
        recovery_candidate = stored_intent.get("candidate_id", candidate)
        if not isinstance(recovery_candidate, str):
            return None
        candidate = recovery_candidate
        if "semantic_change" in stored_intent:
            semantic_change = bool(stored_intent["semantic_change"])
        expected_artifact_revision = stored_intent.get("expected_artifact_revision")
        completed = self.authority.journal.find_completed(command_id)
        if completed is None:
            if isinstance(expected_artifact_revision, int):
                current_artifact_revision = self._canonical_artifact_revision(
                    milestone_id, candidate_id=candidate
                )
                if expected_artifact_revision > 0 and current_artifact_revision != expected_artifact_revision + 1:
                    return None
            can_recover = (
                callable(getattr(self.authority, "can_recover", None))
                and self.authority.can_recover(target)
            )
            if can_recover:
                try:
                    self.authority.accept(
                        target,
                        candidate,
                        confirm=True,
                        command_id=command_id,
                    )
                except RuntimeError:
                    return None
                completed = self.authority.journal.find_completed(command_id)
        if (
            completed is None
            or completed.get("target_artifact_id") != target
            or completed.get("candidate_id") != candidate
        ):
            return None
        completed_result = completed.get("result")
        if isinstance(expected_artifact_revision, int):
            recovered_revision = (
                completed_result.get("revision")
                if isinstance(completed_result, Mapping)
                else None
            )
            if recovered_revision is not None and recovered_revision != expected_artifact_revision + 1:
                return None
        journal_result = completed.get("result")
        reference = self._domain_reference(
            journal_result if isinstance(journal_result, Mapping) else {},
            target=target,
            milestone_id=milestone_id,
            revision=revision,
            fingerprint=fingerprint,
        )
        fresh = self.session_store.load()
        if any(
            ref.milestone_id == milestone_id
            and ref.revision.revision == revision
            and ref.fingerprint == fingerprint
            for ref in fresh.accepted_milestones
        ):
            version = fresh.session_version
        else:
            saved = self._reconcile_accepted_session(
                stage=stage,
                milestone_id=milestone_id,
                revision=revision,
                fingerprint=fingerprint,
                target=target,
                merged=merged,
                is_revision=is_revision,
                revision_id=revision_id,
                command_id=command_id,
                expected_session_version=fresh.session_version,
                semantic_change=semantic_change,
            )
            version = saved.session_version
        result = AcceptResult(
            stage=stage,
            accepted=True,
            revision=revision,
            result_reference=reference,
            session_version=version,
            error=None,
        )
        self.receipt_store.complete(
            existing,
            cast(JsonValue, _freeze_accept(result)),
            domain_result_reference=cast(JsonObject, dict(reference)),
        )
        return result

    def _canonical_artifact_revision(self, milestone_id: str, *, candidate_id: str) -> int | None:
        """Return the durable pre-accept revision for an authority artifact."""
        if milestone_id != "story_identity" or not candidate_id.startswith("composed:"):
            return None
        from ..provenance import ArtifactStore

        path = self.session_store.workspace_root / "story_identity.yaml"
        if not path.exists():
            return 0
        return int(ArtifactStore(self.session_store.workspace_root).status(path, milestone_id).revision)

    def _replay_accept(self, command_id: str) -> AcceptResult | None:
        """Return the recorded accept result for a completed command_id, if any."""
        try:
            replayed = self.receipt_store.replay(command_id)
        except BeginnerPersistenceError:
            return None
        if replayed is None:
            return None
        return self._thaw_accept_record(replayed.result)

    def _thaw_accept_record(self, result: JsonValue) -> AcceptResult | None:
        if not isinstance(result, dict) or result.get("kind") != "accept":
            return None
        data = result.get("data")
        if not isinstance(data, dict):
            return None
        return _thaw_accept(cast(dict[str, Any], data))

    # -- command envelope + receipt plumbing -------------------------------------

    def _envelope_args(
        self,
        *,
        command: MutationCommand | None,
        workspace_id: str | None,
        expected_session_version: int | None,
        command_id: str | None,
    ) -> tuple[int, str | None, dict[str, Any]]:
        """Resolve the common envelope from either a MutationCommand or kwargs."""
        if command is not None:
            if command.workspace_id != self.workspace_id:
                raise BeginnerWorkspaceError(
                    f"command targets workspace {command.workspace_id!r}, not {self.workspace_id!r}"
                )
            return command.expected_session_version, command.command_id, dict(command.payload)
        if workspace_id is not None and workspace_id != self.workspace_id:
            raise BeginnerWorkspaceError(f"command targets workspace {workspace_id!r}, not {self.workspace_id!r}")
        if expected_session_version is None:
            raise BeginnerWorkspaceError("expected_session_version is required")
        return expected_session_version, command_id, {}

    def _replay_completed(self, command_id: str, kind: str) -> Any | None:
        """Return the recorded result for a completed command_id, if any.

        Uses CommandReceiptStore.replay: a missing receipt returns None (the
        caller proceeds to claim), while an in-progress receipt raises so a
        concurrent retry cannot double-apply.
        """
        try:
            replayed = self.receipt_store.replay(command_id)
        except BeginnerPersistenceError:
            return None
        if replayed is None:
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")
        return self._thaw_result(kind, replayed.result)

    def _complete_command(self, command_id: str | None, kind: str, record: dict[str, Any]) -> ReceiptAcquisition | None:
        """Claim and complete the receipt for a newly executed command."""
        if command_id is None:
            return None
        acquisition = self.receipt_store.begin(command_id, command_type="create_workspace")
        if acquisition.outcome == "completed_replay":
            # A concurrent actor completed between our replay check and claim.
            return acquisition
        if acquisition.outcome != "owner_claim":
            raise BeginnerWorkspaceError(f"command already in progress: {command_id}")
        self.receipt_store.complete(acquisition, cast(JsonValue, record))
        return acquisition

    def _thaw_result(self, kind: str, result: JsonValue) -> Any:
        """Rebuild a recorded command result; rejects kind mismatches."""
        if not isinstance(result, dict) or result.get("kind") != kind:
            raise BeginnerWorkspaceError(f"command receipt mismatch for {kind}")
        data = result.get("data")
        if not isinstance(data, dict):
            raise BeginnerWorkspaceError(f"command receipt mismatch for {kind}")
        payload = cast(dict[str, Any], data)
        if kind == "select":
            return _thaw_select_result(payload)
        if kind == "continue":
            return _thaw_continue_result(payload)
        if kind == "open_review":
            return _thaw_review(payload)
        if kind == "reassess":
            return _thaw_guidance(payload)
        if kind == "acknowledge":
            return _thaw_tension(payload)
        if kind in ("open_revision", "cancel_revision"):
            return _thaw_revision(payload)
        if kind == "request_acceptance":
            return _thaw_acceptance(payload)
        if kind == "accept":
            return _thaw_accept(payload)
        if kind == "composition":
            return _thaw_composition(payload)
        raise BeginnerWorkspaceError(f"unknown command receipt kind: {kind}")

    # -- read-only projection --------------------------------------------------

    def projection(self, *, focus_card_id: str | None = None) -> WorkspaceProjection:
        """Render every surface from the same session/domain snapshot."""
        session = self.session_store.load()
        active = self._journey.get("active_revision") or {}
        if isinstance(active, dict):
            revision_updates: dict[str, Any] = {}
            if isinstance(active.get("premise"), str):
                revision_updates["premise"] = active["premise"]
            if active.get("architecture_analysis") is not None:
                revision_updates["architecture_analysis"] = NarrativeArchitectureAnalysis.model_validate_json(
                    json.dumps(active["architecture_analysis"])
                )
            if active.get("working_composition") is not None:
                revision_updates["working_composition"] = WorkingComposition.model_validate_json(
                    json.dumps(active["working_composition"])
                )
            if "discovery_recommendation" in active:
                recommendation = active.get("discovery_recommendation")
                if recommendation is None:
                    revision_updates["discovery_recommendation"] = None
                else:
                    from .discovery_models import DiscoveryRecommendation

                    revision_updates["discovery_recommendation"] = DiscoveryRecommendation.model_validate_json(
                        json.dumps(recommendation)
                    )
            if revision_updates:
                session = session.model_copy(update=revision_updates)
        inventory = self._inventory_for(session)
        answers = dict(self._journey.get("answers") or {})
        exploratory = dict(active.get("overlay") or {})
        tensions = tuple(self._tension_view(raw) for raw in (dict(self._journey.get("tensions") or {}).values()))
        reviews_open = {self._coerce_stage(name) for name in (self._journey.get("reviews_open") or [])}
        cursor = self._cursor_card(session, inventory)
        composition, mapping_preview = self._composition_preview(session)
        guidance_session = (
            session.model_copy(update={"working_composition": composition})
            if composition is not None
            else session
        )
        guidance: BeginnerGuidance | None = None
        if cursor is not None:
            try:
                guidance = guidance_for(cursor.card_id, guidance_session)
            except ValueError:
                guidance = None
        active_analysis = self._active_architecture_analysis(session)
        active_premise = self._active_premise(session)
        story_orientation = build_story_orientation(
            analysis=active_analysis,
            analysis_current=self._analysis_value_is_current(
                session,
                active_analysis,
                active_premise,
            ),
            accepted_milestones=tuple(session.accepted_milestones),
        )
        continuation = session.continuation
        if continuation is not None and continuation.draft_handoff is not None:
            chapter_dir = self.session_store.workspace_root / "chapters" / "01"
            final_path = chapter_dir / "final.md"
            candidate_exists = any(chapter_dir.glob("draft_v*.md")) if chapter_dir.is_dir() else False
            if final_path.is_file() and continuation.draft_status != "accepted":
                continuation = continuation.model_copy(update={"draft_status": "accepted"})
            elif candidate_exists and continuation.draft_status != "drafted":
                continuation = continuation.model_copy(update={"draft_status": "drafted"})
        literary_source = None
        source_organization_notice = None
        try:
            literary_source = load_literary_source(
                self.session_store.workspace_root, self.workspace_id
            )
        except (OSError, ValueError):
            source_organization_notice = (
                "The saved source snapshot could not be verified. Source-derived organization is unavailable; "
                "restore a valid source snapshot to use this reference."
            )
        return build_workspace_projection(
            session=session,
            inventory=inventory,
            answers=answers,
            exploratory_answers=exploratory,
            tensions=tensions,
            reviews_open=reviews_open,
            active_revision_id=active.get("revision_id"),
            revision_base_version=active.get("base_session_version"),
            revision_target_stage=(
                self._coerce_stage(active["target_stage"])
                if active.get("target_stage") is not None
                else None
            ),
            basis_digest=self._journey.get("basis_digest"),
            current_digest=self._current_digest(session),
            guidance=guidance,
            cursor_override=focus_card_id or self._journey.get("cursor_override"),
            working_composition=composition,
            mapping_preview=mapping_preview,
            story_orientation=story_orientation,
            continuation=continuation,
            blueprint_available=(self.session_store.workspace_root / "blueprint.yaml").is_file(),
            source_organization=(
                propose_source_organization(literary_source)
                if literary_source is not None
                else None
            ),
            source_organization_notice=source_organization_notice,
            source_manifest_sha256=(
                literary_source.manifest_sha256 if literary_source is not None else None
            ),
        )

    # -- internals ---------------------------------------------------------------

    def _lifecycle_targets(
        self,
        session: SessionEnvelope,
        inventory: Any,
        *,
        answers: dict[str, str],
        tensions: dict[str, Any],
        basis_digest: str | None,
    ) -> dict[DecisionStage, LifecycleStatus]:
        """Compute persistable lifecycles for available stages (never availability)."""
        views = tuple(self._tension_view(raw) for raw in tensions.values() if isinstance(raw, dict))
        current_digest = self._current_digest(session)
        stale = bool(answers) and basis_digest is not None and basis_digest != current_digest
        targets: dict[DecisionStage, LifecycleStatus] = {}
        for stage in STAGE_ORDER:
            if session.stages[stage].availability is not StageAvailability.AVAILABLE:
                continue
            stage_cards = cards_for_stage(inventory, stage)
            stage_stale = bool(stale) and any(card.card_id in answers for card in stage_cards)
            targets[stage] = resolve_stage_lifecycle(
                stage=stage,
                stage_cards=stage_cards,
                answers=answers,
                tensions=views,
                stale=stage_stale,
            )
        return targets

    @staticmethod
    def _with_lifecycles(
        envelope: SessionEnvelope,
        targets: Mapping[DecisionStage, LifecycleStatus],
        exclude: set[DecisionStage] | frozenset[DecisionStage] = frozenset(),
    ) -> SessionEnvelope:
        """Apply lifecycle targets inside a store.update mutator."""
        stages = dict(envelope.stages)
        for stage, lifecycle in targets.items():
            if stage in exclude:
                continue
            stages[stage] = stages[stage].model_copy(update={"lifecycle": lifecycle})
        return envelope.model_copy(update={"stages": stages})

    def _inventory_for(self, session: SessionEnvelope):  # type: ignore[no-untyped-def]
        adapter = _adapter_for(session.guidance_genre)
        recommendation = session.discovery_recommendation
        active_analysis = self._active_architecture_analysis(session)
        if (
            active_analysis is not None
            and (
                recommendation is None
                or recommendation.status is not DiscoveryRecommendationStatus.UNAVAILABLE
            )
        ):
            inventory = structure_inventory_for(
                session=session,
                analysis=active_analysis,
                accepted_identity=(
                    self._canonical_identity()
                    if any(
                        reference.milestone_id == "story_identity"
                        for reference in session.accepted_milestones
                    )
                    else self._selected_discovery_identity(session)
                ),
            )
        else:
            inventory = adapter.inventory()
        validate_inventory_for(inventory, session.guidance_genre)
        return inventory

    def _available_dimension_sources(self, session: SessionEnvelope) -> tuple[PackProvenance, ...]:
        premise = session.premise.casefold()
        sources = [
            PackProvenance(
                pack_id=session.guidance_genre,
                version="domain",
                content_hash=hashlib.sha256(session.premise.encode("utf-8")).hexdigest(),
            )
        ]
        if any(token in premise for token in ("superhero", "superhuman", "masked hero", "cape", "heroic")):
            pack, digest = get_design_pack_registry().get("superhero", "0.1.0")
            sources.append(PackProvenance(pack_id=pack.pack_id, version=pack.version, content_hash=digest))
        return tuple(sources)

    def _analysis_value_is_current(
        self,
        session: SessionEnvelope,
        analysis: NarrativeArchitectureAnalysis | None,
        premise: str,
    ) -> bool:
        if analysis is None:
            return False
        if analysis.stale or analysis.premise_fingerprint != premise_fingerprint(premise):
            return False
        source_session = session.model_copy(update={"premise": premise})
        current_sources = {
            (source.pack_id, source.version): source.content_hash
            for source in self._available_dimension_sources(source_session)
        }
        return all(
            current_sources.get((source.pack_id, source.version)) == source.content_hash
            for source in analysis.source_provenance
        )

    def _analysis_is_current(self, session: SessionEnvelope) -> bool:
        return self._analysis_value_is_current(
            session,
            session.architecture_analysis,
            session.premise,
        )

    def _architecture_analysis(self, session: SessionEnvelope) -> NarrativeArchitectureAnalysis | None:
        analysis = session.architecture_analysis
        if analysis is None:
            return None
        if self._analysis_is_current(session):
            return analysis
        return analysis.model_copy(update={"stale": True})

    def _initial_composition(self, session: SessionEnvelope) -> WorkingComposition:
        analysis = self._architecture_analysis(session)
        if analysis is not None and not analysis.stale:
            return composition_from_analysis(
                workspace_id=self.workspace_id,
                analysis=analysis,
                prior=None,
            )
        sources = self._available_dimension_sources(session)
        proposals = propose_dimensions(session.premise, session.guidance_genre, sources)
        return WorkingComposition(
            workspace_id=self.workspace_id,
            composition_id=f"composition:{self.workspace_id}:1",
            schema_version=1,
            source_provenance=proposals.source_provenance,
            dimensions=proposals.proposals,
        )

    @staticmethod
    def _default_identity() -> StoryIdentity:
        return StoryIdentity.model_validate(
            {
                "title": "Untitled story",
                "core_answer": "The story's central truth is still being discovered.",
                "story_type": {"genre": "other", "mode": "other", "subgenres": []},
                "target_experience": {"primary": "dread", "progression": "rising", "avoid": []},
                "central_engine": {
                    "want": "Understand what is happening.",
                    "resistance": "The truth remains obscured.",
                    "conflict": "Certainty versus uncertainty.",
                    "stakes": "The protagonist's understanding of the world.",
                    "change": "The protagonist accepts a changed understanding.",
                },
            }
        )

    def _canonical_identity(self) -> StoryIdentity:
        path = self.session_store.workspace_root / "story_identity.yaml"
        return StoryIdentity.from_yaml(path) if path.exists() else self._default_identity()

    def _mapping_context(self, session: SessionEnvelope) -> MappingDomainContext:
        return MappingDomainContext(
            vocabulary={
                "story_type.genre": tuple(item.value for item in Genre),
                "story_type.subgenres": ("superhero",),
                "story_type.length_class": tuple(
                    item.value for item in LengthClass if item is not LengthClass.SERIES
                ),
                "target_experience.primary": ("dread", "jealous uncertainty", "wonder", "curiosity"),
            },
            source_provenance=self._available_dimension_sources(session),
        )

    def _selected_discovery_identity(self, session: SessionEnvelope) -> StoryIdentity | None:
        if not any(
            reference.milestone_id == "story_direction"
            for reference in session.accepted_milestones
        ):
            return None
        recommendation = session.discovery_recommendation
        if recommendation is None or recommendation.selected_direction_id is None:
            return None
        try:
            return recommendation.direction(
                recommendation.selected_direction_id
            ).identity_candidate
        except KeyError:
            return None

    @staticmethod
    def _validate_source_reading(
        recommendation, source: LiterarySourceManifest
    ) -> None:
        reading = recommendation.literary_source_reading
        if (
            recommendation.literary_source_manifest_sha256 != source.manifest_sha256
            or reading is None
            or reading.source_manifest_sha256 != source.manifest_sha256
        ):
            raise BeginnerWorkspaceError(
                "source-grounded Discovery is stale; reread the selected literary snapshot"
            )
        try:
            reading.validate_against_sources(
                {item.item_id: item.canvas_item.content for item in source.items},
                source_chapter_sections(source),
            )
        except ValueError as exc:
            raise BeginnerWorkspaceError(f"invalid source-grounded Discovery: {exc}") from exc

    def _refresh_composition(
        self,
        composition: WorkingComposition,
        session: SessionEnvelope,
        *,
        candidate_identity: StoryIdentity | None = None,
    ) -> WorkingComposition:
        identity = candidate_identity or self._selected_discovery_identity(session) or self._canonical_identity()
        mappings = tuple(
            mapping
            for dimension in active_dimensions(composition)
            for mapping in map_dimension(dimension, identity, self._mapping_context(session))
        )
        prior_overrides = {
            mapping.mapping_id: mapping
            for mapping in composition.mapping_records
            if mapping.review_status is MappingReviewStatus.OVERRIDDEN and mapping.author_override is not None
        }
        mappings = tuple(
            prior_overrides.get(mapping.mapping_id, mapping)
            for mapping in mappings
        )
        resolution = reconcile_review_state(composition, compose_mappings(mappings, identity))
        return composition.model_copy(
            update={
                "mapping_records": resolution.mappings,
                "tensions": resolution.tensions,
                "unmapped_remainders": resolution.unmapped_remainder,
            }
        )

    def _composition_preview(self, session: SessionEnvelope) -> tuple[WorkingComposition | None, PromotionPreview | None]:
        composition = self._active_working_composition(session)
        if composition is None:
            return None, None
        selected_identity = self._selected_discovery_identity(session)
        if (
            session.architecture_analysis is not None
            and session.discovery_recommendation is not None
            and session.discovery_recommendation.status is not DiscoveryRecommendationStatus.UNAVAILABLE
            and selected_identity is None
        ):
            refreshed = self._refresh_composition(composition, session)
            return refreshed, None
        candidate_identity = selected_identity or self._canonical_identity()
        refreshed = self._refresh_composition(
            composition,
            session,
            candidate_identity=candidate_identity,
        )
        if not refreshed.mapping_records and (
            composition.dimensions
            or composition.unmapped_remainders
            or composition.tensions
        ):
            return refreshed, None
        resolution = reconcile_review_state(
            refreshed,
            compose_mappings(refreshed.mapping_records, candidate_identity),
        )
        preview = build_promotion_preview(
            self._canonical_identity(), resolution, refreshed.mapping_records
        )
        analysis = self._active_architecture_analysis(session)
        if analysis is not None:
            mapped_component_ids = {
                mapping.source_dimension_id.removeprefix("architecture:")
                for mapping in refreshed.mapping_records
                if mapping.source_dimension_id.startswith("architecture:")
            }
            provenance_components = tuple(
                f"architecture:{component.component_id}"
                for component in analysis.components
                if component.component_id not in mapped_component_ids
                and component.activation is ArchitectureActivation.ACTIVE
            )
            unresolved_components = tuple(
                component.label
                for component in analysis.components
                if component.certainty is ArchitectureCertainty.UNCERTAIN
                and component.activation is ArchitectureActivation.SUPPRESSED
            )
            preview = preview.model_copy(
                update={
                    "preserved_as_provenance": tuple(
                        dict.fromkeys(
                            (*preview.preserved_as_provenance, *provenance_components)
                        )
                    ),
                    "unresolved_not_representable": tuple(
                        dict.fromkeys(
                            (
                                *preview.unresolved_not_representable,
                                *unresolved_components,
                            )
                        )
                    ),
                }
            )
        return refreshed, preview

    def _active_premise(self, session: SessionEnvelope) -> str:
        active = self._journey.get("active_revision")
        if isinstance(active, dict) and isinstance(active.get("premise"), str):
            return str(active["premise"])
        return session.premise

    def _active_discovery_recommendation(self, session: SessionEnvelope):
        active = self._journey.get("active_revision")
        if isinstance(active, dict) and "discovery_recommendation" in active:
            value = active.get("discovery_recommendation")
            if value is None:
                return None
            from .discovery_models import DiscoveryRecommendation

            return DiscoveryRecommendation.model_validate_json(json.dumps(value))
        return session.discovery_recommendation

    def _current_source_digest(self) -> str | None:
        try:
            source = load_literary_source(self.session_store.workspace_root, self.workspace_id)
        except (OSError, ValueError) as exc:
            raise BeginnerWorkspaceError("the saved literary source could not be verified") from exc
        return source.manifest_sha256 if source is not None else None

    def _active_architecture_analysis(
        self,
        session: SessionEnvelope,
    ) -> NarrativeArchitectureAnalysis | None:
        active = self._journey.get("active_revision")
        if isinstance(active, dict) and active.get("architecture_analysis") is not None:
            return NarrativeArchitectureAnalysis.model_validate_json(
                json.dumps(active["architecture_analysis"])
            )
        return session.architecture_analysis

    def _active_working_composition(self, session: SessionEnvelope) -> WorkingComposition | None:
        active = self._journey.get("active_revision")
        if isinstance(active, dict) and active.get("working_composition") is not None:
            return WorkingComposition.model_validate_json(
                json.dumps(active["working_composition"])
            )
        return session.working_composition

    def _store_working_composition(
        self,
        expected: int,
        command_id: str | None,
        composition: WorkingComposition,
        session: SessionEnvelope,
    ) -> WorkingComposition:
        refreshed = self._refresh_composition(composition, session)
        active = self._journey.get("active_revision")
        if isinstance(active, dict):
            # Preserve optimistic concurrency semantics without writing the
            # exploratory composition into the parent session.
            saved = self.session_store.update(expected, lambda current: current)
            active["working_composition"] = refreshed.model_dump(mode="json")
            self._journey["active_revision"] = active
            self._save_journey()
            result = refreshed
        else:
            saved = self.session_store.update(
                expected,
                lambda current: current.model_copy(update={"working_composition": refreshed}),
            )
            result = saved.working_composition or refreshed
        self._complete_command(command_id, "composition", _freeze_composition(result))
        return result

    def _current_digest(self, session: SessionEnvelope) -> str:
        del session
        return json.dumps(guidance_source_fingerprints(), sort_keys=True, separators=(",", ":"))

    def _require_card(self, inventory, card_id: str):  # type: ignore[no-untyped-def]
        try:
            return inventory.card(card_id)
        except KeyError as exc:
            raise BeginnerWorkspaceError(f"unknown card: {card_id}") from exc

    def _stage_of(self, inventory, card_id: str) -> DecisionStage:  # type: ignore[no-untyped-def]
        from .projections import QUALIFICATION_STAGE_BY_DECISION

        card = self._require_card(inventory, card_id)
        for stage, qualification in QUALIFICATION_STAGE_BY_DECISION.items():
            if card.stage is qualification:
                return stage
        raise BeginnerWorkspaceError(f"card has no decision stage: {card_id}")

    def _require_available(self, session: SessionEnvelope, stage: DecisionStage) -> None:
        if session.stages[stage].availability is not StageAvailability.AVAILABLE:
            raise LockedStageError(f"stage is locked: {stage.value}")

    def _check_version(self, session: SessionEnvelope, expected: int) -> None:
        if session.session_version != expected:
            raise BeginnerConcurrencyError(
                f"session version mismatch: expected {expected}, found {session.session_version}"
            )

    def _coerce_stage(self, stage: DecisionStage | str) -> DecisionStage:
        if isinstance(stage, DecisionStage):
            return stage
        try:
            return DecisionStage(stage)
        except ValueError as exc:
            raise BeginnerWorkspaceError(f"unknown stage: {stage!r}") from exc

    def _cursor_card(self, session: SessionEnvelope, inventory):  # type: ignore[no-untyped-def]
        from .projections import _resolve_cursor

        answers = dict(self._journey.get("answers") or {})
        ordered = [(stage, card) for stage in STAGE_ORDER for card in cards_for_stage(inventory, stage)]
        available = {
            stage for stage in STAGE_ORDER if session.stages[stage].availability is StageAvailability.AVAILABLE
        }
        return _resolve_cursor(ordered, available, answers, self._journey.get("cursor_override"))

    @staticmethod
    def _tension_view(raw: Mapping[str, Any]) -> TensionView:
        return TensionView(
            tension_id=str(raw["tension_id"]),
            card_id=str(raw["card_id"]),
            detail=str(raw["detail"]),
            blocking=bool(raw["blocking"]),
            acknowledged=bool(raw["acknowledged"]),
        )

    # -- journey sidecar ---------------------------------------------------------

    def _default_journey(self) -> dict[str, Any]:
        return {
            "version": 1,
            "answers": {},
            "tensions": {},
            "reviews_open": [],
            "reassessed_cards": [],
            "basis_digests": {},
            "active_revision": None,
            "basis_digest": None,
            "cursor_override": None,
            "acceptance_log": [],
            "pending_discovery_supersedes": None,
        }

    def _load_journey(self) -> dict[str, Any]:
        try:
            payload = json.loads(self._journey_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return self._default_journey()
        except (OSError, ValueError) as exc:
            raise BeginnerWorkspaceError(f"could not load journey state: {exc}") from exc
        if not isinstance(payload, dict):
            raise BeginnerWorkspaceError("could not load journey state: expected an object")
        journey = self._default_journey()
        journey.update({key: payload[key] for key in journey if key in payload})
        return journey

    def _save_journey(self) -> None:
        payload = json.dumps(self._journey, sort_keys=True, separators=(",", ":"))
        try:
            self._journey_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._journey_path.parent,
                prefix=f".{self._journey_path.name}.",
                delete=False,
            ) as temporary:
                temporary.write(payload)
                temporary.flush()
                os.fsync(temporary.fileno())
                temporary_path = Path(temporary.name)
            os.replace(temporary_path, self._journey_path)
        except OSError as exc:
            raise BeginnerWorkspaceError(f"could not persist journey state: {exc}") from exc
