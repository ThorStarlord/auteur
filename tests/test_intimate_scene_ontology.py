from pathlib import Path

import yaml


def test_intimate_scene_ontology_is_valid_and_grounded() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    known_concepts: set[str] = set()
    for rel_path in (
        "data/ontology/base_ontology.yaml",
        "data/ontology/narrative_modes_ontology.yaml",
        "data/ontology/netorare_ontology.yaml",
        "data/ontology/ntr_variants_ontology.yaml",
        "data/ontology/medium_ontology.yaml",
        "data/ontology/writing_style_ontology.yaml",
    ):
        data = yaml.safe_load((repo_root / rel_path).read_text(encoding="utf-8"))
        known_concepts |= set(data["concepts"].keys())

    intimate_data = yaml.safe_load(
        (repo_root / "data/ontology/intimate_scene_ontology.yaml").read_text(encoding="utf-8")
    )
    concepts = intimate_data["concepts"]
    metadata = intimate_data["metadata"]

    assert metadata["version"] == "1.0"
    assert len(concepts) == metadata["concept_count"] == 15
    valid_categories = {
        "dramatic-function",
        "consent-agency",
        "threshold-permanence",
        "emotional-interiority",
        "risk-framing",
    }
    all_known = known_concepts | set(concepts.keys())
    for name, concept in concepts.items():
        assert concept["name"] == name
        assert concept["category"] in valid_categories, f"{name} unexpected category {concept['category']}"
        for parent in concept.get("parent_concepts", []):
            assert parent in all_known, f"{name} references unknown parent {parent}"
        for rel in concept.get("relationships", []):
            assert rel["source_concept"] == name
            assert rel["target_concept"] in all_known, (
                f"{name} references unknown target {rel['target_concept']}"
            )
