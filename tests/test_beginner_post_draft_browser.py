import hashlib
import json
from pathlib import Path
import os

from playwright.sync_api import sync_playwright

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.blueprint import StoryBlueprint
from auteur.project import Project


def test_browser_exposes_post_draft_actions_without_direct_canonical_write() -> None:
    html = Path("src/auteur/beginner/browser/index.html").read_text(encoding="utf-8")
    app = Path("src/auteur/beginner/browser/app.js").read_text(encoding="utf-8")
    server = Path("src/auteur/beginner/server.py").read_text(encoding="utf-8")

    assert 'id="post-draft-review"' in html
    assert 'id="post-draft-run-review"' in html
    assert "Sends this Working draft" in html
    assert "configured provider to run Auteur's Chapter critics" in html
    assert "Recommended next step" in html
    assert "accept-latest-draft" in app
    assert "revision-handoff" in app
    assert "draft-chapter-1" in app
    assert '"draft-chapter-1": "draft_chapter_one"' in server
    assert "auteur draft <project> 1" not in app
    assert "Revising Chapter" in app
    assert 'method: "POST"' in app
    assert "candidate_sha256: evidence.dataset.candidateSha256" in app
    assert "window.confirm" in app
    assert "write_final" not in app

def test_browser_reconciliation_bridge_keeps_author_choice_explicit() -> None:
    html = Path("src/auteur/beginner/browser/index.html").read_text(encoding="utf-8")
    app = Path("src/auteur/beginner/browser/app.js").read_text(encoding="utf-8")
    server = Path("src/auteur/beginner/server.py").read_text(encoding="utf-8")

    assert 'id="post-draft-reconcile"' in html
    assert "Keep draft &amp; update story" in html
    assert "Keep as intentional divergence" in html
    assert "Revise to match plan" in html
    assert "/reconcile-new-elements" in app
    assert "prepare_creative_divergence_resolution" in server
    assert "write_final" not in app


def test_accepted_chapter_with_stale_review_keeps_acceptance_and_next_action_clear(tmp_path) -> None:
    blueprint_path = Path(__file__).resolve().parents[1] / "examples" / "sample_blueprint.yaml"
    project = Project.init(tmp_path / "project", StoryBlueprint.from_yaml(blueprint_path))
    project.bible.save()
    chapter = project.chapter_dir(4)
    chapter.mkdir(parents=True, exist_ok=True)
    prose = "The accepted Chapter remains unchanged."
    draft = chapter / "draft_v1.md"
    final = chapter / "final.md"
    draft.write_text(prose, encoding="utf-8")
    final.write_text(prose, encoding="utf-8")
    (chapter / "draft_v1.meta.json").write_text(
        json.dumps({
            "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "upstream_fingerprint": "0" * 64,
        }),
        encoding="utf-8",
    )
    (chapter / "validation_v1.json").write_text(
        json.dumps({"findings": []}),
        encoding="utf-8",
    )
    expected_draft = draft.read_bytes()
    expected_final = final.read_bytes()

    server = BeginnerWorkspaceServer(project.path, port=0)
    thread = server.start_in_thread()
    with sync_playwright() as playwright:
        options = {"headless": True, "args": ["--no-sandbox"]}
        if os.environ.get("CHROMIUM_PATH"):
            options["executable_path"] = os.environ["CHROMIUM_PATH"]
        browser = playwright.chromium.launch(**options)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            page.goto(
                f"http://127.0.0.1:{server.port}/beginner.html?chapter=4",
                wait_until="domcontentloaded",
            )
            page.wait_for_function(
                "document.querySelector('#post-draft-review') && "
                "!document.querySelector('#post-draft-review').hidden && "
                "document.querySelector('#post-draft-next-action').textContent.includes('Chapter 5')"
            )

            assert page.locator("#post-draft-status").inner_text() == "Chapter 4 · accepted"
            assert page.locator("#post-draft-next-action").inner_text() == (
                "Re-orient the story and plan Chapter 5."
            )
            evidence = page.locator("#post-draft-evidence").inner_text()
            assert "prepared against an older story plan" in evidence
            assert "Accepted Chapter preserved." in evidence
            assert "acceptance remains unchanged" in evidence
            assert page.locator("#post-draft-run-review").is_hidden()
            assert page.locator("#post-draft-accept").is_hidden()
            assert page.locator("#post-draft-revise").is_hidden()
            assert page.locator("#post-draft-plan-next").is_visible()
            assert errors == []
            assert draft.read_bytes() == expected_draft
            assert final.read_bytes() == expected_final
        finally:
            browser.close()
            server.stop()
            thread.join(timeout=2)
            assert not thread.is_alive()



def test_coding_agent_critics_retry_and_reopen_without_accepting(tmp_path) -> None:
    from playwright.sync_api import expect

    from auteur.host_agent import HostAgentRequest, build_host_agent_response
    from test_beginner_post_draft_server import _review_project

    project, draft = _review_project(tmp_path)
    original = draft.read_bytes()
    server = BeginnerWorkspaceServer(project.path, port=0)
    thread = server.start_in_thread()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH"), args=["--no-sandbox"]
            )
            page = browser.new_page()
            page.set_default_timeout(5000)
            page.goto(f"http://127.0.0.1:{server.port}/beginner.html?chapter=1")
            prepare = page.locator("#critic-prepare")
            prepare.click()
            expect(page.locator("#critic-response")).to_be_visible(timeout=15000)
            request = HostAgentRequest(**json.loads(page.locator("#critic-request").input_value()))
            answer = page.locator("#critic-response")
            submit = page.locator("#critic-submit")
            status = page.locator("#critic-status")
            answer.fill(json.dumps({"request_sha256": "0" * 64}))
            submit.click()
            expect(status).to_contain_text("different request")
            bad = build_host_agent_response(request, "{}").model_dump()
            answer.fill(json.dumps(bad))
            submit.click()
            expect(status).to_contain_text("contract")
            expect(answer).to_have_value(json.dumps(bad))
            assert not draft.with_name("validation_v1.json").exists()
            response = build_host_agent_response(request, json.dumps({"responses": [
                {"critic": name, "text": "findings: []"}
                for name in ("contract", "arc", "tension", "slop", "theme")
            ]}))
            answer.fill(json.dumps(response.model_dump()))
            submit.click()
            expect(page.locator("#post-draft-evidence")).to_contain_text("Review complete")
            page.reload()
            expect(page.locator("#post-draft-evidence")).to_contain_text("Review complete")
            expect(prepare).to_be_hidden()
            assert draft.read_bytes() == original
            assert draft.with_name("validation_v1.json").exists()
            assert not draft.with_name("final.md").exists()
            browser.close()
    finally:
        server.stop()
        thread.join(timeout=5)
