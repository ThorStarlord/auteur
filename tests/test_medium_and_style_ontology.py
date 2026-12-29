from pathlib import Path

import yaml


def test_medium_and_writing_style_ontologies_are_valid_and_consistent() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    base_data = yaml.safe_load((repo_root / "data/ontology/base_ontology.yaml").read_text(encoding="utf-8"))
    modes_data = yaml.safe_load(
        (repo_root / "data/ontology/narrative_modes_ontology.yaml").read_text(encoding="utf-8")
    )
    medium_data = yaml.safe_load((repo_root / "data/ontology/medium_ontology.yaml").read_text(encoding="utf-8"))
    style_data = yaml.safe_load(
        (repo_root / "data/ontology/writing_style_ontology.yaml").read_text(encoding="utf-8")
    )

    known_concepts = (
        set(base_data["concepts"].keys())
        | set(modes_data["concepts"].keys())
        | set(medium_data["concepts"].keys())
        | set(style_data["concepts"].keys())
    )

    for data, expected_category, expected_count in (
        (medium_data, "medium", 21),
        (style_data, "style", 21),
    ):
        concepts = data["concepts"]
        assert len(concepts) == data["metadata"]["concept_count"] == expected_count
        for name, concept in concepts.items():
            assert concept["name"] == name
            assert concept["category"] == expected_category
            for parent in concept.get("parent_concepts", []):
                assert parent in known_concepts, f"{name} references unknown parent {parent}"
            for rel in concept.get("relationships", []):
                assert rel["source_concept"] == name
                assert rel["target_concept"] in known_concepts, (
                    f"{name} references unknown target {rel['target_concept']}"
                )
