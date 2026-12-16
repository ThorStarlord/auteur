from pathlib import Path

from auteur.expression.book import BookExpressionStore
from auteur.expression.book_reconciliation import BookManuscriptParser, BookReconciliationStore


def make_book(tmp_path: Path) -> tuple[Path, str]:
    project = tmp_path / "project"
    project.mkdir(parents=True, exist_ok=True)
    from conftest import copy_bootstrap_template as _cbt
    _cbt(project)
    book = BookExpressionStore(project).compose(
        ["chapter_01", "chapter_02"], title="The Lantern at Low Water"
    )
    return project, book["book_expression_id"]


def test_book_parser_keeps_chapter_title_markers_inside_chapter_ownership() -> None:
    manuscript = """<!-- auteur:chapter id=chapter_07 expression_revision=2 -->
<!-- auteur:chapter-title id=chapter_07 -->
# The Column
<!-- auteur:end-chapter-title id=chapter_07 -->
<!-- auteur:scene id=scene_07_01 expression_revision=1 -->
The accepted Scene prose.
<!-- auteur:end-scene id=scene_07_01 -->
<!-- auteur:end-chapter id=chapter_07 -->
"""

    parsed = BookManuscriptParser().parse(manuscript)

    assert parsed["findings"] == []
    assert parsed["chapters"][0]["text"].startswith(
        "<!-- auteur:chapter-title id=chapter_07 -->\n# The Column\n"
    )
    assert "<!-- auteur:scene id=scene_07_01 expression_revision=1 -->" in parsed["chapters"][0]["text"]


def test_marked_unchanged_book_has_no_findings_and_markerless_is_unresolved(tmp_path: Path) -> None:
    project, book_id = make_book(tmp_path)
    store = BookReconciliationStore(project)
    manuscript = project / "book" / "expression" / "book_v001.md"
    unchanged = store.inspect(manuscript, book_id)
    assert unchanged["status"] == "no_changes"
    markerless = project / "markerless.md"
    markerless.write_text("Plain manuscript text.", encoding="utf-8")
    result = store.inspect(markerless, book_id)
    assert result["status"] == "unresolved"
    assert [item["classification"] for item in result["unresolved_findings"]] == ["markerless"]


def test_independent_edits_in_multiple_chapters_route_to_their_owners(tmp_path: Path) -> None:
    project, book_id = make_book(tmp_path)
    store = BookReconciliationStore(project)
    source = project / "book" / "expression" / "book_v001.md"
    manuscript = source.read_text(encoding="utf-8")
    for chapter_id, revision in (
        ("chapter_01", "A distinct Chapter One working addition."),
        ("chapter_02", "A distinct Chapter Two working addition."),
    ):
        closing_marker = f"<!-- auteur:end-chapter id={chapter_id} -->"
        assert closing_marker in manuscript
        manuscript = manuscript.replace(
            closing_marker, f"{revision}\n\n{closing_marker}", 1
        )
    candidate = project / "independent-chapter-edits.md"
    candidate.write_text(manuscript, encoding="utf-8")

    inspection = store.inspect(candidate, book_id)

    assert inspection["status"] == "changed"
    assert {item["chapter_id"] for item in inspection["chapter_findings"]} == {
        "chapter_01",
        "chapter_02",
    }
    assert inspection["unresolved_findings"] == []
    routed = store.route(inspection["inspection_id"])
    assert routed["status"] == "routed"
    assert {item["chapter_id"] for item in routed["chapter_routes"]} == {
        "chapter_01",
        "chapter_02",
    }


def test_recomposition_uses_the_book_title_once_when_first_chapter_matches(tmp_path: Path) -> None:
    project, _ = make_book(tmp_path)
    books = BookExpressionStore(project)
    first_chapter = books._accepted_chapter("chapter_01")
    chapter_text = books._chapter_text(first_chapter)
    chapter_title = next(line[2:].strip() for line in chapter_text.splitlines() if line.startswith("# "))
    recomposed = {
        "title_rendering": chapter_title,
        "separator": "---",
        "chapters": [{"chapter_id": "chapter_01", "accepted_revision": 1}],
    }

    rendered = BookReconciliationStore(project)._render_recomposition_text(recomposed)

    assert rendered.count(f"# {chapter_title}") == 1


def test_inspection_does_not_treat_book_owned_title_as_chapter_edit(tmp_path: Path) -> None:
    project, _ = make_book(tmp_path)
    books = BookExpressionStore(project)
    first_chapter = books._accepted_chapter("chapter_01")
    chapter_text = books._chapter_text(first_chapter)
    chapter_title = next(
        line[2:].strip() for line in chapter_text.splitlines() if line.startswith("# ")
    )
    book = books.compose(["chapter_01"], title=chapter_title)

    inspection = BookReconciliationStore(project).inspect(
        books._path(book["revision"], "md"), book["book_expression_id"]
    )

    assert inspection["status"] == "no_changes"
    assert inspection["chapter_findings"] == []


