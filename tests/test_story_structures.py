from pathlib import Path

import yaml


def test_story_structures_catalog_is_valid_and_grounded() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    base_data = yaml.safe_load((repo_root / "data/ontology/base_ontology.yaml").read_text(encoding="utf-8"))
    modes_data = yaml.safe_load(
        (repo_root / "data/ontology/narrative_modes_ontology.yaml").read_text(encoding="utf-8")
    )
    structures_data = yaml.safe_load(
        (repo_root / "data/ontology/story_structures.yaml").read_text(encoding="utf-8")
    )

    known_concepts = set(base_data["concepts"].keys()) | set(modes_data["concepts"].keys())
    structures = structures_data["structures"]
    metadata = structures_data["metadata"]

    assert len(structures) == metadata["structure_count"] == 4
    for struct_id, spec in structures.items():
        assert spec["primary_mode"] in modes_data["concepts"], (
            f"{struct_id} references unknown primary_mode {spec['primary_mode']}"
        )
        assert spec["reset_policy"] in {"none", "partial", "full"}
        assert len(spec["core_shape"]) >= 3
        assert len(spec["failure_modes"]) >= 1
        for concept in spec["required_concepts"] + spec["optional_concepts"]:
            assert concept in known_concepts, f"{struct_id} references unknown concept {concept}"
        low_ch, high_ch = spec["typical_book_chapters"]
        low_s, high_s = spec["typical_series_entries"]
        assert 1 <= low_ch <= high_ch
        assert 1 <= low_s <= high_s
