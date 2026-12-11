"""PipelineRunner — orchestrates planning, drafting, validation, iteration."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any, Callable

import yaml

from auteur.bard import draft_chapter as bard_draft
from auteur.bible import StoryBible
from auteur.cartographer import render_cartographer_prompt
from auteur.cartographer_models import AcceptedArcMilestone, AcceptedPriorChapter, PlanningCall
from auteur.blueprint import StoryBlueprint
from auteur.critic import CriticFinding, ValidationReport
from auteur.critic.repair_writer import write_critic_proposals
from auteur.expression import ChapterExpression, ChapterExpressionStore
from auteur.llm import LLMClient, LLMRequest
from auteur.llm.counting import _CountingClient
from auteur.pipeline.extraction import extract_character_state_changes
from auteur.pipeline.models import DraftResult, PlanResult
from auteur.pipeline.parsing import _parse_outline_yaml
from auteur.provenance import ArtifactStore, Lifecycle
from auteur.project import Project
from auteur.reasoning.draft_critics import register_draft_critics
from auteur.reasoning.runtime import CriticRegistry, ReasoningRuntime, RuntimeRequest


CARTOGRAPHER_TEMPERATURE = 0.4
CARTOGRAPHER_MAX_TOKENS = 4000


def _accepted_arc_advancements(
    outline: dict[str, Any],
) -> tuple[list[str], list[AcceptedArcMilestone]]:
    result: list[str] = []
    milestones: list[AcceptedArcMilestone] = []

    def add(value: Any) -> None:
        if isinstance(value, str) and value.strip():
            result.append(value.strip())
        elif isinstance(value, dict):
            parts = [f"{key}: {item}" for key, item in value.items() if item is not None]
            if parts:
                result.append("; ".join(parts))
            character = value.get("character")
            milestone = value.get("milestone_touched")
            if isinstance(character, str) and character.strip() and isinstance(milestone, str) and milestone.strip():
                milestones.append(AcceptedArcMilestone(
                    character=character.strip(),
                    milestone=milestone.strip(),
                ))

    for item in outline.get("arc_pushes", []) or []:
        add(item)
    for item in outline.get("arc_advancements", []) or []:
        add(item)
    for scene in outline.get("scenes", []) or []:
        if isinstance(scene, dict):
            for item in scene.get("arc_advancements", []) or []:
                add(item)
    return result, milestones


def _accepted_prior_chapters(project_path: Path, chapter_index: int) -> list[AcceptedPriorChapter]:
    artifact_store = ArtifactStore(project_path)
    expression_store = ChapterExpressionStore(project_path)
    prior_paths = {
        prior_index: project_path / "chapters" / f"{prior_index:02d}" / "outline.yaml"
        for prior_index in range(1, chapter_index)
    }
    outline_statuses = artifact_store.status_many(
        [(path, "chapter_outline") for path in prior_paths.values()]
    )
    candidates: list[tuple[int, dict[str, Any], str, str]] = []
    for prior_index in range(1, chapter_index):
        chapter_id = f"chapter_{prior_index:02d}"
        outline_path = prior_paths[prior_index]
        pointer_path = expression_store.chapter_dir(prior_index) / "accepted.yaml"
        try:
            outline_status = outline_statuses[outline_path]
            # ArtifactStore.status checks upstream dependencies; this also guards
            # against edits to the accepted outline itself after its snapshot.
            if (
                outline_status.lifecycle is not Lifecycle.ACCEPTED
                or outline_status.health != "valid"
                or outline_status.freshness != "fresh"
                or outline_status.content_hash != artifact_store.content_hash(outline_path)
            ):
                continue
            outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
            if not isinstance(outline, dict):
                continue
            summary = outline.get("chapter_summary")
            if not isinstance(summary, str) or not summary.strip():
                continue

            if not pointer_path.is_file():
                continue
            pointer = ChapterExpression.model_validate(
                yaml.safe_load(pointer_path.read_text(encoding="utf-8"))
            )
            if (
                pointer.lifecycle is not Lifecycle.ACCEPTED
                or pointer.source_chapter.get("artifact_id") != chapter_id
            ):
                continue
            stored = expression_store.inspect(pointer.artifact_id)
            if stored.model_dump(mode="json") != pointer.model_dump(mode="json"):
                continue
            candidates.append((prior_index, outline, summary.strip(), pointer.artifact_id))
        except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError):
            # Unavailable or malformed earlier evidence cannot be treated as accepted continuity.
            continue

    expression_statuses = expression_store.status_many(
        [expression_id for _, _, _, expression_id in candidates]
    )
    accepted: list[AcceptedPriorChapter] = []
    for prior_index, outline, summary, expression_id in candidates:
        expression_status = expression_statuses.get(expression_id, {})
        if (
            expression_status.get("lifecycle") != Lifecycle.ACCEPTED.value
            or expression_status.get("health") != "valid"
            or expression_status.get("freshness") != "fresh"
        ):
            continue
        tension = outline.get("estimated_chapter_tension")
        arc_advancements, milestones_touched = _accepted_arc_advancements(outline)
        accepted.append(AcceptedPriorChapter(
            chapter_index=prior_index,
            summary=summary,
            arc_advancements=arc_advancements,
            milestones_touched=milestones_touched,
            estimated_tension=tension if isinstance(tension, int) and 1 <= tension <= 10 else None,
        ))
    return accepted

# Lazy-global ReasoningRuntime, initialised on first use.
_REASONING_RUNTIME: ReasoningRuntime | None = None
_REASONING_REGISTRY: CriticRegistry | None = None


def _get_reasoning_runtime(reasoning_runtime: ReasoningRuntime | None = None, *,
                           report_dir: Path | None = None) -> ReasoningRuntime:
    """Return the supplied instance or the lazy-global default.

    The report_dir contract: reasoning reports are written to
    ``<project>/.auteur/reasoning/<report_id>.json`` (see cli_dispatch.py).
    The repo root is never a report target — a caller that knows its project
    passes ``report_dir=<project>/.auteur/reasoning``; otherwise the default
    resolves to ``.auteur/reasoning`` under the current directory.
    """
    if reasoning_runtime is not None:
        return reasoning_runtime
    global _REASONING_RUNTIME, _REASONING_REGISTRY
    if _REASONING_RUNTIME is None:
        _REASONING_REGISTRY = CriticRegistry()
        register_draft_critics(_REASONING_REGISTRY)
        _REASONING_RUNTIME = ReasoningRuntime(
            _REASONING_REGISTRY, report_dir=report_dir or Path(".auteur") / "reasoning")
    elif report_dir is not None and _REASONING_RUNTIME.report_dir != report_dir:
        # Project-scoped call: use a runtime bound to that project's canonical
        # report dir instead of the shared default.
        return ReasoningRuntime(_REASONING_REGISTRY, report_dir=report_dir)
    return _REASONING_RUNTIME

def _run_critics_via_runtime(
    *,
    draft: str,
    outline: dict[str, Any],
    blueprint: StoryBlueprint,
    bible: StoryBible,
    chapter_index: int,
    iteration: int,
    llm: LLMClient,
    reasoning_runtime: ReasoningRuntime | None = None,
    report_dir: Path | None = None,
) -> ValidationReport:
    import json
    from auteur.llm.counting import _CountingClient

    counted = _CountingClient(llm) if not isinstance(llm, _CountingClient) else llm

    runtime = _get_reasoning_runtime(reasoning_runtime, report_dir=report_dir)
    req = RuntimeRequest(
        critic_ids=["draft.contract", "draft.arc", "draft.tension", "draft.slop", "draft.theme"],
        inputs={
            "draft": draft,
            "outline": outline,
            "blueprint": blueprint,
            "bible": bible,
            "chapter_index": chapter_index,
            "llm": counted,
        },
    )
    result = runtime.run(req)

    # Convert ExecutionOutcomes into CriticFindings
    findings: list[CriticFinding] = []
    for oc in result.outcomes:
        if oc.status == "success" and oc.report_id:
            report_path = runtime.report_dir / f"{oc.report_id}.json"
            if report_path.exists():
                report = json.loads(report_path.read_text(encoding="utf-8"))
                for f in report.get("findings", []):
                    # Strip 'draft.' prefix to match CriticFinding Literal types
                    raw_critic = f.get("critic", oc.critic_id)
                    critic_name = raw_critic.replace("draft.", "")
                    findings.append(CriticFinding(
                        critic=critic_name,
                        severity=f.get("severity", "error"),
                        rule=f.get("rule", ""),
                        evidence=f.get("evidence", ""),
                        requested_change=f.get("requested_change", ""),
                    ))
        elif oc.status == "failed":
            critic_name = oc.critic_id.replace("draft.", "")
            findings.append(CriticFinding(
                critic=critic_name, severity="error",
                rule="critic.execution_failure",
                evidence=oc.error or "critic execution failed",
                requested_change=f"Resolve execution error in {critic_name} critic",
            ))
        elif oc.status == "stale":
            critic_name = oc.critic_id.replace("draft.", "")
            findings.append(CriticFinding(
                critic=critic_name, severity="error",
                rule="critic.stale_inputs",
                evidence=oc.reason or "stale inputs",
                requested_change=f"Re-run with fresh inputs for {critic_name}",
            ))

    return ValidationReport(
        chapter_index=chapter_index,
        iteration=iteration,
        findings=findings,
        passed=not any(f.severity == "error" for f in findings),
    )


class PipelineRunner:
    def __init__(self, blueprint: StoryBlueprint, bible: StoryBible | None = None, *,
                 reasoning_runtime: ReasoningRuntime | None = None):
        self.blueprint = blueprint
        self.bible = bible
        self._reasoning_runtime = reasoning_runtime

    def plan_chapter(
        self,
        chapter_index: int,
        *,
        project: Project | Path | str | None = None,
    ) -> PlanResult:
        return self.plan_chapters((chapter_index,), project=project)[chapter_index]

    def plan_chapters(
        self,
        chapter_indices: Iterable[int],
        *,
        project: Project | Path | str | None = None,
    ) -> dict[int, PlanResult]:
        """Plan several Chapters from one consistent accepted-history read."""
        indices = tuple(dict.fromkeys(chapter_indices))
        if any(type(index) is not int or index < 1 for index in indices):
            raise ValueError("chapter indices must be positive integers")
        if not indices:
            return {}

        project_record: Project | None = None
        accepted_prior_chapters: list[AcceptedPriorChapter] = []
        if project is not None:
            project_record = Project.load(Path(project)) if isinstance(project, (str, Path)) else project
            if not isinstance(project_record, Project):
                raise TypeError("project must be a Project or a project directory path")
            if project_record.blueprint.model_dump(mode="json") != self.blueprint.model_dump(mode="json"):
                raise ValueError("project Blueprint does not match the planning Blueprint")
            accepted_prior_chapters = _accepted_prior_chapters(
                Path(project_record.path), max(indices),
            )

        results: dict[int, PlanResult] = {}
        for chapter_index in indices:
            prior = [
                chapter
                for chapter in accepted_prior_chapters
                if chapter.chapter_index < chapter_index
            ]
            call = PlanningCall.for_chapter(
                self.blueprint,
                chapter_index,
                accepted_prior_chapters=prior,
            )
            system, user = render_cartographer_prompt(call)
            results[chapter_index] = PlanResult(
                call=call,
                system_prompt=system,
                user_message=user,
            )
        return results

    def draft_chapter(
        self,
        chapter_index: int,
        *,
        llm: LLMClient,
        project: Any,
        max_iterations: int = 3,
        on_iteration: Callable[[int, ValidationReport], None] | None = None,
        initial_outline: dict[str, Any] | None = None,
        start_iteration: int = 1,
        prior_draft: str | None = None,
        prior_findings: list[Any] | None = None,
    ) -> DraftResult:
        if max_iterations < 1:
            raise ValueError("max_iterations must be at least 1.")
        if start_iteration < 1:
            raise ValueError("start_iteration must be at least 1.")
        if self.bible is None:
            raise ValueError("PipelineRunner needs a StoryBible to draft chapters.")
        bible = self.bible
        counted_llm = _CountingClient(llm)

        if initial_outline is None:
            plan = self.plan_chapter(chapter_index, project=project)
            cart_resp = counted_llm.complete(LLMRequest(
                system=plan.system_prompt,
                user=plan.user_message,
                temperature=CARTOGRAPHER_TEMPERATURE,
                max_tokens=CARTOGRAPHER_MAX_TOKENS,
            ))
            outline = _parse_outline_yaml(cart_resp.text)
            project.write_outline(chapter_index, outline)
        else:
            outline = initial_outline

        if outline.get("conflict_report"):
            return DraftResult(
                chapter_index=chapter_index,
                accepted=False,
                iterations=0,
                final_path=None,
                last_validation=None,
                conflict_report=outline["conflict_report"],
                total_input_tokens=counted_llm.input_tokens,
                total_output_tokens=counted_llm.output_tokens,
            )

        last_report: ValidationReport | None = None

        for i in range(start_iteration, start_iteration + max_iterations):
            prose = bard_draft(
                outline=outline,
                bible=bible,
                blueprint=self.blueprint,
                chapter_index=chapter_index,
                llm=counted_llm,
                prior_draft=prior_draft,
                findings=prior_findings,
            )
            project.write_draft(chapter_index, i, prose)

            # Execute critics through ReasoningRuntime instead of direct run_critics
            report = _run_critics_via_runtime(
                draft=prose,
                outline=outline,
                blueprint=self.blueprint,
                bible=bible,
                chapter_index=chapter_index,
                iteration=i,
                llm=counted_llm,
                reasoning_runtime=self._reasoning_runtime,
                report_dir=(getattr(project, "path", None) / ".auteur" / "reasoning")
                if getattr(project, "path", None) is not None else None,
            )
            project.write_validation(chapter_index, i, report)
            last_report = report

            if on_iteration is not None:
                on_iteration(i, report)

            if report.passed:
                final_path = project.write_final(chapter_index, prose)
                state_changes = extract_character_state_changes(outline)
                bible.record_event(
                    chapter_index=chapter_index,
                    summary=outline.get("chapter_summary", ""),
                    deltas={
                        "draft_iterations": i,
                        "character_state_changes": state_changes,
                    },
                )
                for change in state_changes:
                    bible.upsert_character(
                        change["character"],
                        **{change["field"]: change["after"]},
                    )
                tension_score = outline.get("estimated_chapter_tension")
                if isinstance(tension_score, int):
                    bible.record_tension(chapter_index, tension_score)
                bible.save()
                return DraftResult(
                    chapter_index=chapter_index,
                    accepted=True,
                    iterations=i,
                    final_path=final_path,
                    last_validation=report,
                    conflict_report=None,
                    total_input_tokens=counted_llm.input_tokens,
                    total_output_tokens=counted_llm.output_tokens,
                )

            prior_draft = prose
            prior_findings = report.findings

        # Exhausted — write critic proposals for error findings
        if last_report is not None:
            proposals_dir = project.structure_proposals_dir()
            proposal_paths = write_critic_proposals(
                proposals_dir, last_report, chapter_index,
            )
        else:
            proposal_paths = []

        return DraftResult(
            critic_proposal_paths=proposal_paths,
            chapter_index=chapter_index,
            accepted=False,
            iterations=max_iterations,
            final_path=None,
            last_validation=last_report,
            conflict_report=None,
            total_input_tokens=counted_llm.input_tokens,
            total_output_tokens=counted_llm.output_tokens,
        )
