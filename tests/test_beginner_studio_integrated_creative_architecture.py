"""Integrated creative qualification using authored specimens, not model-quality evidence."""
from copy import deepcopy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from auteur.beginner import studio_architecture as arch
from auteur.beginner.studio_architecture_consequence import prepare_architecture_consequence
from auteur.beginner.studio_architecture_discovery import prepare_architecture_discovery
from auteur.beginner.studio_architecture_inquiry import (
    complete_architecture_inquiry, prepare_architecture_inquiry,
)
from auteur.beginner.studio_genre_context import (
    build_genre_pack_context, validate_genre_contributions,
)
from auteur.beginner.studio_realization import (
    complete_realization, prepare_realization, project_realization, realization_proposal_source,
)
from test_beginner_studio_architecture import response, working_store
from test_book_development_opportunity_discovery import answer, complete, focus, narrative_files
from test_series_working_book_architecture import develop_book, develop_series, make_store, series_candidate


CORPUS = Path(__file__).resolve().parents[1] / "docs/qualification-evidence/genre-grounded-creative-intelligence-20261201/INTEGRATED-CASES.json"
CASES = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]


def normalize(body):
    return arch.ComposedArchitectureCandidate.model_validate(
        body, context={"new_host_agent_response": True},
    ).model_dump(mode="json")


def packet(request):
    return json.loads(request["user"])["narrative_design_context"]["genre_pack_context"]


@pytest.mark.parametrize("case", CASES, ids=[row["id"] for row in CASES])
def test_complete_authored_architecture_and_selective_revision(case):
    context = build_genre_pack_context(case["vision"])
    assert context["status"] == "ready"
    for body in (case["candidate"], case["revised"]):
        model = arch.ComposedArchitectureCandidate.model_validate_json(
            json.dumps(body, ensure_ascii=False), context={"new_host_agent_response": True},
        )
        validate_genre_contributions(model.nodes, context)
        serialized = model.model_dump(mode="json")
        assert arch.ComposedArchitectureCandidate.model_validate_json(
            json.dumps(serialized, ensure_ascii=False), context={"new_host_agent_response": True},
        ).model_dump(mode="json") == serialized
        with pytest.raises(ValueError, match="no captured pack item"):
            validate_genre_contributions(model.nodes, None)
    base, revision = normalize(case["candidate"]), normalize(case["revised"])
    assert not arch.question_identity_problems(base, None, [])
    assert not arch.question_identity_problems(revision, base, [base])
    diff = arch._candidate_diff(base, revision)
    for collection, key in (("nodes", "changed_nodes"), ("links", "changed_links"), ("phases", "changed_phases")):
        assert diff[collection]["changed"] == sorted(case[key])
        assert not diff[collection]["added"] and not diff[collection]["removed"]
    original = {row["id"]: row for row in base["nodes"]}
    after = {row["id"]: row for row in revision["nodes"]}
    assert all(original[id_] == after[id_] for id_ in case["preserve_nodes"])
    assert base["open_question_ids"] == revision["open_question_ids"]
    assert base["open_questions"] == revision["open_questions"]


@pytest.mark.parametrize("case", CASES, ids=[row["id"] for row in CASES])
def test_authored_specimens_keep_opt_in_response_shapes(case):
    for body in (case["candidate"], case["revised"]):
        plain = deepcopy(body)
        for row in plain["nodes"]:
            row.pop("engine_design", None)
            row.pop("genre_contributions", None)
        for row in plain["links"]:
            row.pop("engine_composition", None)
        for row in plain["phases"]:
            row.pop("development", None)
        assert arch.ArchitectureCandidate.model_validate(plain).model_dump(mode="json") == normalize(plain)
        with pytest.raises(ValidationError):
            arch.ArchitectureCandidate.model_validate(body)
        with pytest.raises(ValidationError):
            arch.GenreGroundedArchitectureCandidate.model_validate(body)
        composition = deepcopy(body)
        for row in composition["nodes"]:
            row.pop("genre_contributions", None)
        model = arch.ComposedArchitectureCandidate.model_validate(composition)
        validate_genre_contributions(model.nodes, None)
        assert all("genre_contributions" not in row for row in model.model_dump(mode="json")["nodes"])


@pytest.mark.parametrize("case", CASES, ids=[row["id"] for row in CASES])
def test_authored_specimens_refuse_uncaptured_knowledge_and_invalid_composition(case):
    context = build_genre_pack_context(case["vision"])
    body = deepcopy(case["candidate"])
    attributed = next(row for row in body["nodes"] if row.get("genre_contributions"))
    attributed["genre_contributions"][0]["item_id"] = "not_a_pack_item"
    with pytest.raises(ValueError, match="no captured pack item"):
        validate_genre_contributions(arch.ComposedArchitectureCandidate.model_validate(body).nodes, context)

    body = deepcopy(case["candidate"])
    engine = next(row for row in body["nodes"] if row.get("engine_design"))
    nonengine = next(row for row in body["nodes"] if row["category"] != "engine")
    nonengine["engine_design"] = deepcopy(engine["engine_design"])
    with pytest.raises(ValidationError, match="engine_design must belong to an engine node"):
        normalize(body)

    body = deepcopy(case["candidate"])
    body["schema_version"] = 1
    with pytest.raises(ValidationError, match="schema_version 2"):
        normalize(body)


