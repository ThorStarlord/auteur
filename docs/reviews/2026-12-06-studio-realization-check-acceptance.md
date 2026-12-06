# Studio realization review â€” human acceptance walkthrough (2026-12-06)

**Branch:** `feat/studio-realization-check-apply`  
**Reconciled code head before this document:** `d569f78b` (rebased onto
`005e8edc`, which already includes merged PR #697 and PR #698; this acceptance
document is the final docs-only commit)  
**Scope:** the existing Studio Story Realization review: inspect a stored
revision, run the advisory check, recover from refusal, apply authoritatively,
and observe the working result. No canon, accepted fiction or narrative
meaning changes.

## What is authoritative

- **Check before applying** is read-only and advisory. It records what it
  established against the current working state at a time, plus what it did not
  assess. It never applies and cannot guarantee apply.
- **Apply to working realization** is authoritative. It re-reads the stored
  review, revalidates the stored candidate and dependencies under its lock, and
  can refuse after a passing check.
- A failing check is not an apply result; apply returns its own
  `REALIZATION_*` code and structured errors.

## Setup

Use the repository venv with `src` on the path:

```powershell
$env:PYTHONPATH = "H:\GithubRepositories\auteur\.worktrees\vendored-contract-completeness\src"
& H:\GithubRepositories\auteur\.venv\Scripts\python.exe -c "import auteur; print(auteur.__file__)"
```

Create a disposable fixture project (run outside the repository; it writes only
to the disposable path). Save as `make_fixture.py` and run it with the venv:

```python
import json
from pathlib import Path
from auteur.beginner.studio_architecture import complete_architecture, prepare_architecture
from auteur.beginner.studio_realization import complete_realization, prepare_realization
from auteur.beginner.studio_store import CanvasStore
from auteur.host_agent import HostAgentRequest, build_host_agent_response

root = Path(r"C:\Temp\auteur-acceptance")
store = CanvasStore(root, "acceptance")
store.create()
store.apply(
    "create-item", expected_revision=0, command_id="vision",
    payload={"item": {"id": "story-vision", "kind": "note", "title": "Story Vision",
                      "content": "A recurring allocation changes what people owe one another."},
             "position": {"x": 40, "y": 50}},
)

def answer(state, payload):
    request = HostAgentRequest(**state["request"])
    return build_host_agent_response(
        request, json.dumps(payload), runtime="acceptance", model="fixture"
    ).model_dump()

complete_architecture(store, answer(prepare_architecture(store), {
    "schema_version": 2, "summary": "Allocation becomes contested.",
    "nodes": [{"id": "allocation", "title": "Allocation", "category": "engine",
               "summary": "Communities negotiate distribution."}],
    "links": [],
}))
candidate = {
    "schema_version": 1, "summary": "A working scene.",
    "elements": [{"id": "assembly", "kind": "scene", "title": "The allocation",
                  "description": "Neighbors disagree about the price of a gift.",
                  "architecture_refs": ["allocation"]}],
    "links": [], "architecture_feedback": [], "open_questions": [],
}
complete_realization(store, answer(prepare_realization(store, ["allocation"]), candidate))
complete_realization(store, answer(
    prepare_realization(store, ["allocation"], "Adjust the stakes."), candidate
))
print("fixture ready:", root)
```

Start the Studio server:

```powershell
& H:\GithubRepositories\auteur\.venv\Scripts\python.exe -m auteur.beginner.server `
  --project C:\Temp\auteur-acceptance --port 8765
```

Open `http://127.0.0.1:8765/studio.html?canvas=acceptance`, then open **Story
Realization**. The review panel shows the proposed diff and the advisory line.

## Happy path

1. Click **Check before applying**. Expect the live region to say the stored
   revision still satisfied the same checks at the recorded time, that the check
   is advisory, and that apply revalidates authoritatively and can still refuse.
   The review remains; nothing is written.
2. Click **Apply to working realization**. Expect the review to hide, the
   working realization to show the applied scene, and the status line to say the
   working realization was applied and accepted fiction/canon are unchanged.
3. Reload the page and reopen **Story Realization**. The applied scene is still
   the working proposal, the review stays hidden, and the check region is empty.
4. Confirm `story_identity.yaml` and `blueprint.yaml` do not exist in the
   fixture project.

## Refusal and recovery

1. With a fresh review, edit Story Vision, click **Save vision**, and confirm
   the check region clears.
2. Click **Check before applying**. Expect `SOURCE_STALE` guidance naming the
   changed source and telling you to prepare a new revision or ask the coding
   agent to redo the request.
3. Click **Apply**. Expect a 409 refusal, status
   `Apply refused (REALIZATION_SOURCE_STALE).`, a detailed list in the check
   region, and the review still present. Nothing is applied.
4. The same pattern applies to `SUPERSEDED`, `BASELINE_CHANGED`, `NO_REVIEW`,
   and `REALIZATION_CANDIDATE_INVALID` (a stored review whose candidate violates
   the contract). Apply refuses before writing and returns its own errors.

## Race and accessibility cases

- The delayed-response race is automated: a check computed while the state is
  ready is held; a save changes the state; the late success response must not
  render. A fresh check then reports `SOURCE_STALE`.
- `#realization-check-result` is a persistent `role="status" aria-live="polite"`
  region. Check success, check refusal, and apply failure are announced by
  insertion; apply failure keeps details there and uses a concise status line.
- The clipboard failure text asks the user to select and copy the listed errors
  manually.

## Automated evidence and what a human must judge

Automated at the reconciled studio head: focused realization Python/HTTP tests,
the static browser-contract test, and the three served Playwright files
(`test_beginner_studio_realization_browser.py`,
`test_beginner_studio_realization_check_apply_browser.py`,
`test_beginner_studio_architecture_to_realization_browser.py`) pass locally with
headless Chrome. `*_browser.py` is excluded from the L1 CI job, which does not
install Playwright.

A human must judge what automation cannot: whether the advisory wording is
understandable and does not read as approval; whether refusal guidance leads to
a useful next action; whether the persistent live region is announced sanely;
whether apply failure preserves enough review context; and whether the working
result is visibly distinct from accepted canon. No human walkthrough has
occurred yet. This branch is not integrated or release-qualified, and the check
can become stale immediately after it returns.
