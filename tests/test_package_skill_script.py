from __future__ import annotations

import importlib.util
import sys
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load_package_module():
    module_path = ROOT / "scripts" / "package_skill.py"
    assert module_path.exists(), "scripts/package_skill.py must exist"

    spec = importlib.util.spec_from_file_location("package_skill_script", module_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(module_path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def test_package_story_identity_architect_skill_zip(tmp_path: Path) -> None:
    module = _load_package_module()
    skill_path = ROOT / "skills" / "story-identity-architect"
    output_path = tmp_path / "story-identity-architect.skill.zip"

    result = module.package_skill(skill_path, output_path)

    assert result == output_path
    assert output_path.exists()
    with zipfile.ZipFile(output_path) as archive:
        names = archive.namelist()

    assert names == [
        "SKILL.md",
        "agents/openai.yaml",
    ]


def test_package_skill_rejects_missing_metadata(tmp_path: Path) -> None:
    module = _load_package_module()
    skill_path = tmp_path / "incomplete-skill"
    skill_path.mkdir()
    (skill_path / "SKILL.md").write_text(
        """---
name: incomplete-skill
description: "valid but not package-ready"
---

# Incomplete Skill
""",
        encoding="utf-8",
    )

    output_path = tmp_path / "incomplete-skill.skill.zip"

    try:
        module.package_skill(skill_path, output_path)
    except module.PackageSkillError as exc:
        assert "agents/openai.yaml" in str(exc)
    else:
        raise AssertionError("Expected package_skill to reject missing openai metadata")


def _copy_skill(tmp_path: Path) -> Path:
    import shutil
    return Path(shutil.copytree(ROOT / "skills" / "story-identity-architect", tmp_path / "skill"))


def test_repeat_build_is_identical_and_default_output_is_excluded(tmp_path: Path) -> None:
    module = _load_package_module()
    skill = _copy_skill(tmp_path)
    target = module.package_skill(skill)
    previous = target.read_bytes()
    module.package_skill(skill)
    assert target.read_bytes() == previous
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["SKILL.md", "agents/openai.yaml"]
        assert archive.read("agents/openai.yaml") == (skill / "agents/openai.yaml").read_bytes()


def test_custom_output_inside_source_is_refused_without_overwrite(tmp_path: Path) -> None:
    module = _load_package_module()
    skill = _copy_skill(tmp_path)
    output = skill / "custom.zip"
    output.write_bytes(b"keep")
    with pytest.raises(module.PackageSkillError, match="inside skill source"):
        module.package_skill(skill, output)
    assert output.read_bytes() == b"keep"


def test_symlink_source_is_refused_without_replacing_previous_archive(tmp_path: Path) -> None:
    module = _load_package_module()
    skill = _copy_skill(tmp_path)
    output = module.package_skill(skill, tmp_path / "package.zip")
    previous = output.read_bytes()
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"not selected source")
    try:
        (skill / "external.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("host does not permit symlinks")
    with pytest.raises(module.PackageSkillError, match="Symlink"):
        module.package_skill(skill, output)
    assert output.read_bytes() == previous
