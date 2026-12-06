"""WorkflowEngine — composes stage detection, blockers, recommendations, and safe execution."""

from __future__ import annotations

import shutil
import re
import shlex
import subprocess
from pathlib import Path
from typing import Any

from auteur.status import gather_status
from auteur.workflow.models import (
    BlockerCategory,
    BlockerSeverity,
    EXECUTABLE_AUTHORITIES,
    WorkflowAction,
    WorkflowBlocker,
    WorkflowState,
)
from auteur.workflow.rules import (
    collect_blockers,
    current_stage,
    detect_stages,
    recommend_actions,
)

# Characters that have special meaning in shells and must not appear
# in command arguments when dispatching via subprocess with a list.
_SHELL_METACHARACTERS = frozenset(";&|`$(){}[]!#~")
_WINDOWS_PATH_TOKEN = re.compile(
    r'''(?<!\S)(?P<quoted>"(?:[A-Za-z]:\\|\\\\)[^"]*"|'(?:[A-Za-z]:\\|\\\\)[^']*')|(?P<bare>(?:[A-Za-z]:\\|\\\\)[^\s]+)'''
)


def _normalize_windows_paths(command: str) -> str:
    """Protect Windows path separators before POSIX-style CLI tokenization."""
    def normalize(match: re.Match[str]) -> str:
        token = match.group("quoted") or match.group("bare")
        if token[0] in {"'", '"'}:
            quote = token[0]
            return quote + token[1:-1].replace("\\", "/") + quote
        return token.replace("\\", "/")

    return _WINDOWS_PATH_TOKEN.sub(normalize, command)


def _find_auteur_command() -> str | None:
    """Locate the ``auteur`` CLI executable on PATH as an absolute path.

    Prefer the installed Windows console script over the repository's
    ``Auteur.cmd`` helper, which changes directories before dispatch. Workflow
    actions run from the project directory, so anchor any relative fallback
    before changing the child process cwd.
    """
    executable = shutil.which("auteur.exe") or shutil.which("auteur")
    return str(Path(executable).resolve()) if executable is not None else None


def _validate_arg_safety(args: list[str]) -> str | None:
    """Validate argument list for shell metacharacters and empty tokens.

    Returns an error message or None if safe.
    """
    for i, arg in enumerate(args):
        if not arg:
            return f"Argument {i} is empty"
        if any(c in _SHELL_METACHARACTERS for c in arg):
            return f"Argument {i} contains shell metacharacters: {arg!r}"
        # Path traversal on Windows (backslash) is a path separator, not dangerous
        # Normalize to forward slash before length check to avoid false positives
        norm = arg.replace("\\", "/")
        # Check for consecutive dots that could indicate directory traversal
        # Only flag leading .. segments, not embedded ones
        for segment in norm.split("/"):
            if segment == "..":
                pass  # allow relative paths like ../blueprint.yaml
    return None
def _has_placeholders(args: list[str]) -> list[str]:
    """Return args that look like placeholders needing author substitution."""
    import re as _re
    return [
        a for a in args
        if _re.fullmatch(r"[A-Z_]+", a) or _re.fullmatch(r"<[^>]+>", a)
    ]


# Decision subcommands that are safe for automatic dispatch
# All other decision subcommands require author authority.
_SAFE_DECISION_SUBCOMMANDS: frozenset[str] = frozenset([
    "impact-preview",
    "compare",
    "next",
    "conflicts",
    "list",
    "evidence",
    "inspect",
    "status",
    "history",
    "lineage",
    "diff",
    "refresh",
    "revalidate",
])


# Workflow subcommand families that must never be dispatched recursively.
_FORBIDDEN_SUBCOMMAND_PREFIXES = frozenset(["workflow", "decision"])

