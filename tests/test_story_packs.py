from pathlib import Path

import yaml


def test_story_packs_and_author_brief_template_are_valid() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    base_data = yaml.safe_load((repo_root / "data/ontology/base_ontology.yaml").read_text(encoding="utf-8"))
    modes_data = yaml.safe_load(
        (repo_root / "data/ontology/narrative_modes_ontology.yaml").read_text(encoding="utf-8")
    )
    ntr_data = yaml.safe_load((repo_root / "data/ontology/netorare_ontology.yaml").read_text(encoding="utf-8"))
    ntr_variants_data = yaml.safe_load(
        (repo_root / "data/ontology/ntr_variants_ontology.yaml").read_text(encoding="utf-8")
    )
    structures_data = yaml.safe_load(
        (repo_root / "data/ontology/story_structures.yaml").read_text(encoding="utf-8")
    )
    packs_data = yaml.safe_load((repo_root / "data/ontology/story_packs.yaml").read_text(encoding="utf-8"))
    brief_data = yaml.safe_load(
        (repo_root / "data/ontology/author_brief_template.yaml").read_text(encoding="utf-8")
    )

    known_concepts = (
        set(base_data["concepts"].keys())
        | set(modes_data["concepts"].keys())
        | set(ntr_data["concepts"].keys())
        | set(ntr_variants_data["concepts"].keys())
    )
    valid_pacing = {"very_slow", "slow", "medium", "fast", "very_fast"}
    valid_epistemic = {"fair_play", "dramatic_irony", "inverted"}

    from auteur.mediums.registry import load_medium_contract

    packs = packs_data["story_packs"]
    assert len(packs) == packs_data["metadata"]["pack_count"] == 1
    for pack_id, pack in packs.items():
        assert pack["structure"] in structures_data["structures"], f"{pack_id} unknown structure"
        if pack.get("default_medium"):
            assert load_medium_contract(pack["default_medium"]).medium.value == pack["default_medium"]
        for concept in pack["primary_ontology_concepts"]:
            assert concept in known_concepts, f"{pack_id} unknown concept {concept}"
        if pack.get("micro_cycle"):
            assert pack["micro_cycle"] in known_concepts
        for tempo in pack["pacing_progression"].values():
            assert tempo in valid_pacing, f"{pack_id} invalid tempo {tempo}"
        for mode in pack["epistemic_progression"].values():
            assert mode in valid_epistemic, f"{pack_id} invalid epistemic_mode {mode}"

    brief = brief_data["author_brief"]
    assert brief["story_pack_ref"] in packs
    if brief.get("medium"):
        assert load_medium_contract(brief["medium"]).medium.value == brief["medium"]
    assert brief["tone_and_aesthetic"]["split_register"]["exterior"]
    assert brief["tone_and_aesthetic"]["split_register"]["interior"]
