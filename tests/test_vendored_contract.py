"""Focused tests for scripts/verify_vendored_contract.py (manifest schema 2)."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import verify_vendored_contract as vvc  # noqa: E402

PIN = "a" * 40
HEAD = "b" * 40


def _normalise(data: bytes) -> bytes:
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.replace(b"\r\n", b"\n")


def _sha(data: bytes) -> str:
    return hashlib.sha256(_normalise(data)).hexdigest()


def _entry(path: str, data: bytes, relation: str = "identical_to_pin"):
    return (path, data, relation)


def _write(tmp_path: Path, path: str, data: bytes) -> Path:
    target = tmp_path / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def _contract(
    tmp_path: Path,
    files,
    *,
    skills=None,
    scripts=None,
    docs=None,
    excluded=None,
    legacy=None,
    outside=None,
    verifier: str = "scripts/verify_vendored_contract.py",
    create_verifier: bool = True,
    comparison=None,
):
    content = {}
    for path, data, relation in files:
        _write(tmp_path, path, data)
        content[path] = {"relation": relation, "sha256": _sha(data)}
    if create_verifier:
        _write(tmp_path, verifier, b"# stub verifier\n")
    return {
        "schema_version": 3,
        "contract_name": "demo-contract",
        "status": "intentional_curated_subset",
        "verifier": verifier,
        "source": {
            "revision": PIN,
            "comparison": comparison
            if comparison is not None
            else {
                "upstream_head": HEAD,
                "commits_behind": 7,
                "compared_at": "2026-12-06",
                "method": "normalised content comparison",
                "normalization": "strip UTF-8 BOM; CRLF -> LF",
                "upstream_version_at_pin": "0.1.0",
                "upstream_version_at_comparison": "1.0.0",
            },
        },
        "included": {
            "skills": skills if skills is not None else ["demo-skill"],
            "scripts": scripts or [],
            "framework_docs": docs or [],
        },
        "content": content,
        "excluded": excluded or [],
        "retained_legacy_deviations": legacy or {"skills": [], "scripts": []},
        "auteur_owned_paths": outside or [],
    }


def _base_files():
    return [
        _entry("skills/demo-skill/SKILL.md", b"# demo\n"),
        _entry("skills/demo-skill/references/evidence-rules.md", b"rules\n"),
        _entry("scripts/demo-script.py", b"print('x')\n"),
        _entry("docs/demo.md", b"# doc\n"),
    ]


def _base(tmp_path: Path, **kwargs):
    return _contract(
        tmp_path,
        _base_files(),
        scripts=["demo-script.py"],
        docs=["docs/demo.md"],
        **kwargs,
    )


def _load(tmp_path: Path, manifest) -> dict:
    path = tmp_path / "VENDORED.yaml"
    path.write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
    return vvc.load_manifest(path)


def _modernization():
    return {
        "capability": "demo",
        "adopted_from": PIN,
        "upstream_blobs": {"skills/demo-skill/SKILL.md": HEAD},
        "paths": ["skills/demo-skill/SKILL.md"],
        "intentional_deviations": [
            {
                "path": "skills/demo-skill/SKILL.md",
                "change": "omitted a demo section",
                "reason": "the demo section names unvendored scripts",
            }
        ],
    }


class TestManifest:
    def test_real_manifest_records_pin_and_comparison(self):
        manifest = vvc.load_manifest()
        assert manifest["schema_version"] == 3
        assert manifest["verifier"] == "scripts/verify_vendored_contract.py"
        assert (
            manifest["source"]["revision"]
            == "1458f9210c79336175878b8527ed7ecba1e0b6a3"
        )
        comparison = manifest["source"]["comparison"]
        assert (
            comparison["upstream_head"]
            == "6a0a5c688d8fca34c8fcbc94d85e3308e09d3bea"
        )
        assert comparison["commits_behind"] == 3681
        assert comparison["compared_at"] == "2026-12-06"
        assert comparison["upstream_version_at_pin"] == "0.2.2"
        assert comparison["upstream_version_at_comparison"] == "1.0.0rc5.dev0"
        assert comparison["normalization"]

    def test_missing_manifest_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            vvc.load_manifest(tmp_path / "nope.yaml")

    def test_schema_1_manifest_is_rejected(self, tmp_path):
        path = tmp_path / "VENDORED.yaml"
        path.write_text("schema_version: 1\n", encoding="utf-8")
        with pytest.raises(ValueError, match="schema_version 3"):
            vvc.load_manifest(path)

    def test_schema_2_manifest_is_rejected(self, tmp_path):
        path = tmp_path / "VENDORED.yaml"
        path.write_text("schema_version: 2\n", encoding="utf-8")
        with pytest.raises(ValueError, match="schema_version 3"):
            vvc.load_manifest(path)

    def test_missing_comparison_metadata_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        del manifest["source"]["comparison"]
        with pytest.raises(ValueError, match=r"source\.comparison"):
            _load(tmp_path, manifest)

    def test_unknown_relation_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        manifest["content"]["skills/demo-skill/SKILL.md"]["relation"] = "probably_fine"
        with pytest.raises(ValueError, match="unknown relation"):
            _load(tmp_path, manifest)

    def test_bad_digest_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        manifest["content"]["skills/demo-skill/SKILL.md"]["sha256"] = "not-a-digest"
        with pytest.raises(ValueError, match="sha256"):
            _load(tmp_path, manifest)

    def test_duplicate_yaml_key_is_rejected(self, tmp_path):
        path = tmp_path / "VENDORED.yaml"
        path.write_text(
            "schema_version: 3\ncontent:\n"
            "  skills/demo-skill/SKILL.md: {relation: identical_to_pin, sha256: "
            + "0" * 64
            + "}\n"
            "  skills/demo-skill/SKILL.md: {relation: identical_to_pin, sha256: "
            + "1" * 64
            + "}\n",
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="duplicate manifest key"):
            vvc.load_manifest(path)

    def test_real_manifest_records_handoff_modernization(self):
        manifest = vvc.load_manifest()
        modernization = manifest["modernization"]
        assert modernization["capability"] == "handoff"
        assert (
            modernization["adopted_from"]
            == "1458f9210c79336175878b8527ed7ecba1e0b6a3"
        )
        assert set(modernization["paths"]) == {
            "skills/handoff/SKILL.md",
            "skills/handoff/agents/openai.yaml",
            "skills/handoff/references/prompt-handoff-template.md",
        }
        assert [row["path"] for row in modernization["intentional_deviations"]] == [
            "skills/handoff/SKILL.md"
        ]

    def test_valid_modernization_block_is_accepted(self, tmp_path):
        manifest = _base(tmp_path)
        manifest["modernization"] = _modernization()
        assert (
            _load(tmp_path, manifest)["modernization"]["capability"] == "demo"
        )

    def test_modernization_with_empty_capability_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        modernization = _modernization()
        modernization["capability"] = ""
        manifest["modernization"] = modernization
        with pytest.raises(ValueError, match=r"modernization\.capability"):
            _load(tmp_path, manifest)

    def test_modernization_with_bad_adopted_from_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        modernization = _modernization()
        modernization["adopted_from"] = "not-a-revision"
        manifest["modernization"] = modernization
        with pytest.raises(ValueError, match=r"modernization\.adopted_from"):
            _load(tmp_path, manifest)

    def test_modernization_blob_path_must_be_content(self, tmp_path):
        manifest = _base(tmp_path)
        modernization = _modernization()
        modernization["upstream_blobs"]["skills/ghost/SKILL.md"] = "d" * 40
        modernization["paths"].append("skills/ghost/SKILL.md")
        manifest["modernization"] = modernization
        with pytest.raises(ValueError, match="not declared in content"):
            _load(tmp_path, manifest)

    def test_modernization_paths_must_match_blobs(self, tmp_path):
        manifest = _base(tmp_path)
        modernization = _modernization()
        modernization["paths"].append("scripts/demo-script.py")
        manifest["modernization"] = modernization
        with pytest.raises(ValueError, match="must match"):
            _load(tmp_path, manifest)

    def test_modernization_deviation_path_must_be_content(self, tmp_path):
        manifest = _base(tmp_path)
        modernization = _modernization()
        modernization["intentional_deviations"][0]["path"] = "skills/ghost/SKILL.md"
        manifest["modernization"] = modernization
        with pytest.raises(ValueError, match="deviation path is not declared"):
            _load(tmp_path, manifest)

    def test_content_path_traversal_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        manifest["content"]["skills/../demo-skill/SKILL.md"] = manifest["content"].pop(
            "skills/demo-skill/SKILL.md"
        )
        with pytest.raises(ValueError, match="repo-relative"):
            _load(tmp_path, manifest)

    def test_content_backslash_path_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        manifest["content"]["skills\\demo-skill\\SKILL.md"] = manifest["content"].pop(
            "skills/demo-skill/SKILL.md"
        )
        with pytest.raises(ValueError, match="forward slashes"):
            _load(tmp_path, manifest)

    def test_duplicate_included_skill_is_rejected(self, tmp_path):
        manifest = _contract(
            tmp_path,
            _base_files(),
            skills=["demo-skill", "demo-skill"],
            scripts=["demo-script.py"],
            docs=["docs/demo.md"],
        )
        with pytest.raises(ValueError, match="duplicate included skill"):
            _load(tmp_path, manifest)

    def test_content_entry_with_extra_key_is_rejected(self, tmp_path):
        manifest = _base(tmp_path)
        manifest["content"]["skills/demo-skill/SKILL.md"]["approved"] = True
        with pytest.raises(ValueError, match="only relation and sha256"):
            _load(tmp_path, manifest)

    def test_duplicate_excluded_path_is_rejected(self, tmp_path):
        manifest = _base(tmp_path, excluded=["skills/upstream-only", "skills/upstream-only"])
        with pytest.raises(ValueError, match="duplicate excluded path"):
            _load(tmp_path, manifest)

    def test_auteur_owned_path_missing_is_drift(self, tmp_path):
        manifest = _base(
            tmp_path,
            outside=[
                {"path": "scripts/missing-owned.py", "disposition": "AUTEUR_OWNED"}
            ],
        )
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("Auteur-owned path missing" in p for p in problems)


class TestDrift:
    def test_clean_contract(self, tmp_path):
        manifest = _base(tmp_path)
        assert vvc.check_drift(manifest, root=tmp_path) == []

    def test_missing_declared_file_is_drift(self, tmp_path):
        manifest = _base(tmp_path)
        (tmp_path / "scripts" / "demo-script.py").unlink()
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("demo-script.py" in p for p in problems)

    def test_changed_declared_content_is_drift(self, tmp_path):
        manifest = _base(tmp_path)
        _write(tmp_path, "skills/demo-skill/SKILL.md", b"# demo changed\n")
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any(
            "skills/demo-skill/SKILL.md" in p and "content changed" in p
            for p in problems
        )
        assert any("must update" in p for p in problems)

    def test_undeclared_skill_file_is_drift(self, tmp_path):
        manifest = _base(tmp_path)
        _write(tmp_path, "skills/demo-skill/references/extra.md", b"extra\n")
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("undeclared file" in p and "extra.md" in p for p in problems)

    def test_missing_supporting_file_is_drift(self, tmp_path):
        manifest = _base(tmp_path)
        (tmp_path / "skills" / "demo-skill" / "references" / "evidence-rules.md").unlink()
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("evidence-rules.md" in p for p in problems)

    def test_excluded_present_is_drift(self, tmp_path):
        manifest = _base(tmp_path, excluded=["skills/upstream-only"])
        _write(tmp_path, "skills/upstream-only/SKILL.md", b"x\n")
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("upstream-only" in p for p in problems)

    def test_absent_included_component_needs_legacy_disposition(self, tmp_path):
        files = [_entry("skills/legacy/SKILL.md", b"x\n", "absent_from_pin")]
        manifest = _contract(tmp_path, files, skills=["legacy"])
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("retained_legacy_deviations" in p for p in problems)

    def test_retained_path_must_be_governed_or_outside(self, tmp_path):
        manifest = _base(
            tmp_path,
            legacy={
                "skills": [],
                "scripts": [{"path": "scripts/ghost.py", "disposition": "RETAIN"}],
            },
        )
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("not governed" in p for p in problems)

    def test_auteur_owned_path_cannot_stay_in_content(self, tmp_path):
        manifest = _base(
            tmp_path,
            outside=[
                {"path": "scripts/demo-script.py", "disposition": "AUTEUR_OWNED"}
            ],
        )
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("also declared in content" in p for p in problems)

    def test_verifier_reference_must_exist(self, tmp_path):
        manifest = _base(
            tmp_path,
            verifier="scripts/missing_verifier.py",
            create_verifier=False,
        )
        problems = vvc.check_drift(manifest, root=tmp_path)
        assert any("verifier" in p and "missing" in p for p in problems)

    def test_crlf_and_bom_match_recorded_lf_digest(self, tmp_path):
        manifest = _base(tmp_path)
        _write(
            tmp_path,
            "skills/demo-skill/SKILL.md",
            b"\xef\xbb\xbf# demo\r\n",
        )
        assert vvc.check_drift(manifest, root=tmp_path) == []
        assert vvc.content_sha256(b"a\n") == vvc.content_sha256(
            b"\xef\xbb\xbfa\r\n"
        )

    def test_real_tree_is_clean(self):
        manifest = vvc.load_manifest()
        assert vvc.check_drift(manifest) == []
