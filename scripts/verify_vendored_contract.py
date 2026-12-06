"""Verify Auteur's curated vendored Sensemaking subset against skills/VENDORED.yaml.

Drift detection for the vendoring contract (owner decision 2026-08-14:
curated vendored subset is intentional; schema 3 adds a machine-read
`modernization` block for selectively adopted capabilities). Enforces:

- every declared file still exists and its normalized content still matches
  the recorded digest (a content change must be an explicit manifest change);
- each included skill directory contains exactly the declared files (an
  undeclared supporting file is drift);
- every EXCLUDED component stays absent (current-era Sensemaking machinery
  appearing without a contract change is drift);
- every retained legacy path is governed by the contract or explicitly
  declared outside it;
- every included component that is absent from the pinned upstream baseline
  has an explicit retained-legacy disposition.

Digests are computed over normalized content (UTF-8 BOM stripped, CRLF
normalized to LF) so Windows and Linux checkouts agree.

Exit codes:
  0  contract holds (inventory present and matching, excluded absent)
  1  drift detected (list printed)
  2  manifest missing or malformed
"""

from __future__ import annotations

import datetime
import hashlib
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "skills" / "VENDORED.yaml"

RELATIONS = frozenset(
    {"identical_to_pin", "differs_from_pin", "absent_from_pin"}
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REVISION = re.compile(r"^[0-9a-f]{40}$")
_SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_SCRIPT_NAME = re.compile(r"^[A-Za-z0-9_.-]+\.py$")
_BOM = b"\xef\xbb\xbf"


def _normalized_bytes(data: bytes) -> bytes:
    if data.startswith(_BOM):
        data = data[len(_BOM):]
    return data.replace(b"\r\n", b"\n")


def content_sha256(data: bytes) -> str:
    """Digest one file's content after BOM stripping and CRLF normalization."""
    return hashlib.sha256(_normalized_bytes(data)).hexdigest()


def file_sha256(path: Path) -> str:
    return content_sha256(path.read_bytes())


def _validate_path_value(path: object) -> str:
    """Manifest path values must be repo-relative, slash-separated, and safe."""
    if not isinstance(path, str) or not path:
        raise ValueError(f"manifest path must be a non-empty string: {path!r}")
    if "\\" in path:
        raise ValueError(
            f"manifest path must use forward slashes: {path!r}"
        )
    if ":" in path or path.startswith("/") or ".." in path.split("/"):
        raise ValueError(f"manifest path must be repo-relative: {path!r}")
    return path


def _reject_duplicate_keys(text: str) -> None:
    """Reject duplicate mapping keys anywhere in the manifest.

    ``yaml.safe_load`` silently keeps the last duplicate key, which would let
    two content entries collapse into one without any drift signal.
    """
    node = yaml.compose(text)
    stack = [node] if node is not None else []
    while stack:
        current = stack.pop()
        if isinstance(current, yaml.MappingNode):
            seen: set[str] = set()
            for key_node, value_node in current.value:
                if isinstance(key_node, yaml.ScalarNode):
                    key = key_node.value
                    if key in seen:
                        raise ValueError(f"duplicate manifest key: {key!r}")
                    seen.add(key)
                stack.append(value_node)
        elif isinstance(current, yaml.SequenceNode):
            stack.extend(current.value)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _validate_source(data: dict) -> None:
    source = data.get("source")
    _require(isinstance(source, dict), "source block missing")
    revision = source.get("revision")
    _require(
        isinstance(revision, str) and bool(_REVISION.fullmatch(revision)),
        "source.revision must be a 40-character lowercase hex revision",
    )

    comparison = source.get("comparison")
    _require(isinstance(comparison, dict), "source.comparison block missing")
    head = comparison.get("upstream_head")
    _require(
        isinstance(head, str) and bool(_REVISION.fullmatch(head)),
        "source.comparison.upstream_head must be a 40-character lowercase hex revision",
    )
    behind = comparison.get("commits_behind")
    _require(
        isinstance(behind, int) and not isinstance(behind, bool) and behind >= 0,
        "source.comparison.commits_behind must be a non-negative integer",
    )
    compared_at = comparison.get("compared_at")
    _require(
        isinstance(compared_at, str),
        "source.comparison.compared_at must be an ISO date string",
    )
    try:
        datetime.date.fromisoformat(compared_at)
    except ValueError as exc:
        raise ValueError(
            "source.comparison.compared_at must be an ISO date string"
        ) from exc
    for key in ("method", "normalization"):
        value = comparison.get(key)
        _require(
            isinstance(value, str) and bool(value.strip()),
            f"source.comparison.{key} must be a non-empty string",
        )
    for key in ("upstream_version_at_pin", "upstream_version_at_comparison"):
        value = comparison.get(key)
        _require(
            isinstance(value, str) and bool(value.strip()),
            f"source.comparison.{key} must be a non-empty string",
        )


def _validate_included(data: dict) -> None:
    included = data.get("included")
    _require(isinstance(included, dict), "included block missing")

    skills = included.get("skills")
    _require(
        isinstance(skills, list) and bool(skills),
        "included.skills must be a non-empty list",
    )
    seen: set[str] = set()
    for name in skills:
        _require(
            isinstance(name, str) and bool(_SKILL_NAME.fullmatch(name)),
            f"included skill name is invalid: {name!r}",
        )
        _require(name not in seen, f"duplicate included skill: {name}")
        seen.add(name)

    scripts = included.get("scripts", [])
    _require(isinstance(scripts, list), "included.scripts must be a list")
    seen_scripts: set[str] = set()
    for name in scripts:
        _require(
            isinstance(name, str) and bool(_SCRIPT_NAME.fullmatch(name)),
            f"included script name is invalid: {name!r}",
        )
        _require(name not in seen_scripts, f"duplicate included script: {name}")
        seen_scripts.add(name)

    docs = included.get("framework_docs", [])
    _require(
        isinstance(docs, list), "included.framework_docs must be a list"
    )
    seen_docs: set[str] = set()
    for doc in docs:
        path = _validate_path_value(doc)
        _require(path not in seen_docs, f"duplicate framework doc: {path}")
        seen_docs.add(path)


def _validate_content(data: dict) -> None:
    content = data.get("content")
    _require(
        isinstance(content, dict) and bool(content),
        "content mapping must be a non-empty mapping of path to relation/digest",
    )
    for path, entry in content.items():
        _validate_path_value(path)
        _require(
            isinstance(entry, dict),
            f"content entry for {path} must be a mapping",
        )
        _require(
            set(entry) == {"relation", "sha256"},
            f"content entry for {path} must contain only relation and sha256",
        )
        relation = entry.get("relation")
        _require(
            relation in RELATIONS,
            f"unknown relation for {path}: {relation!r} "
            f"(expected one of {sorted(RELATIONS)})",
        )
        digest = entry.get("sha256")
        _require(
            isinstance(digest, str) and bool(_SHA256.fullmatch(digest)),
            f"content sha256 for {path} must be 64 lowercase hex characters",
        )


def _validate_dispositions(data: dict) -> None:
    legacy = data.get("retained_legacy_deviations", {})
    _require(
        isinstance(legacy, dict),
        "retained_legacy_deviations must be a mapping",
    )
    for section in ("skills", "scripts"):
        items = legacy.get(section, [])
        _require(
            isinstance(items, list),
            f"retained_legacy_deviations.{section} must be a list",
        )
        for item in items:
            _require(
                isinstance(item, dict),
                f"retained_legacy_deviations.{section} entry must be a mapping",
            )
            _validate_path_value(item.get("path"))
            disposition = item.get("disposition")
            _require(
                isinstance(disposition, str) and bool(disposition.strip()),
                f"retained legacy path {item.get('path')!r} needs a disposition",
            )
            note = item.get("note", "")
            _require(
                isinstance(note, str),
                f"retained legacy path {item.get('path')!r} note must be a string",
            )

    outside = data.get("auteur_owned_paths", [])
    _require(
        isinstance(outside, list), "auteur_owned_paths must be a list"
    )
    for item in outside:
        _require(
            isinstance(item, dict),
            "auteur_owned_paths entry must be a mapping",
        )
        _validate_path_value(item.get("path"))
        disposition = item.get("disposition")
        _require(
            isinstance(disposition, str) and bool(disposition.strip()),
            f"Auteur-owned path {item.get('path')!r} needs a disposition",
        )


def _validate_modernization(data: dict) -> None:
    modernization = data.get("modernization")
    if modernization is None:
        return
    _require(
        isinstance(modernization, dict),
        "modernization block must be a mapping",
    )
    capability = modernization.get("capability")
    _require(
        isinstance(capability, str) and bool(capability.strip()),
        "modernization.capability must be a non-empty string",
    )
    adopted_from = modernization.get("adopted_from")
    _require(
        isinstance(adopted_from, str) and bool(_REVISION.fullmatch(adopted_from)),
        "modernization.adopted_from must be a 40-character lowercase hex revision",
    )

    blobs = modernization.get("upstream_blobs")
    _require(
        isinstance(blobs, dict) and bool(blobs),
        "modernization.upstream_blobs must be a non-empty mapping",
    )
    content = data["content"]
    for path, blob in blobs.items():
        _validate_path_value(path)
        _require(
            isinstance(blob, str) and bool(_REVISION.fullmatch(blob)),
            f"modernization blob for {path} must be a 40-character lowercase hex revision",
        )
        _require(
            path in content,
            f"modernization path is not declared in content: {path}",
        )

    paths = modernization.get("paths")
    _require(
        isinstance(paths, list) and bool(paths),
        "modernization.paths must be a non-empty list",
    )
    seen: set[str] = set()
    for path in paths:
        value = _validate_path_value(path)
        _require(value not in seen, f"duplicate modernization path: {value}")
        seen.add(value)
        _require(
            value in content,
            f"modernization path is not declared in content: {value}",
        )
    _require(
        seen == set(blobs),
        "modernization.paths must match modernization.upstream_blobs keys",
    )

    deviations = modernization.get("intentional_deviations", [])
    _require(
        isinstance(deviations, list), "modernization.intentional_deviations must be a list"
    )
    seen_deviations: set[str] = set()
    for item in deviations:
        _require(
            isinstance(item, dict),
            "modernization.intentional_deviations entry must be a mapping",
        )
        path = _validate_path_value(item.get("path"))
        _require(
            path in content,
            f"modernization deviation path is not declared in content: {path}",
        )
        _require(
            path not in seen_deviations,
            f"duplicate modernization deviation path: {path}",
        )
        seen_deviations.add(path)
        for key in ("change", "reason"):
            value = item.get(key)
            _require(
                isinstance(value, str) and bool(value.strip()),
                f"modernization deviation for {path} needs a non-empty {key}",
            )


def _validate_manifest(data: dict) -> None:
    for key in ("contract_name", "status"):
        value = data.get(key)
        _require(
            isinstance(value, str) and bool(value.strip()),
            f"manifest {key} must be a non-empty string",
        )
    verifier = _validate_path_value(data.get("verifier"))
    _require(
        verifier.startswith("scripts/"),
        "manifest verifier must be a path under scripts/",
    )
    _validate_source(data)
    _validate_included(data)
    _validate_content(data)
    _validate_dispositions(data)
    _validate_modernization(data)

    content = data["content"]
    for skill in data["included"]["skills"]:
        _require(
            f"skills/{skill}/SKILL.md" in content,
            f"included skill {skill} has no SKILL.md content entry",
        )
    for path in _included_script_paths(data):
        _require(
            path in content, f"included script has no content entry: {path}"
        )
    for path in _included_doc_paths(data):
        _require(
            path in content,
            f"included framework doc has no content entry: {path}",
        )

    excluded = data.get("excluded", [])
    _require(isinstance(excluded, list), "excluded must be a list")
    seen: set[str] = set()
    for path in excluded:
        value = _validate_path_value(path)
        _require(value not in seen, f"duplicate excluded path: {value}")
        seen.add(value)


def load_manifest(path: Path = MANIFEST) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"vendoring manifest not found: {path}")
    text = path.read_text(encoding="utf-8")
    try:
        _reject_duplicate_keys(text)
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"malformed vendoring manifest: {path} ({exc})") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 3:
        raise ValueError(
            f"malformed vendoring manifest: {path} (schema_version 3 required)"
        )
    _validate_manifest(data)
    return data


