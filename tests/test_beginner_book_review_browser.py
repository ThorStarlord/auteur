"""The recommended Book review action opens a clean accepted Book copy."""
from __future__ import annotations

import hashlib
from pathlib import Path

from playwright.sync_api import sync_playwright

from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.expression.book import BookExpressionStore
from auteur.expression.composition import ChapterExpressionStore
from conftest import copy_bootstrap_template


def _completed_book_project(root: Path) -> tuple[str, Path, list[str]]:
    copy_bootstrap_template(root)
    app = BeginnerWorkspaceApplication(root, "book-review-workspace")
    app.create_workspace(
        command_id="create-book-review-workspace",
        project_id="book-review-project",
        premise="Two neighbors compare the records they kept after a shared crossing.",
    )
    book_store = BookExpressionStore(root)
    manifest = book_store.compose(["chapter_01", "chapter_02"], title="The Two Shores")
    book_store.accept(manifest["book_expression_id"])

    chapters = ChapterExpressionStore(root)
    accepted_chapters = []
    for index, reference in enumerate(manifest["chapters"], start=1):
        chapter_root = root / "chapters" / f"{index:02d}"
        chapter_root.mkdir(parents=True, exist_ok=True)
        prose = chapters.clean_export(reference["chapter_expression_id"])
        accepted_chapters.append(prose)
        (chapter_root / "final.md").write_text(prose, encoding="utf-8")
        (chapter_root / "draft_v1.md").write_text(prose, encoding="utf-8")

    (root / "blueprint.yaml").write_text(
        "structure:\n  estimated_chapters: 2\n", encoding="utf-8",
    )
    return app.workspace_id, root / "book" / "expression" / "accepted.yaml", accepted_chapters


def test_review_book_download_uses_fresh_accepted_book_without_mutating_it(tmp_path) -> None:
    workspace_id, accepted_pointer, accepted_chapters = _completed_book_project(tmp_path)
    pointer_before = accepted_pointer.read_bytes()
    book_files_before = sorted(
        path.relative_to(tmp_path).as_posix()
        for path in (tmp_path / "book" / "expression").rglob("*")
        if path.is_file()
    )
    pointer_hash = hashlib.sha256(pointer_before).hexdigest()

    server = BeginnerWorkspaceServer(tmp_path, port=0)
    thread = server.start_in_thread()
    page_errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page(accept_downloads=True)
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(
                f"http://127.0.0.1:{server.port}/index.html?workspace={workspace_id}",
                wait_until="networkidle",
            )
            page.wait_for_function(
                "document.querySelector('#book-next-story-action').textContent.trim() === 'Review your Book'",
                timeout=15000,
            )
            review_button = page.get_by_role("button", name="Download a copy to review")
            assert review_button.is_visible()

            with page.expect_download(timeout=15000) as download_info:
                review_button.click()
            download = download_info.value
            assert download.suggested_filename == "accepted-book-v001-review.md"
            downloaded = Path(download.path()).read_text(encoding="utf-8")
            assert downloaded.startswith("# The Two Shores\n")
            assert "<!-- auteur:" not in downloaded
            assert all(chapter.strip() in downloaded for chapter in accepted_chapters)
            page.wait_for_function(
                "document.querySelector('#book-review-copy-status').textContent === 'Clean accepted Book downloaded for review. No story state changed.'",
                timeout=5000,
            )
            assert page.locator("#book-review-copy-status").inner_text() == (
                "Clean accepted Book downloaded for review. No story state changed."
            )
            assert not page_errors, page_errors
            browser.close()
    finally:
        server.stop()
        thread.join(timeout=5)
        assert not thread.is_alive()

    assert accepted_pointer.read_bytes() == pointer_before
    assert hashlib.sha256(accepted_pointer.read_bytes()).hexdigest() == pointer_hash
    assert sorted(
        path.relative_to(tmp_path).as_posix()
        for path in (tmp_path / "book" / "expression").rglob("*")
        if path.is_file()
    ) == book_files_before
