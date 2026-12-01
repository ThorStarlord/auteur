"""Exercise the actual owners with authored fixtures; not model efficacy evidence."""
import importlib.util
import json
from pathlib import Path

import pytest

from auteur.beginner.studio_architecture import project_architecture
from auteur.host_agent import build_host_agent_response, load_host_agent_request

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/probe_creative_architecture_comparison.py"
spec = importlib.util.spec_from_file_location("creative_comparison", SCRIPT)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_three_arms_separate_guidance_and_never_apply_revision(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "_checkout_sha", lambda: "a" * 40)
    root = tmp_path / "comparison"
    staged = probe.stage(root, "last-message")
    assert set(staged["arms"]) == set(probe.ARMS)
    assert staged["arms"]["plain"]["initial"]["model_contract"] == "ArchitectureCandidate"
    assert staged["arms"]["composition"]["initial"]["model_contract"] == "ComposedArchitectureCandidate"
    assert not staged["arms"]["composition"]["initial"]["pack_context_present"]
    assert staged["arms"]["genre-composition"]["initial"]["pack_context_present"]
    assert all(row["initial"]["standing"] == "awaiting_response" for row in probe.collect(root)["arms"].values())
    with pytest.raises(ValueError, match="exact staged initial"):
        probe.stage_revision(root, "plain")
    case, _ = probe._case("last-message")
    arm = "genre-composition"
    store = probe._store(root, arm)
    initial = staged["arms"][arm]["initial"]
    request = load_host_agent_request(Path(initial["request_file"]))
    response_file = tmp_path / "response.json"
    response_file.write_text(json.dumps(build_host_agent_response(
        request, json.dumps(case["candidate"]), runtime="authored-test", model="UNAVAILABLE",
    ).model_dump()), encoding="utf-8")
    with pytest.raises(ValueError, match="different request|different candidate|fingerprint"):
        probe.submit(root, "plain", "initial", response_file)
    assert probe.submit(root, arm, "initial", response_file)["status"] == "ready"
    with pytest.raises(ValueError, match="not pending"):
        probe.submit(root, arm, "initial", response_file)
    revision = probe.stage_revision(root, arm)
    with pytest.raises(ValueError, match="already staged"):
        probe.stage_revision(root, arm)
    request = load_host_agent_request(Path(revision["request_file"]))
    response_file.write_text(json.dumps(build_host_agent_response(
        request, json.dumps(case["revised"]), runtime="authored-test", model="UNAVAILABLE",
    ).model_dump()), encoding="utf-8")
    assert probe.submit(root, arm, "revision", response_file)["status"] == "review_ready"
    result = probe.collect(root)["arms"][arm]
    assert result["architecture_status"] == "review_ready"
    assert result["initial"]["request_sha256"] == initial["request_sha256"]
    assert result["revision"]["request_sha256"] == revision["request_sha256"]
    assert result["initial"]["runtime"] == "authored-test"
    assert project_architecture(store)["candidate_request_sha256"] == initial["request_sha256"]


def test_stage_refuses_existing_material_and_changed_receipt(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "_checkout_sha", lambda: "a" * 40)
    root = tmp_path / "comparison"
    root.mkdir()
    sentinel = root / "keep.txt"
    sentinel.write_text("do not modify", encoding="utf-8")
    with pytest.raises(ValueError, match="NEW or EMPTY"):
        probe.stage(root, "last-message")
    assert sentinel.read_text(encoding="utf-8") == "do not modify"
    root = tmp_path / "separate"
    probe.stage(root, "last-message")
    monkeypatch.setattr(probe, "_checkout_sha", lambda: "b" * 40)
    with pytest.raises(ValueError, match="checkout changed"):
        probe.collect(root)
