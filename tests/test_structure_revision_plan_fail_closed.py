from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from auteur.blueprint import StoryBlueprint
from auteur.structure.proposal_models import ProposalOption, StructureProposal
from auteur.structure.revision_service import RevisionService


def _project(tmp_path: Path) -> Path:
    (tmp_path / ".auteur").mkdir()
    (tmp_path / "blueprint.yaml").write_text("accepted blueprint sentinel\n", encoding="utf-8")
    return tmp_path


def _valid_project(tmp_path: Path) -> Path:
    project = _project(tmp_path)
    fixture = Path(__file__).parent / "fixtures" / "author_decisions" / "case-goal-significance" / "blueprint.yaml"
    blueprint = StoryBlueprint.from_yaml(fixture)
    (project / "blueprint.yaml").write_text(
        yaml.safe_dump(blueprint.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    return project


def _write(project: Path, proposal: StructureProposal, name: str = "proposal.yaml") -> Path:
    path = project / name
    path.write_text(
        yaml.safe_dump(proposal.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    return path


def _proposal(data: dict, *, selected: bool) -> StructureProposal:
    proposal = StructureProposal(
        proposal_id="proposal_fail_closed",
        type="repair",
        summary="A bounded structural change.",
        options=[
            ProposalOption(
                id="option_a",
                summary="Apply the bounded change.",
                tradeoffs="Controlled fixture.",
                data=data,
            )
        ],
    )
    if selected:
        proposal.accept("option_a")
    return proposal


def _assert_no_revision_artifacts(project: Path) -> None:
    base = project / ".auteur" / "structure"
    for name in ("revision-plans", "revision-events"):
        path = base / name
        assert not path.exists() or not list(path.glob("*.yaml"))


def test_revision_plan_rejects_unselected_proposal_before_persistence(tmp_path: Path):
    project = _project(tmp_path)
    before = (project / "blueprint.yaml").read_bytes()
    path = _write(project, _proposal({"structure": {"estimated_chapters": 48}}, selected=False))
    service = RevisionService(project)

    with pytest.raises(ValueError, match="selected"):
        service.plan(proposal_path=path)

    _assert_no_revision_artifacts(project)
    assert (project / "blueprint.yaml").read_bytes() == before


def test_revision_plan_rejects_selected_proposal_with_zero_operations(tmp_path: Path):
    project = _project(tmp_path)
    path = _write(project, _proposal({}, selected=True))
    service = RevisionService(project)

    with pytest.raises(ValueError, match="operations"):
        service.plan(proposal_path=path)

    _assert_no_revision_artifacts(project)


def test_revision_plan_still_accepts_selected_proposal_with_concrete_operation(tmp_path: Path):
    project = _project(tmp_path)
    path = _write(
        project,
        _proposal(
            {
                "structure": {
                    "estimated_chapters": 48,
                    "act_structure": "three_act",
                    "subplot_budget": 3,
                }
            },
            selected=True,
        ),
    )
    plan = RevisionService(project).plan(proposal_path=path)

    assert plan.operations
    assert plan.operations[0].target_id == "blueprint"
    assert plan.operations[0].requested_change == {
        "field": "structure.estimated_chapters",
        "value": 48,
    }
    assert (project / ".auteur" / "structure" / "revision-plans" / f"{plan.plan_id}.yaml").is_file()


def test_selected_proposal_can_replace_a_blueprint_list_field(tmp_path: Path):
    project = _valid_project(tmp_path)
    blueprint = StoryBlueprint.from_yaml(project / "blueprint.yaml")
    character = blueprint.characters[0].model_dump(mode="json")
    character["name"] = "Reviewed protagonist"
    path = _write(
        project,
        _proposal({"characters": [character]}, selected=True),
    )
    service = RevisionService(project)

    plan = service.plan(proposal_path=path)

    assert plan.operations
    assert all(operation.target_id == "blueprint" for operation in plan.operations)
    assert all(operation.target_type == "blueprint" for operation in plan.operations)
    assert plan.operations[0].requested_change == {"data": {"characters": [character]}}
    assert service.validate(plan.plan_id)[0] == "ready"

    application = service.apply(plan.plan_id, confirmed=True)

    assert application.state == "applied"
    assert application.target_results
    assert all(result.success for result in application.target_results)
    updated = StoryBlueprint.from_yaml(project / "blueprint.yaml")
    assert [item.name for item in updated.characters] == ["Reviewed protagonist"]


def test_revision_apply_cli_supports_cp1252_terminal_output(tmp_path: Path):
    project = _valid_project(tmp_path)
    blueprint = StoryBlueprint.from_yaml(project / "blueprint.yaml")
    character = blueprint.characters[0].model_dump(mode="json")
    character["name"] = "Reviewed protagonist"
    proposal_path = _write(
        project,
        _proposal({"characters": [character]}, selected=True),
    )
    plan = RevisionService(project).plan(proposal_path=proposal_path)

    repository = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repository / "src")
    env["PYTHONIOENCODING"] = "cp1252"
    validation = subprocess.run(
        [
            sys.executable,
            "-m",
            "auteur.cli",
            "structure",
            "revision",
            "validate",
            plan.plan_id,
            "--project",
            str(project),
        ],
        cwd=repository,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert validation.returncode == 0, validation.stdout + validation.stderr
    assert "ok blueprint" in validation.stdout.lower()

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "auteur.cli",
            "structure",
            "revision",
            "apply",
            plan.plan_id,
            "--project",
            str(project),
            "--confirm",
        ],
        cwd=repository,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ok blueprint" in result.stdout.lower()
    assert RevisionService(project).status(plan.plan_id)["state"] == "applied"
    updated = StoryBlueprint.from_yaml(project / "blueprint.yaml")
    assert [item.name for item in updated.characters] == ["Reviewed protagonist"]


def test_failed_empty_result_application_is_not_marked_applied(tmp_path: Path):
    project = _valid_project(tmp_path)
    original = StoryBlueprint.from_yaml(project / "blueprint.yaml")
    path = _write(
        project,
        _proposal(
            {"structure": {"estimated_chapters": original.structure.estimated_chapters + 1}},
            selected=True,
        ),
    )
    proposal_data = yaml.safe_load(path.read_text(encoding="utf-8"))
    proposal_data["scope"] = {"target_artifact_ids": ["not-blueprint"]}
    path.write_text(yaml.safe_dump(proposal_data, sort_keys=False), encoding="utf-8")
    service = RevisionService(project)

    plan = service.plan(proposal_path=path)
    assert service.validate(plan.plan_id)[0] == "ready"

    application = service.apply(plan.plan_id, confirmed=True)

    assert application.state == "failed"
    assert application.target_results == []
    assert service.status(plan.plan_id)["state"] == "failed"
    assert service.status(plan.plan_id)["latest_event"] == "failed"
    updated = StoryBlueprint.from_yaml(project / "blueprint.yaml")
    assert updated.structure.estimated_chapters == original.structure.estimated_chapters
