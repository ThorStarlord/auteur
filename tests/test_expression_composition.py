from pathlib import Path

import pytest
import yaml

from auteur.expression import ChapterExpressionStore, ExpressionStore
from auteur.expression.book import BookExpressionStore
from auteur.expression.reconciliation import ReconciliationStore
from auteur.cli import main
from auteur.provenance import ArtifactStore, Lifecycle


def write_yaml(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")


def make_project(tmp_path: Path, *, outline_overrides: dict | None = None) -> tuple[Path, list[Path], Path]:
    project = tmp_path / "project"
    outline = project / "chapter_07.yaml"
    outline_data = {"id": "chapter_07", "chapter_id": "chapter_07", "scenes": ["scene_07_02", "scene_07_01", "scene_07_03"]}
    outline_data.update(outline_overrides or {})
    write_yaml(outline, outline_data)
    ArtifactStore(project).accept(outline, "chapter_outline")
    scenes = []
    expressions = ExpressionStore(project)
    for scene_id in ("scene_07_01", "scene_07_02", "scene_07_03"):
        scene = project / "chapters" / "07" / "scenes" / f"{scene_id}.yaml"
        write_yaml(scene, {"id": scene_id, "chapter_id": "chapter_07", "participants": ["mara"], "pov_character_id": "mara", "outcome": f"outcome for {scene_id}"})
        ArtifactStore(project).accept(scene, "scene_realization")
        candidate = expressions.generate(scene, f"Prose for {scene_id}.")
        expressions.accept(candidate.candidate_id)
        scenes.append(scene)
    return project, scenes, outline


def test_three_accepted_scene_expressions_compose_with_markers_and_section_map(tmp_path: Path) -> None:
    project, scenes, _ = make_project(tmp_path)
    before = {scene: scene.read_text(encoding="utf-8") for scene in scenes}
    store = ChapterExpressionStore(project)
    assembly = store.compose("07")
    text = (store.chapter_dir("07") / "chapter_v001.md").read_text(encoding="utf-8")
    assert assembly.artifact_type == "expression_chapter"
    assert [item["scene_id"] for item in assembly.source_scenes] == ["scene_07_02", "scene_07_01", "scene_07_03"]
    assert "<!-- auteur:scene id=scene_07_02 expression_revision=1 -->" in text
    assert "<!-- auteur:end-scene id=scene_07_03 -->" in text
    assert assembly.section_map[0]["section_id"] == "scene_07_02"
    assert {scene: scene.read_text(encoding="utf-8") for scene in scenes} == before


def test_chapter_composition_resolves_canonical_ids_in_source_slug_scene_files(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    outline = project / "chapters" / "02" / "outline.yaml"
    write_yaml(
        outline,
        {
            "id": "chapter_02",
            "chapter_id": "chapter_02",
            "scenes": ["scene_02_01", "scene_02_02"],
        },
    )
    ArtifactStore(project).accept(outline, "chapter_outline")
    expressions = ExpressionStore(project)
    for filename, scene_id in (
        ("festival-board.yaml", "scene_02_01"),
        ("dated-records.yaml", "scene_02_02"),
    ):
        scene = project / "chapters" / "02" / "scenes" / filename
        write_yaml(
            scene,
            {
                "id": scene_id,
                "chapter_id": "chapter_02",
                "participants": ["mara"],
                "pov_character_id": "mara",
                "outcome": "the record remains incomplete",
            },
        )
        ArtifactStore(project).accept(scene, "scene_realization")
        candidate = expressions.generate(scene, f"Accepted prose for {scene_id}.")
        expressions.accept(candidate.candidate_id)

    assembly = ChapterExpressionStore(project).compose("02")

    assert [item["scene_id"] for item in assembly.source_scenes] == [
        "scene_02_01",
        "scene_02_02",
    ]


def test_accepted_chapter_title_is_a_fresh_chapter_section_and_survives_book_export(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    final = project / "chapters" / "07" / "final.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# The Column\n\nAccepted Chapter prose stays outside Scene inputs.\n", encoding="utf-8")
    store = ChapterExpressionStore(project)

    assembly = store.compose("07")
    manuscript = (store.chapter_dir("07") / "chapter_v001.md").read_text(encoding="utf-8")
    clean = store.clean_export(assembly.artifact_id)

    assert "<!-- auteur:chapter-title id=chapter_07 -->\n# The Column\n<!-- auteur:end-chapter-title id=chapter_07 -->" in manuscript
    assert assembly.section_map[0] == {"section_id": "chapter_07:title", "kind": "chapter_title"}
    assert assembly.source_chapter_prose["path"] == "chapters/07/final.md"
    assert assembly.source_chapter_prose["title"] == "# The Column"
    assert assembly.transformation["version"] == 2
    assert clean.startswith("# The Column\n")
    assert "Accepted Chapter prose stays outside Scene inputs." not in clean
    assert "auteur:chapter-title" not in clean
    assert store.status(assembly.artifact_id)["stale_reasons"] == []

    store.accept(assembly.artifact_id)
    book = BookExpressionStore(project).compose(["chapter_07"])
    book_text = BookExpressionStore(project)._path(book["revision"], "md").read_text(encoding="utf-8")
    assert "# The Column" in book_text
    assert "auteur:chapter-title" not in book_text

    final.write_text("# The Ledger\n\nAccepted Chapter prose stays outside Scene inputs.\n", encoding="utf-8")
    status = store.status(assembly.artifact_id)
    assert status["freshness"] == "stale"
    assert any(item["code"] == "chapter_prose_changed" for item in status["stale_reasons"])


def test_accepted_chapter_prose_can_be_explicitly_carried_into_book_expression(tmp_path: Path, capsys) -> None:
    import hashlib
    import json

    project, _, _ = make_project(tmp_path)
    final = project / "chapters" / "07" / "final.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    source = "# The Column\n\nAccepted whole-Chapter prose remains intact.\n"
    final.write_text(source, encoding="utf-8")
    digest = hashlib.sha256(final.read_bytes()).hexdigest()
    receipt = project / ".auteur" / "beginner" / "acceptance" / "7-simulated.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps({
        "status": "complete",
        "chapter_index": 7,
        "candidate_sha256": digest,
    }), encoding="utf-8")

    chapters = ChapterExpressionStore(project)
    assert main([
        "expression", "compose-chapter", "07", "--project", str(project), "--accepted-prose"
    ]) == 0
    candidate_id = capsys.readouterr().out.strip().splitlines()[-1]
    candidate = chapters.inspect(candidate_id)

    assert candidate.lifecycle is Lifecycle.DRAFT
    assert candidate.source_mode == "accepted_chapter_prose"
    assert candidate.source_scenes == []
    assert candidate.source_chapter_prose["sha256"] == digest
    assert chapters.clean_export(candidate.artifact_id).encode("utf-8") == final.read_bytes()
    assert chapters.status(candidate.artifact_id)["freshness"] == "fresh"
    with pytest.raises(ValueError, match="Chapter Expression"):
        BookExpressionStore(project).compose(["chapter_07"])

    chapters.accept(candidate.artifact_id, accepted_by="simulated-author")
    books = BookExpressionStore(project)
    book = books.compose(["chapter_07"])
    assert "Accepted whole-Chapter prose remains intact." in books.export(
        book["book_expression_id"], tmp_path / "book.md"
    ).read_text(encoding="utf-8")

    final.write_text(source + "A changed source.\n", encoding="utf-8")
    status = chapters.status(candidate.artifact_id)
    assert status["freshness"] == "stale"
    assert any(item["code"] == "chapter_prose_changed" for item in status["stale_reasons"])
    book_status = books.inspect(book["book_expression_id"])
    assert book_status["freshness"] == "stale"
    assert any("stale Chapter Expression" in item["reason"] for item in book_status["stale_sources"])
    with pytest.raises(ValueError, match="stale Chapter Expression"):
        books.compose(["chapter_07"])


