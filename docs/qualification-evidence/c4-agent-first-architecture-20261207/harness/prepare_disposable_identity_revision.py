from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import auteur
from auteur.beginner.server import BeginnerWorkspaceServer


PROJECT = Path(sys.argv[1]).resolve()
EVIDENCE = Path(sys.argv[2]).resolve()
WORKSPACE_ID = "workspace-installed-structure"
REVISION_ID = "simulated-author-dangerous-choice"
PREMISE = (
    "Before the winter ferry launches, Lysa must discover how the harbor wind chart was altered and who made the "
    "dangerous choice behind that change. The central mystery is what risk someone chose to accept and why; the "
    "responsible person's identity, the exact chart mechanics, and the hazard remain open. Lysa must decide what the "
    "evidence justifies telling the people affected before departure. The pressure must be answered in the world, "
    "not only inside her."
)
COMMANDS = EVIDENCE / "commands"


def save(name: str, payload: object) -> None:
    (COMMANDS / f"{name}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def request(base: str, method: str, path: str, payload: dict | None = None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(base + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=45) as response:
            raw = response.read()
            return response.status, json.loads(raw.decode("utf-8")), raw
    except HTTPError as error:
        raw = error.read()
        try:
            result = json.loads(raw.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            result = raw.decode("utf-8", errors="replace")
        return error.code, result, raw


def command(base: str, slug: str, version: int, command_id: str, payload: dict) -> tuple[int, dict]:
    return request(
        base,
        "POST",
        f"/api/beginner/workspaces/{WORKSPACE_ID}/commands/{slug}",
        {
            "workspace_id": WORKSPACE_ID,
            "expected_session_version": version,
            "command_id": command_id,
            "payload": payload,
        },
    )[:2]


def main() -> None:
    import_path = Path(auteur.__file__).resolve()
    if "site-packages" not in str(import_path).lower():
        raise RuntimeError(f"expected installed Auteur, got {import_path}")
    COMMANDS.mkdir(parents=True, exist_ok=True)
    server = BeginnerWorkspaceServer(PROJECT, port=0)
    thread = server.start_in_thread()
    base = f"http://127.0.0.1:{server.port}"
    try:
        route = f"/api/beginner/workspaces/{WORKSPACE_ID}"
        status, before, _ = request(base, "GET", route)
        if status != 200 or before["workspace"]["session_version"] != 20:
            raise RuntimeError(f"unexpected disposable Beginner workspace state: {before!r}")
        save("08-identity-revision-before", before)

        status, opened = command(
            base,
            "open-revision",
            before["workspace"]["session_version"],
            "simulated-author-open-identity-revision",
            {"revision_id": REVISION_ID, "stage": "story_identity"},
        )
        if status != 200:
            raise RuntimeError(f"Story Identity revision did not open: {opened!r}")
        save("09-identity-revision-opened", opened)

        status, revised = command(
            base,
            "reanalyze-premise",
            opened["workspace"]["session_version"],
            "simulated-author-dangerous-choice-premise",
            {"premise": PREMISE},
        )
        if status != 200:
            raise RuntimeError(f"Story Identity revision proposal was not created: {revised!r}")
        save("10-identity-revision-proposal", revised)

        candidate = revised.get("identity_candidate")
        mapping = revised.get("mapping_preview")
        summary = {
            "installed_auteur": str(import_path),
            "python": sys.version,
            "workspace_id": WORKSPACE_ID,
            "revision_id": REVISION_ID,
            "session_version_before": before["workspace"]["session_version"],
            "session_version_after_prepare": revised["workspace"]["session_version"],
            "accepted_milestones_before": [item["milestone_id"] for item in before["canonical_refs"]],
            "accepted_milestones_after": [item["milestone_id"] for item in revised["canonical_refs"]],
            "revision_active": revised["revision"]["active_revision_id"],
            "candidate_core_answer": candidate.get("core_answer") if candidate else None,
            "candidate_engine": candidate.get("central_engine") if candidate else None,
            "mapping_preview_ready": mapping.get("ready_to_accept") if mapping else None,
            "mapping_preview_blockers": mapping.get("blocking_items") if mapping else None,
            "canonical_identity_unchanged_during_proposal": before["identity_candidate"] == revised["identity_candidate"],
        }
        save("11-identity-revision-summary", summary)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    finally:
        server.stop()
        thread.join(timeout=3)
        if thread.is_alive():
            raise RuntimeError("served Beginner Studio did not stop")


if __name__ == "__main__":
    main()