def test_recomposition_comparison_uses_book_owned_title_for_first_chapter(tmp_path: Path) -> None:
    project, _ = make_book(tmp_path)
    books = BookExpressionStore(project)
    first_chapter = books._accepted_chapter("chapter_01")
    chapter_text = books._chapter_text(first_chapter)
    chapter_title = next(
        line[2:].strip() for line in chapter_text.splitlines() if line.startswith("# ")
    )
    book = books.compose(["chapter_01"], title=chapter_title)
    books.accept(book["book_expression_id"], accepted_by="simulated-author")
    manuscript = books._path(book["revision"], "md")
    reconciliation = BookReconciliationStore(project)

    inspection = reconciliation.inspect(manuscript, book["book_expression_id"])
    reconciliation.route(inspection["inspection_id"])
    plan = reconciliation.plan(inspection["inspection_id"], [])
    publication = reconciliation.publish(plan["plan_id"])
    ready, recomposed = reconciliation.recompose_book_from_accepted_sources(
        publication["publication_id"]
    )
    assert ready
    compared, report = reconciliation.compare_book_recomposition(
        recomposed["recomposition_id"], manuscript
    )

    assert compared
    assert report["summary"]["exact_match"] is True
    assert report["summary"]["residual_counts"] == {
        "exact_match": 3,
        "book_owned_residual": 0,
        "chapter_owned_residual": 0,
        "structural_residual": 0,
        "marker_residual": 0,
        "unresolved_residual": 0,
    }


def test_separator_edit_creates_book_proposal_without_canonical_mutation(tmp_path: Path) -> None:
    project, book_id = make_book(tmp_path)
    book_path = project / "book" / "expression" / "book_v001.md"
    original = book_path.read_text(encoding="utf-8")
    edited = project / "edited.md"
    edited.write_text(original.replace("\n---\n", "\n***\n"), encoding="utf-8")
    store = BookReconciliationStore(project)
    inspection = store.inspect(edited, book_id)
    assert inspection["book_findings"][0]["classification"] == "separator_changed"
    routed = store.route(inspection["inspection_id"])
    assert routed["status"] == "routed"
    assert len(routed["book_proposals"]) == 1
    assert book_path.read_text(encoding="utf-8") == original


def test_title_edit_creates_book_proposal_without_canonical_mutation(tmp_path: Path) -> None:
    project, book_id = make_book(tmp_path)
    book_path = project / "book" / "expression" / "book_v001.md"
    original = book_path.read_text(encoding="utf-8")
    edited = project / "edited.md"
    edited.write_text(original.replace("# The Lantern at Low Water", "# The Bowl Under the Lamp", 1), encoding="utf-8")

    store = BookReconciliationStore(project)
    inspection = store.inspect(edited, book_id)

    assert inspection["status"] == "changed"
    assert inspection["book_findings"] == [
        {
            "finding_id": "book:title",
            "owner": "book_expression",
            "target_id": "book_01",
            "classification": "title_changed",
            "source_revision": 1,
            "source_hash": inspection["book_content_hash"],
            "original_text": "The Lantern at Low Water",
            "edited_text": "The Bowl Under the Lamp",
            "recommended_proposal": "book_title_change_proposal",
        }
    ]

    routed = store.route(inspection["inspection_id"])

    assert routed["status"] == "routed"
    assert len(routed["book_proposals"]) == 1
    proposal = store._load_proposal(routed["book_proposals"][0])
    assert proposal["proposal_type"] == "book_title_change_proposal"
    assert proposal["original"] == "The Lantern at Low Water"
    assert proposal["proposed"] == "The Bowl Under the Lamp"
    assert book_path.read_text(encoding="utf-8") == original


def test_stale_book_blocks_routing(tmp_path: Path) -> None:
    project, book_id = make_book(tmp_path)
    manuscript = project / "book" / "expression" / "book_v001.md"
    inspection = BookReconciliationStore(project).inspect(manuscript, book_id)
    chapter_store = __import__("auteur.expression.composition", fromlist=["ChapterExpressionStore"]).ChapterExpressionStore(project)
    revised = chapter_store.compose("chapter_01")
    chapter_store.accept(revised.artifact_id)
    routed = BookReconciliationStore(project).route(inspection["inspection_id"])
    assert routed["status"] == "stale"
    assert not list((project / "book" / "expression" / "reconciliation" / "routing").glob("*"))
