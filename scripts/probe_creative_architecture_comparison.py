"""Stage and collect matched-brief Studio requests, never simulate a model run.

Use separate disposable projects for plain, composition-only and pack-guided
construction. The host agent must read each real request and supply a response.
No automatic revision application, canonical acceptance, provider calls or scores.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from auteur.beginner.studio_architecture import (
    complete_architecture, prepare_architecture, project_architecture, review_context_changed,
)
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import _atomic_json_write, load_host_agent_request, validate_host_agent_response

CHECKOUT = Path(__file__).resolve().parents[1]
CORPUS = CHECKOUT / "docs/qualification-evidence/genre-grounded-creative-intelligence-20261201/INTEGRATED-CASES.json"
CANVAS = "architecture-comparison"
ARMS = ("plain", "composition", "genre-composition")
FOCUS = "Architecture focus: engine composition"
MANIFEST = "comparison-manifest.json"
CANONICAL = ("story_identity.yaml", "blueprint.yaml", "relations.yaml",
             "story_structure.yaml", "story_realization.yaml")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checkout_sha() -> str:
    def git(*args):
        return subprocess.check_output(["git", "-C", str(CHECKOUT), *args], text=True).strip()
    head = git("rev-parse", "HEAD")
    if git("status", "--porcelain"):
        raise ValueError("matched-brief qualification requires a clean checkout")
    return head


def _brief(case: dict) -> tuple[str, dict[str, str]]:
    lines = case["vision"].splitlines()
    selection = [line for line in lines if line.strip().casefold().startswith("genre packs:")]
    if len(selection) != 1:
        raise ValueError("fixture must contain one explicit pack selection")
    plain = "\n".join(line for line in lines if line not in selection).strip()
    if not plain or any(line.strip().casefold().startswith("architecture focus:") for line in lines):
        raise ValueError("fixture contains a confounding focus declaration")
    return plain, {
        "plain": plain, "composition": plain + "\n" + FOCUS,
        "genre-composition": plain + "\n" + FOCUS + "\n" + selection[0],
    }


def _case(case_id):
    data = CORPUS.read_bytes()
    cases = [case for case in json.loads(data)["cases"] if case["id"] == case_id]
    if len(cases) != 1:
        raise ValueError("select exactly one known qualification brief")
    return cases[0], _sha(data)


def _root(root: Path) -> Path:
    root = root.resolve()
    if root == CHECKOUT or CHECKOUT in root.parents or root in CHECKOUT.parents:
        raise ValueError("qualification project must be outside the source checkout")
    return root


def _store(root, arm):
    if arm not in ARMS:
        raise ValueError("unknown comparison arm")
    return CanvasStore(root / arm, CANVAS)


def _request_file(store, sha):
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("invalid staged request identity")
    return store.directory / "architecture" / "requests" / sha / "request.json"


def _request_receipt(store, sha, arm, vision):
    path = _request_file(store, sha)
    request = load_host_agent_request(path)
    packet = json.loads(request.user)
    model = (request.output_contract or {}).get("model")
    expected = "ArchitectureCandidate" if arm == "plain" else "ComposedArchitectureCandidate"
    if request.request_sha256 != sha or request.role != "studio_architecture":
        raise ValueError("request does not match the staged Architecture identity")
    if request.settings.get("canvas_id") != CANVAS or model != expected:
        raise ValueError("unexpected canvas or Architecture contract")
    if packet["working_context"]["vision"] != vision:
        raise ValueError("request did not preserve the matched brief")
    packs = packet["narrative_design_context"].get("genre_pack_context")
    if bool(packs) != (arm == "genre-composition"):
        raise ValueError("request has unexpected Genre Pack context")
    if packs and packs.get("status") != "ready":
        raise ValueError("pack context was not resolved")
    if review_context_changed(store, request):
        raise ValueError("staged request source or guidance changed; do not compare this project")
    return {"request_sha256": sha, "request_file": str(path), "model_contract": model,
            "pack_context_present": bool(packs)}


def _verify_project(store, vision):
    canvas = store.load()
    if len(canvas.items) != 1 or canvas.items[0].id != "story-vision" or canvas.items[0].content != vision:
        raise ValueError("matched Story Vision changed; do not compare this project")
    if any((store.project_root / name).exists() for name in CANONICAL):
        raise ValueError("unexpected accepted story artifact in disposable project")
    if any((store.project_root / "chapters").glob("*/final.md")):
        raise ValueError("unexpected accepted chapter in disposable project")


def stage(root: Path, case_id: str):
    root = _root(root)
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise ValueError("staging requires a NEW or EMPTY disposable directory")
    case, corpus_sha = _case(case_id)
    head = _checkout_sha()
    brief, visions = _brief(case)
    root.mkdir(parents=True, exist_ok=True)
    arms = {}
    for arm, vision in visions.items():
        store = _store(root, arm)
        store.create()
        store.apply("create-item", expected_revision=0, command_id="matched-vision",
                    payload={"item": {"id": "story-vision", "kind": "note",
                                      "title": "Story Vision", "content": vision},
                             "position": {"x": 20, "y": 50}})
        _verify_project(store, vision)
        request = prepare_architecture(store)["request"]
        arms[arm] = {"vision_sha256": _sha(vision.encode("utf-8")),
                     "initial": _request_receipt(store, request["request_sha256"], arm, vision)}
    manifest = {"format": 1, "checkout_sha": head, "case_id": case_id,
                "corpus_sha256": corpus_sha, "common_brief_sha256": _sha(brief.encode("utf-8")),
                "arms": arms, "authority": "staged_working_requests_not_model_execution"}
    _atomic_json_write(root / MANIFEST, manifest)
    return manifest


def _resume(root):
    root = _root(root)
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    case, corpus_sha = _case(manifest["case_id"])
    brief, visions = _brief(case)
    if (manifest["format"] != 1 or manifest["checkout_sha"] != _checkout_sha()
            or manifest["corpus_sha256"] != corpus_sha
            or manifest["common_brief_sha256"] != _sha(brief.encode("utf-8"))
            or set(manifest["arms"]) != set(ARMS)):
        raise ValueError("comparison source or checkout changed")
    for arm in ARMS:
        _verify_project(_store(root, arm), visions[arm])
        if manifest["arms"][arm]["vision_sha256"] != _sha(visions[arm].encode("utf-8")):
            raise ValueError("recorded vision identity mismatch")
    return root, manifest, case, visions


def _collect_response(store, receipt, arm, vision):
    sha = receipt["request_sha256"]
    # Never read a path supplied by a response or untrusted manifest.
    verified = _request_receipt(store, sha, arm, vision)
    path = _request_file(store, sha)
    if verified != receipt:
        raise ValueError("request receipt no longer matches")
    request = load_host_agent_request(path)
    response_file = path.with_name("response.json")
    if not response_file.is_file():
        return {"standing": "awaiting_response", "request_sha256": sha}
    response = validate_host_agent_response(request, json.loads(response_file.read_text(encoding="utf-8")))
    return {"standing": "recorded_response_not_independently_qualified",
            "request_sha256": sha, "response_file_sha256": _sha(response_file.read_bytes()),
            "response_text": response.text, "runtime": response.runtime, "model": response.model,
            "elapsed_seconds": response.elapsed_seconds}


def _require_pending(projection, sha):
    if (projection["status"] != "awaiting_host_agent"
            or (projection.get("request") or {}).get("request_sha256") != sha):
        raise ValueError("the exact staged request is not pending")


def collect(root: Path):
    root, manifest, case, visions = _resume(root)
    observations = {}
    for arm in ARMS:
        store = _store(root, arm)
        entry = manifest["arms"][arm]
        projection = project_architecture(store)
        initial = _collect_response(store, entry["initial"], arm, visions[arm])
        if initial["standing"] == "awaiting_response":
            _require_pending(projection, initial["request_sha256"])
            if projection["candidate_request_sha256"] is not None or "revision" in entry:
                raise ValueError("initial working candidate was replaced or revision staged prematurely")
        else:
            if projection["candidate_request_sha256"] != initial["request_sha256"]:
                raise ValueError("initial working candidate was replaced; retain the revision pending for comparison")
            if "revision" not in entry and projection["status"] != "ready":
                raise ValueError("initial working candidate is not ready; unexpected request or stale source")
            initial["candidate"] = projection["candidate"]
        row = {"initial": initial, "architecture_status": projection["status"]}
        if "revision" in entry:
            revision = _collect_response(store, entry["revision"], arm, visions[arm])
            if revision["standing"] == "awaiting_response":
                _require_pending(projection, revision["request_sha256"])
            else:
                review = projection.get("review")
                if (projection["status"] != "review_ready" or not review
                        or review["request_sha256"] != revision["request_sha256"]
                        or review.get("prior_request_sha256") != initial["request_sha256"]):
                    raise ValueError("recorded revision is not the exact pending review of the staged initial candidate")
                revision["candidate"] = review["candidate"]
                revision["changes"] = review["changes"]
            row["revision"] = revision
        observations[arm] = row
    return {"case_id": case["id"], "checkout_sha": manifest["checkout_sha"],
            "common_brief_sha256": manifest["common_brief_sha256"], "arms": observations,
            "authority": "working_response_records_not_artistic_quality_or_reader_evidence"}


def submit(root: Path, arm: str, stage_name: str, response_file: Path):
    """Accept only an explicit exact response envelope on the named pending arm."""
    root, manifest, _, visions = _resume(root)
    if arm not in ARMS or stage_name not in ("initial", "revision"):
        raise ValueError("unknown arm or response stage")
    receipt = manifest["arms"][arm].get(stage_name)
    if receipt is None:
        raise ValueError("stage the named request before submitting")
    store = _store(root, arm)
    sha = receipt["request_sha256"]
    if _request_receipt(store, sha, arm, visions[arm]) != receipt:
        raise ValueError("request receipt no longer matches")
    projection = project_architecture(store)
    _require_pending(projection, sha)
    expected_baseline = manifest["arms"][arm]["initial"]["request_sha256"] if stage_name == "revision" else None
    if projection["candidate_request_sha256"] != expected_baseline:
        raise ValueError("initial working candidate was replaced; do not submit against a different baseline")
    request = load_host_agent_request(_request_file(store, sha))
    raw = json.loads(response_file.read_text(encoding="utf-8"))
    response = validate_host_agent_response(request, raw)
    completed = complete_architecture(store, response.model_dump())
    return {"request_sha256": sha, "status": completed["status"],
            "candidate_request_sha256": completed["candidate_request_sha256"],
            "authority": "working_response_record_not_artistic_quality_evidence"}


def stage_revision(root: Path, arm: str):
    root, manifest, case, visions = _resume(root)
    if arm not in ARMS:
        raise ValueError("unknown comparison arm")
    entry = manifest["arms"][arm]
    if "revision" in entry:
        raise ValueError("revision already staged; do not replace the matched request")
    store = _store(root, arm)
    initial = _collect_response(store, entry["initial"], arm, visions[arm])
    projection = project_architecture(store)
    if (initial["standing"] == "awaiting_response" or projection["status"] != "ready"
            or projection["candidate_request_sha256"] != entry["initial"]["request_sha256"]):
        raise ValueError("complete the exact staged initial Architecture first")
    request = prepare_architecture(store, case["revision_instruction"])["request"]
    entry["revision"] = _request_receipt(store, request["request_sha256"], arm, visions[arm])
    _atomic_json_write(root / MANIFEST, manifest)
    return entry["revision"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    first = commands.add_parser("stage")
    first.add_argument("--case", required=True)
    commands.add_parser("collect")
    submit_response = commands.add_parser("submit")
    submit_response.add_argument("--arm", choices=ARMS, required=True)
    submit_response.add_argument("--stage", choices=("initial", "revision"), required=True)
    submit_response.add_argument("--response", type=Path, required=True)
    revise = commands.add_parser("stage-revision")
    revise.add_argument("--arm", choices=ARMS, required=True)
    args = parser.parse_args(argv)
    if args.action == "stage":
        result = stage(args.root, args.case)
    elif args.action == "collect":
        result = collect(args.root)
    elif args.action == "submit":
        result = submit(args.root, args.arm, args.stage, args.response)
    else:
        result = stage_revision(args.root, args.arm)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
