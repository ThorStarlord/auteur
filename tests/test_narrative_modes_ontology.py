from pathlib import Path

import yaml


def test_narrative_modes_ontology_pack_is_valid_and_consistent() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    base_data = yaml.safe_load((repo_root / "data/ontology/base_ontology.yaml").read_text(encoding="utf-8"))
    modes_data = yaml.safe_load(
        (repo_root / "data/ontology/narrative_modes_ontology.yaml").read_text(encoding="utf-8")
    )

    concepts = modes_data["concepts"]
    metadata = modes_data["metadata"]
    assert len(concepts) == metadata["concept_count"] == 11

    all_known_concepts = set(base_data["concepts"].keys()) | set(concepts.keys())
    for name, concept in concepts.items():
        assert concept["name"] == name
        assert concept["category"] in {"mode", "causal_commitment"}
        for parent in concept.get("parent_concepts", []):
            assert parent in all_known_concepts, f"{name} references unknown parent {parent}"
        for rel in concept.get("relationships", []):
            assert rel["source_concept"] == name
            assert rel["target_concept"] in all_known_concepts, (
                f"{name} references unknown target {rel['target_concept']}"
            )
            assert rel["cardinality"]
        for rule in concept.get("validation_rules", []):
            assert rule["applies_to"] == ["general"]
