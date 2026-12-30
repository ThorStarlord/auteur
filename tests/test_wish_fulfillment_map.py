from pathlib import Path

import yaml


def test_wish_fulfillment_map_is_valid() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    data = yaml.safe_load((repo_root / "data/ontology/wish_fulfillment_map.yaml").read_text(encoding="utf-8"))
    engines = data["engines"]
    assert len(engines) == data["metadata"]["engine_count"] == 6
    for key, engine in engines.items():
        assert engine["name"]
        assert engine["core_reward"]
        assert engine["escalation_direction"]
        assert engine["fitting_tropes"]
        assert engine["key_risk"]
    for combo_key, combo in data["combos"].items():
        for eng_ref in combo["engines"]:
            assert eng_ref in engines, f"{combo_key} references unknown engine {eng_ref}"
