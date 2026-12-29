from pathlib import Path

import yaml


def test_ntr_variants_ontology_pack_is_valid_and_grounded() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    known_concepts: set[str] = set()
    for rel_path in (
        "data/ontology/base_ontology.yaml",
        "data/ontology/netorare_ontology.yaml",
        "data/ontology/narrative_modes_ontology.yaml",
    ):
        data = yaml.safe_load((repo_root / rel_path).read_text(encoding="utf-8"))
        known_concepts |= set(data["concepts"].keys())

    variants_data = yaml.safe_load(
        (repo_root / "data/ontology/ntr_variants_ontology.yaml").read_text(encoding="utf-8")
    )
    concepts = variants_data["concepts"]
    metadata = variants_data["metadata"]

    assert metadata["version"] == "1.1"
    assert len(concepts) == metadata["concept_count"] == 20
    all_known = known_concepts | set(concepts.keys())
    valid_categories = {
        "genre-variant",
        "psychological-mechanism",
        "epistemic-pattern",
        "theme-motif",
    }
    for name, concept in concepts.items():
        assert concept["name"] == name
        assert concept["category"] in valid_categories, (
            f"{name} has unexpected category {concept['category']}"
        )
        for parent in concept.get("parent_concepts", []):
            assert parent in all_known, f"{name} references unknown parent {parent}"
        for rel in concept.get("relationships", []):
            assert rel["source_concept"] == name
            assert rel["target_concept"] in all_known, (
                f"{name} references unknown target {rel['target_concept']}"
            )
