"""Task 7: Beginner Workspace browser vertical slice tests (TDD failing first).

File-read smoke tests only: the browser is presentation-only over the Task 6
local JSON API, so these tests assert static structure/wiring without a server.
"""

from __future__ import annotations

from pathlib import Path

BROWSER_DIR = Path(__file__).resolve().parent.parent / "src" / "auteur" / "beginner" / "browser"
INDEX = BROWSER_DIR / "index.html"
APP = BROWSER_DIR / "app.js"
STYLES = BROWSER_DIR / "styles.css"
PROJECTIONS = BROWSER_DIR.parent / "projections.py"

FORBIDDEN_SEALED_STRINGS = ("six strangers", "killer never leaves")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_browser_surfaces_host_agent_waiting_state():
    js = _read(APP)
    assert 'draft.status === "awaiting_host_agent"' in js
    assert "Waiting for the active coding agent" in js
    assert "first_scene: firstScene" in js
    assert "reader_experience: readerExperience" in js


def test_pending_quick_draft_exposes_safe_refresh_and_agent_handoff():
    html = _read(INDEX)
    js = _read(APP)
    css = _read(STYLES)
    for element_id in (
        "quick-draft-host-controls",
        "quick-draft-agent-instructions",
        "quick-draft-copy-handoff",
        "quick-draft-check-result",
        "quick-draft-handoff-status",
    ):
        assert html.count(f'id="{element_id}"') == 1

    assert "this browser cannot invoke the coding agent" in html
    assert "quick-draft-handoff-file" in js
    assert "quick-draft-handoff-sha" in js
    assert "load_host_agent_request" in js
    assert "complete_quick_draft_host_agent_response" in js
    assert "navigator.clipboard.writeText" in js
    assert "quickDraftPollAttempts >= 12" in js
    assert "quickDraftPollGeneration" in js
    assert "document.hidden" in js
    assert ".quick-draft-host-controls" in css


def test_chapter_continuation_uses_the_existing_host_agent_owner_path():
    js = _read(APP)
    assert 'data-chapter-launch="host-agent"' in js
    assert 'projectedPrimary.action_id === "prepare-host-agent-chapter"' in js
    assert "projectedPrimary.label" in js
    assert "/chapter-generation/prepare" in js
    assert "load_host_agent_request" in js
    assert "build_host_agent_response" in js
    assert "write_host_agent_response" in js
    assert "--expected-session-version" in js
    assert "data-chapter-agent-check" in js
    assert "review.review_error" in js
    assert "Automated review unavailable" in js
    assert 'Use a configured provider instead' in js
    assert 'data-chapter-launch="draft"' in js
    assert 'data-testid="chapter-agent-handoff"' in js


def test_chapter_n_continuation_shows_accepted_context_and_requires_plan_acceptance():
    js = _read(APP)
    assert "Accepted story outcomes" in js
    assert "Accepted prose to carry forward" in js
    assert "/plan/prepare" in js
    assert "/plan/accept" in js
    assert "/generation/prepare" in js
    assert 'data-next-chapter-action="accept-plan"' in js
    assert 'planning.outline_ready' in js
    assert "Accept it to make it the current Chapter plan" in js
    assert "Accept it to replace the stale current Chapter plan" in js
    assert "python -m auteur.beginner.chapter_planning --project . --chapter " in js
    assert "Check for Chapter plan" in js
    assert 'JSON.stringify(payload.plan, null, 2)' not in js


def test_browser_surfaces_explicit_blueprint_seed_before_chapter_work():
    js = _read(APP)
    assert 'available.indexOf("seed-blueprint") >= 0' in js
    assert 'Create the working Blueprint' in js
    assert 'data-continuation-action="seed-blueprint"' in js
    assert 'sendAction("seed-blueprint"' in js
    assert "accepted Story Identity" in js


def test_book_length_is_optional_author_identity_with_provisional_seed_disclosure():
    js = _read(APP)
    assert 'id="book-length-panel"' in _read(INDEX)
    assert 'id="book-length-choice"' in js
    assert 'value: "short_story"' in js
    assert 'value: "novella"' in js
    assert 'value: "novel"' in js
    assert 'value: "epic_novel"' in js
    assert 'category: "BOOK_LENGTH"' in js
    assert 'sendAction("add-dimension"' in js
    assert "Story Identity review and acceptance make it canonical." in js
    assert "only a planning default" in js


