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


@pytest.mark.parametrize(("selection", "versions"), [
    ("fantasy, mystery", ("0.1.0", "0.1.0")),
    ("fantasy@0.2.0, mystery@0.1.0", ("0.2.0", "0.1.0")),
    ("fantasy@0.2.0, mystery@0.2.0", ("0.2.0", "0.2.0")),
])
def test_same_selected_knowledge_reaches_all_creative_owners(tmp_path, selection, versions):
    store = working_store(tmp_path, f"A world of unexpected encounters.\nGenre packs: {selection}")
    before = arch.project_architecture(store)
    live = before["genre_pack_guidance"]["live"]
    assert tuple(p["version"] for p in live["packs"]) == versions
    prepared = arch.prepare_architecture(store)
    request = prepared["request"]
    assert packet(request) == live
    assert "distinguish its narrative" in request["system"]
    assert "characteristic pleasure" in request["system"]
    assert "A possible unselected genre" in request["system"]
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
    assert "A stated" in realization["request"]["system"]
    assert "outcome is not itself an earned experience" in realization["request"]["system"]
    assert "Distinguish encountering a method" in realization["request"]["system"]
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
    assert "characteristic pleasure" not in prepared["request"]["system"]
    bad = working_store(tmp_path / "bad", "A mystery.\nGenre packs: unknown")
    assert arch.project_architecture(bad)["genre_pack_guidance"]["live"]["status"] == "invalid"
    with pytest.raises(ValueError, match="Unknown creative genre pack"):
        arch.prepare_architecture(bad)
    assert not (bad.directory / "architecture" / "latest_request.json").exists()



def contribution(**changes):
    row = {
        "pack_id": "fantasy", "section": "narrative_engines", "item_id": "encounter",
        "role": "adapt", "application": "Make visits locally worthwhile beyond clues.",
        "tradeoff": "Less clue density, more experiential autonomy.",
    }
    return dict(row, **changes)


def test_node_contributions_are_captured_and_revisable(tmp_path):
    store = working_store(tmp_path, "Independent wonder.\nGenre packs: fantasy")
    prepared = arch.prepare_architecture(store)
    assert prepared["request"]["output_contract"]["model"] == "ComposedArchitectureCandidate"
    body = candidate()
    body["nodes"][0]["genre_contributions"] = [contribution()]
    applied = arch.complete_architecture(store, response(prepared, body))
    assert applied["candidate"]["nodes"][0]["genre_contributions"] == [contribution()]
    assert "genre_contributions" not in applied["candidate"]["nodes"][1]
    sha = applied["candidate_request_sha256"]
    assert arch._version_candidate(store, sha) == applied["candidate"]
    revised = arch.prepare_architecture(store, "Let encounters remain worthwhile.")
    updated = copy.deepcopy(body)
    updated["nodes"][0]["genre_contributions"][0]["tradeoff"] = "Less mystery pacing pressure."
    review = arch.complete_architecture(store, response(revised, updated))
    assert review["review"]["changes"]["nodes"]["changed"] == ["engine"]
    assert review["candidate"] == applied["candidate"]
    result = arch.apply_architecture_review(store, revised["request"]["request_sha256"])
    assert result["candidate"]["nodes"][0]["genre_contributions"] == updated["nodes"][0]["genre_contributions"]


@pytest.mark.parametrize("rows", [
    [contribution(pack_id="mystery")],
    [contribution(section="scene_functions")],
    [contribution(item_id="invented")],
    [contribution(), contribution()],
    [contribution(tradeoff="  ")],
])
def test_unresolved_or_duplicate_contributions_are_refused(tmp_path, rows):
    store = working_store(tmp_path, "Wonder.\nGenre packs: fantasy")
    prepared = arch.prepare_architecture(store)
    body = candidate()
    body["nodes"][0]["genre_contributions"] = rows
    with pytest.raises(ValueError, match="genre contribution"):
        arch.complete_architecture(store, response(prepared, body))
    assert arch.project_architecture(store)["candidate"] is None


def test_plain_contract_does_not_invite_attribution(tmp_path):
    store = working_store(tmp_path, "An unexpected encounter.")
    prepared = arch.prepare_architecture(store)
    assert prepared["request"]["output_contract"] == arch.model_output_contract(arch.ArchitectureCandidate)
    body = candidate()
    body["nodes"][0]["genre_contributions"] = [contribution()]
    with pytest.raises(ValueError, match="genre_contributions"):
        arch.complete_architecture(store, response(prepared, body))
    assert arch.project_architecture(store)["candidate"] is None


def test_release_preserves_historical_attribution_but_not_new_contract(tmp_path):
    store = working_store(tmp_path, "Independent wonder.\nGenre packs: fantasy")
    prepared = arch.prepare_architecture(store)
    body = candidate()
    body["nodes"][0]["genre_contributions"] = [contribution()]
    applied = arch.complete_architecture(store, response(prepared, body))
    original_sha = applied["candidate_request_sha256"]
    canvas = store.load()
    vision = next(item for item in canvas.items if item.id == "story-vision")
    modified = vision.model_copy(update={"content": "Independent wonder.\nGenre packs: none"})
    store.apply("update-item", expected_revision=canvas.revision, command_id="release-lens",
                payload={"item": modified.model_dump(mode="json")})
    revised = arch.prepare_architecture(store, "Retain the encounter without a selected lens.")
    assert revised["request"]["output_contract"]["model"] == "ArchitectureCandidate"
    assert "historical Architecture" in revised["request"]["system"]
    assert "A possible unselected genre" not in revised["request"]["system"]
    without = candidate()
    review = arch.complete_architecture(store, response(revised, without))
    assert review["review"]["changes"]["nodes"]["changed"] == ["engine"]
    assert arch._version_candidate(store, original_sha)["nodes"][0]["genre_contributions"] == [contribution()]
    result = arch.apply_architecture_review(store, revised["request"]["request_sha256"])
    assert "genre_contributions" not in result["candidate"]["nodes"][0]