class WorkflowEngine:
    """Deterministic workflow analysis engine.

    Composes with ``auteur.status.gather_status()`` for project state, then
    layers typed workflow semantics on top. Optionally integrates with the
    Decision Workspace for decision-aware actions.
    """

    def __init__(self, project_root: str | Path, decision_service: Any | None = None,
                 lifecycle_service: Any | None = None,
                 commitment_service: Any | None = None) -> None:
        self.root = Path(project_root)
        self._decision_service = decision_service
        self._lifecycle_service = lifecycle_service
        self._commitment_service = commitment_service

    def analyze(self) -> WorkflowState:
        """Analyze project state and return a complete WorkflowState."""
        project_status = gather_status(self.root)
        stages = detect_stages(self.root, status=project_status)
        errors: list[str] = []

        # Probe lifecycle data if a lifecycle service is configured
        lifecycle_data: dict[str, Any] = {}
        if self._lifecycle_service is not None:
            try:
                lc = self._lifecycle_service.summary()
                lifecycle_data = lc.to_dict() if hasattr(lc, "to_dict") else {}
            except Exception as exc:
                errors.append(f"lifecycle probe failed: {exc}")
                lifecycle_data = {"probe_status": "unavailable"}

        # Probe commitment data if a commitment service is configured
        commitment_data: dict[str, Any] = {}
        if self._commitment_service is not None:
            try:
                cm = self._commitment_service.status()
                commitment_data = cm if isinstance(cm, dict) else {"has_commitments": False}
                # Add execution plan progress
                latest_id = commitment_data.get("latest_commitment_id", "")
                if latest_id:
                    c = self._commitment_service.inspect(latest_id)
                    if c is not None:
                        commitment_data["state"] = getattr(c, "state", "")
                        commitment_data["assignments"] = len(getattr(c, "assignments", {}))
                        # Try to load execution plan progress
                        try:
                            plan = self._commitment_service.plan(latest_id)
                            steps = getattr(plan, "steps", [])
                            commitment_data["total_steps"] = len(steps)
                            commitment_data["completed_steps"] = sum(
                                1 for s in steps if getattr(s, "state", "").value == "completed"
                            )
                            commitment_data["failed_steps"] = sum(
                                1 for s in steps if getattr(s, "state", "").value == "failed"
                            )
                        except Exception as exc:
                            errors.append(f"commitment plan probe failed: {exc}")
                            commitment_data["plan_probe_status"] = "unavailable"
            except Exception as exc:
                errors.append(f"commitment probe failed: {exc}")
                commitment_data = {"probe_status": "unavailable"}

        cs = current_stage(stages)
        blockers = collect_blockers(stages)

        # Query decisions if a decision service is configured
        decisions: list[Any] | None = None
        if self._decision_service is not None:
            try:
                decisions = self._decision_service.list_decisions()
            except Exception as exc:
                errors.append(f"decision probe failed: {exc}")
                decisions = None

        for error in errors:
            blockers.append(WorkflowBlocker(
                category=BlockerCategory.UNSUPPORTED_STATE,
                severity=BlockerSeverity.BLOCKING,
                message=error,
                details={"source": "workflow_probe"},
            ))

        actions = recommend_actions(stages, status=project_status,
                                    decisions=decisions, lifecycle=lifecycle_data,
                                    commitment=commitment_data, project_root=self.root)
        if cs is not None and cs.value == "identity" and not decisions:
            from auteur.story_discovery_workflow import apply_story_discovery_workflow_routing

            actions = apply_story_discovery_workflow_routing(self.root, actions)
        summary = self._build_summary(stages, cs, blockers, lifecycle=lifecycle_data,
                                      commitment=commitment_data)

        return WorkflowState(
            project_path=str(self.root),
            current_stage=cs,
            stages=stages,
            blockers=blockers,
            actions=actions,
            status_summary=summary,
            lifecycle=lifecycle_data,
            commitment=commitment_data,
            errors=errors,
        )


    def _build_summary(
        self,
        stages: list,
        cs: Any,
        blockers: list[WorkflowBlocker],
        lifecycle: dict[str, Any] | None = None,
        commitment: dict[str, Any] | None = None,
    ) -> str:
        lc = lifecycle or {}
        cm = commitment or {}
        total = lc.get("total_decisions", 0)
        open_count = lc.get("by_stage", {}).get("open", 0)
        simulated = lc.get("simulated", 0)
        committed_lc = lc.get("committed", 0)
        diverged = lc.get("diverged", 0)

        if not stages:
            return "No stages detected."
        if cs is None:
            if self._decision_service is not None:
                try:
                    status = self._decision_service.status()
                    decision_count = status.get("total_decisions", 0)
                    ready_count = status.get("ready_for_acceptance", 0)
                    if decision_count > 0:
                        parts = [f"Workflow complete, {decision_count} open decision(s)"]
                        if ready_count > 0:
                            parts.append(f"{ready_count} ready for acceptance")
                        return " — ".join(parts)
                except Exception:
                    pass
            base = "All workflow stages are complete."
            if total > 0:
                base += f" ({total} decision{'s' if total != 1 else ''})"
            return base
        blocking = [b for b in blockers if b.severity.value == "blocking"]
        summary = f"Blocked at {cs.value}: {blocking[0].message}" if blocking else f"Current stage: {cs.value}"

        # Append lifecycle info when decisions exist
        if total > 0:
            parts = [f"Decisions: {total} total"]
            if open_count > 0:
                parts.append(f"{open_count} open")
            if simulated > 0:
                parts.append(f"{simulated} simulated")
            if committed_lc > 0:
                parts.append(f"{committed_lc} committed")
            if diverged > 0:
                parts.append(f"{diverged} diverged")
            summary += " | " + ", ".join(parts)

        # Append commitment info
        cm_total = cm.get("total_commitments", 0)
        cm_state = cm.get("state", "")
        if cm_total > 0:
            cm_parts = [f"Commitments: {cm_total}"]
            if cm_state:
                cm_parts.append(f"state={cm_state}")
            cs_completed = cm.get("completed_steps", 0)
            cs_total = cm.get("total_steps", 0)
            if cs_total > 0:
                cm_parts.append(f"execution {cs_completed}/{cs_total} steps")
            summary += " | " + ", ".join(cm_parts)

        return summary

    def can_execute(self, action: WorkflowAction) -> bool:
        """Check if an action is eligible for safe execution."""
        from auteur.workflow.models import SAFE_DECISION_ACTIONS

        if action.authority in EXECUTABLE_AUTHORITIES:
            return True

        action_label = action.label.lower()
        for safe_id in SAFE_DECISION_ACTIONS:
            if safe_id.replace("-", " ") in action_label:
                return True

        return False

    def filter_safe_actions(self, actions: list[WorkflowAction]) -> list[WorkflowAction]:
        """Return only safe-executable actions."""
        return [a for a in actions if self.can_execute(a)]

    def execute(self, action: WorkflowAction) -> dict:
        """Execute a workflow action by dispatching the underlying CLI command.

        Safety guarantees:
        - Only actions with eligible authority levels are dispatched.
        - Decision authority-bearing actions are refused.
        - Commands with placeholder arguments (UPPERCASE, <angle>) are refused.
        - ``workflow`` subcommands are blocked to prevent recursion.
        - Arguments with shell metacharacters (;&|`$(){}[]!#~) are rejected.
        - The ``auteur`` CLI is resolved from PATH; no shell string interpolation.
        - Project state is re-evaluated before dispatch to prevent stale actions.
        - A failed child command does not advance or mutate workflow state.
        - stdout and stderr from the child are captured and surfaced.
        """
        if not self.can_execute(action):
            return {
                "action": action.label,
                "executed": False,
                "exit_code": 4,
                "error": (
                    f"Cannot execute '{action.label}': authority level "
                    f"'{action.authority.value}' requires author decision."
                ),
            }

        # Re-evaluate project state before dispatching
        state = self.analyze()
        if state.current_stage is None and (
            action not in state.actions or not action.command
        ):
            return {
                "action": action.label,
                "executed": False,
                "exit_code": 0,
                "error": "All workflow stages already complete.",
            }

        # Parse command into structured argument list (no shell=True)
        try:
            parts = shlex.split(_normalize_windows_paths(action.command))
        except ValueError as exc:
            return {
                "action": action.label,
                "executed": False,
                "exit_code": 2,
                "error": f"Cannot parse command: {exc}",
            }
        if len(parts) < 2 or parts[0] != "auteur":
            return {
                "action": action.label,
                "executed": False,
                "exit_code": 2,
                "error": f"Cannot parse command: {action.command!r}",
            }

        subcommand = parts[1].lower()
        args = parts[1:]  # everything after "auteur"

        # Recursion prevention: block workflow subcommands and
        # non-safe decision subcommands
        if subcommand in _FORBIDDEN_SUBCOMMAND_PREFIXES:
            if subcommand == "decision":
                subcmd = args[1] if len(args) > 1 else ""
                if subcmd in _SAFE_DECISION_SUBCOMMANDS:
                    pass
                else:
                    return {
                        "action": action.label,
                        "executed": False,
                        "exit_code": 2,
                        "error": (
                            f"Cannot execute '{action.label}': "
                            f"'{subcmd}' decision subcommand requires author authority."
                        ),
                    }
            else:
                return {
                    "action": action.label,
                    "executed": False,
                    "exit_code": 2,
                    "error": f"Cannot execute '{action.label}': workflow subcommands "
                             f"are not eligible for automatic dispatch.",
                }

        # Reject placeholder arguments
        placeholders = _has_placeholders(args)
        if placeholders:
            return {
                "action": action.label,
                "executed": False,
                "exit_code": 2,
                "error": (
                    f"Cannot execute '{action.label}': command contains "
                    f"placeholders {placeholders}. Run manually: {action.command}"
                ),
            }

        # Validate no shell metacharacters in arguments
        arg_error = _validate_arg_safety(args)
        if arg_error:
            return {
                "action": action.label,
                "executed": False,
                "exit_code": 2,
                "error": f"Cannot execute '{action.label}': {arg_error}",
            }

        # Resolve the auteur CLI executable
        auteur_exe = _find_auteur_command()
        if auteur_exe is None:
            return {
                "action": action.label,
                "executed": False,
                "exit_code": -1,
                "error": "auteur CLI not found on PATH.",
            }

        cmd = [auteur_exe] + args

        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(self.root), timeout=120)
            return {
                "action": action.label,
                "executed": proc.returncode == 0,
                "exit_code": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "authority": action.authority.value,
            }
        except subprocess.TimeoutExpired:
            return {"action": action.label, "executed": False, "exit_code": -1, "error": "Command timed out."}
        except FileNotFoundError:
            return {"action": action.label, "executed": False, "exit_code": -1, "error": "auteur CLI not found."}
        except OSError as exc:
            return {"action": action.label, "executed": False, "exit_code": -1, "error": f"Failed: {exc}"}
        except Exception as exc:
            return {"action": action.label, "executed": False, "exit_code": -1, "error": f"Execution failed: {exc}"}
