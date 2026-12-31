"""Integration of canonical collections across explicit source boundaries."""

import hashlib
from pathlib import Path

import pytest
import yaml

from auteur.narrative_ontology.knowledge import discover, load, UnknownReference, CollectionError

REFERENCE = Path(__file__).parent / "fixtures/l0_reference.yaml"


def write(path, **records):
    data = {"metadata": {"id": path.stem, "version": "1", "schema_version": "0.1", "origin": "test"}, **records}
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


@pytest.fixture
def split(tmp_path):
    data = yaml.safe_load(REFERENCE.read_text(encoding="utf-8"))
    return [
        write(tmp_path / f"{family}.yaml", **{family: data[family]})
        for family in ("claims", "concepts", "configurations", "profiles")
    ]


def test_reference_snapshot(split):
    whole = load([REFERENCE])
    index = load(reversed(split))
    assert index.refs == whole.refs == load(split).refs
    assert len(index.refs) == 42
    for ref in index.refs:
        assert index.resolve(ref).record == whole.resolve(ref).record
        for target in index.outgoing(ref):
            assert ref in index.incoming(target)
    hit = index.resolve("claim:correction")
    assert hit.source.path == split[0]
    assert hit.source.digest == hashlib.sha256(split[0].read_bytes()).hexdigest()
    assert hit.source.collection_id == "claims"
    assert "concept:Underestimation" in index.outgoing("claim:correction")
    assert "claim:exposure" in index.incoming("concept:DramaticSituation")
    assert "configuration:DiscoveryChain" in index.incoming("concept:NarrativeEngine")
    assert "claim:correction" in index.by_relation(hit.record.relation)
    assert "profile:RecognitionRevision" in index.profiles_for("claim:credible_gap")
    assert "configuration:CorrectiveDiscovery" in index.by_role("estimate")
    assert "claim:correction" in index.from_collection("claims")


def test_search_does_not_choose_senses_or_rewrite_refs():
    index = load([REFERENCE])
    assert index.terms("  WISH   fulfilment ")[0].ref == "concept:WishFulfillment"
    assert index.terms("plot engine")[0].reason == "related"
    assert index.terms("drama")[0].reason == "ambiguous"
    assert index.terms("unlisted") == ()
    assert len(index.senses("concept:Recognition")) == 5
    assert index.senses("concept:Recognition")[1] == "concept:EpistemicRecognition"
    for ref in ("recognition", "concept:recognition", "claim:Recognition", "plot engine"):
        with pytest.raises(UnknownReference):
            index.resolve(ref)


def test_discovery_and_optional_isolation(tmp_path):
    core = write(tmp_path / "b.yml", concepts={"A": {"name": "Name", "definition": "A"}})
    pack = write(tmp_path / "a.yaml", concepts={"B": {"name": "Name", "definition": "B", "senses": ["concept:A"]}})
    (tmp_path / "ignored.txt").touch()
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested/bad.yaml").touch()
    assert discover(tmp_path) == (pack, core)
    base = load([core])
    extended = load([core], optional=[pack])
    assert [m.ref for m in extended.terms("name")] == ["concept:A", "concept:B"]
    assert base.refs == ("concept:A",)
    with pytest.raises(CollectionError, match="concept:A"):
        load([pack], optional=[core])
    extended.resolve("concept:B").record.senses.clear()
    assert extended.resolve("concept:B").record.senses == ["concept:A"]
    pack.write_text("bad: 1\nbad: 2")
    with pytest.raises(CollectionError, match="a.yaml.*duplicate"):
        load([core], optional=[pack])
    assert extended.senses("concept:B") == ("concept:A",)


def test_duplicates_and_incomplete_sets(split, tmp_path):
    with pytest.raises(CollectionError, match="collection.*claims"):
        load([*split, split[0]])
    extra = write(tmp_path / "extra.yaml", concepts={"Recognition": {"name": "Other", "definition": "X"}})
    with pytest.raises(CollectionError, match="concept:Recognition"):
        load(split, optional=[extra])
    with pytest.raises(CollectionError, match="unresolved"):
        load(split[1:])
    with pytest.raises(CollectionError):
        load([])


@pytest.mark.parametrize(
    "before,after",
    [("estimate.estimator", "estimate.missing"), ("subject_binding: update", "subject_binding: estimate")],
)
def test_cross_file_constraints(split, before, after):
    path = next(p for p in split if before in p.read_text())
    path.write_text(path.read_text().replace(before, after))
    with pytest.raises(CollectionError, match="slot path|subject_binding"):
        load(split)
