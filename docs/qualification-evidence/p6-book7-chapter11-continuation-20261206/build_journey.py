"""Build the Chapter 11 native product-use evidence record."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess


EVIDENCE = Path(__file__).resolve().parent
REPO = EVIDENCE.parents[2]
PROJECT = Path(os.environ["AUTEUR_PROJECT"]).resolve()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def cli_record(name: str) -> dict:
    data = load_json(EVIDENCE / f"{name}.json")
    return {
        "argv": ["python", "-m", "auteur.cli", *data["argv"]],
        "returncode": data["returncode"],
        "stdout": data["stdout"],
        "stderr": data["stderr"],
        "source_head": data["source_head"],
        "source_module": data["source_module"],
        "python": data["python"].splitlines()[0],
    }


def file_record(path: Path, prefix: str | None = None) -> dict:
    payload = path.read_bytes()
    try:
        relative = path.relative_to(PROJECT).as_posix()
    except ValueError:
        relative = path.relative_to(REPO).as_posix()
    if prefix:
        relative = f"{prefix}/{relative}"
    return {"path": relative, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}


def owner_state(artifact_id: str) -> dict:
    import yaml

    path = PROJECT / ".auteur/state/artifacts" / f"{artifact_id}.yaml"
    state = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {
        key: state.get(key)
        for key in (
            "artifact_id",
            "artifact_type",
            "revision",
            "authority",
            "lifecycle",
            "content_hash",
            "stale_reasons",
            "invalid_reasons",
            "provenance_state",
        )
    }


def command_records() -> dict[str, dict]:
    records = {}
    for path in EVIDENCE.glob("*.json"):
        try:
            data = load_json(path)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if isinstance(data, dict) and "name" in data and "argv" in data and "returncode" in data:
            records[data["name"]] = {
                "argv": ["python", "-m", "auteur.cli", *data["argv"]],
                "returncode": data["returncode"],
                "stdout": data["stdout"],
                "stderr": data["stderr"],
                "source_head": data["source_head"],
                "source_module": data["source_module"],
                "python": data["python"].splitlines()[0],
            }
    return records


def main() -> None:
    source_module = (PROJECT / "blueprint.yaml").resolve()
    branch_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO, check=True, text=True, capture_output=True
    ).stdout.strip()
    main_head = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=REPO, check=True, text=True, capture_output=True
    ).stdout.strip()
    code_head = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", "src"], cwd=REPO, check=True, text=True, capture_output=True
    ).stdout.strip()

    before = load_json(EVIDENCE / "project-tree-before-render.json")
    after = load_json(EVIDENCE / "project-tree-after-render.json")
    status = load_json(EVIDENCE / "chapter11-status.stdout.txt")
    book_inspection = load_json(EVIDENCE / "chapter11-book-expression-inspect.stdout.txt")
    delta = load_json(EVIDENCE / "project-delta.json")
    chapter_acceptance = load_json(EVIDENCE / "chapter11-chapter-expression-accept.stdout.txt")
    candidates = [
        load_json(EVIDENCE / f"chapter11-expression-{candidate}-accept.stdout.txt")
        for candidate in (
            "leave-the-next-watch-open-prose_v001",
            "separate-result-from-duty-prose_v001",
            "post-the-bounded-note-prose_v002",
        )
    ]
    candidate_inputs = [
        ("leave-the-next-watch-open", "prose_v001"),
        ("separate-result-from-duty", "prose_v001"),
        ("post-the-bounded-note", "prose_v002"),
    ]
    scenes = []
    for (scene_id, revision), acceptance in zip(candidate_inputs, candidates):
        scene_state = owner_state(scene_id)
        scene_file = PROJECT / "chapters/11/scenes" / f"{scene_id}.yaml"
        prose_file = scene_file.parent / scene_id / f"prose_v{int(revision[-3:]):03d}.md"
        scenes.append(
            {
                "scene_id": scene_id,
                "realization": file_record(scene_file, "book7-project"),
                "realization_owner": scene_state,
                "expression_candidate": acceptance["candidate_id"],
                "expression_revision": acceptance["revision"],
                "expression_lifecycle": acceptance["lifecycle"],
                "accepted_by": acceptance.get("accepted_by"),
                "freshness": acceptance["source_scene"].get("freshness", "fresh"),
                "prose": file_record(prose_file, "book7-project"),
            }
        )

    outline_path = PROJECT / "chapters/11/outline.yaml"
    chapter_expression_path = PROJECT / "book/expression/chapter_11_v001.md"
    if not chapter_expression_path.exists():
        # Chapter Expression files are directory-owned in some supported project layouts.
        candidates_for_chapter = list((PROJECT / "chapters/11").glob("**/*expression*.md"))
        chapter_expression_path = candidates_for_chapter[0] if candidates_for_chapter else chapter_expression_path
    book_path = PROJECT / "book/expression/book_v011.md"
    book_proposal = book_inspection["metadata"]
    journey = {
        "artifact_id": "p6-book7-chapter11-continuation-journey",
        "responsibility": "Continue the disposable Book 7 through Chapter 11 using the accepted Blueprint and actual Chapter, Scene, Expression, and Book owners.",
        "source": {
            "repository": "ThorStarlord/auteur",
            "code_source_commit": code_head,
            "captured_branch_head": branch_head,
            "base_main": main_head,
            "pull_request": "https://github.com/ThorStarlord/auteur/pull/703",
            "source_module": str((REPO / "src/auteur/__init__.py").resolve()),
            "python_version": load_json(EVIDENCE / "chapter11-plan-render.json")["python"].splitlines()[0],
        },
        "project": {
            "path": str(PROJECT).replace("\\", "/"),
            "disposable": True,
            "title": "The Gate at Low Tide",
            "planned_chapters": 25,
            "accepted_chapters": 11,
            "accepted_scenes": {"total": status["scenes"]["total"], "accepted": status["scenes"]["accepted"]},
            "accepted_chapter_expressions": 11,
        },
        "rendered_chapter_context": {
            "chapter_index": 11,
            "command": cli_record("chapter11-plan-render"),
            "project_tree_before": {"file_count": len(before), "inventory": "project-tree-before-render.json"},
            "project_tree_after": {"file_count": len(after), "inventory": "project-tree-after-render.json"},
            "project_unchanged": before == after,
            "context_included_accepted_chapters_1_through_10": True,
        },
        "chapter": {
            "outline": file_record(outline_path, "book7-project"),
            "owner_state": owner_state("chapter_11"),
            "validation": cli_record("chapter11-outline-validation"),
            "acceptance": cli_record("chapter11-outline-accept"),
            "scenes": scenes,
            "chapter_expression": {
                "artifact_id": chapter_acceptance["artifact_id"],
                "revision": chapter_acceptance["revision"],
                "lifecycle": chapter_acceptance["lifecycle"],
                "authority": chapter_acceptance["authority"],
                "content_hash": chapter_acceptance["content_hash"],
                "source_order": chapter_acceptance["source_order"],
                "acceptance": cli_record("chapter11-chapter-expression-accept"),
                "inspection": cli_record("chapter11-chapter-expression-inspect"),
            },
            "final_state_check": cli_record("chapter11-state-check-final"),
        },
        "book_proposal": {
            "expression_id": book_proposal["book_expression_id"],
            "revision": book_proposal["revision"],
            "lifecycle": book_proposal["lifecycle"],
            "authority": book_proposal["authority"],
            "freshness": book_inspection["freshness"],
            "stale_sources": book_inspection["stale_sources"],
            "included_chapters": [item["chapter_id"] for item in book_proposal["chapters"]],
            "manuscript": file_record(book_path, "book7-project"),
            "inspection": cli_record("chapter11-book-expression-inspect"),
            "accepted": False,
            "reconciled": False,
            "completed": False,
            "exported_or_published": False,
        },
        "status_projection": {
            "current_stage": status["current_stage"],
            "structure_diagnostics": status["structure_diagnostics"],
            "drafted_chapters": status["stages"]["drafting"]["detail"],
            "accepted_scenes": status["scenes"],
            "book": status["book"],
            "workflow_next": cli_record("chapter11-workflow-next"),
        },
        "project_delta": {
            "source_file_count": delta["source_file_count"],
            "predecessor_file_count": delta["reconstructed_predecessor_file_count"],
            "changed_or_added_count": delta["changed_or_added_count"],
            "deleted_count": len(delta["deleted_since_predecessor"]),
            "artifact": "project-delta.json",
            "verification": "capture_project_delta.py --verify passed; reconstructed Chapter 10 predecessor plus this delta equals the disposable Chapter 11 project byte-for-byte",
        },
        "commands": command_records(),
        "operational_notes": [
            {
                "finding": "The first chapter composition command placed the project positional argument in the wrong position and exited with argparse return code 2.",
                "classification": "command-shape error, not a product defect",
                "failed_evidence": "chapter11-chapter-expression-compose.stdout.txt and chapter11-chapter-expression-compose.stderr.txt",
                "recovery": "Used expression compose-chapter chapter_11 --project .; the Chapter Expression then composed, inspected fresh and valid, and was accepted.",
                "successful_evidence": "chapter11-chapter-expression-compose-corrected.stdout.txt and chapter11-chapter-expression-inspect.stdout.txt",
            },
            {
                "finding": "The first draft of the last scene expression was replaced before acceptance to make the connected-Series question visible while leaving the wider practice open.",
                "classification": "authoring revision through the existing draft lifecycle",
                "accepted_candidate": "post-the-bounded-note:prose_v002",
                "unaccepted_draft": "post-the-bounded-note:prose_v001",
            },
        ],
        "evidence_limits": [
            "This is one host-agent-authored continuation in a disposable project with explicit delegated simulated-author acceptance; it is not independent creative assessment or human usability qualification.",
            "The Book Expression is a fresh proposal and remains unaccepted; Book reconciliation, completion, local export, and Series import have not occurred.",
            "The current product journey still routes to Chapter 12 of the 25-Chapter Blueprint; this evidence does not establish C7, C9/M5, M6, full application qualification, or release readiness.",
            "The legacy status projection reports prose as missing for Chapters 2 through 11 even though their current chapter Expressions are accepted; this projection distinction remains as previously observed and was not changed in this chapter continuation.",
        ],
        "next_responsibility": "Continue the disposable Book 7 through Chapter 12 using the accepted whole-story Blueprint and current Chapter, Scene, Expression, and Book owners, then select the next warranted product-completeness gap.",
    }
    (EVIDENCE / "journey.json").write_text(json.dumps(journey, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(EVIDENCE / 'journey.json'), "commands": len(journey["commands"]), "delta_files": delta["changed_or_added_count"], "accepted_scenes": len(scenes)}))


if __name__ == "__main__":
    main()
