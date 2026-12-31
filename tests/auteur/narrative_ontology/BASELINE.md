# L0 compatibility before migration

Reference revision `f6e1e149305c5740870eeef3a86801c41138d2c9`. Run from the repository root in an editable development environment with the declared runtime and dev dependencies.

```bash
python -m pytest tests/auteur/narrative_ontology/test_l0_compatibility.py
```

For the broader consumer comparison use Bash with the following selection.

```bash
python -m pytest -o addopts="--tb=short -W ignore::UserWarning" tests/auteur/narrative_ontology tests/test_{intimate_scene_ontology,medium_and_style_ontology,narrative_modes_ontology,ntr_variants_ontology,system_tropes_ontology,story_packs,story_structures,wish_fulfillment_map,style_linter,expression_style_check,beginner_studio_ontology_context,studio_genre_pack_context,beginner_studio_genre_pack_integration,beginner_studio_architecture_resume,cli_genre_packs}.py tests/auteur/narrative_blueprint/test_arc_validator.py tests/auteur/narrative_blueprint/test_outline_validator.py tests/auteur/narrative_orchestration/test_contradiction_validator.py tests/test_beginner_studio_architecture.py tests/test_architecture_preferences.py tests/test_genre_setup_contract.py
```

The repository pytest bootstrap enforces source provenance. Run the wheel checks separately to exclude that checkout. This is a packaging smoke test for L0, outside release qualification.

```bash
root=$PWD
work=$(mktemp -d)
uv build --wheel --out-dir "$work" .
uv venv "$work/env"
uv pip install --python "$work/env/bin/python" "$work"/*.whl
(cd "$work" && env/bin/python -I "$root/tests/auteur/narrative_ontology/check_installed_l0.py" -v)
```

## What changes should trigger review?

* The 15 top-level YAML resources and nine serialized Python genre entries are fingerprinted as sorted-key JSON (UTF-8, Python json.dumps defaults except sort_keys=True and ensure_ascii=False). This ignores mapping order, comments and whitespace while retaining list order. The four root/package mirror pairs are additionally compared byte for byte. New collections can be staged in a subdirectory without changing top-level discovery.
* The ten pack hashes follow the deployed text reader, including universal newline decoding. Version, content and captured Studio context matter independently. Check prior requests and deliberate author departures before changing a published version.
* Evaluate a digest difference by comparing the affected source at the reference revision and the proposed version. Update only reviewed entries with the reason for the change. Keep a regression case for each newly supported interpretation. Do not bulk-refresh to silence differences.
* Legacy reader observations include 20 typed successes, ignored extra fields, inconsistent genre names and missing relationship targets, empty CLI theme mappings, permissive rule checks, and different unknown-genre behavior in blueprint and orchestration. The wheel currently lacks default style data and the CLI accepts lint-style without dispatch. Replace these observations with positive tests when a fix is intentional. They do not prescribe future canonical behavior.
* Studio selection, stale guidance, captured versions and resume checks exercise deterministic fixtures. They do not establish live author journeys, migration equivalence for arbitrary projects or release readiness.
