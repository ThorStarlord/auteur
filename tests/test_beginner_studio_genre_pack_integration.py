"""Named L2 risk: selected genre knowledge travels through actual Studio owners."""
import copy
import json

import pytest

from auteur.beginner import studio_architecture as arch
from auteur.beginner.persistence import BeginnerConcurrencyError
from auteur.beginner.studio_architecture_discovery import prepare_architecture_discovery
from auteur.beginner.studio_architecture_inquiry import prepare_architecture_inquiry
from auteur.beginner.studio_realization import prepare_realization

from test_beginner_studio_architecture import candidate, response, working_store


def packet(request):
    return json.loads(request["user"])["narrative_design_context"]["genre_pack_context"]


def test_same_selected_knowledge_reaches_all_creative_owners(tmp_path):
    store = working_store(tmp_path, "A world of unexpected encounters.\nGenre packs: fantasy, mystery")
    before = arch.project_architecture(store)
    live = before["genre_pack_guidance"]["live"]
    prepared = arch.prepare_architecture(store)
    request = prepared["request"]
    assert packet(request) == live
    assert prepared["genre_pack_guidance"]["pending"]["request_sha256"] == request["request_sha256"]
    assert prepared["genre_pack_guidance"]["live_matches_pending"]
    body = candidate()
    body["open_questions"] = []
    applied = arch.complete_architecture(store, response(prepared, body))
    assert applied["status"] == "ready"
    assert applied["genre_pack_guidance"]["applied"]["context"] == live
    assert applied["genre_pack_guidance"]["live_matches_applied"]
    assert arch.project_architecture_resume(store)["genre_pack_guidance"] == applied["genre_pack_guidance"]
    inquiry = prepare_architecture_inquiry(store, {
        "version": 1, "canvas_id": store.canvas_id, "operation": "explain", "target": "current",
        "expected_candidate_request_sha256": request["request_sha256"],
        "anchors": [{"kind": "node", "id": "engine"}],
        "author_text": "How could discovery matter beyond the mystery?",
    })
    assert packet(inquiry["request"]) == live
    discovery = prepare_architecture_discovery(store, goal="Consider worthwhile possibilities.")
    assert packet(discovery["pending"]["request"]) == live
    realization = prepare_realization(store, ["engine"])
    assert json.loads(realization["request"]["user"])["source"]["genre_pack_context"] == live
    assert arch.project_architecture(store)["candidate"] == applied["candidate"]
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()


def test_knowledge_change_is_guidance_drift_not_author_source_change(tmp_path, monkeypatch):
    store = working_store(tmp_path, "Wonder and mystery.\nGenre packs: fantasy")
    prepared = arch.prepare_architecture(store)
    original = packet(prepared["request"])
    applied = arch.complete_architecture(store, response(prepared, candidate()))
    revision = arch.prepare_architecture(store, "Explore more varied encounters.")
    changed = copy.deepcopy(original)
    changed["packs"][0]["content_hash"] = "f" * 64
    monkeypatch.setattr(arch, "build_genre_pack_context", lambda vision: changed)
    with pytest.raises(BeginnerConcurrencyError, match="guidance"):
        arch.complete_architecture(store, response(revision, candidate()))
    assert arch.project_architecture(store)["candidate"] == applied["candidate"]
    assert arch._current_candidate_freshness(store, arch._candidate(store)) == "guidance_changed"
    realization = prepare_realization(store, ["engine"])
    assert json.loads(realization["request"]["user"])["source"]["genre_pack_context"] == original
    assert arch.project_architecture(store)["genre_pack_guidance"]["live_matches_applied"] is False


def test_no_selection_preserves_request_shape_and_invalid_selection_writes_no_request(tmp_path):
    store = working_store(tmp_path / "plain", "A fantasy with mystery and horror.")
    prepared = arch.prepare_architecture(store)
    assert "genre_pack_context" not in json.loads(prepared["request"]["user"])["narrative_design_context"]
    assert "genre_pack_guidance" not in prepared
    assert prepared["request"]["system"] == arch._SYSTEM
    bad = working_store(tmp_path / "bad", "A mystery.\nGenre packs: unknown")
    assert arch.project_architecture(bad)["genre_pack_guidance"]["live"]["status"] == "invalid"
    with pytest.raises(ValueError, match="Unknown creative genre pack"):
        arch.prepare_architecture(bad)
    assert not (bad.directory / "architecture" / "latest_request.json").exists()