def test_accepted_prose_composition_requires_current_chapter_owner_acceptance(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    final = project / "chapters" / "07" / "final.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# Unaccepted\n\nWorking prose.\n", encoding="utf-8")

    with pytest.raises(ValueError, match="no matching acceptance record"):
        ChapterExpressionStore(project).compose_from_accepted_prose("07")


def test_book_title_matching_first_chapter_title_is_rendered_once(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    final = project / "chapters" / "07" / "final.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# The Column\n\nAccepted Chapter prose.\n", encoding="utf-8")
    chapters = ChapterExpressionStore(project)
    chapter = chapters.compose("07")
    chapters.accept(chapter.artifact_id)

    books = BookExpressionStore(project)
    book = books.compose(["chapter_07"], title="The Column")
    manuscript = books._path(book["revision"], "md").read_text(encoding="utf-8")
    exported = books.export(book["book_expression_id"], tmp_path / "book-export.md").read_text(
        encoding="utf-8"
    )

    assert manuscript.count("# The Column") == 1
    assert exported.count("# The Column") == 1
    assert book["transformation"]["version"] == 2
    assert "Prose for scene_07_02." in exported


def test_chapter_title_reconciliation_stays_at_chapter_scope(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    final = project / "chapters" / "07" / "final.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# The Column\n\nAccepted prose.\n", encoding="utf-8")
    composition = ChapterExpressionStore(project)
    assembly = composition.compose("07")
    manuscript = composition.chapter_dir("07") / "title-edit.md"
    internal = (composition.chapter_dir("07") / "chapter_v001.md").read_text(encoding="utf-8")
    manuscript.write_text(internal.replace("# The Column", "# The Register"), encoding="utf-8")

    reconciliation = ReconciliationStore(project)
    report = reconciliation.inspect(manuscript, assembly.artifact_id)
    title_finding = next(item for item in report["findings"] if item["classification"] == "chapter_title_modified")
    proposals = reconciliation.propose(report["inspection_id"])

    assert title_finding["owner"] == "Chapter Expression"
    assert title_finding["source_section"] == "chapter_07:title"
    assert not any(item["classification"] == "modified" for item in report["findings"])
    assert proposals["proposal_ids"] == []


