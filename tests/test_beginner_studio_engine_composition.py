"""Multidimensional composition: actual working owner and pure evidence projection."""
from copy import deepcopy
import json

import pytest
from pydantic import ValidationError

from auteur.beginner import studio_architecture as arch
from auteur.beginner.studio_architecture_consequence import prepare_architecture_consequence
from auteur.beginner.studio_architecture_inquiry import prepare_architecture_inquiry
from auteur.beginner.studio_architecture_mechanisms import mechanism_inventory, seed_node_identifiers

from test_beginner_studio_architecture import candidate, response, working_store


def design():
    return {
        "role": "co_governing", "purpose": "Wonder has independent value.",
        "activation": "A new encounter affords participation.",
        "state_change": "Shared capacities and responsibilities change.",
        "continuation": "New obligations can generate different pressures; finite closure remains legitimate.",
        "exhaustion_or_cost": "Repeated encounters may become interchangeable.",
    }


def composed():
    body = candidate()
    body["open_questions"] = []
    body["nodes"][0]["engine_design"] = design()
    body["nodes"].append({
        "id": "mystery", "title": "Inquiry", "category": "engine",
        "summary": "Test competing accounts; close the question when evidence warrants it.",
    })
    body["links"].append({
        "id": "independence", "source": "engine", "target": "mystery",
        "function": "Retains independent local value",
        "engine_composition": {
            "kind": "productive_independence", "mechanism": "Not every encounter yields evidence.",
            "tradeoff": "Less clue density, greater experiential autonomy.",
        },
    })
    body["phases"][0]["development"] = [{
        "dimension": "experiential", "engine_ids": ["engine", "mystery"],
        "movement": "Wonder retains local meaning while uncertainty becomes discriminable.",
        "condition_or_cost": "Keep non-clue encounters consequential in their own domain.",
    }]
    return body


def test_empty_extension_serializes_like_original_candidate():
    body = candidate()
    plain = arch.ArchitectureCandidate.model_validate(body).model_dump(mode="json")
    enriched = arch.ComposedArchitectureCandidate.model_validate(body).model_dump(mode="json")
    assert enriched == plain
    old_selected = arch.GenreGroundedArchitectureCandidate.model_validate(body).model_dump(mode="json")
    assert enriched == old_selected
    with pytest.raises(ValidationError, match="engine_design"):
        arch.ArchitectureCandidate.model_validate(composed())
    with pytest.raises(ValidationError, match="engine_design"):
        arch.GenreGroundedArchitectureCandidate.model_validate(composed())


@pytest.mark.parametrize("invalid", ["nonengine", "wrong_endpoint", "missing_engine", "duplicate_engine", "too_many_rows"])
def test_composition_rejects_invalid_record_ownership(invalid):
    body = composed()
    if invalid == "nonengine":
        body["nodes"][1]["engine_design"] = design()
    elif invalid == "wrong_endpoint":
        body["links"][-1]["target"] = "emotion"
    elif invalid == "missing_engine":
        body["phases"][0]["development"][0]["engine_ids"] = ["missing"]
    elif invalid == "duplicate_engine":
        body["phases"][0]["development"][0]["engine_ids"] = ["engine", "engine"]
    else:
        body["phases"][0]["development"] *= 7
    with pytest.raises(ValidationError):
        arch.ComposedArchitectureCandidate.model_validate(body)