@pytest.mark.parametrize("case", CASES, ids=[row["id"] for row in CASES])
def test_composition_inquiry_realization_and_review_share_source_authority(tmp_path, case):
    store = working_store(tmp_path, case["vision"])
    request = arch.prepare_architecture(store)
    context = packet(request["request"])
    assert request["request"]["output_contract"]["model"] == "ComposedArchitectureCandidate"
    applied = arch.complete_architecture(store, response(request, deepcopy(case["candidate"])))
    sha = applied["candidate_request_sha256"]
    assert applied["candidate"] == normalize(case["candidate"])
    assert applied["genre_pack_guidance"]["applied"]["context"] == context
    baseline = arch._candidate(store)
    inquiry = prepare_architecture_inquiry(store, {
        "version": 1, "canvas_id": store.canvas_id, "target": "current", "operation": "explore",
        "expected_candidate_request_sha256": sha,
        "anchors": [{"kind": "node", "id": case["anchor"], "field": "engine_design"}],
        "author_text": case["question"],
    })
    assert packet(inquiry["request"]) == context
    assert "A presentation alternative may hold the same fictional events fixed" in inquiry["request"]["system"]
    assert "Productive independence is not a causal dependency" in inquiry["request"]["system"]
    inquiry_body = {
        "schema_version": 1, "analysis": case["lesson"], "hypotheses": case["hypotheses"],
        "recorded_observations": [], "uncertainties": [],
    }
    completed = complete_architecture_inquiry(store, response(inquiry, inquiry_body))
    selected = completed["request_sha256"] + "#h1"
    realization = prepare_realization(store, [case["anchor"]], inquiry_refs=[selected],
                                      creative_goal=case["question"])
    source = json.loads(realization["request"]["user"])["source"]
    assert source["genre_pack_context"] == context
    (supplement,) = source["creative_context"]["sources"]
    assert supplement["source_ref"] == selected
    assert supplement["baseline_candidate_request_sha256"] == sha
    assert supplement["alternative"]["title"] == case["hypotheses"][0]["title"]
    assert "source.genre_pack_context" in realization["request"]["system"]
    assert "source.creative_context.sources" in realization["request"]["system"]
    result = complete_realization(store, response(realization, {
        "schema_version": 2, "summary": "Authored provisional realization specimen.",
        "elements": [{
            "id": "specimen", "kind": "scene", **case["realization"],
            "architecture_refs": [case["anchor"]], "context_refs": [supplement["ref"]],
        }],
    }))
    realization_sha = result["candidate_request_sha256"]
    assert result["status"] == "ready"
    assert result["candidate_creative_context"] == source["creative_context"]
    assert arch._candidate(store) == baseline

    pending = arch.prepare_architecture(store, case["revision_instruction"])
    reviewed = arch.complete_architecture(store, response(pending, deepcopy(case["revised"])))
    assert reviewed["status"] == "review_ready"
    assert reviewed["candidate"] == applied["candidate"]
    for collection, key in (("nodes", "changed_nodes"), ("links", "changed_links"), ("phases", "changed_phases")):
        assert reviewed["review"]["changes"][collection]["changed"] == sorted(case[key])
    prospective = prepare_architecture_consequence(store)
    payload = json.loads(prospective["request"]["user"])
    assert payload["baseline_candidate"] == applied["candidate"]
    assert payload["proposed_candidate"] == reviewed["review"]["candidate"]
    assert any(row.get("composition_details") for row in payload["consequence_packet"]["evidence"])
    assert arch._candidate(store) == baseline
    new = arch.apply_architecture_review(store, reviewed["review"]["request_sha256"])
    assert new["candidate"] == normalize(case["revised"])
    assert arch._version_candidate(store, sha) == applied["candidate"]
    assert realization_proposal_source(store, realization_sha)["creative_context"] == source["creative_context"]
    assert project_realization(store)["status"] == "stale"
    with pytest.raises(ValueError, match="historical|stale"):
        prepare_realization(store, [case["anchor"]], inquiry_refs=[selected])
    assert not (tmp_path / "story_identity.yaml").exists()
    assert not (tmp_path / "blueprint.yaml").exists()


def test_book_development_discovery_retains_composition_and_genre_context(tmp_path):
    store = make_store(tmp_path, series=False)
    canvas = store.load()
    vision = next(item for item in canvas.items if item.id == "story-vision")
    modified = vision.model_copy(update={"content": vision.content + "\nGenre packs: fantasy, mystery"})
    store.apply("update-item", expected_revision=canvas.revision, command_id="select-craft-lenses",
                payload={"item": modified.model_dump(mode="json")})
    body = series_candidate()
    ledger = next(node for node in body["nodes"] if node["id"] == "eng_ledger")
    ledger["engine_design"] = {
        "role": "governing", "purpose": "Make stewardship and trust concrete.",
        "activation": "A contested withdrawal requires accounting.",
        "state_change": "The community changes its knowledge and obligations.",
        "continuation": "Different disputes change responsibilities; local questions may close.",
        "exhaustion_or_cost": "Repeated identical disputes risk repetition.",
    }
    ledger["genre_contributions"] = [{
        "pack_id": "fantasy", "section": "narrative_engines", "item_id": "stewardship",
        "role": "adapt", "application": "Let accounting support care for a shared practice.",
        "tradeoff": "Do not equate belonging with accounting.",
    }]
    applied = develop_series(store, body)
    develop_book(store)
    before = narrative_files(store)
    request = prepare_architecture_discovery(store, book_number=2)["pending"]["request"]
    assert packet(request) == applied["genre_pack_guidance"]["applied"]["context"]
    assert focus(request)["book_number"] == 2
    assert focus(request)["realization"] == "not_realized_prose"
    finished = complete(store, request, answer())
    item = finished["discoveries"][0]["possibilities"][0]
    assert item["status"]["state"] == "advisory_development"
    assert item["status"]["transferable"] is False
    assert narrative_files(store) == before