def test_chapter_composition_rejects_title_repeated_as_scene_heading(tmp_path: Path) -> None:
    project, scenes, _ = make_project(tmp_path)
    final = project / "chapters" / "07" / "final.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# The Column\n\nAccepted Chapter prose.\n", encoding="utf-8")
    scene = next(path for path in scenes if path.stem == "scene_07_02")
    expressions = ExpressionStore(project)
    expressions.generate(scene, "# The Column\n\nProse for scene_07_02.")
    expressions.accept("scene_07_02:prose_v002")

    store = ChapterExpressionStore(project)
    with pytest.raises(ValueError, match="Chapter title is also present in Scene Expression"):
        store.compose("07")
    assert not (store.chapter_dir("07") / "chapter_v001.yaml").exists()


def test_chapter_composition_reads_cartographer_scene_id_fields(tmp_path: Path) -> None:
    project, _, _ = make_project(
        tmp_path,
        outline_overrides={
            "chapter_index": 7,
            "chapter_summary": "Resolve the archive question.",
            "scenes": [
                {"scene_id": scene_id, "summary": f"Outline for {scene_id}."}
                for scene_id in ("scene_07_02", "scene_07_01", "scene_07_03")
            ],
        },
    )

    assembly = ChapterExpressionStore(project).compose("07")

    assert [item["scene_id"] for item in assembly.source_scenes] == [
        "scene_07_02",
        "scene_07_01",
        "scene_07_03",
    ]


def test_mixed_scene_expression_revisions_are_valid(tmp_path: Path) -> None:
    project, scenes, _ = make_project(tmp_path)
    expressions = ExpressionStore(project)
    expressions.generate(scenes[0], "Replacement prose.")
    expressions.accept("scene_07_01:prose_v002")
    assembly = ChapterExpressionStore(project).compose("chapter_07")
    selected = {item["scene_id"]: item["expression_revision"] for item in assembly.source_scenes}
    assert selected["scene_07_01"] == 2
    assert set(selected.values()) == {1, 2}


def test_missing_or_rejected_scene_expression_blocks_composition(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    accepted = project / "chapters" / "07" / "scenes" / "scene_07_02" / "accepted.yaml"
    metadata = yaml.safe_load(accepted.read_text(encoding="utf-8"))
    metadata["lifecycle"] = Lifecycle.REJECTED.value
    accepted.write_text(yaml.safe_dump(metadata, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="not accepted"):
        ChapterExpressionStore(project).compose("07")
    assert not (ChapterExpressionStore(project).chapter_dir("07") / "chapter_v001.md").exists()


def test_transition_is_chapter_owned_and_boundary_is_validated(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    assembly = store.compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "text": "At dawn."}})
    assert assembly.transitions[0]["transition_id"] == "t1"
    assert assembly.section_map[1]["kind"] == "transition"
    with pytest.raises(ValueError, match="invalid Scene boundary"):
        store.compose("07", transitions={"bad": {"before_scene": "scene_07_02", "after_scene": "scene_07_03", "text": "Wrong."}})