def test_accepted_book_length_opens_identity_revision_through_existing_owner():
    js = _read(APP)
    assert 'id="open-book-length-revision"' in js
    assert 'sendAction("open-revision"' in js
    assert 'stage: "story_identity"' in js


def test_stale_outline_has_an_explicit_refresh_and_review_action():
    js = _read(APP)
    assert "data-stale-outline-refresh" in js
    assert 'sendAction("propose-outline"' in js
    assert "continuation.outline_proposal" in js


def test_browser_files_exist_and_nonempty():
    for path in (INDEX, APP, STYLES):
        assert path.is_file(), f"missing browser file: {path}"
        assert path.stat().st_size > 0, f"browser file is empty: {path}"


def test_browser_has_navigator_card_continue():
    html = _read(INDEX).lower()
    assert 'aria-label="story navigator"' in html
    assert 'data-testid="decision-card"' in html
    assert 'data-testid="continue"' in html


def test_browser_select_autosaves_and_continue_advances():
    js = _read(APP)
    assert "/api/beginner/workspaces" in js
    assert "commands/select" in js
    assert "commands/continue" in js
    assert "expected_session_version" in js
    assert "command_id" in js
    lowered = js.lower()
    assert "saved" in lowered
    # Selecting an option autosaves without advancing: the select path must not
    # trigger the continue command.
    select_idx = js.find("commands/select")
    continue_idx = js.find("commands/continue")
    assert select_idx != -1 and continue_idx != -1 and select_idx != continue_idx


def test_browser_tutor_collapsed_and_warnings_inline():
    html = _read(INDEX)
    js = _read(APP)
    combined = html + js
    assert "<details" in combined
    # Tutor teaching/rationale/impact/evidence collapsed by default: no details
    # element may carry the open attribute in the static shell or templates.
    assert "<details open" not in combined
    for token in ("why_this_matters", "narrative_principle", "downstream_consequences", "evidence"):
        assert token in js, f"browser must render tutor field: {token}"
    assert "blocking" in combined.lower()
    assert "stale" in combined.lower()
    assert "story details" in combined.lower()


def test_browser_narrow_screens_collapse_navigator_into_drawer():
    css = _read(STYLES)
    html = _read(INDEX)
    js = _read(APP)
    assert "@media" in css
    assert "drawer" in (css + html + js).lower() or "nav-open" in (css + html + js)


def test_browser_contains_no_sealed_logic():
    for path in (INDEX, APP):
        lowered = _read(path).lower()
        for forbidden in FORBIDDEN_SEALED_STRINGS:
            assert forbidden not in lowered, f"{path.name} leaks sealed fixture logic: {forbidden!r}"


def test_browser_render_smoke_via_file_reads():
    html = _read(INDEX)
    js = _read(APP)
    assert "app.js" in html
    assert "styles.css" in html
    assert "decision_card" in js
    assert "navigator" in js
    assert "session_version" in js
    assert "selected_option" in js


def test_browser_exposes_review_and_acceptance_commands():
    js = _read(APP)
    for token in ("available_actions", "open-review", "accept-direction", "accept-identity", "accept-structure"):
        assert token in js
    assert "What this choice changes" in js


def test_browser_renders_candidate_prose_in_post_draft_review():
    js = _read(APP)
    css = _read(STYLES)

    assert "review.draft_text" in js
    assert "chapter + ' draft</h4>'" in js
    assert 'class="draft-prose"' in js
    assert ".draft-prose" in css
    assert "white-space: pre-wrap" in css


def test_browser_renders_review_labels_instead_of_internal_card_ids():
    js = _read(APP)
    assert "summary.label" in js
    assert '(summary.card_id || "card") + " — "' not in js


def test_browser_uses_tri_state_guidance_alignment_and_clear_review_language():
    js = _read(APP)
    assert "guidance_alignment" in js
    assert "unanswered" in js.lower()
    assert "differs from guidance" in js
    assert "ready for review" in js.lower()
    assert "working interpretation" in js.lower()
    assert "Review " in js
    assert "guidance-note" in js


def test_browser_exposes_revision_controls_without_domain_rules():
    js = _read(APP)
    for token in (
        "open-revision",
        "cancel-revision",
        "accept-revised-direction",
        "accept-revised-identity",
        "accept-revised-structure",
        "revision_id",
    ):
        assert token in js


def test_browser_exposes_composition_review_controls_and_author_inputs():
    js = _read(APP)
    for token in ('data-command="acknowledge"', "acknowledge-remainder", "data-composition-label", "data-composition-rationale"):
        assert token in js
    assert "Add a relationship lens" in js