def _included_script_paths(manifest: dict) -> set[str]:
    return {
        f"scripts/{name}" for name in manifest["included"].get("scripts", [])
    }


def _included_doc_paths(manifest: dict) -> set[str]:
    return set(manifest["included"].get("framework_docs", []))


def _is_governed(manifest: dict, path: str) -> bool:
    if path in manifest["content"]:
        return True
    return any(
        candidate.startswith(path.rstrip("/") + "/")
        for candidate in manifest["content"]
    )


def check_drift(manifest: dict, root: Path = ROOT) -> list[str]:
    """Return a list of drift descriptions; empty means the contract holds."""
    problems: list[str] = []
    content = manifest["content"]
    skills = manifest["included"]["skills"]
    script_paths = _included_script_paths(manifest)
    doc_paths = _included_doc_paths(manifest)

    verifier = manifest["verifier"]
    if not (root / verifier).is_file():
        problems.append(f"manifest verifier path missing: {verifier}")

    for path in sorted(content):
        target = root / path
        if not target.is_file():
            problems.append(f"declared file missing: {path}")
            continue
        actual = file_sha256(target)
        recorded = content[path]["sha256"]
        if actual != recorded:
            problems.append(
                f"declared file content changed: {path} "
                f"(recorded {recorded[:12]}..., actual {actual[:12]}...); "
                "an intentional change must update skills/VENDORED.yaml and "
                "record the file's relation to the pin"
            )

    for skill in skills:
        skill_dir = root / "skills" / skill
        prefix = f"skills/{skill}/"
        expected = {
            path[len(prefix):] for path in content if path.startswith(prefix)
        }
        actual = {
            target.relative_to(skill_dir).as_posix()
            for target in skill_dir.rglob("*")
            if target.is_file()
        }
        for extra in sorted(actual - expected):
            problems.append(
                f"undeclared file in included skill {skill}: "
                f"skills/{skill}/{extra} "
                "(declare it in content with a relation, or remove it)"
            )

    for path in content:
        if path.startswith("skills/"):
            skill = path.split("/")[1]
            if skill not in skills:
                problems.append(
                    f"content path is not under an included skill: {path}"
                )
        elif path.startswith("scripts/"):
            if path not in script_paths:
                problems.append(
                    f"content path is not a declared included script: {path}"
                )
        elif path not in doc_paths:
            problems.append(
                f"content path is not a declared framework doc: {path}"
            )

    for excluded in manifest.get("excluded", []):
        _validate_path_value(excluded)
        if (root / excluded).exists():
            problems.append(
                f"excluded component present: {excluded} "
                "(adding current-era machinery is an intentional contract "
                "change; record it in skills/VENDORED.yaml first)"
            )

    legacy_paths = [
        item["path"]
        for section in ("skills", "scripts")
        for item in manifest.get("retained_legacy_deviations", {}).get(
            section, []
        )
    ]
    outside_paths = {
        item["path"] for item in manifest.get("auteur_owned_paths", [])
    }
    for path in legacy_paths:
        if not _is_governed(manifest, path) and path not in outside_paths:
            problems.append(
                "retained legacy path is not governed by the contract and "
                f"not declared outside it: {path}"
            )
    for path in sorted(outside_paths):
        if not (root / path).exists():
            problems.append(f"Auteur-owned path missing: {path}")
        if path in content or any(
            candidate.startswith(path.rstrip("/") + "/")
            for candidate in content
        ):
            problems.append(
                f"Auteur-owned path is also declared in content: {path}"
            )
        if path in legacy_paths:
            problems.append(
                f"Auteur-owned path is also a retained legacy path: {path}"
            )

    for skill in skills:
        if content[f"skills/{skill}/SKILL.md"]["relation"] == "absent_from_pin":
            if f"skills/{skill}" not in legacy_paths:
                problems.append(
                    "included component absent from the pin has no "
                    f"retained_legacy_deviations entry: skills/{skill}"
                )
    for path in sorted(script_paths):
        if content[path]["relation"] == "absent_from_pin":
            if path not in legacy_paths:
                problems.append(
                    "included component absent from the pin has no "
                    f"retained_legacy_deviations entry: {path}"
                )

    return problems


def main(argv: list[str] | None = None) -> int:
    try:
        manifest = load_manifest()
    except (FileNotFoundError, ValueError) as exc:
        print(f"VENDORED CONTRACT: MANIFEST ERROR: {exc}")
        return 2

    problems = check_drift(manifest)
    if problems:
        print("VENDORED CONTRACT: DRIFT DETECTED")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    counts = {
        relation: sum(
            1 for entry in manifest["content"].values()
            if entry["relation"] == relation
        )
        for relation in sorted(RELATIONS)
    }
    summary = ", ".join(f"{counts[name]} {name}" for name in sorted(counts))
    print(
        f"VENDORED CONTRACT: OK ({len(manifest['content'])} declared files: "
        f"{summary}; excluded absent)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
