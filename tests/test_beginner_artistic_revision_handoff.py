from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest

from auteur.beginner.chapter_generation import complete_chapter_generation
from auteur.beginner.chapter_planning import (
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
    project_chapter_planning,
)
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.host_agent import build_host_agent_response, load_host_agent_request
from auteur.project import Project

from tests.test_beginner_chapter_n_planning import _chapter_two_plan, _project

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright


def test_served_artistic_revision_preserves_selected_working_source(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    plan = prepare_chapter_plan(root, 2, command_id="browser-artistic-revision-plan")
    plan_request = load_host_agent_request(plan.request_path)
    plan_response = build_host_agent_response(plan_request, _chapter_two_plan())
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="browser-artistic-revision-plan",
        response_payload=plan_response.model_dump(),
    )
    accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="browser-artistic-revision-accept-plan",
    )
    initial_draft = "Mara tests the copied mark and keeps her conclusion provisional."
    Project.load(root).write_draft(2, 1, initial_draft)
    source = root / "chapters" / "02" / "draft_v1.md"
    warning = "Let the date narrow what Mara can claim."
    ignored = "Resolve the ledger mystery immediately."
    source.with_name("validation_v1.json").write_text(
        json.dumps({"findings": [
            {"severity": "warning", "message": warning},
            {"severity": "warning", "message": ignored},
        ]}),
        encoding="utf-8",
    )
    planning = project_chapter_planning(root, 2)
    expressions = planning["context"]["author_context"]["accepted_expression"]
    assert expressions
    selected_ref = expressions[0]["source_ref"]
    selected_passage = expressions[0]["text"]

    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    page_errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser_options = {"headless": True, "args": ["--no-sandbox"]}
            if os.environ.get("CHROMIUM_PATH"):
                browser_options["executable_path"] = os.environ["CHROMIUM_PATH"]
            browser = playwright.chromium.launch(**browser_options)
            page = browser.new_page()
            page.set_default_timeout(45000)
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            try:
                page.goto(f"http://127.0.0.1:{server.port}/beginner.html?chapter=2")
                page.locator("#artistic-revision-panel").wait_for(state="visible")
                page.locator(f'[data-artistic-expression-ref="{selected_ref}"]').check()
                artistic_goal = "Carry the earlier trust in Mara's restraint into this test without resolving the ledger's uncertain cause."
                aim = page.locator("#artistic-revision-goal")
                page.locator("#post-draft-revise").click()
                assert aim.evaluate("element => document.activeElement === element")
                assert aim.input_value() == ""
                aim.fill(artistic_goal)
                page.locator("#revision-feedback button").first.click()
                assert aim.input_value() == artistic_goal + "\n" + warning
                original = source.read_bytes()
                source.write_text("Changed while reading", encoding="utf-8")
                page.locator("#artistic-revision-prepare").click()
                page.get_by_text("draft changed").wait_for(timeout=45000)
                assert not page.locator("#artistic-revision-handoff textarea").count()
                source.write_bytes(original)
                page.locator("#artistic-revision-prepare").click()
                page.locator("#artistic-revision-handoff .chapter-agent-handoff").wait_for(state="visible")

                instructions = page.locator("#artistic-revision-handoff textarea").input_value()
                request_path = re.search(r"Request file: ([^\r\n]+)", instructions).group(1)
                command_id = re.search(r"--command-id \"([^\"]+)\"", instructions).group(1)
                request = load_host_agent_request(root / request_path)
                assert request.role == "chapter_generation"
                assert selected_ref in request.user
                # The host request carries author_context as pretty JSON, so
                # passage line breaks are escaped within that projection.
                assert selected_passage.splitlines()[1] in request.user
                assert artistic_goal in request.user
                assert warning in request.user
                assert ignored not in request.user
                assert initial_draft in request.user
                source_path = root / "chapters" / "02" / "draft_v1.md"
                source_before = source_path.read_bytes()

                response = build_host_agent_response(
                    request,
                    "Mara aligned the copies, then left the writer's name open. The date narrowed what she could claim, not whom she could blame.",
                    runtime="browser-test",
                    model="fixture",
                )
                completed = complete_chapter_generation(
                    root,
                    2,
                    command_id=command_id,
                    response_payload=response.model_dump(),
                )
                assert completed.draft_version == 2
                assert source_path.read_bytes() == source_before
                assert not (root / "chapters" / "02" / "final.md").exists()

                page.locator("#artistic-revision-handoff [data-next-chapter-action='check-revision']").click()
                page.get_by_text("Mara aligned the copies", exact=False).wait_for(state="visible")
                page.wait_for_function(
                    "() => document.querySelector('#status-line').textContent.includes("
                    "'Working revision v2 is ready for review')"
                )
                assert page.locator("#post-draft-plan-next").is_hidden()
                assert "Working revision v2 is ready for review" in page.locator("#status-line").inner_text()
                assert aim.input_value() == ""
                page.reload()
                comparison = page.locator("#revision-comparison")
                comparison.locator("summary").click(timeout=45000)
                assert initial_draft in comparison.inner_text()
                assert warning in comparison.inner_text()
                assert ignored not in comparison.inner_text()
                source.write_text("Unrelated replacement", encoding="utf-8")
                page.reload()
                page.locator("#post-draft-evidence .draft-prose").first.wait_for()
                assert not comparison.count()
                assert not (root / "chapters" / "02" / "final.md").exists()
                assert page_errors == []
            finally:
                page.close()
                browser.close()
    finally:
        server.stop()
        thread.join(timeout=5)