def test_acceptance_preserves_versions_and_staleness_is_dependency_specific(tmp_path: Path) -> None:
    project, scenes, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    first = store.compose("07")
    store.accept(first.artifact_id, accepted_by="author")
    second = store.compose("07")
    store.accept(second.artifact_id, accepted_by="author")
    assert store.inspect(first.artifact_id).lifecycle is Lifecycle.REPLACED
    assert (store.chapter_dir("07") / "chapter_v001.md").exists()
    changed = scenes[0]
    changed.write_text(changed.read_text(encoding="utf-8").replace("outcome for scene_07_01", "changed outcome"), encoding="utf-8")
    status = store.status(second.artifact_id)
    assert status["freshness"] == "stale"
    assert any(item["scene_id"] == "scene_07_01" for item in status["stale_reasons"])


def test_chapter_expression_status_many_batches_artifact_checks_and_preserves_staleness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, scenes, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    assembly = store.compose("07")
    store.accept(assembly.artifact_id)

    real_status_many = ArtifactStore.status_many
    calls = 0

    def count_status_many(artifact_store, artifacts):
        nonlocal calls
        calls += 1
        return real_status_many(artifact_store, artifacts)

    monkeypatch.setattr(ArtifactStore, "status_many", count_status_many)
    fresh = store.status_many([assembly.artifact_id])[assembly.artifact_id]
    assert calls == 1
    assert fresh["lifecycle"] == Lifecycle.ACCEPTED.value
    assert fresh["health"] == "valid"
    assert fresh["freshness"] == "fresh"

    scenes[0].write_text(
        scenes[0].read_text(encoding="utf-8").replace("outcome for scene_07_01", "changed outcome"),
        encoding="utf-8",
    )
    stale = store.status_many([assembly.artifact_id])[assembly.artifact_id]
    assert calls == 2
    assert stale["freshness"] == "stale"
    assert any(item["scene_id"] == "scene_07_01" for item in stale["stale_reasons"])


def test_clean_export_removes_markers_but_internal_manuscript_keeps_them(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    assembly = store.compose("07")
    clean = store.clean_export(assembly.artifact_id)
    assert "auteur:scene" not in clean
    assert "Prose for scene_07_01." in clean


def test_marker_inspection_maps_marked_text_and_flags_markerless_divergence(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    store.compose("07")
    manuscript = (store.chapter_dir("07") / "chapter_v001.md").read_text(encoding="utf-8")
    assert store.inspect_markers(manuscript)["status"] == "mapped"
    assert store.inspect_markers("Edited chapter without markers.")["status"] == "unresolved_divergence"


def test_divergent_scene_section_requires_chapter_review_acknowledgement(tmp_path: Path) -> None:
    project, scenes, _ = make_project(tmp_path)
    expressions = ExpressionStore(project)
    expressions.generate(scenes[0], "Divergent prose.")
    scene_dir = scenes[0].parent / scenes[0].stem
    accepted = yaml.safe_load((scene_dir / "accepted.yaml").read_text(encoding="utf-8"))
    accepted["lifecycle"] = "accepted"
    accepted["review_state"] = "acknowledged_divergence"
    accepted["reviewed_source"] = accepted.get("source_scene")
    (scene_dir / "accepted.yaml").write_text(yaml.safe_dump(accepted, sort_keys=False), encoding="utf-8")
    candidate_meta = scene_dir / "prose_v001.yaml"
    candidate_meta.write_text(yaml.safe_dump(accepted, sort_keys=False), encoding="utf-8")
    assembly = ChapterExpressionStore(project).compose("07")
    assert assembly.review_state.value == "review_required"
    with pytest.raises(ValueError, match="requires explicit review"):
        ChapterExpressionStore(project).accept(assembly.artifact_id)


def test_transition_manifest_change_stales_assembly_and_event_requires_review(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    transition = {"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "revision": 1, "lifecycle": "accepted", "text": "Mara crossed the hall.", "declared_events": ["new revelation"]}}
    assembly = store.compose("07", transitions=transition)
    assert assembly.review_state.value == "review_required"
    transition["t1"]["text"] = "The archive fell silent."
    store.save_transitions("07", transition)
    status = store.status(assembly.artifact_id)
    assert any(item["code"] == "transition_changed" for item in status["stale_reasons"])


def test_transition_boundary_and_lifecycle_are_validated(tmp_path: Path) -> None:
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    with pytest.raises(ValueError, match="invalid Scene boundary"):
        store.compose("07", transitions={"bad": {"transition_id": "bad", "before_scene": "scene_07_02", "after_scene": "scene_07_03", "text": "Wrong boundary."}})
    assembly = store.compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "lifecycle": "archived", "text": "Old bridge."}})
    assert store.status(assembly.artifact_id)["health"] == "invalid"


def test_strict_marker_inspection_reports_malformed_and_mismatched_markers(tmp_path: Path) -> None:
    report = ChapterExpressionStore(tmp_path).inspect_markers("""<!-- auteur:scene id=scene_01 expression_revision=x -->\nText\n<!-- auteur:end-scene id=scene_02 -->""")
    codes = {finding["code"] for finding in report["findings"]}
    assert "malformed_marker" in codes
    assert "ambiguous_marker" in codes
    assert all("line" in finding and "recommended_action" in finding for finding in report["findings"])


def test_marked_and_markerless_manuscript_reports_are_read_only(tmp_path: Path) -> None:
    project, scenes, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    assembly = store.compose("07")
    manuscript = store.chapter_dir("07") / "external.md"
    original_scene = scenes[0].read_text(encoding="utf-8")
    internal = (store.chapter_dir("07") / "chapter_v001.md").read_text(encoding="utf-8")
    manuscript.write_text(internal.replace("Prose for scene_07_02.", "Edited Scene Two."), encoding="utf-8")
    report = store.inspect_manuscript(manuscript, assembly.artifact_id)
    assert report["modified"][0]["scene_id"] == "scene_07_02"
    manuscript.write_text("Markerless edited manuscript.", encoding="utf-8")
    unresolved = store.inspect_manuscript(manuscript, assembly.artifact_id)
    assert unresolved["status"] == "unresolved_divergence"
    assert scenes[0].read_text(encoding="utf-8") == original_scene


def test_export_and_chapter_comparison_cli(tmp_path: Path, capsys) -> None:
    from auteur.cli import main
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    first = store.compose("07")
    second = store.compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "text": "At dusk."}})
    output = tmp_path / "clean.md"
    assert main(["expression", "export-chapter", first.artifact_id, "--project", str(project), "--output", str(output), "--clean"]) == 0
    assert "auteur:scene" not in output.read_text(encoding="utf-8")
    assert output.read_bytes() == store.clean_export(first.artifact_id).encode("utf-8")
    assert main(["expression", "compare-chapters", first.artifact_id, second.artifact_id, "--project", str(project)]) == 0
    assert "transitions_a" in capsys.readouterr().out


