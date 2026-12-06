"""Focused checks that the inherited skill catalog tells the truth about this subset."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "skills" / "workflow-orchestrator" / "references" / "skill-registry.yaml"
MANIFEST = ROOT / "skills" / "VENDORED.yaml"
WORKFLOWS = ROOT / "skills" / "workflow-orchestrator" / "references" / "workflow-registry.yaml"
ARTIFACTS = ROOT / "skills" / "workflow-orchestrator" / "references" / "artifact-contracts.yaml"
UNREGISTERED_EXCEPTION = "workflow-orchestrator"


def _registry_skills() -> dict[str, dict]:
    data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    return {
        skill["id"]: skill
        for ecosystem in data["ecosystems"].values()
        for skill in ecosystem.get("skills", [])
    }


def test_registry_declares_resolution_policy() -> None:
    data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    policy = data["resolution_policy"]
    assert "requires host installation" in policy
    assert "not verified by this repository" in policy


def test_every_vendored_marker_is_a_real_declared_skill() -> None:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    included = set(manifest["included"]["skills"])
    content = manifest["content"]
    marked = {
        skill_id
        for skill_id, skill in _registry_skills().items()
        if skill.get("resolution") == "vendored"
    }
    assert marked
    for skill_id in marked:
        assert (ROOT / "skills" / skill_id).is_dir(), skill_id
        assert skill_id in included, skill_id
        assert f"skills/{skill_id}/SKILL.md" in content, skill_id
        assert (
            _registry_skills()[skill_id]["availability"]["requires_installed_skill"]
            is True
        ), skill_id


def test_each_installed_skill_is_marked_except_documented_exception() -> None:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    registry = _registry_skills()
    for skill_id in manifest["included"]["skills"]:
        if skill_id == UNREGISTERED_EXCEPTION:
            assert skill_id not in registry
            continue
        assert registry[skill_id].get("resolution") == "vendored", skill_id


def test_handoff_is_the_canonical_producer_and_prompt_handoff_is_alias() -> None:
    registry = _registry_skills()
    assert registry["handoff"]["artifact"] == "prompt_handoff"
    assert "alias_of" not in registry["handoff"]
    assert registry["prompt-handoff"]["alias_of"] == "handoff"

    contracts = yaml.safe_load(ARTIFACTS.read_text(encoding="utf-8"))
    prompt_handoff = next(
        item for item in contracts["artifacts"] if item["id"] == "prompt_handoff"
    )
    assert prompt_handoff["produced_by"] == ["handoff"]


def test_no_workflow_still_references_prompt_handoff() -> None:
    data = yaml.safe_load(WORKFLOWS.read_text(encoding="utf-8"))
    steps = [
        step["skill"]
        for workflow in data["workflows"]
        for step in workflow.get("steps", [])
        if step.get("skill")
    ]
    assert steps.count("handoff") == 13
    assert "prompt-handoff" not in steps