def test_browser_uses_beginner_labels_and_completion_state():
    js = _read(APP)
    assert "function stageLabel" in js
    assert "function milestoneLabel" in js
    assert "Story foundation ready" in js
    assert "revision workspace" in js
    assert "Open thread:" not in js
    assert 'class="nav-review"' not in js


def test_browser_has_decision_workspace_and_on_demand_inspector():
    html = _read(INDEX)
    js = _read(APP)
    css = _read(STYLES)
    assert 'id="decision-workspace"' in html
    assert 'id="guidance-inspector"' in html
    assert "Explore details" in html
    assert "guidance_inspector" in js
    assert "decision-workspace" in css


def test_browser_does_not_build_semantics_or_readiness():
    js = _read(APP)
    assert "narrative_consequences" not in js.replace("guidance_inspector", "")
    assert "ready_to_accept" not in js


def test_browser_inspector_and_navigator_are_accessible_drawers():
    html = _read(INDEX)
    js = _read(APP)
    css = _read(STYLES)
    assert 'aria-controls="guidance-inspector"' in html
    assert 'aria-expanded="false"' in html
    assert 'aria-live="polite"' in html
    assert ".guidance-inspector.is-open" in css
    assert "window.innerWidth <= 800" in js
    assert "Escape" in js
    assert "aria-hidden" in js


def test_browser_renders_contextual_inspector_without_internal_semantic_labels():
    js = _read(APP)
    assert "Story experience & craft context" in js
    assert "Reader experience" in js
    assert "Emotional promise" in js
    assert "Narrative promise" in js
    assert "Genre conventions" in js
    assert "Craft principle" in js
    assert "Common failure mode" in js
    assert "Mystery & reader contract" not in js
    assert "Mystery craft principle" not in js
    assert "option_comparisons" in js
    assert "Semantic Area:" not in js


def test_browser_renders_composition_dispositions_without_internal_state_labels():
    html = _read(INDEX)
    js = _read(APP)
    combined = html + js

    assert "Will remain supporting context" in combined
    assert "Will become part of the accepted story" in combined
    assert "working_composition" in js
    assert "component.label" in js
    assert 'textContent = component.component_id' not in js
    assert "mapping_preview" in js


def test_browser_keeps_tradeoffs_out_of_center_warnings():
    js = _read(APP)
    assert "warnings = warnings.concat" not in js
    assert "card.warnings_or_tensions" not in js



def test_browser_makes_phase_transitions_and_primary_actions_explicit():
    js = _read(APP)
    css = _read(STYLES)

    assert "Ready for Chapter 1" in js
    assert "primary-next-action" in js
    assert "projection.primary_action" in js
    assert "projectedPrimary.action_id" in js
    assert "primary-action-reason" in js
    assert "phase-complete-banner" in js
    assert ".review-action.primary-action" in css
    assert ".navigator-entry.is-accepted" in css
    assert "focus-visible" in css


def test_browser_exposes_integrated_story_composition_and_explicit_craft_dimensions():
    js = _read(APP)

    for token in (
        "How these parts work together",
        "Aesthetic framing",
        "Common tropes",
        "Narrative structure",
        "Relationship / thematic dynamics",
        "relationship_explanation",
        "expected_tropes",
        "narrative_structure",
    ):
        assert token in js


def test_browser_story_lenses_are_composable_without_story_mutation():
    html = _read(INDEX)
    js = _read(APP)
    css = _read(STYLES)

    for token in (
        "Explore the story insights",
        "reset-lens-layout",
        "story-lens-grid",
        "inspector-title",
    ):
        assert token in html

    for token in (
        "story_orientation.story_lenses",
        "orderedStoryLenses",
        "storyLensLayoutKey",
        "window.localStorage",
        "data-story-lens-move",
        "data-story-lens-open",
        "renderStoryLensInspector",
    ):
        assert token in js

    assert "Layout preference failure is non-punitive" in js
    assert ".story-lens-card--anchor" in css
    assert ".story-lens-grid" in css


def test_browser_story_lens_refinement_routes_through_existing_architecture_commands():
    js = _read(APP)
    for command in (
        "confirm-architecture-component",
        "suppress-architecture-component",
        "restore-architecture-component",
        "rename-architecture-component",
        "choose-architecture-alternative",
    ):
        assert command in js

    # Layout changes remain client-only; they do not invent a server-side
    # Story Lens mutation command or parallel authority.
    assert 'sendAction("move-story-lens"' not in js
    assert 'sendAction("pin-story-lens"' not in js


