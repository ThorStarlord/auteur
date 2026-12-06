"""Build a traceable Chapter 10 product-use record from captured evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


EVIDENCE = Path(__file__).resolve().parent
REPO = EVIDENCE.parents[2]
PROJECT = Path(
    "C:/Users/Admin/AppData/Local/Temp/auteur-series-book7-406c21ff131e4adeb0fe7add60fc3d1a/book7-project"
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def cli_metadata(name: str) -> dict:
    return load_json(EVIDENCE / f"{name}.json")


def cli_record(name: str) -> dict:
    data = cli_metadata(name)
    return {
        "argv": ["python", "-m", "auteur.cli", *data["argv"]],
        "returncode": data["returncode"],
        "stdout": data["stdout"],
        "stderr": data["stderr"],
        "source_head": data["source_head"],
        "source_module": data["source_module"],
        "python": data["python"].splitlines()[0],
    }


def captured_command(entry: dict, source_head: str) -> dict:
    return {
        "argv": ["python", "-m", "auteur.cli", *entry["argv"]],
        "returncode": entry["returncode"],
        "stdout": entry["stdout"],
        "stderr": entry["stderr"],
        "source_head": source_head,
    }


def file_record(relative: str) -> dict:
    path = PROJECT / relative
    payload = path.read_bytes()
    return {
        "path": f"book7-project/{relative}",
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def owner_state_record(artifact_id: str) -> dict:
    state = load_yaml(PROJECT / ".auteur/state/artifacts" / f"{artifact_id}.yaml")
    return {
        "artifact_id": state["artifact_id"],
        "artifact_type": state["artifact_type"],
        "lifecycle": state["lifecycle"],
        "authority": state["authority"],
        "revision": state["revision"],
        "content_hash": state["content_hash"],
        "stale_reasons": state["stale_reasons"],
        "invalid_reasons": state["invalid_reasons"],
        "provenance_state": state["provenance_state"],
    }


def load_yaml(path: Path) -> dict:
    import yaml

    return yaml.safe_load(path.read_text(encoding="utf-8"))


def stdout_json(name: str) -> dict:
    text = (EVIDENCE / f"{name}.stdout.txt").read_text(encoding="utf-8")
    decoder = json.JSONDecoder()
    start = text.find("{")
    if start < 0:
        raise ValueError(f"no JSON object in {name}.stdout.txt")
    value, _end = decoder.raw_decode(text[start:])
    return value


def main() -> None:
    scenes = []
    state_acceptances = load_json(EVIDENCE / "chapter10-scene-acceptances.json")
    for scene_id, pov in [
        ("take-the-public-position", "Mara"),
        ("watch-the-high-water", "Davin"),
        ("report-one-tide", "Mara"),
    ]:
        scene_path = f"chapters/10/scenes/{scene_id}"
        state = owner_state_record(scene_id)
        acceptance = stdout_json(f"chapter10-expression-{scene_id}-accept")
        inspection = stdout_json(f"chapter10-expression-{scene_id}-inspect")
        prose = (PROJECT / scene_path / "prose_v001.md").read_text(encoding="utf-8")
        scenes.append(
            {
                "scene_id": scene_id,
                "pov": pov,
                "realization": {
                    "file": file_record(f"{scene_path}.yaml"),
                    "owner_state": state,
                    "acceptance_command": captured_command(
                        next(item for item in state_acceptances["acceptances"] if item["scene_id"] == scene_id),
                        state_acceptances["source_head"],
                    ),
                },
                "expression": {
                    "candidate_id": acceptance["candidate_id"],
                    "file": file_record(f"{scene_path}/prose_v001.md"),
                    "metadata_file": file_record(f"{scene_path}/prose_v001.yaml"),
                    "word_count": len(re.findall(r"\b[\w’'-]+\b", prose)),
                    "lifecycle": acceptance["lifecycle"],
                    "authority": acceptance["authority"],
                    "accepted_by": acceptance["accepted_by"],
                    "accepted_at": acceptance["accepted_at"],
                    "content_hash": acceptance["content_hash"],
                    "freshness_before_acceptance": inspection["status"]["freshness"],
                    "health_before_acceptance": inspection["status"]["health"],
                    "validation_findings": inspection["status"]["findings"],
                    "generation_command": cli_record(f"chapter10-expression-{scene_id}-generate"),
                    "inspection_command": cli_record(f"chapter10-expression-{scene_id}-inspect"),
                    "acceptance_command": cli_record(f"chapter10-expression-{scene_id}-accept"),
                },
            }
        )

    outline_state = owner_state_record("chapter_10")
    preacceptance = load_json(EVIDENCE / "chapter10-preacceptance-checks.json")
    outline_acceptance = load_json(EVIDENCE / "chapter10-outline-acceptance.json")
    outline_validation = next(
        item for item in preacceptance["checks"] if item["name"] == "chapter10-outline-validation"
    )
    chapter_acceptance = stdout_json("chapter10-chapter-expression-accept")
    chapter_file = file_record("chapters/10/expression/chapter_v001.md")
    book_inspection = stdout_json("chapter10-book-expression-inspect-book")
    status = stdout_json("chapter10-status")
    workflow = stdout_json("chapter10-workflow-next")
    plan = load_json(EVIDENCE / "chapter10-plan-render.json")
    diagnostics = status["structure_diagnostics"]
    project_delta = load_json(EVIDENCE / "project-delta.json")
    journey = {
        "responsibility": "Continue the disposable Book 7 through Chapter 10 using the accepted Blueprint and actual Chapter, Scene, Expression, and Book owners.",
        "source": {
            "repository": "ThorStarlord/auteur",
            "code_commit": "473f5f3a559b73c2bee615a71f0598af4d4ccb85",
            "captured_branch_head": plan["source_head"],
            "base_main": "005e8edc132a70408d1cb81759a9ca1e3c50072a",
            "pull_request": "https://github.com/ThorStarlord/auteur/pull/703",
            "source_module": plan["source_module"],
            "python_version": plan["python_version"],
        },
        "project": {
            "path": str(PROJECT).replace("\\", "/"),
            "disposable": True,
            "title": "The Gate at Low Tide",
            "planned_chapters": 25,
            "accepted_chapters": 10,
            "accepted_scenes": {"total": status["scenes"]["total"], "accepted": status["scenes"]["accepted"]},
            "source_module": plan["source_module"],
            "python_version": plan["python_version"],
        },
        "predecessor": "docs/qualification-evidence/p6-book7-chapter9-continuation-20261206/journey.json",
        "plan_continuity": {
            "command": "auteur plan render blueprint.yaml 10 --project .",
            "returncode": plan["returncode"],
            "captured_at_source_head": plan["source_head"],
            "stdout_encoding": plan["stdout_encoding"],
            "continuity_chapters": plan["continuity_chapters"],
            "accepted_prior_chapter_count": plan["accepted_prior_chapter_count"],
            "outline_written": plan["writes_outline"],
            "project_unchanged": plan["project_unchanged"],
            "evidence": "chapter10-plan-render.stdout.txt",
            "capture": load_json(EVIDENCE / "chapter10-plan-render.json"),
        },
        "chapter10": {
            "outline": {
                "file": file_record("chapters/10/outline.yaml"),
                "owner_state": outline_state,
                "owner_command": "auteur state accept chapters/10/outline.yaml --type chapter_outline",
                "acceptance_record": "chapter10-outline-acceptance.json",
                "cartographer_validation": "PASS",
                "cartographer_validation_command": captured_command(outline_validation, preacceptance["source_head"]),
                "acceptance_command": captured_command(outline_acceptance["acceptance"], outline_acceptance["source_head"]),
                "state_check": {
                    "returncode": 0,
                    "errors": diagnostics["errors"],
                    "warnings": diagnostics["warnings"],
                    "info": diagnostics["total"] - diagnostics["errors"] - diagnostics["warnings"],
                    "evidence": "chapter10-state-check-final.stdout.txt",
                    "capture": cli_record("chapter10-state-check-final"),
                },
                "summary": load_yaml(PROJECT / "chapters/10/outline.yaml")["chapter_summary"],
            },
            "authoring": {
                "outline_source": "host-agent response to the actual rendered Cartographer prompt; no external model call",
                "scene_count": len(scenes),
                "accepted_by": "existing State and Expression owners; simulated-author acceptance was delegated",
                "result": "The first natural tide after the authorized collar realignment is observed from public access. The collar remains visibly aligned and the shared stores stay dry for this one interval; long-term performance and future access remain unverified.",
            },
            "scenes": scenes,
            "chapter_expression": {
                "artifact_id": chapter_acceptance["artifact_id"],
                "lifecycle": chapter_acceptance["lifecycle"],
                "authority": chapter_acceptance["authority"],
                "accepted_by": chapter_acceptance["accepted_by"],
                "accepted_at": chapter_acceptance["accepted_at"],
                "content_hash": chapter_acceptance["content_hash"],
                "content_file": chapter_file,
                "source_order": chapter_acceptance["source_order"],
                "validation_findings": chapter_acceptance["validation_findings"],
                "freshness_at_preaccept_inspection": "fresh",
                "inspection_evidence": "chapter10-chapter-expression-inspect.stdout.txt",
                "acceptance_evidence": "chapter10-chapter-expression-accept.stdout.txt",
                "compose_command": cli_record("chapter10-chapter-expression-compose"),
                "inspection_command": cli_record("chapter10-chapter-expression-inspect"),
                "acceptance_command": cli_record("chapter10-chapter-expression-accept"),
            },
            "book_expression": {
                "artifact_id": book_inspection["metadata"]["book_expression_id"],
                "lifecycle": book_inspection["metadata"]["lifecycle"],
                "authority": book_inspection["metadata"]["authority"],
                "freshness": book_inspection["freshness"],
                "chapter_count": len(book_inspection["metadata"]["chapters"]),
                "chapter_ids": [chapter["chapter_id"] for chapter in book_inspection["metadata"]["chapters"]],
                "stale_sources": book_inspection["stale_sources"],
                "manuscript_candidate": file_record("book/expression/book_v010.md"),
                "accepted": False,
                "assembly_complete": False,
                "compose_command": cli_record("chapter10-book-expression-compose"),
                "inspection_command": cli_record("chapter10-book-expression-inspect-book"),
                "evidence": "chapter10-book-expression-inspect-book.stdout.txt",
            },
            "status_projection": {
                "book": status["book"],
                "scenes": status["scenes"],
                "structure_diagnostics": diagnostics,
                "drafted_chapters": status["stages"]["drafting"]["detail"],
                "accepted_chapters": status["chapters"],
                "evidence": "chapter10-status.stdout.txt",
                "command": cli_record("chapter10-status"),
            },
            "workflow_next": {
                "action": workflow["action_details"],
                "executed": workflow["executed"],
                "alerts": workflow["alerts"],
                "evidence": "chapter10-workflow-next.stdout.txt",
                "command": cli_record("chapter10-workflow-next"),
            },
            "project_delta": {
                "file_count": project_delta["source_file_count"],
                "changed_or_added_count": project_delta["changed_or_added_count"],
                "deleted_count": len(project_delta["deleted_since_predecessor"]),
                "path": "project-delta.json",
                "verification": "capture_project_delta.py --verify passed; reconstructed predecessor plus snapshot equals the current disposable project byte-for-byte",
            },
        },
        "operational_notes": [
            {
                "finding": "The first Book inspection used the Scene candidate inspector and returned exit code 1 because the composed Book has a distinct owner command.",
                "classification": "command-shape error, not a product defect",
                "failed_evidence": "chapter10-book-expression-inspect.stdout.txt and chapter10-book-expression-inspect.stderr.txt",
                "recovery": "Used expression inspect-book book_01:expression_v010 --project . --json; the Book proposal inspected fresh with no stale sources.",
                "successful_evidence": "chapter10-book-expression-inspect-book.stdout.txt",
            }
        ],
        "evidence_limits": [
            "This is one host-agent-authored continuation accepted through existing owners with delegated simulated-author decisions; it is not independent creative assessment or human UX qualification.",
            "The Book Expression remains proposed and unaccepted; no reconciliation, completion, local export, publication, or Series import occurred.",
            "The collar was visibly aligned and the stores remained dry through one natural tide observed from public access; this is not controlled verification or a long-term performance guarantee.",
            "This does not qualify C9/M5, M6, full application operation, or release readiness; no L3 or release qualification was run.",
        ],
        "next_responsibility": "Continue Book 7 through Chapter 11 using the accepted whole-story Blueprint and current Chapter, Scene, Expression, and Book owners, then select the next warranted product-completeness gap.",
    }
    (EVIDENCE / "journey.json").write_text(
        json.dumps(journey, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({"written": "journey.json", "accepted_scenes": len(scenes), "book_expression": journey["chapter10"]["book_expression"]["artifact_id"], "next": journey["next_responsibility"]}))


if __name__ == "__main__":
    main()
