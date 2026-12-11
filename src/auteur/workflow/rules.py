"""Deterministic stage detection, blocker inference, and recommendation ranking."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from auteur.status import _reasoning_stage_complete, gather_status
from auteur.workflow.models import (
    AuthorityLevel,
    BlockerCategory,
    BlockerSeverity,
    StageProgress,
    WorkflowAction,
    WorkflowBlocker,
    WorkflowStage,
)

STAGE_ORDER = [
    WorkflowStage.IDENTITY,
    WorkflowStage.STRUCTURE,
    WorkflowStage.REALIZATION,
    WorkflowStage.DRAFTING,
    WorkflowStage.REASONING,
    WorkflowStage.RECONCILIATION,
    WorkflowStage.ACCEPTANCE,
    WorkflowStage.ASSEMBLY,
    WorkflowStage.PUBLISHING,
]

_STAGE_INDEX = {s: i for i, s in enumerate(STAGE_ORDER)}


def detect_stages(
    project_root: Path,
    *,
    status: dict[str, Any] | None = None,
) -> list[StageProgress]:
    """Detect completeness for each workflow stage. Read-only."""
    root = Path(project_root)
    status = status if status is not None else gather_status(root)
    blocks = status.get("blocks", [])

    identity_paths = [
        root / "story_identity.yaml",
        root / ".auteur" / "state" / "artifacts" / "story_identity.yaml",
    ]
    identity_ok = any(p.exists() for p in identity_paths)
    blueprint_ok = (root / "blueprint.yaml").exists()
    blueprint_valid = blueprint_ok and _read_yaml(root / "blueprint.yaml") is not None

    chapter_dirs = sorted(root.glob("chapters/*"))
    has_outlines = any((ch / "outline.yaml").exists() for ch in chapter_dirs if ch.is_dir())
    draft_files = list(root.rglob("draft_v*.md"))
    has_accepted = any(
        (ch / "expression" / "accepted.yaml").exists()
        for ch in chapter_dirs if ch.is_dir()
    )
    has_drafts = bool(draft_files) or has_accepted

    book_acc = root / "book" / "expression" / "accepted.yaml"
    book_status = status.get("book") if isinstance(status, dict) else None
    if not isinstance(book_status, dict):
        book_status = {}
    has_book = book_acc.exists() or book_status.get("accepted") is True

    reconciliation_status = status.get("reconciliation") if isinstance(status, dict) else None
    if not isinstance(reconciliation_status, dict):
        reconciliation_status = {}
    reconciliation_stage_complete = (
        reconciliation_status.get("status") in {"accepted", "completed"}
        or _reconciliation_done(root)
    )
    _detect_recon_complete = (
        reconciliation_status.get("status") == "completed"
        or _reconciliation_done(root)
    )

    stages: list[StageProgress] = []

    # Identity
    id_blockers = []
    if not identity_ok:
        id_blockers.append(WorkflowBlocker(
            category=BlockerCategory.MISSING_PREREQUISITE,
            severity=BlockerSeverity.BLOCKING,
            message="No accepted story identity found",
            artifact="story_identity.yaml",
        ))
    stages.append(StageProgress(
        stage=WorkflowStage.IDENTITY,
        is_complete=identity_ok,
        current_artifact="story_identity.yaml" if identity_ok else None,
        blockers=id_blockers,
    ))

    # Structure
    struct_blockers = []
    if not blueprint_ok:
        struct_blockers.append(WorkflowBlocker(
            category=BlockerCategory.MISSING_PREREQUISITE,
            severity=BlockerSeverity.BLOCKING,
            message="No blueprint.yaml found",
            artifact="blueprint.yaml",
        ))
    elif not blueprint_valid:
        struct_blockers.append(WorkflowBlocker(
            category=BlockerCategory.INVALID_ARTIFACT,
            severity=BlockerSeverity.BLOCKING,
            message="blueprint.yaml is unparseable or invalid",
            artifact="blueprint.yaml",
        ))
    stages.append(StageProgress(
        stage=WorkflowStage.STRUCTURE,
        is_complete=blueprint_valid,
        current_artifact="blueprint.yaml" if blueprint_ok else None,
        blockers=struct_blockers,
    ))

    # Realization (outlines)
    real_blockers = []
    if blueprint_valid and not has_outlines:
        real_blockers.append(WorkflowBlocker(
            category=BlockerCategory.MISSING_PREREQUISITE,
            severity=BlockerSeverity.BLOCKING,
            message="No chapter outlines found — run cartographer compile",
            artifact="outline.yaml",
        ))
    stages.append(StageProgress(
        stage=WorkflowStage.REALIZATION,
        is_complete=has_outlines,
        current_artifact="outline.yaml" if has_outlines else None,
        blockers=real_blockers,
    ))

    # Drafting
    draft_blockers = []
    if not has_drafts and has_outlines:
        draft_blockers.append(WorkflowBlocker(
            category=BlockerCategory.MISSING_PREREQUISITE,
            severity=BlockerSeverity.INFO,
            message="No drafts yet — run auteur draft",
            artifact="draft_v*.md",
        ))
    stages.append(StageProgress(
        stage=WorkflowStage.DRAFTING,
        is_complete=has_drafts,
        current_artifact=("draft_v*.md" if draft_files else "accepted Chapter Expression" if has_accepted else None),
        blockers=draft_blockers,
    ))

    # Reasoning
    reasoning_complete = _reasoning_stage_complete(status)
    reasoning_blockers = []
    if has_drafts and not has_accepted:
        stale = any(
            b.get("severity") == "warning" and b.get("artifact", "").startswith("chapter:")
            for b in blocks
        )
        if stale:
            reasoning_blockers.append(WorkflowBlocker(
                category=BlockerCategory.STALE_ARTIFACT,
                severity=BlockerSeverity.WARNING,
                message="Some chapter expressions are stale",
            ))
    stages.append(StageProgress(
        stage=WorkflowStage.REASONING,
        is_complete=reasoning_complete,
        blockers=reasoning_blockers,
    ))

    # Reconciliation
    recon_blockers = []
    if reasoning_complete and not reconciliation_stage_complete:
        recon_blockers.append(WorkflowBlocker(
            category=BlockerCategory.UNRESOLVED_RECONCILIATION,
            severity=BlockerSeverity.WARNING,
            message="Reconciliation not yet completed",
        ))
    stages.append(StageProgress(
        stage=WorkflowStage.RECONCILIATION,
        is_complete=reconciliation_stage_complete,
        blockers=recon_blockers,
    ))

    # Acceptance (book-level)
    acc_blockers = []
    if _detect_recon_complete and not has_book:
        acc_blockers.append(WorkflowBlocker(
            category=BlockerCategory.UNRESOLVED_RECONCILIATION,
            severity=BlockerSeverity.WARNING,
            message="Book-level expression not yet accepted",
        ))
    stages.append(StageProgress(
        stage=WorkflowStage.ACCEPTANCE,
        is_complete=has_book,
        blockers=acc_blockers,
    ))

    # Assembly
    assembly_complete = (
        (root / "book" / "expression" / "completion.yaml").exists()
        or _detect_recon_complete
    )
    stages.append(StageProgress(
        stage=WorkflowStage.ASSEMBLY,
        is_complete=assembly_complete,
    ))

    # Publishing
    publication = book_status.get("publication")
    publication_status = (
        publication.get("status") if isinstance(publication, dict) else None
    )
    pub_complete = publication_status == "published"
    releases_dir = root / ".auteur" / "publishing" / "releases"
    if not pub_complete and releases_dir.exists():
        pub_complete = any(releases_dir.glob("*.yaml"))
    stages.append(StageProgress(
        stage=WorkflowStage.PUBLISHING,
        is_complete=pub_complete,
    ))

    return stages


def current_stage(stages: list[StageProgress]) -> WorkflowStage | None:
    """Find the first incomplete stage, or None if all complete."""
    for sp in stages:
        if not sp.is_complete:
            return sp.stage
    return None


def _planned_chapter_progress(
    status: dict[str, Any] | None,
) -> tuple[int, tuple[int, ...]] | None:
    """Return a planned Chapter count and its accepted numeric Chapters."""
    blueprint = status.get("blueprint") if isinstance(status, dict) else None
    planned = blueprint.get("planned_chapters") if isinstance(blueprint, dict) else None
    if type(planned) is not int or planned < 1:
        return None

    chapter_rows = status.get("chapters") if isinstance(status, dict) else None
    accepted: set[int] = set()
    if isinstance(chapter_rows, list):
        for row in chapter_rows:
            if not isinstance(row, dict):
                continue
            expression = row.get("expression")
            chapter_id = row.get("chapter_id")
            if not isinstance(expression, str) or not expression.lower().startswith("accepted"):
                continue
            if not isinstance(chapter_id, str):
                continue
            number = chapter_id.removeprefix("chapter_")
            if number.isdigit():
                accepted.add(int(number))

    return planned, tuple(sorted(accepted))


def collect_blockers(stages: list[StageProgress]) -> list[WorkflowBlocker]:
    """Aggregate all blockers from all stages."""
    result: list[WorkflowBlocker] = []
    for sp in stages:
        result.extend(sp.blockers)
    return result


def _story_discovery_recommendation(project_root: Path | None) -> tuple[str, Path] | None:
    """Return a usable advisory Story Discovery winner for an identity-stage project."""
    if project_root is None:
        return None

    root = Path(project_root)
    discovery_dir = root / "story_discovery"
    payload = _read_yaml(discovery_dir / "discovery_set.yaml")
    if not isinstance(payload, dict):
        return None

    raw_winner = payload.get("recommended_candidate_id")
    if not isinstance(raw_winner, str) or not raw_winner.strip():
        return None
    winner = raw_winner.strip()
    if Path(winner).name != winner:
        return None

    candidate_path = discovery_dir / f"{winner}.yaml"
    if not candidate_path.is_file():
        return None
    return winner, candidate_path


def integrate_decision_actions(
    decisions: list[Any],
    current_stage: WorkflowStage | None,
) -> list[WorkflowAction]:
    """Convert AuthorDecision next-actions to WorkflowActions.

    Returns actions ranked by priority: blocked first, then author-decision,
    then evaluation/comparison, then acceptance-ready.
    """
    if not decisions:
        return []

    from auteur.decision.models import DecisionReadiness

    workflow_actions: list[WorkflowAction] = []

    for decision in decisions:
        # Map DecisionReadiness to workflow action
        readiness = decision.readiness
        decision_id = decision.decision_id

        if readiness == DecisionReadiness.BLOCKED:
            workflow_actions.append(WorkflowAction(
                label=f"Review blockers: {decision_id[:12]}...",
                command=f"auteur decision inspect {decision_id}",
                authority=AuthorityLevel.READ_ONLY,
                description=f"Decision {decision_id[:12]}... is blocked. Inspect to see blockers.",
                auto_executable=True,
            ))
        elif readiness == DecisionReadiness.NEEDS_CANDIDATE:
            workflow_actions.append(WorkflowAction(
                label=f"Generate candidate: {decision_id[:12]}...",
                command=f"auteur decision next {decision_id}",
                authority=AuthorityLevel.CANDIDATE_GENERATION,
                description=f"Decision {decision_id[:12]}... needs a candidate.",
                auto_executable=True,
            ))
        elif readiness == DecisionReadiness.NEEDS_EVALUATION:
            workflow_actions.append(WorkflowAction(
                label=f"Evaluate candidate: {decision_id[:12]}...",
                command=f"auteur decision next {decision_id}",
                authority=AuthorityLevel.CANDIDATE_GENERATION,
                description=f"Decision {decision_id[:12]}... has unevaluated candidates.",
                auto_executable=True,
            ))
        elif readiness == DecisionReadiness.NEEDS_COMPARISON:
            workflow_actions.append(WorkflowAction(
                label=f"Compare candidates: {decision_id[:12]}...",
                command=f"auteur decision compare {decision_id}",
                authority=AuthorityLevel.DERIVED_ARTIFACT,
                description=f"Decision {decision_id[:12]}... has multiple candidates to compare.",
                auto_executable=True,
            ))
        elif readiness == DecisionReadiness.NEEDS_RECONCILIATION:
            workflow_actions.append(WorkflowAction(
                label=f"Resolve conflicts: {decision_id[:12]}...",
                command=f"auteur decision conflicts {decision_id}",
                authority=AuthorityLevel.READ_ONLY,
                description=f"Decision {decision_id[:12]}... has unresolved reconciliation conflicts.",
                auto_executable=False,
            ))
        elif readiness == DecisionReadiness.NEEDS_AUTHOR_DECISION:
            workflow_actions.append(WorkflowAction(
                label=f"Author decision needed: {decision_id[:12]}...",
                command=f"auteur decision inspect {decision_id}",
                authority=AuthorityLevel.AUTHORITY_BEARING,
                description=f"Decision {decision_id[:12]}... requires author input.",
                auto_executable=False,
            ))
        elif readiness == DecisionReadiness.READY_FOR_ACCEPTANCE:
            workflow_actions.append(WorkflowAction(
                label=f"Prepare acceptance: {decision_id[:12]}...",
                command=f"auteur decision prepare-acceptance {decision_id} --candidate <id>",
                authority=AuthorityLevel.DERIVED_ARTIFACT,
                description=f"Decision {decision_id[:12]}... is ready for acceptance preparation.",
                auto_executable=False,
            ))

    return workflow_actions


def recommend_actions(
    stages: list[StageProgress],
    status: dict | None = None,
    decisions: list[Any] | None = None,
    lifecycle: dict[str, Any] | None = None,
    commitment: dict[str, Any] | None = None,
    project_root: Path | None = None,
) -> list[WorkflowAction]:
    actions: list[WorkflowAction] = []
    cs = current_stage(stages)


    # Generate impact-aware actions
    impact_actions = _recommend_impact_actions(project_root)
    actions.extend(impact_actions)

    # Keep the accepted Series Book continuation visible beside Book-level
    # workflow recommendations.
    series_continuation = _recommend_series_continuation_actions(status)
    actions.extend(series_continuation)

    # Generate series-aware actions when a series identity exists
    series_actions = _recommend_series_actions(project_root)
    actions.extend(series_actions)

    # Generate lifecycle-gap actions
    lifecycle_actions = _recommend_lifecycle_actions(lifecycle)
    actions.extend(lifecycle_actions)

    # Generate commitment-gap actions
    _recommend_commitment_actions(commitment)

    # Generate decision-aware actions when decisions are provided
    decision_actions: list[WorkflowAction] = []
    if decisions:
        decision_actions = integrate_decision_actions(decisions, cs)

    beginner_workspace = status.get("beginner_workspace") if isinstance(status, dict) else None
    beginner_action: WorkflowAction | None = None
    series = status.get("series") if isinstance(status, dict) else None
    series_has_priority = isinstance(series, dict) and bool(series.get("next_command"))
    if (
        cs in {WorkflowStage.REALIZATION, WorkflowStage.DRAFTING}
        and not series_has_priority
        and isinstance(beginner_workspace, dict)
        and beginner_workspace.get("status") == "chapter_draft_ready"
        and isinstance(beginner_workspace.get("suggested_command"), str)
    ):
        beginner_action = WorkflowAction(
            label="Prepare Chapter 1 from accepted Beginner plans",
            command=beginner_workspace["suggested_command"],
            authority=AuthorityLevel.CANDIDATE_GENERATION,
            description=(
                "Prepare a noncanonical Chapter request from this workspace's fresh, "
                "accepted Outline, Chapter plan, and Scene plans. This does not draft "
                "or accept literary material."
            ),
        )

    # When no decisions are open, pure workflow behavior
    if not decision_actions:
        if cs is None:
            actions.append(WorkflowAction(
                label="All stages complete",
                command="",
                authority=AuthorityLevel.READ_ONLY,
                description="All workflow stages are complete.",
            ))
            return actions

        if beginner_action is not None:
            actions.append(beginner_action)
            return actions

        if cs == WorkflowStage.IDENTITY:
            recommendation = _story_discovery_recommendation(project_root)
            if recommendation is not None:
                winner, _candidate_path = recommendation
                actions.append(WorkflowAction(
                    label="Choose recommended story direction",
                    command=(
                        "auteur story-discovery accept "
                        f"story_discovery/{winner}.yaml --output story_identity.yaml"
                    ),
                    authority=AuthorityLevel.AUTHORITY_BEARING,
                    description=(
                        "Review the Story Discovery recommendation and explicitly accept it "
                        "to make the selected StoryIdentity canonical."
                    ),
                ))
            else:
                actions.append(WorkflowAction(
                    label="Discover story direction",
                    command=(
                        "auteur story-discovery run <premise-or-file> --recommend "
                        "--output story_discovery --project ."
                    ),
                    authority=AuthorityLevel.CANDIDATE_GENERATION,
                    description=(
                        "Explore multiple narrative engines, receive an advisory recommendation, "
                        "and keep canonical state unchanged until explicit acceptance."
                    ),
                ))
        elif cs == WorkflowStage.STRUCTURE:
            blueprint_exists = (
                project_root is None
                or (Path(project_root) / "blueprint.yaml").is_file()
            )
            if blueprint_exists:
                actions.append(WorkflowAction(
                    label="Diagnose structure",
                    command="auteur structure diagnose blueprint.yaml",
                    authority=AuthorityLevel.READ_ONLY,
                    description="Run structural diagnostics on the blueprint.",
                ))
            else:
                actions.append(WorkflowAction(
                    label="Seed blueprint from identity",
                    command="auteur blueprint seed story_identity.yaml --output blueprint.yaml",
                    authority=AuthorityLevel.DERIVED_ARTIFACT,
                    description="Compile identity into a blueprint skeleton.",
                ))
        elif cs == WorkflowStage.REALIZATION:
            actions.append(WorkflowAction(
                label="Compile chapter outlines",
                command="auteur cartographer compile blueprint.yaml --output cartographer_outline.yaml",
                authority=AuthorityLevel.DERIVED_ARTIFACT,
                description="Generate chapter outlines from the blueprint (requires LLM).",
            ))
            actions.append(WorkflowAction(
                label="Check realization convergence status",
                command="auteur realization status --chapter 1 --project .",
                authority=AuthorityLevel.READ_ONLY,
                description="Inspect scene/chapter convergence and revision status.",
            ))
        elif cs == WorkflowStage.DRAFTING:
            actions.append(WorkflowAction(
                label="Draft first chapter",
                command="auteur draft . 1",
                authority=AuthorityLevel.CANDIDATE_GENERATION,
                description="Draft chapter 1 through the planning and iteration pipeline.",
            ))
        elif cs == WorkflowStage.REASONING:
            progress = _planned_chapter_progress(status)
            planned, accepted = progress or (0, ())
            next_chapter = next(
                (number for number in range(1, planned + 1) if number not in accepted),
                None,
            )
            if planned and accepted and next_chapter is not None:
                actions.append(WorkflowAction(
                    label=f"Continue with Chapter {next_chapter}",
                    command=f"auteur plan render blueprint.yaml {next_chapter}",
                    authority=AuthorityLevel.READ_ONLY,
                    description=(
                        "Use the accepted whole-story Structure to continue the next planned Chapter. "
                        f"Book reconciliation follows after all {planned} planned Chapters have accepted expressions."
                    ),
                ))
            else:
                actions.append(WorkflowAction(
                    label="Review reasoning findings",
                    command="auteur reasoning review PATH_TO_REVIEW --project .",
                    authority=AuthorityLevel.READ_ONLY,
                    description="Inspect derived reasoning reviews.",
                ))
        elif cs == WorkflowStage.RECONCILIATION:
            expression_id = _current_fresh_accepted_book_expression_id(project_root)
            if expression_id is None:
                command = ""
                description = (
                    "No fresh accepted Book Expression is available, so there is "
                    "no executable manuscript comparison command."
                )
            else:
                command = (
                    "auteur expression inspect-book-manuscript "
                    f"PATH_TO_MANUSCRIPT --against {expression_id} --project ."
                )
                description = (
                    "Inspect an author-selected Book review manuscript against "
                    "the current fresh accepted Book Expression."
                )
            actions.append(WorkflowAction(
                label="Inspect reconciliation",
                command=command,
                authority=AuthorityLevel.READ_ONLY,
                description=description,
            ))
        elif cs == WorkflowStage.ACCEPTANCE:
            actions.append(WorkflowAction(
                label="Accept book expression",
                command="auteur expression compose-book --project .",
                authority=AuthorityLevel.DERIVED_ARTIFACT,
                description="Compose and accept the book-level expression.",
            ))
        elif cs == WorkflowStage.ASSEMBLY:
            acceptance_id = _current_book_acceptance_id(project_root, status)
            if acceptance_id:
                actions.append(WorkflowAction(
                    label="Complete assembly",
                    command=(
                        "auteur expression complete-book-reconciliation "
                        f"{acceptance_id} --project ."
                    ),
                    authority=AuthorityLevel.AUTHORITY_BEARING,
                    description="Complete book-level reconciliation.",
                ))
        elif cs == WorkflowStage.PUBLISHING:
            actions.append(WorkflowAction(
                label="Export accepted Book locally",
                command="auteur publish --project . --format html,epub",
                authority=AuthorityLevel.DERIVED_ARTIFACT,
                description="Render the current accepted Book to local HTML and EPUB files.",
            ))

        return actions

    # Decisions are open — interleave decision actions with workflow stage actions
    # Decision actions come first when relevant to the current stage
    actions.extend(decision_actions)

    # Append current-stage workflow action if it exists (for context)
    if cs is not None:
        if beginner_action is not None:
            actions.append(beginner_action)
            return actions
        stage_labels = {
            WorkflowStage.IDENTITY: "Current stage: Identity — continue with story definition",
            WorkflowStage.STRUCTURE: "Current stage: Structure — continue with structural planning",
            WorkflowStage.REALIZATION: "Current stage: Realization — continue with scene/outline work",
            WorkflowStage.DRAFTING: "Current stage: Drafting — continue with chapter drafting",
            WorkflowStage.REASONING: "Current stage: Reasoning — continue with review",
            WorkflowStage.RECONCILIATION: "Current stage: Reconciliation",
            WorkflowStage.ACCEPTANCE: "Current stage: Acceptance",
            WorkflowStage.ASSEMBLY: "Current stage: Assembly",
            WorkflowStage.PUBLISHING: "Current stage: Publishing",
        }
        label = stage_labels.get(cs, f"Current stage: {cs.value}")
        actions.append(WorkflowAction(
            label=label,
            command="",
            authority=AuthorityLevel.READ_ONLY,
            description=f"Workflow stage: {cs.value}",
        ))

    return actions


def _recommend_series_continuation_actions(
    status: dict[str, Any] | None,
) -> list[WorkflowAction]:
    """Expose the next accepted-Series continuation step in the workflow."""
    series = status.get("series") if isinstance(status, dict) else None
    if not isinstance(series, dict):
        return []
    command = series.get("next_command")
    label = series.get("next_action")
    current_book = series.get("current_book")
    if (
        not isinstance(command, str)
        or not command
        or not isinstance(label, str)
        or not isinstance(current_book, dict)
    ):
        return []
    book_number = current_book.get("number")
    if not isinstance(book_number, int):
        return []
    if label.startswith(("Review Series continuity", "Refresh Series continuity")):
        description = (
            f"An accepted Book {book_number} Direction and explicit planning "
            "intent are available. Refresh the Series-owned derived continuity "
            "context before continuing Book construction; this does not accept "
            "or change story canon."
        )
        authority = AuthorityLevel.DERIVED_ARTIFACT
    elif label.startswith("Prepare Book"):
        description = (
            f"Prepare a noncanonical Working Book request for Book {book_number} "
            "from this canvas's current Series architecture and source. This "
            "does not accept or change story canon."
        )
        authority = AuthorityLevel.CANDIDATE_GENERATION
    elif label.startswith("Choose "):
        description = (
            "More than one eligible canvas is available. Select the intended "
            "canvas ID before preparing or inspecting a Working Book."
        )
        authority = AuthorityLevel.AUTHORITY_BEARING
    else:
        description = (
            f"Resume or inspect the existing noncanonical Working Book for "
            f"Book {book_number}. This is read-only and does not accept or "
            "change story canon."
        )
        authority = AuthorityLevel.READ_ONLY
    return [
        WorkflowAction(
            label=label,
            command=command,
            authority=authority,
            description=description,
        )
    ]


def _recommend_lifecycle_actions(lifecycle: dict[str, Any] | None) -> list[WorkflowAction]:
    """Generate actions for lifecycle gaps."""
    if not lifecycle:
        return []
    total = lifecycle.get("total_decisions", 0)
    if total == 0:
        return []

    actions: list[WorkflowAction] = []
    gaps = lifecycle.get("with_gaps", 0)
    diverged = lifecycle.get("diverged", 0)
    open_count = lifecycle.get("by_stage", {}).get("open", 0)
    simulated_count = lifecycle.get("by_stage", {}).get("simulated", 0)
    portfolio_count = lifecycle.get("by_stage", {}).get("portfolio", 0)

    if open_count > 0:
        actions.append(WorkflowAction(
            label=f"Inspect {open_count} open decision(s) — no simulation scenarios",
            command="auteur lifecycle summary --project .",
            authority=AuthorityLevel.READ_ONLY,
            description=f"{open_count} decision(s) have no simulation scenarios. Use 'auteur lifecycle status' to see details.",
        ))

    if simulated_count > 0:
        actions.append(WorkflowAction(
            label=f"Assign {simulated_count} simulated decision(s) to a portfolio",
            command="auteur lifecycle status --project . --json",
            authority=AuthorityLevel.READ_ONLY,
            description=f"{simulated_count} decision(s) are simulated but not in any portfolio.",
        ))

    if portfolio_count > 0:
        actions.append(WorkflowAction(
            label="Promote portfolio decision(s) to review",
            command="auteur lifecycle summary --project .",
            authority=AuthorityLevel.READ_ONLY,
            description="Portfolio decisions not yet promoted to review. Use 'auteur portfolio promote'.",
        ))

    if diverged > 0:
        actions.append(WorkflowAction(
            label=f"Check {diverged} diverged commitment(s)",
            command="auteur commit check LATEST --project .",
            authority=AuthorityLevel.READ_ONLY,
            description=f"{diverged} commitment(s) have diverged from live state.",
        ))

    if gaps > 0 and not actions:
        actions.append(WorkflowAction(
            label=f"Review {gaps} lifecycle gap(s)",
            command="auteur lifecycle summary --project . --json",
            authority=AuthorityLevel.READ_ONLY,
            description=f"{gaps} lifecycle gap(s) detected across decisions.",
        ))

    return actions


def _recommend_commitment_actions(commitment: dict[str, Any] | None) -> list[WorkflowAction]:
    """Generate actions for commitment gaps."""
    if not commitment:
        return []
    cm_total = commitment.get("total_commitments", 0)
    if not cm_total and not commitment.get("has_commitments"):
        return []

    actions: list[WorkflowAction] = []
    failed = commitment.get("failed_steps", 0)
    diverged = commitment.get("diverged", 0)

    if failed > 0:
        actions.append(WorkflowAction(
            label=f"Review {failed} failed execution step(s)",
            command="auteur commit execute LATEST --project .",
            authority=AuthorityLevel.READ_ONLY,
            description=f"{failed} commitment execution step(s) failed.",
        ))

    if diverged > 0:
        actions.append(WorkflowAction(
            label="Check diverged commitment(s)",
            command="auteur commit check LATEST --project .",
            authority=AuthorityLevel.READ_ONLY,
            description="Commitment has diverged from live state.",
        ))

    return actions


def _recommend_impact_actions(project_root: Path | None) -> list[WorkflowAction]:
    """Generate workflow actions for unresolved impact findings."""
    if project_root is None:
        return []
    try:
        from auteur.impact.analyzer import ImpactAnalyzer
        from auteur.impact.models import ImpactSeverity, PreservationStatus
        analyzer = ImpactAnalyzer(project_root)
        findings = analyzer.analyze()
    except Exception:
        return []
    if not findings:
        return []
    severe = [f for f in findings
              if f.severity in (ImpactSeverity.BLOCKED, ImpactSeverity.RECONCILE)
              or f.preservation in (PreservationStatus.REGENERATE, "blocked")]
    if not severe:
        return []
    return [
        WorkflowAction(
            label=f"Resolve {len(severe)} impact finding(s)",
            command="auteur impact analyze --project . --json",
            authority=AuthorityLevel.READ_ONLY,
            description=f"Impact analysis found {len(severe)} high-severity findings requiring attention.",
        ),
        WorkflowAction(
            label="Review impact plan",
            command="auteur impact plan --project .",
            authority=AuthorityLevel.DERIVED_ARTIFACT,
            description="Generate an ordered repair plan from impact findings.",
        ),
    ]


def _recommend_series_actions(project_root: Path | None) -> list[WorkflowAction]:
    """Generate workflow actions when a series identity exists."""
    if project_root is None:
        return []
    series_yaml = project_root / "series_identity.yaml"
    if not series_yaml.exists():
        return []
    try:
        import yaml
        data = yaml.safe_load(series_yaml.read_text(encoding="utf-8"))
        title = data.get("title", "untitled series")
        series_type = data.get("series_type", "")
    except Exception:
        return []
    return [
        WorkflowAction(
            label=f"Series: {title} ({series_type})",
            command=f"auteur series status --project {project_root}",
            authority=AuthorityLevel.READ_ONLY,
            description="A series identity exists. Validate and compile book plans.",
        ),
        WorkflowAction(
            label="Validate series",
            command="auteur series validate series_identity.yaml",
            authority=AuthorityLevel.READ_ONLY,
            description="Run validation on the series identity.",
        ),
    ]


def _reconciliation_done(root: Path) -> bool:
    """Check if book-level reconciliation is complete."""
    for base in [root / ".auteur" / "book" / "expression" / "reconciliation",
                 root / "book" / "expression" / "reconciliation"]:
        completions = sorted(base.glob("completions/*.yaml")) if base.exists() else []
        if completions:
            return True
    return False


def _current_book_acceptance_id(
    project_root: Path | None,
    status: dict[str, Any] | None,
) -> str | None:
    """Resolve the complete owner ID for a pending Book reconciliation completion."""
    if project_root is not None:
        pointer = _read_yaml(
            Path(project_root) / "book" / "expression" / "accepted-book-pointer.yaml"
        )
        if isinstance(pointer, dict):
            acceptance_id = pointer.get("acceptance_id")
            if isinstance(acceptance_id, str) and acceptance_id:
                return acceptance_id

    reconciliation = status.get("reconciliation") if isinstance(status, dict) else None
    acceptance_id = reconciliation.get("acceptance") if isinstance(reconciliation, dict) else None
    return acceptance_id if isinstance(acceptance_id, str) and acceptance_id else None


def _current_fresh_accepted_book_expression_id(
    project_root: Path | None,
) -> str | None:
    """Resolve a fresh accepted Book Expression for read-only comparison guidance."""
    if project_root is None:
        return None
    pointer = _read_yaml(Path(project_root) / "book" / "expression" / "accepted.yaml")
    if not isinstance(pointer, dict) or pointer.get("lifecycle") != "accepted":
        return None
    expression_id = pointer.get("book_expression_id")
    book_id = pointer.get("book_id")
    if not isinstance(expression_id, str) or not expression_id:
        return None
    if not isinstance(book_id, str) or not book_id:
        return None

    import yaml
    from auteur.expression.book import BookExpressionStore

    try:
        inspected = BookExpressionStore(Path(project_root), book_id=book_id).inspect(
            expression_id
        )
    except (FileNotFoundError, KeyError, OSError, TypeError, ValueError, yaml.YAMLError):
        return None
    metadata = inspected.get("metadata")
    if (
        not isinstance(metadata, dict)
        or metadata.get("lifecycle") != "accepted"
        or inspected.get("freshness") != "fresh"
    ):
        return None
    return expression_id


def _read_yaml(path: Path) -> dict | None:
    import yaml
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, yaml.YAMLError):
        return None