def test_browser_exposes_actionable_interpretation_diagnostics_without_vanity_metrics():
    js = _read(APP)
    assert "Interpretation diagnostics" in js
    for token in (
        "source_mode",
        "unestablished_lens_ids",
        "needs_attention_lens_ids",
        "author_adjustment_count",
        "active_component_count",
        "suppressed_component_count",
    ):
        assert token in js
    for vanity in ("engagement score", "creativity score", "conversion rate"):
        assert vanity not in js.lower()


def test_browser_home_is_product_first_and_workspace_ids_are_advanced_only():
    html = _read(INDEX)
    js = _read(APP)
    css = _read(STYLES)

    assert "<title>Auteur</title>" in html
    assert "What story do you want to tell?" in html
    assert 'id="new-story-form"' in html
    assert 'id="recent-stories-list"' in html
    assert "Advanced: open by workspace ID" in html
    assert 'id="app-shell" class="app-shell" hidden' in html

    for token in (
        "createStoryFromHome",
        "loadRecentStories",
        "renderRecentStories",
        "showHome",
        "showWorkspace",
        "/api/beginner/workspaces",
        "window.history.pushState",
        "popstate",
    ):
        assert token in js

    assert ".home-surface" in css
    assert ".recent-story-card" in css
    assert ".new-story-form" in css

def test_browser_compresses_direction_choice_into_one_visible_action():
    js = _read(APP)

    assert "function useStoryDirection" in js
    assert ">Use this direction</button>" in js
    assert 'id="accept-selected-direction"' not in js
    assert '"select-direction"' in js
    assert '"accept-direction"' in js
    assert "render: false" in js


def test_browser_defaults_structure_to_one_recommended_story_shape_action():
    js = _read(APP)

    assert "function useRecommendedStoryShape" in js
    assert "Use recommended story shape" in js
    assert "Customize story shape" in js
    assert 'entry.stage === "story_structure"' in js
    assert "Auteur can offer a recommended story shape" in js
    assert "recommended pacing, reversal, and resolution" in js
    assert "mystery defaults" not in js
    assert "clue distribution" not in js
    # The full card-by-card path remains present after customization.
    assert 'input[name="decision-option"]' in js
    assert "sendSelect(input.value)" in js


def test_browser_collapses_continuation_planning_but_preserves_internal_artifacts():
    js = _read(APP)

    assert "function prepareChapterLaunch" in js
    for action in (
        "propose-outline",
        "accept-outline",
        "propose-chapter-plan",
        "accept-chapter-plan",
        "propose-scene-plans",
        "accept-scene-plans",
        "prepare-draft-handoff",
    ):
        assert action in js

    assert "Plan Chapter 1 →" in js
    assert "Plan step by step" in js
    assert "Here is how Auteur will approach Chapter 1" in js
    assert "Planning details" in js


def test_browser_draft_action_opens_visible_chapter_immediately():
    js = _read(APP)

    assert "function draftAndShowChapterOne" in js
    draft_helper = js[js.index("function draftAndShowChapterOne"):]
    assert 'sendAction("draft-chapter-1"' in draft_helper
    assert "openChapterReview(1)" in draft_helper
    assert "Chapter 1 draft" in js
    assert "Keep this draft" in js
    assert 'revise.textContent = "Revise"' in js


def test_browser_progressively_discloses_internal_vocabulary():
    html = _read(INDEX)

    assert "<summary>Story details</summary>" in html
    assert "<summary>Explore the story insights</summary>" in html
    assert '<section aria-label="Book orientation"' in html
    assert "<summary>Show details</summary>" in html
    assert "<summary>Adjust what Auteur sees</summary>" in html
    assert "What this story is becoming" in html
    assert "Choose where the story goes" in html


def test_browser_uses_beginner_facing_stage_names_on_primary_navigation():
    js = _read(APP)

    assert 'stage === "discover" ? "Direction"' in js
    assert '"Story core"' in js
    assert '"Story shape"' in js

