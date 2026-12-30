from pathlib import Path

import yaml


def test_system_tropes_ontology_is_valid() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    data = yaml.safe_load((repo_root / "data/ontology/system_tropes_ontology.yaml").read_text(encoding="utf-8"))
    concepts = data["concepts"]
    assert len(concepts) == data["metadata"]["concept_count"] == 5
    for name, concept in concepts.items():
        assert concept["name"] == name
        assert concept["category"] == "system_trope"
        assert concept["validation_rules"]
        for rel in concept.get("relationships", []):
            assert rel["source_concept"] == name
            assert rel["target_concept"] in concepts