def test_reconciliation_inspection_and_scene_patch_proposal_are_noncanonical(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, scenes, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07")
    manuscript = assembly_store.chapter_dir("07") / "edited.md"
    text = (assembly_store.chapter_dir("07") / "chapter_v001.md").read_text(encoding="utf-8")
    manuscript.write_text(text.replace("Prose for scene_07_01.", "Mara kept the ledger close."), encoding="utf-8")
    before = scenes[0].read_text(encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    assert any(item["classification"] == "modified" for item in report["findings"])
    result = store.propose(report["inspection_id"])
    assert result["proposal_ids"]
    assert scenes[0].read_text(encoding="utf-8") == before


def test_reconciliation_classifies_markerless_cross_boundary_and_missing_sections(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07")
    manuscript = assembly_store.chapter_dir("07") / "markerless.md"
    manuscript.write_text("A rewritten chapter without ownership markers.", encoding="utf-8")
    report = ReconciliationStore(project).inspect(manuscript, assembly.artifact_id)
    assert report["status"] == "unresolved"
    assert any(item["classification"] == "markerless" for item in report["findings"])


def test_reconciliation_clean_and_transition_ownership_have_no_unsourced_noise(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    transition = {"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "text": "At dusk."}}
    assembly = assembly_store.compose("07", transitions=transition)
    manuscript = assembly_store.chapter_dir("07") / "external.md"
    manuscript.write_text(assembly_store._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8"), encoding="utf-8")
    report = ReconciliationStore(project).inspect(manuscript, assembly.artifact_id)
    assert report["status"] == "no_changes"
    assert report["findings"] == []
    assert report["recognized_transitions"][0]["owner"] == "Chapter transition"


def test_markerless_reconciliation_keeps_hierarchical_consequences(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly = ChapterExpressionStore(project).compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "text": "At dusk."}})
    manuscript = tmp_path / "markerless.md"
    manuscript.write_text("No ownership markers.", encoding="utf-8")
    report = ReconciliationStore(project).inspect(manuscript, assembly.artifact_id)
    assert [item["classification"] for item in report["findings"]].count("markerless") == 1
    assert report["primary_finding"]["classification"] == "markerless"
    assert not any(item["classification"] in {"missing", "unsourced"} for item in report["findings"])
    consequences = report["findings"][0]["detail"]["consequences"]
    assert any(item["code"] == "transition_mapping_unavailable" for item in consequences)


def test_reconciliation_normalizes_transition_missing_duplicate_and_revision_errors(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    transition = {"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "revision": 1, "text": "At dusk."}}
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07", transitions=transition)
    path = assembly_store._metadata_path(assembly.artifact_id).with_suffix(".md")
    text = path.read_text(encoding="utf-8")
    start = "<!-- auteur:transition id=t1 revision=1 -->"
    end = "<!-- auteur:end-transition id=t1 -->"
    missing = text.replace(start + "\nAt dusk.\n" + end, "")
    missing_path = tmp_path / "missing.md"
    missing_path.write_text(missing, encoding="utf-8")
    missing_report = ReconciliationStore(project).inspect(missing_path, assembly.artifact_id)
    assert any(item["classification"] == "transition_missing" for item in missing_report["findings"])

    duplicate_path = tmp_path / "duplicate.md"
    duplicate_path.write_text(text.replace(end, end + "\n" + start + "\nAt dusk.\n" + end), encoding="utf-8")
    duplicate_report = ReconciliationStore(project).inspect(duplicate_path, assembly.artifact_id)
    assert any(item["classification"] == "transition_duplicated" for item in duplicate_report["findings"])

    malformed_path = tmp_path / "malformed.md"
    malformed_path.write_text(text.replace(start, "<!-- auteur:transition id=t1 revision=9 -->"), encoding="utf-8")
    malformed_report = ReconciliationStore(project).inspect(malformed_path, assembly.artifact_id)
    assert any(item["classification"] == "transition_malformed" for item in malformed_report["findings"])


def test_reconciliation_scene_change_persists_evidence_and_proposal_deduplicates(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07")
    path = assembly_store._metadata_path(assembly.artifact_id).with_suffix(".md")
    manuscript = tmp_path / "edited.md"
    manuscript.write_text(path.read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Mara kept the ledger close."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    scene = next(item for item in report["findings"] if item["classification"] == "modified")
    assert scene["detail"]["change_metrics"]["classification_reason"]
    result = store.propose(report["inspection_id"])
    assert len(result["proposal_ids"]) == 1
    assert len(store.propose(report["inspection_id"])["proposal_ids"]) == 1


def test_reconciliation_records_structural_review_evidence_for_fact_like_rewrite(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07")
    path = assembly_store._metadata_path(assembly.artifact_id).with_suffix(".md")
    manuscript = tmp_path / "structural.md"
    manuscript.write_text(path.read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Mara discovered the hidden archive and decided to leave."), encoding="utf-8")
    report = ReconciliationStore(project).inspect(manuscript, assembly.artifact_id)
    scene = next(item for item in report["findings"] if item["classification"] == "modified")
    metrics = scene["detail"]["change_metrics"]
    assert metrics["structured_fact_findings"]
    assert "structural review" in metrics["classification_reason"]


def test_reconciliation_cli_creates_and_shows_report(tmp_path: Path, capsys) -> None:
    from auteur.cli import main
    project, _, _ = make_project(tmp_path)
    assembly = ChapterExpressionStore(project).compose("07")
    manuscript = tmp_path / "edited.md"
    manuscript.write_text("No markers; manual mapping required.", encoding="utf-8")
    assert main(["expression", "reconcile", "inspect", str(manuscript), "--against", assembly.artifact_id, "--project", str(project)]) == 0
    output = capsys.readouterr().out
    assert "Chapter change review" in output
    report = next(project.glob("chapters/07/expression/reconciliation/inspections/*.yaml"))
    import yaml as _yaml
    inspection = _yaml.safe_load(report.read_text(encoding="utf-8"))
    assert main(["expression", "reconcile", "show", inspection["inspection_id"], "--project", str(project)]) == 0
    assert "unresolved" in capsys.readouterr().out


def test_reconciliation_application_plan_is_ready_and_noncanonical(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    assembly = store.compose("07")
    manuscript = store.chapter_dir("07") / "edited.md"
    manuscript.write_text((store._metadata_path(assembly.artifact_id).with_suffix(".md")).read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Edited prose."), encoding="utf-8")
    reconcile = ReconciliationStore(project)
    report = reconcile.inspect(manuscript, assembly.artifact_id)
    proposals = reconcile.propose(report["inspection_id"])
    plan = reconcile.plan(report["inspection_id"], proposals["proposal_ids"])
    assert plan["readiness"] == "ready"
    assert plan["planned_outputs"][0]["output_type"] == "scene_expression_candidate"
    assert plan["recomposition_preview"]["canonical"] is False
    assert not (project / "chapters/07/expression/scenes").exists()


def test_reconciliation_application_plan_rejects_duplicate_and_stale_selection(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    store = ChapterExpressionStore(project)
    assembly = store.compose("07")
    manuscript = store.chapter_dir("07") / "edited.md"
    manuscript.write_text((store._metadata_path(assembly.artifact_id).with_suffix(".md")).read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Edited prose."), encoding="utf-8")
    reconcile = ReconciliationStore(project)
    report = reconcile.inspect(manuscript, assembly.artifact_id)
    proposal_id = reconcile.propose(report["inspection_id"])["proposal_ids"][0]
    scenes_path = project / "chapters/07/scenes/scene_07_01.yaml"
    ExpressionStore(project).generate(scenes_path, "New accepted prose.")
    ExpressionStore(project).accept("scene_07_01:prose_v002")
    plan = reconcile.plan(report["inspection_id"], [proposal_id, proposal_id])
    assert plan["readiness"] in {"conflicted", "stale"}
    assert any(item["conflict_code"] == "duplicate_proposal_selection" for item in plan["conflicts"])
    assert any(item["classification"] == "stale" for item in plan["freshness_results"])


def test_reconciliation_publication_creates_unaccepted_candidates_and_chapter(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07")
    manuscript = assembly_store.chapter_dir("07") / "edited.md"
    manuscript.write_text(assembly_store._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Published wording."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposal = store.propose(report["inspection_id"])["proposal_ids"][0]
    plan = store.plan(report["inspection_id"], [proposal])
    publication = store.publish(plan["application_set_id"])
    assert publication["status"] == "published"
    candidate = project / "chapters/07/scenes/scene_07_01/prose_v002.yaml"
    metadata = yaml.safe_load(candidate.read_text(encoding="utf-8"))
    assert metadata["lifecycle"] == "proposed"
    assert metadata["authority"] == "draft"
    chapter = yaml.safe_load((assembly_store._metadata_path(publication["chapter_expression"])).read_text(encoding="utf-8"))
    assert chapter["lifecycle"] == "proposed"
    assert chapter["transformation"]["id"] == "expression.publish_application"


def test_reconciliation_publication_rolls_back_candidates_on_composition_failure(tmp_path: Path, monkeypatch) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assembly_store = ChapterExpressionStore(project)
    assembly = assembly_store.compose("07")
    manuscript = assembly_store.chapter_dir("07") / "edited.md"
    manuscript.write_text(assembly_store._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Published wording."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposal = store.propose(report["inspection_id"])["proposal_ids"][0]
    plan = store.plan(report["inspection_id"], [proposal])
    monkeypatch.setattr(store.composition, "compose", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("simulated filesystem failure")))
    with pytest.raises(RuntimeError, match="simulated filesystem failure"):
        store.publish(plan["application_set_id"])
    assert not list(project.glob("chapters/07/scenes/scene_07_01/prose_v002.yaml"))
    assert not list(project.glob("chapters/07/expression/transition_candidates/*"))


def test_mixed_publication_preserves_transition_identity_and_boundary(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assemblies = ChapterExpressionStore(project)
    assembly = assemblies.compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "revision": 1, "text": "At dawn."}})
    manuscript = assemblies.chapter_dir("07") / "edited.md"
    manuscript.write_text(assemblies._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Published wording.").replace("At dawn.", "At dusk."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposal_ids = store.propose(report["inspection_id"])["proposal_ids"]
    plan = store.plan(report["inspection_id"], proposal_ids)
    publication = store.publish(plan["application_set_id"])
    transition = yaml.safe_load((project / "chapters/07/expression/transition_candidates/t1_v002.yaml").read_text(encoding="utf-8"))
    assert transition["transition_id"] == "t1"
    assert transition["boundary"] == {"before_scene": "scene_07_02", "after_scene": "scene_07_01"}
    chapter = yaml.safe_load(assemblies._metadata_path(publication["chapter_expression"]).read_text(encoding="utf-8"))
    published_transition = next(item for item in chapter["transitions"] if item["transition_id"] == "t1")
    assert published_transition["before_scene"] == "scene_07_02"
    assert published_transition["after_scene"] == "scene_07_01"
    assert chapter["lifecycle"] == "proposed"


def test_publication_revalidates_stale_scene_plan_before_staging(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import PublicationRejected, ReconciliationStore
    project, scenes, _ = make_project(tmp_path)
    assemblies = ChapterExpressionStore(project)
    assembly = assemblies.compose("07")
    manuscript = assemblies.chapter_dir("07") / "edited.md"
    manuscript.write_text(assemblies._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Edited."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposal_id = store.propose(report["inspection_id"])["proposal_ids"][0]
    plan = store.plan(report["inspection_id"], [proposal_id])
    ExpressionStore(project).generate(scenes[0], "New accepted source.")
    ExpressionStore(project).accept("scene_07_01:prose_v002")
    with pytest.raises(PublicationRejected) as error:
        store.publish(plan["application_set_id"])
    assert error.value.result["status"] == "rejected_stale"
    assert any(item["code"] == "TARGET_REVISION_CHANGED" for item in error.value.result["stale_reasons"])
    assert plan["planned_readiness"]["status"] == "ready"
    assert not (project / "chapters/07/scenes/scene_07_01/prose_v003.yaml").exists()
    assert not list((project / "chapters/07/expression/reconciliation/publications").glob("*"))


def test_publication_candidate_decisions_are_independent(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assemblies = ChapterExpressionStore(project)
    assembly = assemblies.compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "revision": 1, "text": "At dawn."}})
    manuscript = assemblies.chapter_dir("07") / "edited.md"
    manuscript.write_text(assemblies._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Edited.").replace("At dawn.", "At dusk."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposals = store.propose(report["inspection_id"])
    plan = store.plan(report["inspection_id"], proposals["proposal_ids"])
    publication = store.publish(plan["application_set_id"])
    candidates = store.review(publication["publication_id"])["candidates"]
    scene = next(item for item in candidates if item["candidate_type"] == "scene")
    decision = store.decide(scene["candidate_id"], "accepted", decided_by="author")
    summary = store.review(publication["publication_id"])
    assert decision["result"]["accepted_pointer_changed"] is True
    assert next(item for item in summary["candidates"] if item["candidate_type"] == "transition")["status"] == "pending"
    assert summary["status"] == "partially_decided"


def test_recompose_uses_current_accepted_sources_only(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assemblies = ChapterExpressionStore(project)
    assembly = assemblies.compose("07", transitions={"t1": {"transition_id": "t1", "before_scene": "scene_07_02", "after_scene": "scene_07_01", "revision": 1, "text": "At dawn."}})
    manuscript = assemblies.chapter_dir("07") / "edited.md"
    manuscript.write_text(assemblies._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Edited.").replace("At dawn.", "At dusk."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposals = store.propose(report["inspection_id"])
    plan = store.plan(report["inspection_id"], proposals["proposal_ids"])
    publication = store.publish(plan["application_set_id"])
    scene = next(item for item in store.review(publication["publication_id"])["candidates"] if item["candidate_type"] == "scene")
    store.decide(scene["candidate_id"], "accepted", decided_by="author")
    result = store.recompose(publication["publication_id"])
    recomposed = assemblies.inspect(result["chapter_expression"])
    assert result["status"] == "recomposed"
    assert result["canonical"] is False
    assert recomposed.transformation["id"] == "expression.recompose_after_reconciliation"
    assert next(item for item in recomposed.source_scenes if item["scene_id"] == "scene_07_01")["expression_revision"] == 2
    assert recomposed.transitions[0]["revision"] == 1


def test_recomposed_chapter_acceptance_and_reconciliation_completion_are_explicit(tmp_path: Path) -> None:
    from auteur.expression.reconciliation import ReconciliationStore
    project, _, _ = make_project(tmp_path)
    assemblies = ChapterExpressionStore(project)
    assembly = assemblies.compose("07")
    manuscript = assemblies.chapter_dir("07") / "edited.md"
    manuscript.write_text(assemblies._metadata_path(assembly.artifact_id).with_suffix(".md").read_text(encoding="utf-8").replace("Prose for scene_07_01.", "Edited."), encoding="utf-8")
    store = ReconciliationStore(project)
    report = store.inspect(manuscript, assembly.artifact_id)
    proposals = store.propose(report["inspection_id"])
    plan = store.plan(report["inspection_id"], proposals["proposal_ids"])
    publication = store.publish(plan["application_set_id"])
    scene = next(item for item in store.review(publication["publication_id"])["candidates"] if item["candidate_type"] == "scene")
    store.decide(scene["candidate_id"], "accepted", decided_by="author")
    recomposed = store.recompose(publication["publication_id"])
    accepted = store.accept_recomposed_chapter(publication["publication_id"], recomposed["chapter_expression"], accepted_by="author")
    assert accepted["canonical"] is True
    completion = store.complete(publication["publication_id"], "partially_reconciled", completed_by="author", rationale="Some external edits remain.")
    assert completion["completion_status"] == "partially_reconciled"
