"""Exercise Beginner's clipboard actions with isolated handoff elements in Node."""

import shutil
import subprocess
from pathlib import Path

import pytest


BROWSER = Path(__file__).resolve().parents[1] / "src/auteur/beginner/browser"


def test_copy_request_paths_and_full_instructions():
    node = shutil.which("node")
    if not node:
        pytest.skip("node unavailable")
    html = (BROWSER / "index.html").read_text(encoding="utf-8")
    assert 'id="scene-realization-copy-path"' in html
    assert 'id="scene-realization-copy-message"' in html
    subprocess.run([node, "-e", SCRIPT], cwd=BROWSER, check=True)


SCRIPT = r"""
const assert = require("node:assert/strict");
const src = require("node:fs").readFileSync("app.js", "utf8");
const elements = {};
const $ = id => elements[id] ??= {addEventListener(event, fn) { this.click = fn; }};
const writes = [];
const navigator = {clipboard: {writeText: async text => writes.push(text)}};
function extract(name) {
  const start = src.indexOf("function " + name + "(");
  assert.ok(start > 0);
  return src.slice(start, src.indexOf("\n  }", start) + 4);
}
const start = src.indexOf('$("scene-realization-copy-path").addEventListener');
const bind = src.slice(start, src.indexOf('$("scene-realization-review-response").addEventListener', start));
const setup = ["escapeHtml", "setStatus", "copySceneRealizationMessage",
               "nextChapterHandoffHtml", "handleNextChapterAction"].map(extract).join("\n");
const api = Function("$", "navigator", setup + "\nasync " + extract("copyRequestPath") +
  "\n" + bind + "\nreturn {nextChapterHandoffHtml, handleNextChapterAction};")($, navigator);

(async () => {
  const path = "Stories & é/<1>/request.json";
  const handoff = {chapter_index:3, request_path:path, response_path:"answer.json",
                   request_sha256:"hash", command_id:"cmd"};
  const plan = api.nextChapterHandoffHtml(handoff, "plan");
  assert.match(plan, /data-request-path>Stories &amp; é\/&lt;1&gt;\/request.json/);
  assert.match(plan, /copy-request-path/);
  assert.match(plan, /copy-handoff/);
  assert.doesNotMatch(api.nextChapterHandoffHtml(handoff, "draft"), /copy-request-path/);
  const value = plan.match(/<textarea[^>]*>([\s\S]*?)<\/textarea>/)[1];
  assert.ok(value.includes("answer.json") && value.includes("hash"));
  function click(action) {
    api.handleNextChapterAction({
      getAttribute: key => key === "data-chapter" ? "3" : action,
      closest: () => ({querySelector: key => key === "[data-request-path]" ?
        {textContent:path} : {value}})
    });
  }
  $("scene-realization-request-path").textContent = "Scene 1/request.json";
  $("scene-realization-agent-message").value = "Full scene message";
  $("scene-realization-copy-path").click();
  $("scene-realization-copy-message").click();
  click("copy-request-path");
  click("copy-handoff");
  await Promise.resolve();
  assert.deepEqual(writes, ["Scene 1/request.json", "Full scene message", path, value]);
  navigator.clipboard.writeText = async () => {throw Error("denied")};
  click("copy-request-path");
  await Promise.resolve();
  assert.match($("status-line").textContent, /Select and copy/);
  delete navigator.clipboard;
  $("scene-realization-copy-path").click();
  assert.match($("scene-realization-status").textContent, /Select and copy/);
})();
"""
