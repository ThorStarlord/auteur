from pathlib import Path
import hashlib
import json
import yaml

root = Path(__file__).parent
source = root / "book7-direction-transport-damaged.yaml"
target = root / "book7-direction.yaml"

def restore(value):
    if isinstance(value, dict):
        return {key: restore(item) for key, item in value.items()}
    if isinstance(value, list):
        return [restore(item) for item in value]
    if isinstance(value, str):
        return value.replace("?s", "'s")
    return value

payload = yaml.safe_load(source.read_text(encoding="utf-8"))
restored = restore(payload)
target.write_text(yaml.safe_dump(restored, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
metadata_path = root / "book7-direction-encoding-correction.json"
metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
metadata["corrected_input_sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
metadata["correction"] = "Restored apostrophes lost as '?' during shell-to-file text transport by loading the original YAML structure and safely re-serializing it; narrative values otherwise unchanged."
metadata["intermediate_restore_attempt"] = {"capture": "book7-direction-propose-corrected", "returncode": 1, "cause": "YAML single-quoted scalar apostrophes were not escaped in the first repair attempt; no proposal was accepted."}
metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({"corrected_sha256": metadata["corrected_input_sha256"], "remaining_question_apostrophes": target.read_text(encoding="utf-8").count("?s")}, indent=2))
