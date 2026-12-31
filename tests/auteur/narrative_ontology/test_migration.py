from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
import yaml

from auteur.narrative_ontology.knowledge import load
from auteur.narrative_ontology.loader import OntologyLoader
from auteur.narrative_ontology.loader.migration import rehearse
from auteur.narrative_ontology.projections import Views

DATA = Path(__file__).resolve().parents[3] / "data/ontology"
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def pilot():
    return rehearse(DATA, revision="test")


def test_archive_and_legacy_comparison(pilot):
    raw = pilot.archive()
    draft = pilot.draft
    pilot.verify(raw)
    assert raw == rehearse(DATA, revision="test").archive()
    with ZipFile(BytesIO(raw)) as z:
        paths = sorted(DATA.glob("*.yaml"))
        assert len(paths) == len(pilot.report["sources"]) == 15
        for path in paths:
            assert z.read("sources/" + path.name) == path.read_bytes()
            for key, old in yaml.safe_load(path.read_bytes()).get("concepts", {}).items():
                assert draft.concepts[key].definition == old["definition"]
                assert draft.concepts[key].name == old["name"]
        assert len(draft.concepts) == 120
        assert yaml.safe_load(z.read("sources/base_ontology.yaml"))["concepts"] == OntologyLoader().load_base_ontology()


def test_review_boundaries(pilot):
    assert set(pilot.draft.profiles) == {"visible_mastery_system", "status_conquest_netori"}
    assert "dramatic_irony" in pilot.report["unresolved_terms"]
    assert len(pilot.report["unresolved_terms"]) == 7
    assert not pilot.draft.claims
    fields = pilot.report["sources"]["narrative_modes_ontology.yaml"]["fields"]
    for field in ("parent_concepts", "category", "relationships", "validation_rules"):
        assert fields["/concepts/Fact/" + field]["status"] == "review"
    assert fields["/concepts/Fact/definition"]["target"] == "/concepts/Fact/definition"


def test_example_overlay(pilot, tmp_path):
    path = tmp_path / "draft.yaml"
    with ZipFile(BytesIO(pilot.archive())) as z:
        path.write_bytes(z.read("draft.yaml"))
    core = [FIXTURES / "l0_reference.yaml", path]
    index = load(core, optional=[FIXTURES / "legacy_examples.yaml"])
    plain = load(core)
    views = Views(index)
    for name, profile in zip(
        ("Underestimation", "Recognition", "WishFulfillment", "DramaticSituation", "NarrativeEngine"),
        ("Estimate", "Recognition", "Reward", "Pressure", "Engine"),
    ):
        ref = "concept:" + name
        key = "profile:" + profile + "Evidence"
        assert key in views.concept(ref, "composition").sections["profiles"]
        assert key not in plain.profiles_for(ref)


@pytest.mark.parametrize("member", ["sources/base_ontology.yaml", "draft.yaml", "report.json"])
def test_archive_drift(pilot, member):
    data = BytesIO()
    with ZipFile(BytesIO(pilot.archive())) as original, ZipFile(data, "w") as changed:
        for key in original.namelist():
            changed.writestr(key, original.read(key) + (b" " if key == member else b""))
    with pytest.raises(ValueError, match=member):
        pilot.verify(data.getvalue())


def test_unknown_fields_and_duplicate_inputs(tmp_path):
    path = tmp_path / "example_ontology.yaml"
    original = b"# original\r\nconcepts:\r\n  A: {name: A, definition: ' a ', extra: [1, 2]}\r\n"
    path.write_bytes(original)
    result = rehearse(tmp_path, revision="test")
    assert result.report["sources"][path.name]["fields"]["/concepts/A/extra"]["status"] == "unmapped"
    assert result.draft.concepts["A"].definition == " a "
    with ZipFile(BytesIO(result.archive())) as z:
        assert z.read("sources/" + path.name) == original
    (tmp_path / "second_ontology.yaml").write_bytes(original)
    with pytest.raises(ValueError, match="duplicate"):
        rehearse(tmp_path, revision="test")
    path.write_bytes(original + b"concepts: {}")
    with pytest.raises(ValueError, match="duplicate"):
        rehearse(tmp_path, revision="test")


def test_field_coverage_and_mapped_values(pilot):
    draft = pilot.draft.model_dump(mode="json", by_alias=True, exclude_unset=True)
    for name, source in pilot.report["sources"].items():
        doc = yaml.safe_load((DATA / name).read_bytes())
        expected = {}
        for section, content in doc.items():
            if section in ("concepts", "engines"):
                for key, item in content.items():
                    for field, value in item.items():
                        expected[f"/{section}/{key}/{field}"] = value
            else:
                expected[f"/{section}"] = content
        assert source["fields"].keys() == expected.keys()
        for path, info in source["fields"].items():
            if info["status"] != "mapped":
                continue
            value = draft
            for part in info["target"].split("/")[1:]:
                value = value[part]
            if path.endswith("/fitting_tropes"):
                value = [member["ref"].removeprefix("concept:") for member in value]
            assert value == expected[path]
    assert pilot.report["counts"]["mapped"] == 246


def test_rejects_incomplete_profile(tmp_path):
    (tmp_path / "base.yaml").write_text("concepts: {A: {name: A, definition: example}}")
    (tmp_path / "wish_fulfillment_map.yaml").write_text("engines: {trial: {fitting_tropes: [A]}}")
    with pytest.raises(ValueError, match="trial"):
        rehearse(tmp_path, revision="test")