def test_explicit_genre_independent_focus_and_working_revision(tmp_path):
    store = working_store(tmp_path, "Wonder and inquiry.\nArchitecture focus: engine composition")
    prepared = arch.prepare_architecture(store)
    assert prepared["request"]["output_contract"]["model"] == "ComposedArchitectureCandidate"
    assert "productive independence" in prepared["request"]["system"].lower()
    assert "without the other engine\'s payoff" in prepared["request"]["system"]
    assert "prerequisites as conditions, not established story facts" in prepared["request"]["system"]
    assert "an enabling achievement does not prescribe" in prepared["request"]["system"]
    assert "Reader repertoire can develop without new character" in prepared["request"]["system"]
    assert "genre_pack_context" not in json.loads(prepared["request"]["user"])["narrative_design_context"]
    applied = arch.complete_architecture(store, response(prepared, composed()))
    source = applied["candidate_request_sha256"]
    assert applied["candidate"]["nodes"][0]["engine_design"] == design()
    assert arch._version_candidate(store, source) == applied["candidate"]
    inquiry = prepare_architecture_inquiry(store, {
        "version": 1, "canvas_id": store.canvas_id, "operation": "explore", "target": "current",
        "expected_candidate_request_sha256": source,
        "anchors": [{"kind": "node", "id": "engine", "field": "engine_design"}],
        "author_text": "What changes if this engine reaches closure earlier?",
    })
    packet = json.loads(inquiry["request"]["user"])
    assert packet["graph_intent"]["anchors"][0]["fieldValue"] == design()
    assert "Productive independence is not a causal dependency" in inquiry["request"]["system"]
    assert "relation with its nonactivation" in inquiry["request"]["system"]
    assert "holding protected" in inquiry["request"]["system"]
    revised = arch.prepare_architecture(store, "Let this engine reach meaningful closure.")
    body = composed()
    body["nodes"][0]["engine_design"]["continuation"] = "The local undertaking closes."
    review = arch.complete_architecture(store, response(revised, body))
    assert review["candidate"] == applied["candidate"]
    assert review["review"]["changes"]["nodes"]["changed"] == ["engine"]
    prospective = prepare_architecture_consequence(store)
    p = json.loads(prospective["request"]["user"])
    assert p["baseline_candidate"]["nodes"][0]["engine_design"] == design()
    assert p["proposed_candidate"]["nodes"][0]["engine_design"]["continuation"] == "The local undertaking closes."
    inventory = {row["record_id"]: row for row in p["consequence_packet"]["evidence"] if row["kind"] == "mechanism"}
    assert set(inventory["engine"]["composition_details"]) == {"baseline", "proposed"}
    assert inventory["mystery"]["provenance"] == "preserved"
    assert inventory["investigation"]["provenance"] == "preserved"
    assert "Productive independence is not a causal dependency" in prospective["request"]["system"]
    assert "relation with its nonactivation" in prospective["request"]["system"]
    assert arch.project_architecture(store)["candidate"] == applied["candidate"]
    updated = arch.apply_architecture_review(store, revised["request"]["request_sha256"])
    assert updated["candidate"]["nodes"][0]["engine_design"]["continuation"] == "The local undertaking closes."
    assert arch._version_candidate(store, source)["nodes"][0]["engine_design"] == design()
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()


def test_previous_composition_survives_release_of_genre_lens(tmp_path):
    store = working_store(tmp_path, "Wonder and inquiry.\nGenre packs: fantasy")
    prepared = arch.prepare_architecture(store)
    body = composed()
    body["nodes"][0]["genre_contributions"] = [{
        "pack_id": "fantasy", "section": "narrative_engines", "item_id": "encounter",
        "role": "adapt", "application": "Preserve local value.", "tradeoff": "Less clue density.",
    }]
    applied = arch.complete_architecture(store, response(prepared, body))
    canvas = store.load()
    vision = next(item for item in canvas.items if item.id == "story-vision")
    modified = vision.model_copy(update={"content": "Wonder and inquiry.\nGenre packs: none"})
    store.apply("update-item", expected_revision=canvas.revision, command_id="release-composition-lens",
                payload={"item": modified.model_dump(mode="json")})
    revised = arch.prepare_architecture(store, "Keep both engines, but release the selected lens.")
    assert revised["request"]["output_contract"]["model"] == "ComposedArchitectureCandidate"
    review = arch.complete_architecture(store, response(revised, composed()))
    assert "genre_contributions" not in review["review"]["candidate"]["nodes"][0]
    assert review["review"]["candidate"]["nodes"][0]["engine_design"] == design()
    assert arch._version_candidate(store, applied["candidate_request_sha256"])["nodes"][0]["genre_contributions"]


def test_direct_composition_context_is_not_recursive_or_inheritance():
    before = composed()
    before["nodes"].append({"id": "far", "title": "Far", "category": "engine", "summary": "Other engine"})
    before["links"].append({"id": "far-link", "source": "mystery", "target": "far",
                            "function": "Other relation", "engine_composition": deepcopy(before["links"][-1]["engine_composition"])})
    after = deepcopy(before)
    after["nodes"][0]["engine_design"]["continuation"] = "Finite"
    result = mechanism_inventory(before, after, book_nodes={})
    by_id = {(r["record_kind"], r["record_id"]): r for r in result["items"]}
    assert by_id["node", "engine"]["changed_fields"] == ["engine_design"]
    assert set(by_id["node", "engine"]["composition_details"]) == {"baseline", "proposed"}
    assert by_id["node", "mystery"]["routes"] == ["composition_context:engine"]
    assert by_id["phase", "investigation"]["endpoints"] == []
    assert ("node", "far") not in by_id
    assert ("link", "far-link") not in by_id
    assert seed_node_identifiers(result) == {"engine"}
    bounded = mechanism_inventory(before, after, book_nodes={}, limit=1)
    assert bounded["items"][0]["record_id"] == "engine"
    assert bounded["omitted"] == result["considered"] - 1


def test_removed_composition_still_recovers_both_recorded_endpoints():
    before = composed()
    after = deepcopy(before)
    after["links"].pop()
    result = mechanism_inventory(before, after, book_nodes={})
    by_id = {(r["record_kind"], r["record_id"]): r for r in result["items"]}
    removed = by_id["link", "independence"]
    assert removed["provenance"] == "removed"
    assert set(removed["composition_details"]) == {"baseline"}
    assert ("node", "engine") in by_id and ("node", "mystery") in by_id
    assert seed_node_identifiers(result) == set()