def test_beginner_default_premise_to_prose_path_targets_eight_visible_interactions():
    html = _read(INDEX)
    js = _read(APP)

    default_path = (
        "Your story idea",
        "Explore this story →",
        "That feels right →",
        "Use this direction",
        "Yes, keep going",
        "Use recommended story shape",
        # T4 trial: the recommended shape is shown for review, never accepted silently.
        "Use this story shape",
        "Plan Chapter 1 →",
        "Ask your coding agent to draft Chapter 1",
    )
    assert len(default_path) == 9
    combined = html + js + _read(PROJECTIONS)
    for interaction in default_path:
        assert interaction in combined

    # Separate approval ceremonies remain implementation details or optional
    # step-by-step controls rather than extra default-path interactions.
    assert 'id="accept-selected-direction"' not in js
    assert "Plan step by step" in js
    assert "Customize story shape" in js

def test_bundled_beginner_actions_do_not_render_internal_transition_flicker():
    js = _read(APP)

    assert "function rememberProjection" in js
    assert "settings.render === false" in js
    assert "{ render: false, keepStatus: true }" in js
    assert "finalPlanningStep" in js

def test_browser_offers_optional_two_input_quick_draft_without_replacing_explore_flow():
    html = _read(INDEX)
    js = _read(APP)
    css = _read(STYLES)
    combined = html + js

    for token in (
        'id="new-story-premise"',
        "Explore this story →",
        'id="quick-draft-first-scene"',
        'id="quick-draft-reader-experience"',
        'id="quick-draft-start"',
        "Start writing now →",
        'id="quick-draft-editor"',
        "What did we discover?",
        "Shape this story →",
    ):
        assert token in combined

    assert "/api/beginner/quick-draft" in js
    assert "startQuickDraft" in js
    assert "saveQuickDraft" in js
    assert "discoverQuickDraftElements" in js
    assert ".quick-draft-result" in css


def test_browser_surfaces_reconcile_new_elements_as_story_choices():
    html = _read(INDEX)
    js = _read(APP)

    for token in (
        "Auteur noticed the story changed while you were writing",
        "Keep draft &amp; update story",
        "Keep as intentional divergence",
        "Revise to match plan",
        "reconcile-new-elements",
        "keep_and_reconcile",
        "keep_intentional_divergence",
        "revise_to_plan",
    ):
        assert token in html + js

    assert "resolveCreativeDivergence" in js
    assert "review.reconciliation_available" in js
    assert "review.review_stale" in js

def test_quick_draft_shape_handoff_requires_explicit_remember_choices():
    js = _read(APP)

    assert "Carry this idea into story shaping" in js
    assert "Nothing is selected automatically" in js
    assert "selectedQuickDraftDiscoveries" in js
    assert "quick_draft_session_id" in js
    assert "quick_draft_discoveries" in js
    assert "Ideas I discovered while drafting and explicitly want to carry forward" in js
    assert "state.quickDraftDirty" in js
    assert "Draft changed. Save it before reviewing discoveries." in js

def test_quick_draft_browser_url_is_resumable():
    js = _read(APP)

    for token in (
        "updateQuickDraftUrl",
        "currentQuickDraftFromQuery",
        "loadQuickDraftSession",
        'url.searchParams.set("quick_draft", sessionId)',
        'url.searchParams.delete("quick_draft")',
        'params.get("quick_draft")',
        '"/api/beginner/quick-draft/" + encodeURIComponent(sessionId)',
    ):
        assert token in js

    # Entering a normal workspace leaves the provisional URL mode.
    assert 'url.searchParams.delete("quick_draft")' in js

def test_quick_draft_home_cleanup_and_reopen_restore_inputs():
    js = _read(APP)

    assert 'if (!currentQuickDraftFromQuery())' in js
    assert '$("quick-draft-result").hidden = true' in js
    assert '$("new-story-premise").value = state.quickDraftPremise' in js
    assert '$("quick-draft-first-scene").value = state.quickDraftFirstScene' in js
    assert '$("quick-draft-reader-experience").value = state.quickDraftReaderExperience' in js



def test_request_path_copy_preserves_full_scene_and_chapter_handoffs():
    html = _read(INDEX)
    js = _read(APP)
    assert 'id="scene-realization-copy-path"' in html
    assert 'id="scene-realization-copy-message"' in html
    assert 'copyRequestPath($("scene-realization-request-path")' in js
    assert 'kind === "plan" && handoff.request_path' in js
    assert 'data-next-chapter-action="copy-path"' in js
    assert 'data-next-chapter-action="copy-handoff"' in js
    assert 'button.closest(".chapter-agent-handoff").querySelector("[data-request-path]")' in js
    assert "range.selectNodeContents(element)" in js
