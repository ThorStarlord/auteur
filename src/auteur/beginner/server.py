"""Thin local JSON API over BeginnerWorkspaceApplication (Task 6).

Routes (all JSON):
- POST /api/beginner/workspaces -> create workspace; 201 + full projection.
- GET /api/beginner/workspaces/<workspace_id> -> full projection read.
- POST /api/beginner/workspaces/<workspace_id>/commands/<command> -> journey
  command with a full MutationCommand envelope; 200 + full projection.
- POST /api/beginner/quick-draft -> provisional first-scene draft with optional reader-experience intent.
- GET/POST /api/beginner/quick-draft/<session>/... -> inspect/edit provisional draft.
- POST /api/beginner/chapters/<chapter>/reconcile-new-elements -> explicit
  keep/update-story, intentional-divergence, or revise-to-plan decision.

The handler holds no narrative rules: the sealed fixture premise enters only
via workspace creation passthrough and every mutation delegates to
BeginnerWorkspaceApplication. Error mapping: 400 malformed envelope, 409
concurrency/idempotency conflicts, 422 domain/readiness rejection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import mimetypes
import re
import secrets
import threading
from dataclasses import asdict, dataclass, is_dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse, parse_qs

from pydantic import ValidationError
import yaml

from auteur.llm import LLMClient
from auteur.llm.factory import build_client

from . import literary_discovery
from .application import BeginnerWorkspaceApplication, BeginnerWorkspaceError
from .architecture_analysis import (
    ArchitectureAnalyzer,
    DeterministicArchitectureAnalyzer,
    ProviderArchitectureAnalyzer,
    ResilientArchitectureAnalyzer,
)
from .architecture_models import ArchitectureFacet, ArchitectureRole
from .drafting import (
    accept_beginner_chapter,
    complete_candidate_chapter_review_host_agent,
    prepare_candidate_chapter_review_host_agent,
    review_candidate_chapter,
)
from .discovery import (
    DeterministicDiscoveryRecommender,
    DiscoveryRecommender,
    StoryDiscoveryRecommender,
)
from .contracts import MutationCommand
from .persistence import BeginnerConcurrencyError, BeginnerPersistenceError
from .studio_store import CanvasStore, list_canvas_summaries
from .literary_formalization import (
    StudioArchitectureContext,
    build_literary_source_manifest,
    canvas_fingerprint,
    load_literary_source,
)
from .studio_full_evidence import project_legacy_genre_evidence
from .studio_architecture import (
    apply_architecture_review, complete_architecture, prepare_architecture, project_architecture,
)
from .studio_architecture_discovery import (
    complete_architecture_discovery, prepare_architecture_discovery, project_architecture_discoveries,
    record_possibility_decision,
)
from .studio_architecture_synthesis import (
    complete_architecture_synthesis, prepare_architecture_synthesis, project_architecture_synthesis,
)
from .studio_architecture_verification import (
    complete_claim_verification, prepare_claim_verification, project_claim_verifications,
)
from .studio_architecture_consequence import (
    complete_architecture_consequence, prepare_architecture_consequence, project_architecture_consequence,
)
from .studio_architecture_reconsideration import (
    complete_consequence_reconsideration, prepare_consequence_reconsideration, project_consequence_reconsiderations,
)
from .studio_architecture_inquiry import (
    complete_architecture_inquiry, prepare_architecture_inquiry, project_architecture_inquiry,
)
from .studio_mentor import complete_mentor, prepare_mentor, project_mentor
from .studio_realization import (
    apply_realization_review, complete_realization, prepare_realization, project_realization,
    realization_proposal_source, literary_context, historical_literary_sources, literary_source_fingerprints,
)
from .studio_projection import project_studio_graph
from .studio_impact import preview_studio_impact
from .studio_architecture_question_projection import project_architecture_questions
from .studio_series_context import project_series_context
from .studio_series_planning import (
    enter_repeated_book_planning_from_studio,
    project_repeated_book_planning,
)
from .studio_series_book_direction import (
    accept_book_direction_handoff,
    complete_book_direction_handoff,
    prepare_book_direction_handoff,
    project_book_direction_workflow,
)
from .studio_series_lifecycle import (
    accept_book_outcome,
    import_book_expression_source,
    propose_book_outcome,
)
from .studio_book_development import (
    apply_book_revision, book_number_from_path, complete_book_revision, prepare_book_revision,
    prepare_initial_book_development, preview_book_scope, project_book_development,
)
from .workspace_index import list_workspace_summaries
from .projections import WorkspaceProjection
from .continuation import build_contextual_chapter_plan, build_contextual_scene_plans
from .chapter_planning import (
    _chapter_outline_path,
    accept_chapter_plan,
    prepare_chapter_plan,
    project_chapter_planning,
)
from .book_progress import accepted_book_review_copy, project_book_progress
from .post_draft import (
    accept_latest_chapter,
    prepare_creative_divergence_resolution,
    prepare_revision_handoff,
    project_chapter_outcome,
    project_draft_review,
    project_next_chapter_context,
)
from .scene_realization_handoff import (
    accept_scene_realization_handoff,
    complete_scene_realization_handoff,
    prepare_scene_realization_handoff,
    project_scene_realization_handoff,
)
from auteur.quick_draft import (
    complete_quick_draft_host_agent_response,
    prepare_quick_draft_host_agent_request,
    prepare_quick_draft_shape_handoff,
    project_quick_draft_discoveries,
    project_quick_draft_session,
    run_quick_draft,
    save_quick_draft_revision,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BeginnerRuntimeDependencies:
    architecture_analyzer: ArchitectureAnalyzer
    discovery_recommender: DiscoveryRecommender
    drafting_client: LLMClient | None = None


def default_runtime_dependencies() -> BeginnerRuntimeDependencies:
    return BeginnerRuntimeDependencies(
        architecture_analyzer=DeterministicArchitectureAnalyzer(),
        discovery_recommender=DeterministicDiscoveryRecommender(),
        drafting_client=None,
    )


class BeginnerRequestError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _enum_value(value: Any) -> Any:
    return value.value if hasattr(value, "value") else value


def _json_value(value: Any) -> Any:
    if is_dataclass(value):
        return _json_value(asdict(value))
    if hasattr(value, "model_dump"):
        return _json_value(value.model_dump(mode="json"))
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "value"):
        return value.value
    return value


def projection_to_dict(
    projection: WorkspaceProjection, *, workspace_id: str, project_root: Path | None = None
) -> dict[str, Any]:
    card = projection.decision_card
    decision_workspace = projection.decision_workspace
    guidance_inspector = projection.guidance_inspector
    literary_source = (
        load_literary_source(project_root, workspace_id)
        if project_root is not None else None
    )
    return {
        "workspace": {
            "workspace_id": workspace_id,
            "session_version": projection.session_version,
            "literary_source": None if literary_source is None else literary_source.model_dump(mode="json"),
        },
        "session_version": projection.session_version,
        "navigator": [
            {
                "stage": _enum_value(entry.stage),
                "lifecycle": _enum_value(entry.lifecycle),
                "availability": _enum_value(entry.availability),
                "total_cards": entry.total_cards,
                "answered_cards": entry.answered_cards,
                "current_card_id": entry.current_card_id,
                "review_available": entry.review_available,
                "ready_to_accept": entry.ready_to_accept,
                "at_risk_if_accepted": entry.at_risk_if_accepted,
                "stale": entry.stale,
                "canonical_ref": entry.canonical_ref,
            }
            for entry in projection.navigator
        ],
        "decision_card": (
            None
            if card is None
            else {
                "card_id": card.card_id,
                "stage": _enum_value(card.stage),
                "question": card.question,
                "options": list(card.options),
                "selected_option": card.selected_option,
                "recommendation": card.recommendation,
                "why_this_matters": card.why_this_matters,
                "narrative_principle": card.narrative_principle,
                "warnings_or_tensions": list(card.warnings_or_tensions),
                "downstream_consequences": list(card.downstream_consequences),
                "evidence": list(card.evidence),
                "option_impacts": {
                    option: impact.model_dump(mode="json") if hasattr(impact, "model_dump") else impact
                    for option, impact in card.option_impacts.items()
                },
                "is_exploratory": card.is_exploratory,
            }
        ),
        "decision_workspace": (
            None
            if decision_workspace is None
            else {
                "current_focus": {
                    "stage": _enum_value(decision_workspace.current_focus.stage),
                    "position": decision_workspace.current_focus.position,
                    "question": decision_workspace.current_focus.question,
                    "why_this_matters_now": decision_workspace.current_focus.why_this_matters_now,
                },
                "options": [
                    {
                        "label": option.label,
                        "selected": option.selected,
                        "recommended": option.recommended,
                    }
                    for option in decision_workspace.options
                ],
                "immediate_consequence": decision_workspace.immediate_consequence,
                "working_state": decision_workspace.working_state,
                "active_issue_summary": decision_workspace.active_issue_summary,
                "next_action": decision_workspace.next_action,
                "authority_status": decision_workspace.authority_status,
            }
        ),
        "guidance_inspector": (
            None
            if guidance_inspector is None
            else {
                "recommendation": guidance_inspector.recommendation,
                "recommendation_rationale": guidance_inspector.recommendation_rationale,
                "selected_choice_relationship": guidance_inspector.selected_choice_relationship,
                "context_guidance": {
                    "reader_experience": guidance_inspector.context_guidance.reader_experience,
                    "emotional_promise": guidance_inspector.context_guidance.emotional_promise,
                    "narrative_promise": guidance_inspector.context_guidance.narrative_promise,
                    "genre_conventions": list(guidance_inspector.context_guidance.genre_conventions),
                    "patterns": list(guidance_inspector.context_guidance.patterns),
                    "craft_principle": guidance_inspector.context_guidance.craft_principle,
                    "common_failure_mode": guidance_inspector.context_guidance.common_failure_mode,
                },
                "narrative_consequences": [
                    {
                        "semantic_area": _enum_value(consequence.semantic_area),
                        "summary": consequence.summary,
                        "implications": list(consequence.implications),
                        "what_becomes_easier": list(consequence.what_becomes_easier),
                        "what_becomes_harder": list(consequence.what_becomes_harder),
                        "risks": list(consequence.risks),
                        "compensating_requirements": list(consequence.compensating_requirements),
                    }
                    for consequence in guidance_inspector.narrative_consequences
                ],
                "option_comparisons": [
                    {
                        "label": comparison.label,
                        "reader_experience": comparison.reader_experience,
                        "aesthetic_framing": comparison.aesthetic_framing,
                        "expected_tropes": list(comparison.expected_tropes),
                        "narrative_structure": comparison.narrative_structure,
                        "relationship_explanation": comparison.relationship_explanation,
                        "narrative_promise": comparison.narrative_promise,
                        "genre_conventions": list(comparison.genre_conventions),
                        "tradeoffs": list(comparison.tradeoffs),
                    }
                    for comparison in guidance_inspector.option_comparisons
                ],
                "alternatives": list(guidance_inspector.alternatives),
                "tradeoffs": list(guidance_inspector.tradeoffs),
                "craft_principles": list(guidance_inspector.craft_principles),
                "evidence": list(guidance_inspector.evidence),
                "freshness": guidance_inspector.freshness,
                "authority_status": guidance_inspector.authority_status,
            }
        ),
        "stage_status": {
            _enum_value(stage): {
                "stage": _enum_value(status.stage),
                "lifecycle": _enum_value(status.lifecycle),
                "availability": _enum_value(status.availability),
            }
            for stage, status in projection.stage_status.items()
        },
        "warnings": list(projection.warnings),
        "tensions": [
            {
                "tension_id": tension.tension_id,
                "card_id": tension.card_id,
                "detail": tension.detail,
                "blocking": tension.blocking,
                "acknowledged": tension.acknowledged,
            }
            for tension in projection.tensions
        ],
        "reviews": {
            _enum_value(stage): {
                "stage": _enum_value(review.stage),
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
            }
            for stage, review in projection.reviews.items()
        },
        "canonical_refs": [ref.model_dump(mode="json") for ref in projection.canonical_refs],
        "revision": {
            "active_revision_id": projection.revision.active_revision_id,
            "is_exploration": projection.revision.is_exploration,
            "at_risk_stages": [_enum_value(stage) for stage in projection.revision.at_risk_stages],
            "base_session_version": projection.revision.base_session_version,
            "target_stage": _enum_value(projection.revision.target_stage),
        },
        "available_actions": list(projection.available_actions),
        "primary_action": (
            None
            if projection.primary_action is None
            else {
                "action_id": projection.primary_action.action_id,
                "label": projection.primary_action.label,
                "kind": projection.primary_action.kind,
                "reason": projection.primary_action.reason,
            }
        ),
        "working_composition": (
            None
            if projection.working_composition is None
            else projection.working_composition.model_dump(mode="json")
        ),
        "mapping_preview": (
            None
            if projection.mapping_preview is None
            else projection.mapping_preview.model_dump(mode="json")
            if hasattr(projection.mapping_preview, "model_dump")
            else projection.mapping_preview
        ),
        "identity_consequences": projection.identity_consequences,
        "story_orientation": (
            None
            if projection.story_orientation is None
            else projection.story_orientation.model_dump(mode="json")
        ),
        "primary_surface": projection.primary_surface,
        "discovery": (
            None if projection.discovery is None else projection.discovery.model_dump(mode="json")
        ),
        "identity_candidate": (
            None
            if projection.identity_candidate is None
            else projection.identity_candidate.model_dump(mode="json")
        ),
        "source_organization": (
            None
            if projection.source_organization is None
            else projection.source_organization.model_dump(mode="json")
        ),
        "source_organization_notice": projection.source_organization_notice,
        "continuation": (
            None
            if projection.continuation is None
            else projection.continuation.model_dump(mode="json")
        ),
    }


_COMMAND_HANDLERS: dict[str, str] = {
    "select": "select_working_option",
    "continue": "continue_decision",
    "open-review": "open_milestone_review",
    "reassess": "reassess_guidance",
    "acknowledge": "acknowledge_tension",
    "acknowledge-remainder": "acknowledge_unmapped_remainder",
    "confirm-dimension": "confirm_dimension",
    "reject-dimension": "reject_dimension",
    "add-dimension": "add_author_dimension",
    "override-mapping": "override_mapping",
    "open-revision": "open_revision",
    "cancel-revision": "cancel_revision",
    "request-acceptance": "request_acceptance",
    "accept-direction": "accept_story_direction",
    "accept-identity": "accept_story_identity",
    "accept-structure": "accept_whole_story_structure",
    "accept-revised-direction": "accept_revised_story_direction",
    "accept-revised-identity": "accept_revised_story_identity",
    "accept-revised-structure": "accept_revised_whole_story_structure",
    "continue-architecture": "continue_from_architecture",
    "select-direction": "select_story_direction",
    "confirm-architecture-component": "confirm_architecture_component",
    "suppress-architecture-component": "suppress_architecture_component",
    "restore-architecture-component": "restore_architecture_component",
    "rename-architecture-component": "rename_architecture_component",
    "choose-architecture-alternative": "choose_architecture_alternative",
    "set-architecture-component-role": "set_architecture_component_role",
    "add-architecture-component": "add_architecture_component",
    "reanalyze-premise": "reanalyze_premise",
    "propose-outline": "propose_outline",
    "accept-outline": "accept_outline",
    "revise-outline": "revise_outline",
    "reject-outline": "reject_outline",
    "reopen-outline": "reopen_outline",
    "propose-chapter-plan": "propose_chapter_plan",
    "accept-chapter-plan": "accept_chapter_plan",
    "propose-scene-plans": "propose_scene_plans",
    "revise-scene-plans": "revise_scene_plans",
    "accept-scene-plans": "accept_scene_plans",
    "prepare-draft-handoff": "prepare_draft_handoff",
    "seed-blueprint": "seed_blueprint",
    "draft-chapter-1": "draft_chapter_one",
    "use-studio-working-prose-draft": "stage_studio_working_prose_draft",
}

_IDEMPOTENCY_MARKERS = ("already in progress", "receipt mismatch", "intent conflict", "already exists")


def _is_idempotency_conflict(message: str) -> bool:
    lowered = message.lower()
    return any(marker in lowered for marker in _IDEMPOTENCY_MARKERS)


class _RequestHandler(BaseHTTPRequestHandler):
    project_root: Path
    dependencies: BeginnerRuntimeDependencies
    studio_development_default: bool = True

    _BROWSER_ASSETS = {
        "/": "index.html",
        "/index.html": "index.html",
        "/beginner.html": "index.html",
        "/app.js": "app.js",
        "/styles.css": "styles.css",
        "/studio.html": "studio.html",
        "/studio.js": "studio.js",
        "/studio_explanations.js": "studio_explanations.js",
        "/studio_explanation_views.js": "studio_explanation_views.js",
        "/studio_unfolding.js": "studio_unfolding.js",
        "/studio_unfolding_controller.js": "studio_unfolding_controller.js",
        "/studio_mentor_context.js": "studio_mentor_context.js",
        "/studio_mentor_dialogue_controller.js": "studio_mentor_dialogue_controller.js",
        "/studio_mentorship.js": "studio_mentorship.js",
        "/studio_full_architecture.js": "studio_full_architecture.js",
        "/studio_full_architecture_controller.js": "studio_full_architecture_controller.js",
        "/studio_atelier_model.js": "studio_atelier_model.js",
        "/studio_atelier_series.js": "studio_atelier_series.js",
        "/studio_atelier_series_lifecycle.js": "studio_atelier_series_lifecycle.js",
        "/studio_atelier_questions.js": "studio_atelier_questions.js",
        "/studio_atelier_discovery.js": "studio_atelier_discovery.js",
        "/studio_atelier_book.js": "studio_atelier_book.js",
        "/studio_atelier_impact.js": "studio_atelier_impact.js",
        "/studio_atelier.js": "studio_atelier.js",
        "/studio_atelier.css": "studio_atelier.css",
        "/studio_atelier_desk.css": "studio_atelier_desk.css",
        "/studio_architecture_reader.js": "studio_architecture_reader.js",
        "/studio_architecture_revision_bridge.js": "studio_architecture_revision_bridge.js",
        "/studio_architecture_graph_actions.js": "studio_architecture_graph_actions.js",
        "/studio_architecture_graph_selection.js": "studio_architecture_graph_selection.js",
        "/studio_architecture_agent_bridge.js": "studio_architecture_agent_bridge.js",
        "/studio_architecture_creative_panel.js": "studio_architecture_creative_panel.js",
        "/studio_architecture_creative_feedback.js": "studio_architecture_creative_feedback.js",
        "/studio_architecture_consequence.js": "studio_architecture_consequence.js",
        "/studio_architecture_consequence.css": "studio_architecture_consequence.css",
        "/studio_architecture_synthesis.js": "studio_architecture_synthesis.js",
        "/studio_architecture_synthesis.css": "studio_architecture_synthesis.css",
        "/studio_architecture_creative.css": "studio_architecture_creative.css",
        "/studio_architecture_revision_compare.mjs": "studio_architecture_revision_compare.mjs",
        "/studio_architecture_revision_view.mjs": "studio_architecture_revision_view.mjs",
        "/studio_architecture_revision.css": "studio_architecture_revision.css",
        "/studio.css": "studio.css",
    }

    def log_message(self, format: str, *args: Any) -> None:
        logger.info(format, *args)

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(_json_value(payload), ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BeginnerRequestError(400, "Request body must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise BeginnerRequestError(400, "Request body must be a JSON object")
        return payload

    def _handle_error(self, error: Exception) -> None:
        if isinstance(error, BeginnerRequestError):
            self._send_json(error.status, {"error": error.message})
        elif isinstance(error, ValidationError):
            self._send_json(400, {"error": f"malformed command envelope: {error}"})
        elif isinstance(error, BeginnerConcurrencyError):
            self._send_json(409, {"error": str(error)})
        elif isinstance(error, BeginnerWorkspaceError):
            if _is_idempotency_conflict(str(error)):
                self._send_json(409, {"error": str(error)})
            else:
                self._send_json(422, {"error": str(error)})
        elif isinstance(error, BeginnerPersistenceError):
            self._send_json(409, {"error": str(error)})
        elif isinstance(error, ValueError):
            self._send_json(400, {"error": str(error)})
        else:
            logger.exception("Unhandled beginner workspace request error")
            self._send_json(500, {"error": "Internal server error"})

    def _app_for(self, workspace_id: str) -> BeginnerWorkspaceApplication:
        return BeginnerWorkspaceApplication(
            self.project_root,
            workspace_id,
            architecture_analyzer=self.dependencies.architecture_analyzer,
            discovery_recommender=self.dependencies.discovery_recommender,
            drafting_client=self.dependencies.drafting_client,
        )

    def _serve_browser_asset(self, path: str) -> bool:
        filename = ("studio.html" if path == "/" and self.studio_development_default
                    else self._BROWSER_ASSETS.get(path))
        if filename is None:
            return False
        asset = Path(__file__).parent / "browser" / filename
        if not asset.is_file():
            self._send_json(404, {"error": "Browser asset not found"})
            return True
        body = asset.read_bytes()
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        return True

    def do_GET(self) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        try:
            if self._serve_browser_asset(path):
                return
            parts = [part for part in path.split("/") if part]
            if parts == ["api", "beginner", "health"]:
                from auteur.open_app import project_fingerprint

                self._send_json(
                    200,
                    {
                        "app": "auteur",
                        "surface": "beginner",
                        "status": "ok",
                        # Lets `auteur open` refuse to reuse a server that is
                        # serving a different project (T4 trial).
                        "project": project_fingerprint(self.project_root),
                    },
                )
                return
            if parts == ["api", "beginner", "book", "progress"]:
                self._send_json(200, project_book_progress(self.project_root))
                return
            if parts == ["api", "beginner", "book", "review-copy"]:
                try:
                    review_copy = accepted_book_review_copy(self.project_root)
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, str(exc)) from exc
                except (OSError, ValueError, yaml.YAMLError) as exc:
                    raise BeginnerRequestError(409, str(exc)) from exc
                self._send_json(200, review_copy)
                return
            if parts == ["api", "beginner", "workspaces"]:
                self._send_json(
                    200,
                    {"workspaces": [item.model_dump(mode="json") for item in list_workspace_summaries(self.project_root)]},
                )
                return
            if len(parts) == 4 and parts[:3] == ["api", "beginner", "quick-draft"]:
                projection = project_quick_draft_session(self.project_root, parts[3])
                source = (projection["draft"].get("backend_request") or {}).get("literary_source")
                if source is not None:
                    try:
                        projection["historical_sources"] = historical_literary_sources(
                            self.project_root,
                            source,
                            candidate_session_id=projection.get("session_id"),
                            candidate_text=projection.get("draft_text"),
                        )
                    except (OSError, ValueError, KeyError, TypeError, BeginnerPersistenceError, BeginnerConcurrencyError):
                        projection["literary_source_unavailable"] = True
                self._send_json(200, projection)
                return
            if (
                len(parts) == 5
                and parts[:3] == ["api", "beginner", "quick-draft"]
                and parts[4] == "readings"
            ):
                try:
                    result = literary_discovery.project(
                        self.project_root, parts[3]
                    )
                    self._send_json(200, result)
                except (OSError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 5
                and parts[:3] == ["api", "beginner", "quick-draft"]
                and parts[4] == "discoveries"
            ):
                self._send_json(200, project_quick_draft_discoveries(self.project_root, parts[3]))
                return
            if len(parts) == 5 and parts[:3] == ["api", "beginner", "chapters"]:
                try:
                    chapter_index = int(parts[3])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                action = parts[4]
                try:
                    if action == "review":
                        review = _json_value(project_draft_review(self.project_root, chapter_index))
                        review["automated_review_available"] = (
                            self.dependencies.drafting_client is not None
                            and review["review_action_ready"]
                        )
                        self._send_json(200, review)
                        return
                    if action == "outcome":
                        self._send_json(200, project_chapter_outcome(self.project_root, chapter_index))
                        return
                    if action == "next":
                        self._send_json(200, project_next_chapter_context(self.project_root, chapter_index))
                        return
                    if action == "plan":
                        planning = (
                            project_chapter_planning(self.project_root, chapter_index)
                            if chapter_index > 1 else None
                        )
                        self._send_json(
                            200,
                            {
                                "plan": build_contextual_chapter_plan(self.project_root, chapter_index),
                                "scenes": build_contextual_scene_plans(self.project_root, chapter_index),
                                "planning": planning,
                            },
                        )
                        return
                except (FileNotFoundError, OSError, RuntimeError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
            if parts == ["api", "beginner", "studio", "impact"]:
                artifact = parse_qs(urlparse(self.path).query).get("artifact", [None])[0]
                if not isinstance(artifact, str) or not artifact or len(artifact) > 120:
                    raise BeginnerRequestError(400, "artifact query must identify an existing artifact")
                try:
                    preview = preview_studio_impact(self.project_root, artifact)
                except ValueError as exc:
                    raise BeginnerRequestError(404, str(exc)) from exc
                self._send_json(200, preview)
                return
            if parts == ["api", "beginner", "studio", "graph"]:
                workspace = parse_qs(urlparse(self.path).query).get("workspace", [None])[0]
                orientation = None
                session_version = None
                if workspace:
                    try:
                        current = self._app_for(workspace).projection()
                    except (BeginnerPersistenceError, ValueError) as exc:
                        raise BeginnerRequestError(404, "story workspace not found") from exc
                    session_version = current.session_version
                    orientation = None if current.story_orientation is None else current.story_orientation.model_dump(mode="json")
                self._send_json(200, project_studio_graph(
                    self.project_root, workspace_id=workspace,
                    session_version=session_version, story_orientation=orientation,
                ))
                return
            if (len(parts) == 6 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "realization"):
                try:
                    self._send_json(200, project_realization(CanvasStore(self.project_root, parts[4])))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "realization" and parts[6] == "requests"):
                try:
                    source = realization_proposal_source(CanvasStore(self.project_root, parts[4]), parts[7])
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                if source is None:
                    raise BeginnerRequestError(404, "proposal source unavailable")
                self._send_json(200, source)
                return
            if (len(parts) == 6 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "mentor"):
                try:
                    self._send_json(200, project_mentor(CanvasStore(self.project_root, parts[4])))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 6 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "architecture"):
                try:
                    self._send_json(200, project_architecture(CanvasStore(self.project_root, parts[4])))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 6 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "series-context"):
                # Read-only: this canvas's working Book architectures and the project's Series plan and
                # Directions, each through its own owner. Nothing is linked, accepted or written.
                try:
                    self._send_json(200, project_series_context(self.project_root, parts[4]))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "books"] and parts[8] == "planning"):
                try:
                    book_number = int(parts[7])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "Book number must be an integer") from exc
                if book_number <= 1:
                    raise BeginnerRequestError(400, "Book number must be greater than 1")
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                try:
                    self._send_json(200, project_repeated_book_planning(self.project_root, book_number))
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "books"] and parts[8] == "direction"):
                try:
                    book_number = int(parts[7])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "Book number must be an integer") from exc
                if not 1 < book_number <= 60:
                    raise BeginnerRequestError(400, "Book number must be from 2 to 60")
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                    self._send_json(200, project_book_direction_workflow(self.project_root, book_number))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (len(parts) == 6 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "architecture-questions"):
                # Read-only: the working Architecture's open questions as recorded (continuing identities, earlier
                # formulations, legacy wording and those no longer open) and the Working Book decisions that refer to
                # them by recorded identity. Nothing is accepted, stored or inferred.
                try:
                    store = CanvasStore(self.project_root, parts[4])
                    store.load()
                    self._send_json(200, project_architecture_questions(store))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) in (7, 8) and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "books" and (len(parts) == 7 or parts[7] == "scope")):
                # Read-only: one working Book and where its revision lifecycle stands, from its own owner.
                try:
                    number = book_number_from_path(parts[6])
                    if len(parts) == 7:
                        self._send_json(200, project_book_development(self.project_root, parts[4], number))
                    else:
                        query = parse_qs(urlparse(self.path).query)
                        targets = [t for t in ",".join(query.get("targets", [])).split(",") if t]
                        self._send_json(200, preview_book_scope(self.project_root, parts[4], number,
                                                                {"targets": targets}))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:] == ["architecture", "discovery"]):
                try:
                    self._send_json(200, project_architecture_discoveries(
                        CanvasStore(self.project_root, parts[4])
                    ))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:] == ["architecture", "inquiry"]):
                try:
                    self._send_json(200, project_architecture_inquiry(
                        CanvasStore(self.project_root, parts[4])
                    ))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "consequence"] and parts[8] == "reconsiderations"
                    and len(parts[7]) == 64 and all(c in "0123456789abcdef" for c in parts[7])):
                # Read-only: the reconsiderations of one saved analysis, each with its binding and owner-validated answer.
                try:
                    self._send_json(200, {"reconsiderations": project_consequence_reconsiderations(
                        CanvasStore(self.project_root, parts[4]), parts[7])})
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:] == ["architecture", "synthesis"]):
                # Read-only: the latest synthesis of selected developments, its standing now, and the earlier syntheses.
                try:
                    self._send_json(200, project_architecture_synthesis(CanvasStore(self.project_root, parts[4])))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "synthesis"] and parts[8] == "verifications"):
                # Read-only: each claim's newest claim-basis verification for one synthesis, with its standing now.
                try:
                    self._send_json(200, project_claim_verifications(CanvasStore(self.project_root, parts[4]), parts[7]))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:] == ["architecture", "consequence"]):
                # Read-only: the analyses of pending revisions on this canvas, and the latest one's standing now.
                try:
                    self._send_json(200, project_architecture_consequence(
                        CanvasStore(self.project_root, parts[4])
                    ))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:] == ["architecture", "full-evidence"]):
                # Read-only, exact candidate-scoped legacy source provenance. No genre
                # registry fallback, no automatic pack applicability or story acceptance.
                try:
                    projection = project_architecture(CanvasStore(self.project_root, parts[4]))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                candidate = projection.get("candidate")
                evidence = project_legacy_genre_evidence(candidate)
                self._send_json(200, {
                    "canvas_id": parts[4],
                    "candidate_request_sha256": projection.get("candidate_request_sha256"),
                    "source_status": projection.get("status"),
                    "legacyEvidence": evidence,
                    "genreEvidence": [],
                    "acceptedIdentity": None,
                    "acceptedStructure": None,
                })
                return
            if parts == ["api", "beginner", "studio", "canvases"]:
                self._send_json(200, {"canvases": list_canvas_summaries(self.project_root)})
                return
            if len(parts) == 5 and parts[:4] == ["api", "beginner", "studio", "canvases"]:
                try:
                    canvas = CanvasStore(self.project_root, parts[4]).load()
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                self._send_json(200, canvas.model_dump(mode="json"))
                return
            if (
                len(parts) == 7
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4] == "chapters"
                and parts[6] == "scene-realization"
            ):
                try:
                    chapter_index = int(parts[5])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                try:
                    self._send_json(
                        200,
                        project_scene_realization_handoff(
                            self._app_for(parts[3]), chapter_index=chapter_index
                        ),
                    )
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            # GET /api/beginner/workspaces/<workspace_id>
            if len(parts) == 4 and parts[:3] == ["api", "beginner", "workspaces"]:
                workspace_id = parts[3]
                try:
                    projection = self._app_for(workspace_id).projection()
                except BeginnerPersistenceError as exc:
                    raise BeginnerRequestError(404, str(exc)) from exc
                self._send_json(200, projection_to_dict(
                    projection, workspace_id=workspace_id, project_root=self.project_root
                ))
                return
            self._send_json(404, {"error": "Not found"})
        except Exception as exc:
            self._handle_error(exc)

    def do_POST(self) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        try:
            parts = [part for part in path.split("/") if part]
            if (len(parts) == 10 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "books"]
                    and parts[8] == "direction" and parts[9] in {"prepare", "host-agent-response", "accept"}):
                try:
                    book_number = int(parts[7])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "Book number must be an integer") from exc
                if not 1 < book_number <= 60:
                    raise BeginnerRequestError(400, "Book number must be from 2 to 60")
                payload = self._read_json()
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                    if parts[9] == "prepare":
                        result = prepare_book_direction_handoff(self.project_root, book_number)
                    elif parts[9] == "host-agent-response":
                        response = payload.get("response")
                        if not isinstance(response, dict):
                            raise BeginnerRequestError(400, "response must be a host-agent response object")
                        result = complete_book_direction_handoff(self.project_root, book_number, response)
                    else:
                        proposal_id = payload.get("proposal_id")
                        rationale = payload.get("rationale")
                        if not isinstance(proposal_id, str) or not proposal_id:
                            raise BeginnerRequestError(400, "proposal_id must be a non-empty string")
                        if rationale is not None and not isinstance(rationale, str):
                            raise BeginnerRequestError(400, "rationale must be a string or null")
                        result = accept_book_direction_handoff(
                            self.project_root, book_number, proposal_id=proposal_id, rationale=rationale
                        )
                    self._send_json(200, result)
                except BeginnerRequestError:
                    raise
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas or Series record not found") from exc
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "books"] and parts[8] == "planning"):
                try:
                    book_number = int(parts[7])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "Book number must be an integer") from exc
                if book_number <= 1:
                    raise BeginnerRequestError(400, "Book number must be greater than 1")
                payload = self._read_json()
                intent = payload.get("intent")
                if not isinstance(intent, str) or not intent.strip():
                    raise BeginnerRequestError(400, "intent must be a non-empty string")
                relevance_tokens = payload.get("relevance_tokens", [])
                if (not isinstance(relevance_tokens, list)
                        or any(not isinstance(token, str) or not token for token in relevance_tokens)):
                    raise BeginnerRequestError(400, "relevance_tokens must be a list of non-empty strings")
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                try:
                    self._send_json(200, enter_repeated_book_planning_from_studio(
                        self.project_root,
                        book_number,
                        intent=intent,
                        relevance_tokens=relevance_tokens,
                    ))
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "books"] and parts[8] == "source"):
                try:
                    book_number = int(parts[7])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "Book number must be an integer") from exc
                if book_number < 1:
                    raise BeginnerRequestError(400, "Book number must be positive")
                payload = self._read_json()
                book_project = payload.get("book_project")
                if book_project is not None and not isinstance(book_project, str):
                    raise BeginnerRequestError(400, "book_project must be a string or null")
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                    self._send_json(200, import_book_expression_source(
                        self.project_root, book_number, book_project
                    ))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas or Book source not found") from exc
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "books"] and parts[8] == "outcome"):
                try:
                    book_number = int(parts[7])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "Book number must be an integer") from exc
                if book_number < 1:
                    raise BeginnerRequestError(400, "Book number must be positive")
                payload = self._read_json()
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                    self._send_json(200, propose_book_outcome(
                        self.project_root, book_number, payload
                    ))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (len(parts) == 9 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["series", "outcomes"] and parts[8] == "accept"):
                try:
                    CanvasStore(self.project_root, parts[4]).load()
                    self._send_json(200, accept_book_outcome(self.project_root, parts[7]))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas or outcome proposal not found") from exc
                except (OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 7
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4:6] == ["outline", "host-agent"]
                and parts[6] in {"prepare", "complete"}
            ):
                payload = self._read_json()
                expected_session_version = payload.get("expected_session_version")
                command_id = payload.get("command_id")
                if type(expected_session_version) is not int:
                    raise BeginnerRequestError(400, "expected_session_version must be an integer")
                if not isinstance(command_id, str):
                    raise BeginnerRequestError(400, "command_id must be a string")
                app = self._app_for(parts[3])
                try:
                    if parts[6] == "prepare":
                        handoff = app.prepare_host_agent_source_outline(
                            expected_session_version=expected_session_version,
                            command_id=command_id,
                        )
                        self._send_json(202, handoff)
                    else:
                        response_payload = payload.get("response")
                        if not isinstance(response_payload, dict):
                            raise BeginnerRequestError(400, "response must be a host-agent response object")
                        projection = app.complete_host_agent_source_outline(
                            expected_session_version=expected_session_version,
                            command_id=command_id,
                            response_payload=response_payload,
                        )
                        self._send_json(200, projection_to_dict(
                            projection, workspace_id=parts[3], project_root=self.project_root
                        ))
                except BeginnerRequestError:
                    raise
                except (BeginnerPersistenceError, FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 7
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4:6] == ["discovery", "host-agent"]
                and parts[6] in {"prepare", "complete"}
            ):
                payload = self._read_json()
                expected_session_version = payload.get("expected_session_version")
                command_id = payload.get("command_id")
                if type(expected_session_version) is not int:
                    raise BeginnerRequestError(400, "expected_session_version must be an integer")
                if not isinstance(command_id, str):
                    raise BeginnerRequestError(400, "command_id must be a string")
                app = self._app_for(parts[3])
                try:
                    if parts[6] == "prepare":
                        handoff = app.prepare_host_agent_source_discovery(
                            expected_session_version=expected_session_version,
                            command_id=command_id,
                        )
                        self._send_json(202, handoff)
                    else:
                        response_payload = payload.get("response")
                        if not isinstance(response_payload, dict):
                            raise BeginnerRequestError(400, "response must be a host-agent response object")
                        projection = app.complete_host_agent_source_discovery(
                            expected_session_version=expected_session_version,
                            command_id=command_id,
                            response_payload=response_payload,
                        )
                        self._send_json(200, projection_to_dict(
                            projection, workspace_id=parts[3], project_root=self.project_root
                        ))
                except BeginnerRequestError:
                    raise
                except (BeginnerPersistenceError, FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 6
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4:] == ["chapter-generation", "prepare"]
            ):
                payload = self._read_json()
                expected_session_version = payload.get("expected_session_version")
                command_id = payload.get("command_id")
                if type(expected_session_version) is not int:
                    raise BeginnerRequestError(400, "expected_session_version must be an integer")
                if not isinstance(command_id, str):
                    raise BeginnerRequestError(400, "command_id must be a string")
                try:
                    prepared = self._app_for(parts[3]).prepare_host_agent_chapter_drafting(
                        expected_session_version=expected_session_version,
                        command_id=command_id,
                    )
                except BeginnerPersistenceError as exc:
                    raise BeginnerRequestError(404, str(exc)) from exc
                project_root = self.project_root.resolve()
                request_path = prepared.request_path.resolve().relative_to(project_root).as_posix()
                response_path = (
                    prepared.request_path.parent / f"{command_id}.response.json"
                ).resolve().relative_to(project_root).as_posix()
                self._send_json(
                    202,
                    {
                        "chapter_index": prepared.chapter_index,
                        "command_id": command_id,
                        "request_id": prepared.request_id,
                        "request_sha256": prepared.request_sha256,
                        "request_path": request_path,
                        "response_path": response_path,
                    },
                )
                return
            if (
                len(parts) == 8
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4] == "chapters"
                and parts[6:] == ["scene-realization", "project"]
            ):
                try:
                    chapter_index = int(parts[5])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                try:
                    from .chapter_generation import prepare_accepted_chapter_plan_structure_projection

                    app = self._app_for(parts[3])
                    projection = prepare_accepted_chapter_plan_structure_projection(
                        app.session_store.workspace_root,
                        chapter_index,
                    )
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                root = app.session_store.workspace_root.resolve()
                self._send_json(
                    200,
                    {
                        "chapter_index": chapter_index,
                        "outline_path": projection.chapter_outline_path.resolve().relative_to(root).as_posix(),
                        "scene_paths": [
                            path.resolve().relative_to(root).as_posix()
                            for path in projection.scene_paths
                        ],
                        "scene_id_map": projection.scene_id_map,
                        "continuation_fingerprint": projection.continuation_fingerprint,
                    },
                )
                return
            if (
                len(parts) == 8
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4] == "chapters"
                and parts[6] == "scene-realization"
                and parts[7] in {"prepare", "complete", "accept"}
            ):
                try:
                    chapter_index = int(parts[5])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                payload = self._read_json()
                command_id = payload.get("command_id")
                scene_id = payload.get("scene_id")
                if not isinstance(command_id, str) or not command_id:
                    raise BeginnerRequestError(400, "command_id must be a non-empty string")
                if not isinstance(scene_id, str) or not scene_id:
                    raise BeginnerRequestError(400, "scene_id must be a non-empty string")
                try:
                    app = self._app_for(parts[3])
                    if parts[7] == "prepare":
                        result = prepare_scene_realization_handoff(
                            app,
                            chapter_index=chapter_index,
                            scene_id=scene_id,
                            command_id=command_id,
                            source_excerpt=payload.get("source_excerpt"),
                            instruction=payload.get("instruction", ""),
                        )
                        self._send_json(202, result)
                    elif parts[7] == "complete":
                        response = payload.get("response")
                        if not isinstance(response, dict):
                            raise BeginnerRequestError(400, "response must be a HostAgentResponse object")
                        self._send_json(
                            200,
                            complete_scene_realization_handoff(
                                app,
                                chapter_index=chapter_index,
                                scene_id=scene_id,
                                command_id=command_id,
                                response_payload=response,
                            ),
                        )
                    else:
                        self._send_json(
                            200,
                            accept_scene_realization_handoff(
                                app,
                                chapter_index=chapter_index,
                                scene_id=scene_id,
                                command_id=command_id,
                            ),
                        )
                except BeginnerRequestError:
                    raise
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 6
                and parts[:3] == ["api", "beginner", "chapters"]
                and parts[4:6] == ["plan", "prepare"]
            ):
                try:
                    chapter_index = int(parts[3])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                payload = self._read_json()
                command_id = payload.get("command_id")
                if not isinstance(command_id, str) or not command_id:
                    raise BeginnerRequestError(400, "command_id must be a non-empty string")
                workspace_id = payload.get("workspace_id")
                if workspace_id is not None and not isinstance(workspace_id, str):
                    raise BeginnerRequestError(400, "workspace_id must be a string when supplied")
                try:
                    prepared = prepare_chapter_plan(
                        self.project_root,
                        chapter_index,
                        command_id=command_id,
                        workspace_id=workspace_id,
                    )
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                project_root = self.project_root.resolve()
                self._send_json(202, {
                    "chapter_index": prepared.chapter_index,
                    "command_id": prepared.command_id,
                    "request_id": prepared.request_id,
                    "request_sha256": prepared.request_sha256,
                    "request_path": prepared.request_path.resolve().relative_to(project_root).as_posix(),
                    "response_path": prepared.response_path.resolve().relative_to(project_root).as_posix(),
                })
                return
            if (
                len(parts) == 6
                and parts[:3] == ["api", "beginner", "chapters"]
                and parts[4:6] == ["plan", "accept"]
            ):
                try:
                    chapter_index = int(parts[3])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                payload = self._read_json()
                candidate_id = payload.get("candidate_id")
                command_id = payload.get("command_id")
                if not isinstance(candidate_id, str) or not candidate_id:
                    raise BeginnerRequestError(400, "candidate_id must be a non-empty string")
                if not isinstance(command_id, str) or not command_id:
                    raise BeginnerRequestError(400, "command_id must be a non-empty string")
                try:
                    accepted = accept_chapter_plan(
                        self.project_root,
                        chapter_index,
                        candidate_id=candidate_id,
                        command_id=command_id,
                    )
                except (FileExistsError, FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                self._send_json(200, {
                    "chapter_index": accepted.chapter_index,
                    "command_id": accepted.command_id,
                    "status": accepted.status,
                    "accepted_snapshot_path": accepted.accepted_snapshot_path.resolve().relative_to(self.project_root.resolve()).as_posix(),
                    "canonical_outline_path": accepted.canonical_outline_path.resolve().relative_to(self.project_root.resolve()).as_posix(),
                    "content_hash": accepted.content_hash,
                })
                return
            if (
                len(parts) == 6
                and parts[:3] == ["api", "beginner", "chapters"]
                and parts[4:6] == ["generation", "prepare"]
            ):
                try:
                    chapter_index = int(parts[3])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                payload = self._read_json()
                command_id = payload.get("command_id")
                if not isinstance(command_id, str) or not command_id:
                    raise BeginnerRequestError(400, "command_id must be a non-empty string")
                selected_expression_refs = payload.get("selected_expression_refs", [])
                artistic_goal = payload.get("artistic_goal")
                revision_draft_version = payload.get("revision_draft_version")
                if (
                    not isinstance(selected_expression_refs, list)
                    or any(not isinstance(item, str) or not item for item in selected_expression_refs)
                ):
                    raise BeginnerRequestError(400, "selected_expression_refs must be a list of non-empty strings")
                if artistic_goal is not None and not isinstance(artistic_goal, str):
                    raise BeginnerRequestError(400, "artistic_goal must be a string")
                if revision_draft_version is not None and (
                    type(revision_draft_version) is not int or revision_draft_version < 1
                ):
                    raise BeginnerRequestError(400, "revision_draft_version must be a positive integer")
                if revision_draft_version is not None and not isinstance(artistic_goal, str):
                    raise BeginnerRequestError(400, "artistic_goal is required for a Working-draft revision")
                try:
                    from .chapter_generation import prepare_chapter_generation

                    outline_path = _chapter_outline_path(self.project_root, chapter_index)
                    outline = (
                        yaml.safe_load(outline_path.read_text(encoding="utf-8"))
                        if outline_path.is_file()
                        else None
                    )
                    provenance = outline.get("source_provenance", {}) if isinstance(outline, dict) else {}
                    has_prior_context_provenance = (
                        isinstance(provenance, dict)
                        and provenance.get("kind") == "accepted_prior_chapter_context"
                    )
                    if not has_prior_context_provenance:
                        planning = project_chapter_planning(self.project_root, chapter_index)
                        if not planning["outline_ready"]:
                            raise ValueError(
                                f"Chapter {chapter_index} needs a current accepted Chapter plan first"
                            )
                    prepared = prepare_chapter_generation(
                        self.project_root,
                        chapter_index,
                        command_id=command_id,
                        selected_expression_refs=selected_expression_refs,
                        artistic_goal=artistic_goal,
                        revision_draft_version=revision_draft_version,
                        revision_draft_sha256=payload.get("revision_draft_sha256"),
                    )
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                project_root = self.project_root.resolve()
                self._send_json(202, {
                    "chapter_index": prepared.chapter_index,
                    "command_id": command_id,
                    "request_id": prepared.request_id,
                    "request_sha256": prepared.request_sha256,
                    "request_path": prepared.request_path.resolve().relative_to(project_root).as_posix(),
                    "response_path": (prepared.request_path.parent / f"{command_id}.response.json").resolve().relative_to(project_root).as_posix(),
                    "selected_expression_refs": selected_expression_refs,
                    **({"artistic_goal": artistic_goal} if artistic_goal is not None else {}),
                    **({"revision_draft_version": revision_draft_version}
                       if revision_draft_version is not None else {}),
                })
                return
            if parts == ["api", "beginner", "studio", "canvases"]:
                payload = self._read_json()
                canvas_id = payload.get("canvas_id")
                if not isinstance(canvas_id, str):
                    raise BeginnerRequestError(400, "canvas_id must be a string")
                canvas = CanvasStore(self.project_root, canvas_id).create()
                self._send_json(201, canvas.model_dump(mode="json"))
                return
            if len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"] and parts[5] == "commands":
                payload = self._read_json()
                if type(payload.get("expected_revision")) is not int:
                    raise BeginnerRequestError(400, "expected_revision must be an integer")
                if not isinstance(payload.get("command_id"), str):
                    raise BeginnerRequestError(400, "command_id must be a string")
                if not isinstance(payload.get("payload"), dict):
                    raise BeginnerRequestError(400, "payload must be an object")
                try:
                    canvas = CanvasStore(self.project_root, parts[4]).apply(
                        parts[6], expected_revision=payload["expected_revision"],
                        command_id=payload["command_id"], payload=payload["payload"],
                    )
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                self._send_json(200, canvas.model_dump(mode="json"))
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "realization" and parts[6] in {"prepare", "host-agent-response", "apply"}):
                payload = self._read_json()
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[6] == "prepare":
                        result = prepare_realization(
                            store, payload.get("focus_ids"), payload.get("instruction", ""),
                            payload.get("anchors"),
                            creative_refs=payload.get("creative_refs"),
                            book_element_refs=payload.get("book_element_refs"),
                            inquiry_refs=payload.get("inquiry_refs"),
                            creative_goal=payload.get("creative_goal"),
                        )
                        self._send_json(202, result)
                    elif parts[6] == "apply":
                        self._send_json(200, apply_realization_review(
                            store, payload.get("request_sha256")
                        ))
                    else:
                        self._send_json(200, complete_realization(store, payload))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "mentor" and parts[6] in {"prepare", "host-agent-response"}):
                payload = self._read_json()
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[6] == "prepare":
                        result = prepare_mentor(
                            store, payload.get("focus_id"), payload.get("focus_kind"),
                            payload.get("purpose", "explore"), payload.get("author_reply", ""),
                        )
                        self._send_json(202, result)
                    else:
                        self._send_json(200, complete_mentor(store, payload))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "books" and parts[7] in {"develop", "prepare", "host-agent-response", "apply"}):
                # The Working Book owner prepares, validates and applies; the Studio only relays.
                payload = self._read_json()
                try:
                    number = book_number_from_path(parts[6])
                    if parts[7] == "develop":
                        self._send_json(202, prepare_initial_book_development(self.project_root, parts[4], number, payload))
                    elif parts[7] == "prepare":
                        self._send_json(202, prepare_book_revision(self.project_root, parts[4], number, payload))
                    elif parts[7] == "apply":
                        self._send_json(200, apply_book_revision(self.project_root, parts[4], number, payload))
                    else:
                        self._send_json(200, complete_book_revision(self.project_root, parts[4], number, payload))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "discovery"]
                    and parts[7] in {"prepare", "host-agent-response", "decision"}):
                payload = self._read_json()
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[7] == "prepare":
                        self._send_json(202, prepare_architecture_discovery(
                            store, goal=payload.get("goal"), book_number=payload.get("book_number"),
                        ))
                    elif parts[7] == "decision":
                        self._send_json(200, record_possibility_decision(
                            store, payload.get("request_sha256"), payload.get("possibility_id"),
                            payload.get("decision"), payload.get("reason")))
                    else:
                        self._send_json(200, complete_architecture_discovery(store, payload))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "consequence"]
                    and parts[7] in {"reconsider", "reconsider-response"}):
                # Advisory reconsideration of one claim of an accepted analysis. Nothing here applies or changes a revision.
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[7] == "reconsider":
                        body = self._read_json()
                        prepared = prepare_consequence_reconsideration(
                            store, analysis_request_sha256=body.get("analysis_request_sha256", ""),
                            selection=body.get("selection") or {}, instruction=body.get("instruction", ""),
                            criticism=body.get("criticism") or [])
                        self._send_json(202, prepared)
                    else:
                        self._send_json(200, complete_consequence_reconsideration(store, self._read_json()))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "synthesis"]
                    and parts[7] in {"prepare", "host-agent-response"}):
                # Advisory synthesis of selected developments. Nothing here applies, accepts or changes a record.
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[7] == "prepare":
                        body = self._read_json()
                        prepared = prepare_architecture_synthesis(
                            store, question=body.get("question", ""), developments=body.get("developments") or [],
                            culmination=body.get("culmination"), handoffs=body.get("handoffs") or [],
                            criticism=body.get("criticism") or [], prior_request_sha256=body.get("prior_request_sha256"),
                            verifications=body.get("verifications") or [], horizon_books=body.get("horizon_books"),
                            culmination_origin=body.get("culmination_origin"))
                        self._send_json(202, prepared)
                    else:
                        self._send_json(200, complete_architecture_synthesis(store, self._read_json()))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 10 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "synthesis"] and parts[8:] == ["verifications", "prepare"]):
                # Advisory judgement of one claim of a completed synthesis. Read-only for every record.
                store = CanvasStore(self.project_root, parts[4])
                try:
                    body = self._read_json()
                    prepared = prepare_claim_verification(store, synthesis_request_sha256=parts[7],
                                                          claim=str(body.get("claim", "")))
                    self._send_json(202, prepared)
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "verification"] and parts[7] == "host-agent-response"):
                # Stores the verifier's unedited judgement for the request it names. Nothing here applies it.
                try:
                    self._send_json(200, complete_claim_verification(CanvasStore(self.project_root, parts[4]), self._read_json()))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "consequence"]
                    and parts[7] in {"prepare", "host-agent-response"}):
                # Advisory analysis of the pending revision. Nothing here applies or changes a revision.
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[7] == "prepare":
                        self._send_json(202, prepare_architecture_consequence(store))
                    else:
                        self._send_json(200, complete_architecture_consequence(store, self._read_json()))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 8 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5:7] == ["architecture", "inquiry"]
                    and parts[7] in {"prepare", "host-agent-response"}):
                payload = self._read_json()
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[7] == "prepare":
                        self._send_json(202, prepare_architecture_inquiry(store, payload))
                    else:
                        self._send_json(200, complete_architecture_inquiry(store, payload))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if (len(parts) == 7 and parts[:4] == ["api", "beginner", "studio", "canvases"]
                    and parts[5] == "architecture" and parts[6] in {"prepare", "host-agent-response", "apply"}):
                payload = self._read_json()
                store = CanvasStore(self.project_root, parts[4])
                try:
                    if parts[6] == "prepare":
                        result = prepare_architecture(
                            store, payload.get("instruction", ""), payload.get("graph_intent"),
                            payload.get("selected_alternative"),
                        )
                        self._send_json(202, result)
                    elif parts[6] == "apply":
                        self._send_json(200, apply_architecture_review(
                            store, payload.get("request_sha256")
                        ))
                    else:
                        self._send_json(200, complete_architecture(store, payload))
                except FileNotFoundError as exc:
                    raise BeginnerRequestError(404, "working canvas not found") from exc
                return
            if parts == ["api", "beginner", "quick-draft"]:
                payload = self._read_json()
                premise = payload.get("premise")
                first_scene = payload.get("first_scene")
                reader_experience = payload.get("reader_experience", "")
                story = payload.get("complete_story", False)
                source = payload.get("scene_source")
                if not isinstance(story, bool) or (source is not None and (
                    not isinstance(source, dict) or not isinstance(source.get("canvas_id"), str)
                    or not isinstance(source.get("item_id"), str) or type(source.get("revision")) is not int
                )):
                    raise BeginnerRequestError(400, "Invalid draft scope or saved scene reference.")
                if (story or source) and payload.get("backend", "host-agent") != "host-agent":
                    raise BeginnerRequestError(400, "Use the host agent for this draft request.")
                backend = payload.get("backend", "host-agent")
                if not isinstance(premise, str) or not premise.strip():
                    raise BeginnerRequestError(400, "premise must be a non-empty string")
                if not isinstance(first_scene, str) or not first_scene.strip():
                    raise BeginnerRequestError(400, "first_scene must be a non-empty string")
                if not isinstance(reader_experience, str):
                    raise BeginnerRequestError(400, "reader_experience must be a string")
                if len(reader_experience) > 1200:
                    raise BeginnerRequestError(400, "reader_experience must be 1200 characters or fewer")
                if backend not in {"host-agent", "direct-provider"}:
                    raise BeginnerRequestError(
                        400, "backend must be 'host-agent' or 'direct-provider'"
                    )
                try:
                    if backend == "host-agent":
                        context = literary_context(
                            CanvasStore(self.project_root, source["canvas_id"]),
                            source["item_id"], source["revision"],
                        ) if source else None
                        prepared = prepare_quick_draft_host_agent_request(
                            premise,
                            first_scene,
                            complete_story=story,
                            literary_context=context,
                            literary_source=literary_source_fingerprints(context) if context else None,
                            reader_experience=reader_experience,
                            project_root=self.project_root,
                        )
                        self._send_json(
                            202,
                            project_quick_draft_session(
                                self.project_root, prepared.session_id
                            ),
                        )
                    else:
                        result = run_quick_draft(
                            premise,
                            first_scene,
                            reader_experience=reader_experience,
                            project_root=self.project_root,
                            llm=self.dependencies.drafting_client,
                            provider_label="beginner-server",
                        )
                        self._send_json(
                            201,
                            project_quick_draft_session(
                                self.project_root, result.session_id
                            ),
                        )
                except (OSError, RuntimeError, ValueError, ImportError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 5
                and parts[:3] == ["api", "beginner", "quick-draft"]
                and parts[4] == "readings"
            ):
                question = self._read_json().get("question", "")
                try:
                    result = literary_discovery.prepare(
                        self.project_root, parts[3], question
                    )
                    self._send_json(200, result)
                except (OSError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 5
                and parts[:3] == ["api", "beginner", "quick-draft"]
                and parts[4] == "host-agent-response"
            ):
                payload = self._read_json()
                try:
                    result = complete_quick_draft_host_agent_response(
                        self.project_root,
                        parts[3],
                        payload,
                    )
                    self._send_json(
                        200,
                        project_quick_draft_session(
                            self.project_root, result.session_id
                        ),
                    )
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if (
                len(parts) == 5
                and parts[:3] == ["api", "beginner", "quick-draft"]
                and parts[4] == "save"
            ):
                payload = self._read_json()
                prose = payload.get("draft_text")
                try:
                    self._send_json(
                        200,
                        save_quick_draft_revision(self.project_root, parts[3], prose),
                    )
                except (FileNotFoundError, OSError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
                return
            if len(parts) == 5 and parts[:3] == ["api", "beginner", "chapters"]:
                try:
                    chapter_index = int(parts[3])
                except ValueError as exc:
                    raise BeginnerRequestError(400, "chapter index must be an integer") from exc
                action = parts[4]
                payload = self._read_json()
                try:
                    if action == "review":
                        if self.dependencies.drafting_client is None:
                            raise BeginnerRequestError(
                                503,
                                "Configure a provider before running the Chapter critics.",
                            )
                        draft_version = payload.get("draft_version")
                        candidate_sha256 = payload.get("candidate_sha256")
                        if type(draft_version) is not int:
                            raise BeginnerRequestError(400, "draft_version must be an integer")
                        if not isinstance(candidate_sha256, str):
                            raise BeginnerRequestError(400, "candidate_sha256 must be a string")
                        result = review_candidate_chapter(
                            self.project_root,
                            chapter_index,
                            draft_version=draft_version,
                            candidate_sha256=candidate_sha256,
                            llm=self.dependencies.drafting_client,
                        )
                        self._send_json(
                            200,
                            {
                                "chapter_index": result.chapter_index,
                                "draft_version": result.draft_version,
                                "candidate_sha256": result.candidate_sha256,
                                "validation_artifact": result.validation_path.relative_to(
                                    self.project_root.resolve()
                                ).as_posix(),
                                "reused": result.reused,
                            },
                        )
                        return
                    if action == "review-host-agent-prepare":
                        draft_version = payload.get("draft_version")
                        candidate_sha256 = payload.get("candidate_sha256")
                        if type(draft_version) is not int:
                            raise BeginnerRequestError(400, "draft_version must be an integer")
                        if not isinstance(candidate_sha256, str):
                            raise BeginnerRequestError(400, "candidate_sha256 must be a string")
                        self._send_json(200, prepare_candidate_chapter_review_host_agent(
                            self.project_root,
                            chapter_index,
                            draft_version=draft_version,
                            candidate_sha256=candidate_sha256,
                        ))
                        return
                    if action == "review-host-agent-response":
                        response = payload.get("response")
                        if not isinstance(response, dict):
                            raise BeginnerRequestError(400, "response must be a host-agent response object")
                        result = complete_candidate_chapter_review_host_agent(self.project_root, response)
                        self._send_json(200, {
                            "chapter_index": result.chapter_index,
                            "draft_version": result.draft_version,
                            "candidate_sha256": result.candidate_sha256,
                            "validation_artifact": result.validation_path.relative_to(
                                self.project_root.resolve()
                            ).as_posix(),
                            "passed": result.report.passed,
                            "reused": result.reused,
                        })
                        return
                    if action == "accept-latest-draft":
                        command_id = payload.get("command_id")
                        if not isinstance(command_id, str) or not command_id:
                            raise BeginnerRequestError(400, "command_id must be a non-empty string")
                        self._send_json(
                            200,
                            accept_latest_chapter(
                                self.project_root,
                                chapter_index,
                                command_id=command_id,
                                owner=accept_beginner_chapter,
                            ),
                        )
                        return
                    if action == "reconcile-new-elements":
                        command_id = payload.get("command_id")
                        decision = payload.get("decision")
                        if not isinstance(command_id, str) or not command_id:
                            raise BeginnerRequestError(400, "command_id must be a non-empty string")
                        if not isinstance(decision, str) or not decision:
                            raise BeginnerRequestError(400, "decision must be a non-empty string")
                        self._send_json(
                            200,
                            prepare_creative_divergence_resolution(
                                self.project_root,
                                chapter_index,
                                command_id=command_id,
                                decision=decision,
                                owner=accept_beginner_chapter,
                            ),
                        )
                        return
                    if action == "revision-handoff":
                        command_id = payload.get("command_id")
                        decision = payload.get("decision")
                        route = payload.get("route")
                        if not isinstance(command_id, str) or not command_id:
                            raise BeginnerRequestError(400, "command_id must be a non-empty string")
                        if not isinstance(decision, str) or not decision:
                            raise BeginnerRequestError(400, "decision must be a non-empty string")
                        if not isinstance(route, str) or not route:
                            raise BeginnerRequestError(400, "route must be a non-empty string")
                        self._send_json(
                            200,
                            prepare_revision_handoff(
                                self.project_root,
                                chapter_index,
                                command_id=command_id,
                                decision=decision,
                                route=route,
                            ),
                        )
                        return
                except BeginnerRequestError:
                    raise
                except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
                    raise BeginnerRequestError(422, str(exc)) from exc
            if parts == ["api", "beginner", "workspaces"]:
                self._handle_create(self._read_json())
                return
            if (
                len(parts) == 6
                and parts[:3] == ["api", "beginner", "workspaces"]
                and parts[4] == "commands"
            ):
                workspace_id, slug = parts[3], parts[5]
                self._handle_command(workspace_id, slug, self._read_json())
                return
            self._send_json(404, {"error": "Not found"})
        except Exception as exc:
            self._handle_error(exc)

    def _handle_create(self, payload: dict[str, Any]) -> None:
        command_id = payload.get("command_id")
        guidance_genre = payload.get("guidance_genre", "mystery")
        premise = payload.get("premise")
        quick_draft_session_id = payload.get("quick_draft_session_id")
        quick_draft_discoveries = payload.get("quick_draft_discoveries", [])
        studio_source_request = payload.get("studio_source")
        workspace_id = payload.get("workspace_id") or f"workspace-{secrets.token_hex(4)}"
        project_id = payload.get("project_id") or workspace_id
        if not isinstance(command_id, str) or not command_id:
            raise BeginnerRequestError(400, "command_id must be a non-empty string")
        if not isinstance(project_id, str) or not project_id:
            raise BeginnerRequestError(400, "project_id must be a non-empty string")
        if not isinstance(premise, str) or not premise:
            raise BeginnerRequestError(400, "premise must be a non-empty string")
        if not isinstance(workspace_id, str) or not workspace_id:
            raise BeginnerRequestError(400, "workspace_id must be a non-empty string")
        if guidance_genre not in {"mystery", "generic"}:
            raise BeginnerRequestError(422, f"unsupported guidance_genre: {guidance_genre!r}")
        literary_source = None
        if studio_source_request is not None:
            if not isinstance(studio_source_request, dict):
                raise BeginnerRequestError(400, "studio_source must be an object")
            canvas_id = studio_source_request.get("canvas_id")
            expected_revision = studio_source_request.get("expected_revision")
            item_ids = studio_source_request.get("item_ids")
            scope = studio_source_request.get("scope")
            architecture_request_sha256 = studio_source_request.get("architecture_request_sha256")
            if canvas_id != workspace_id or type(expected_revision) is not int or not isinstance(item_ids, list):
                raise BeginnerRequestError(400, "studio_source must identify the current Canvas, revision, selected items, and scope")
            if type(scope) is not str or not all(isinstance(item_id, str) for item_id in item_ids):
                raise BeginnerRequestError(400, "studio_source scope and item_ids are invalid")
            if architecture_request_sha256 is not None and (
                not isinstance(architecture_request_sha256, str)
                or not re.fullmatch(r"[a-f0-9]{64}", architecture_request_sha256)
            ):
                raise BeginnerRequestError(400, "studio Architecture request identity must be a SHA-256 digest")
            try:
                canvas = CanvasStore(self.project_root, canvas_id).load()
                studio_architecture = None
                if architecture_request_sha256 is not None:
                    architecture = project_architecture(CanvasStore(self.project_root, canvas_id))
                    candidate = architecture.get("candidate")
                    if (
                        architecture.get("status") != "ready"
                        or architecture.get("candidate_request_sha256") != architecture_request_sha256
                        or not isinstance(candidate, dict)
                    ):
                        raise BeginnerRequestError(
                            409,
                            "Studio Architecture changed after inspection; refresh and review it again",
                        )
                    candidate_sha256 = hashlib.sha256(
                        json.dumps(
                            candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":")
                        ).encode("utf-8")
                    ).hexdigest()
                    studio_architecture = StudioArchitectureContext(
                        canvas_id=canvas.canvas_id,
                        canvas_revision=canvas.revision,
                        canvas_sha256=canvas_fingerprint(canvas),
                        candidate_request_sha256=architecture_request_sha256,
                        candidate_sha256=candidate_sha256,
                        candidate=candidate,
                    )
                source_manifest = build_literary_source_manifest(
                    canvas,
                    expected_revision=expected_revision,
                    item_ids=item_ids,
                    scope=scope,
                    studio_architecture=studio_architecture,
                )
                literary_source = source_manifest.model_dump(mode="json")
            except (FileNotFoundError, OSError, ValueError) as exc:
                raise BeginnerRequestError(409, str(exc)) from exc
            guidance_genre = "generic"
        if quick_draft_session_id is not None and (
            not isinstance(quick_draft_session_id, str) or not quick_draft_session_id
        ):
            raise BeginnerRequestError(400, "quick_draft_session_id must be a non-empty string")
        if not isinstance(quick_draft_discoveries, list):
            raise BeginnerRequestError(400, "quick_draft_discoveries must be a list")
        if quick_draft_session_id is not None:
            try:
                quick_projection = project_quick_draft_session(
                    self.project_root,
                    quick_draft_session_id,
                )
                available = {
                    (str(item.get("kind", "")), str(item.get("value", "")))
                    for item in quick_projection.get("discoveries", [])
                    if isinstance(item, dict)
                }
                for item in quick_draft_discoveries:
                    if not isinstance(item, dict):
                        raise ValueError("quick_draft_discoveries entries must be objects")
                    key = (str(item.get("kind", "")), str(item.get("value", "")))
                    if key not in available:
                        raise ValueError("selected Quick Draft discovery is not current")
            except (FileNotFoundError, OSError, ValueError) as exc:
                raise BeginnerRequestError(422, str(exc)) from exc
        try:
            app = self._app_for(workspace_id)
        except ValueError as exc:
            raise BeginnerRequestError(400, str(exc)) from exc
        try:
            app.create_workspace(
                command_id=command_id,
                project_id=project_id,
                premise=premise,
                guidance_genre=guidance_genre,
                literary_source=literary_source,
            )
            if quick_draft_session_id is not None:
                prepare_quick_draft_shape_handoff(
                    self.project_root,
                    quick_draft_session_id,
                    workspace_id,
                    quick_draft_discoveries,
                )
        except BeginnerConcurrencyError:
            raise
        except BeginnerPersistenceError:
            raise
        except ValueError as exc:
            raise BeginnerRequestError(400, str(exc)) from exc
        projection = app.projection()
        self._send_json(201, projection_to_dict(
            projection, workspace_id=workspace_id, project_root=self.project_root
        ))

    def _handle_command(self, workspace_id: str, slug: str, payload: dict[str, Any]) -> None:
        method_name = _COMMAND_HANDLERS.get(slug)
        if method_name is None:
            self._send_json(404, {"error": f"Unknown command: {slug}"})
            return
        try:
            envelope = MutationCommand.model_validate(payload)
        except ValidationError as exc:
            raise BeginnerRequestError(400, f"malformed command envelope: {exc}") from exc
        if envelope.workspace_id != workspace_id:
            raise BeginnerRequestError(400, "envelope workspace_id does not match path workspace_id")
        try:
            app = self._app_for(workspace_id)
        except ValueError as exc:
            raise BeginnerRequestError(400, str(exc)) from exc
        handler: Callable[..., Any] = getattr(app, method_name)
        rich_commands = {
            "continue-architecture",
            "select-direction",
            "confirm-architecture-component",
            "suppress-architecture-component",
            "restore-architecture-component",
            "rename-architecture-component",
            "choose-architecture-alternative",
            "set-architecture-component-role",
            "add-architecture-component",
            "reanalyze-premise",
            "propose-outline",
            "accept-outline",
            "revise-outline",
            "reject-outline",
            "reopen-outline",
            "propose-chapter-plan",
            "accept-chapter-plan",
            "propose-scene-plans",
            "revise-scene-plans",
            "accept-scene-plans",
            "prepare-draft-handoff",
            "seed-blueprint",
            "draft-chapter-1",
            "use-studio-working-prose-draft",
        }
        if slug in rich_commands:
            kwargs: dict[str, Any] = {
                "expected_session_version": envelope.expected_session_version,
                "command_id": envelope.command_id,
                **dict(envelope.payload),
            }
            if "role" in kwargs and isinstance(kwargs["role"], str):
                kwargs["role"] = ArchitectureRole(kwargs["role"])
            if "facet" in kwargs and isinstance(kwargs["facet"], str):
                kwargs["facet"] = ArchitectureFacet(kwargs["facet"])
            handler(**kwargs)
        else:
            handler(command=envelope)
        projection = app.projection()
        self._send_json(200, projection_to_dict(
            projection, workspace_id=workspace_id, project_root=self.project_root
        ))


class _StudioHTTPServer(ThreadingHTTPServer):
    # One Studio page requests about twenty scripts and styles at once, and browsers open several connections
    # per host. With the stdlib listen queue of 5, Windows refuses the overflow whenever accept is briefly busy,
    # leaving a half-loaded page. A deeper queue only lets connections wait; request handling is unchanged.
    request_queue_size = 128


class BeginnerWorkspaceServer:
    def __init__(
        self,
        project_root: Path | str,
        *,
        port: int,
        dependencies: BeginnerRuntimeDependencies | None = None,
        studio_development_default: bool = True,
    ):
        self.project_root = Path(project_root)
        self.dependencies = dependencies or default_runtime_dependencies()
        handler = type(
            "BoundBeginnerWorkspaceRequestHandler",
            (_RequestHandler,),
            {
                "project_root": self.project_root,
                "dependencies": self.dependencies,
                "studio_development_default": studio_development_default,
            },
        )
        self._httpd = _StudioHTTPServer(("127.0.0.1", port), handler)
        self.port = int(self._httpd.server_address[1])
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        try:
            self._httpd.serve_forever(poll_interval=0.05)
        finally:
            self._httpd.server_close()

    def start_in_thread(self) -> threading.Thread:
        if self._thread and self._thread.is_alive():
            raise RuntimeError("Beginner workspace server is already running")
        self._thread = threading.Thread(target=self.start, daemon=True)
        self._thread.start()
        return self._thread

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve an Auteur beginner workspace.")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--provider", choices=("openai", "anthropic"))
    parser.add_argument("--model")
    parser.add_argument("--studio-development-default", action="store_true",
                        help="Kept for compatibility; Living Story Studio is now served at / by default")
    parser.add_argument("--legacy-default", action="store_true",
                        help="Serve the previous Beginner UI at / (it stays available at /beginner.html)")
    args = parser.parse_args(argv)
    if args.provider:
        client = build_client(args.provider, args.model)
        resolved_model = args.model or (
            "gpt-4o" if args.provider == "openai" else "claude-sonnet-4-6"
        )
        dependencies = BeginnerRuntimeDependencies(
            architecture_analyzer=ResilientArchitectureAnalyzer(
                primary=ProviderArchitectureAnalyzer(
                    client=client,
                    analyzer_id="beginner-architecture",
                    analyzer_version="1",
                    model_id=resolved_model,
                    provider_id=args.provider,
                ),
                fallback=DeterministicArchitectureAnalyzer(),
            ),
            discovery_recommender=StoryDiscoveryRecommender(client=client),
            drafting_client=client,
        )
    else:
        dependencies = default_runtime_dependencies()
    server = BeginnerWorkspaceServer(
        args.project,
        port=args.port,
        dependencies=dependencies,
        studio_development_default=not args.legacy_default,
    )
    print(f"Beginner workspace server on http://127.0.0.1:{server.port}")
    try:
        server.start()
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
