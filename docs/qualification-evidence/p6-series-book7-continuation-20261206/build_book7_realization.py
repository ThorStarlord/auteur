from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import auteur
import yaml

from auteur.expression.pilot import ExpressionStore
from auteur.narrative_realization.loader.scene_loader import SceneLoader
from auteur.narrative_realization.schema.scene_outline import SceneOutline
from auteur.narrative_realization.validator.knowledge_validator import KnowledgeValidator
from auteur.provenance import ArtifactStore, Lifecycle


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fact(what: str, how_known: str, source: str, degree: str = "certain") -> dict[str, str]:
    return {"what": what, "how_known": how_known, "degree": degree, "source": source}


def emotional(state: str, intensity: str, rationale: str) -> dict[str, str]:
    return {"state": state, "intensity": intensity, "rationale": rationale}


def state(knowledge: list[dict[str, str]], emotion: str, intensity: str, rationale: str) -> dict:
    return {
        "knowledge": knowledge,
        "emotional": {"attention": emotional(emotion, intensity, rationale)},
    }


def action(
    *,
    goal: str,
    obstacle: str,
    turn: str,
    impact: str,
    choice: str,
    result: str,
    added: list[str],
    consequences: list[str],
    emotional_shift: str,
) -> dict:
    return {
        "goal": {"actor_id": "Inez Vale", "objective": goal},
        "opposition": {"source_id": "external", "pressure": obstacle},
        "turn": {"type": "discovery", "event": turn, "impact": impact},
        "decision": {"actor_id": "Inez Vale", "choice": choice},
        "outcome": {
            "result": result,
            "knowledge_added": added,
            "knowledge_questioned": [],
            "emotional_shifts": {"Inez Vale": emotional_shift},
            "consequences": consequences,
            "arc_beats_realized": [],
        },
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


project = Path(os.environ["AUTEUR_PROJECT"]).resolve()
evidence = Path(os.environ["AUTEUR_EVIDENCE"]).resolve()
source_root = Path(os.environ["AUTEUR_SRC"]).resolve()
require(Path(auteur.__file__).resolve().is_relative_to(source_root), "Auteur did not import from the requested source tree")

try:
    source_head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
except (OSError, subprocess.CalledProcessError):
    source_head = "unavailable"

outline_path = project / "chapters" / "01" / "outline.yaml"
draft_path = project / "chapters" / "01" / "final.md"
require(outline_path.exists() and draft_path.exists(), "Accepted Chapter outline and final prose are required")
outline_status = ArtifactStore(project).status(outline_path, "chapter_outline")
require(outline_status.lifecycle is Lifecycle.ACCEPTED and outline_status.health == "valid" and outline_status.freshness == "fresh", "Chapter outline is not accepted, valid, and fresh")
outline = yaml.safe_load(outline_path.read_text(encoding="utf-8")) or {}
scene_ids = [item["scene_id"] for item in outline.get("scenes", [])]
require(scene_ids == [f"scene_01_{index:02d}" for index in range(1, 5)], "Chapter outline must contain the four ordered Book 7 scenes")

draft = draft_path.read_text(encoding="utf-8")
segments = [part.strip() for part in re.split(r"(?m)^\* \* \*$", draft)]
require(len(segments) == 4, f"Expected four authored scene segments; found {len(segments)}")
require(segments[0].startswith("# The Quiet Basin\n"), "Expected the accepted Book title at the start of the Chapter draft")
segments[0] = re.sub(r"\A# The Quiet Basin\s*\n", "", segments[0], count=1).strip()

facts = {
    "prior_invitation": fact("The earlier Book 6 invitation does not grant permission for this inspection.", "external_source", "document"),
    "lower_mark": fact("The current waterline is below the previous dated chalk mark.", "perceived", "chapter_position"),
    "fresh_offer": fact("A fresh one-day offer permits this inspection and ends when the inspection is done.", "external_source", "document"),
    "ren_date": fact("Ren confirms only the one posted date Inez asked him to check.", "external_source", "character_id"),
    "measured_refill": fact("The inspection records a measured refill and a marked starting level.", "perceived", "chapter_position"),
    "ren_boundary": fact("Ren declines ongoing checks and repeated date verification.", "external_source", "character_id"),
    "drop_without_rain": fact("The measured waterline falls during the observation without rain.", "perceived", "chapter_position"),
    "wick_fracture": fact("The paper wick dampens first at a hairline fracture beneath the overflow.", "perceived", "chapter_position"),
    "seep_path": fact("Moisture follows the fracture beneath the overflow into the gravel.", "perceived", "chapter_position"),
    "bounded_finding": fact("The posted record names the observed seep and covered interval but does not identify a person or claim the cause of earlier water loss.", "perceived", "chapter_position"),
    "offer_ends": fact("The one-day inspection offer has ended; repair or later inspection would require fresh permission.", "external_source", "document"),
}

f01 = [facts["prior_invitation"]]
f02 = f01 + [facts["lower_mark"], facts["fresh_offer"], facts["ren_date"]]
f03 = f02 + [facts["measured_refill"], facts["ren_boundary"]]
f04 = f03 + [facts["drop_without_rain"], facts["wick_fracture"], facts["seep_path"]]
f05 = f04 + [facts["bounded_finding"], facts["offer_ends"]]

specs = [
    {
        "id": scene_ids[0], "chapter_id": "chapter_01", "status": "ready", "narrative_position": 1,
        "story_time": "day_1_morning", "temporal_relation": None, "pov_character_id": "Inez Vale",
        "participants": ["Inez Vale", "Nessa Flores", "Ren Ito"],
        **action(
            goal="Understand the low waterline without turning an interval into an accusation.",
            obstacle="Seep, evaporation, rain, and unrecorded use remain plausible explanations, while the earlier invitation does not grant present access.",
            turn="Nessa brings a fresh one-day offer and Ren confirms only the one posted date Inez asked about.",
            impact="The inspection has current, bounded permission and a narrow date fact, but no evidence about who used water.",
            choice="Keep the resident unnamed and begin a measured inspection only within the new offer.",
            result="partial", added=[facts["lower_mark"]["what"], facts["fresh_offer"]["what"], facts["ren_date"]["what"]],
            consequences=["The inspection can proceed within its stated one-day limit."],
            emotional_shift="curiosity narrows into careful attention",
        ),
        "entry_state": state(f01, "curious but guarded", "moderate", "The earlier open invitation cannot substitute for current permission."),
        "exit_state": state(f02, "focused on bounded observation", "high", "Permission and the single date are clear; the cause is not."),
        "notes": "Do not infer intent, identify the resident, or treat the Book 6 invitation as current access.",
        "tags": ["bounded-permission", "privacy", "setup"],
    },
    {
        "id": scene_ids[1], "chapter_id": "chapter_01", "status": "ready", "narrative_position": 2,
        "story_time": "day_1_late_morning", "temporal_relation": {"follows_scene": scene_ids[0]}, "pov_character_id": "Inez Vale",
        "participants": ["Inez Vale", "Nessa Flores", "Ren Ito"],
        **action(
            goal="Set a reliable starting point for a physical water-path observation.",
            obstacle="The garden has no precise instrument for comparing the level, and Ren will not take on a continuing watch.",
            turn="Inez uses the same measured jug to refill the basin and marks the starting line while Ren declines repeat checks.",
            impact="The observation can compare the same amount against a visible mark without relying on future labor.",
            choice="Use a consistent jug, record the level, and leave the remaining check within the present inspection.",
            result="partial", added=[facts["measured_refill"]["what"], facts["ren_boundary"]["what"]],
            consequences=["The water path, rather than a missing date, will be observed during the permitted visit."],
            emotional_shift="patience replaces pressure for an immediate explanation",
        ),
        "entry_state": state(f02, "focused on bounded observation", "high", "The offer and the limited date check have been made explicit."),
        "exit_state": state(f03, "patient and attentive", "moderate", "A repeatable starting point exists; no continuing check is assigned."),
        "notes": "Ren's contribution ends with the requested date and his stated boundary; do not create a standing role.",
        "tags": ["measurement", "bounded-labor"],
    },
    {
        "id": scene_ids[2], "chapter_id": "chapter_01", "status": "ready", "narrative_position": 3,
        "story_time": "day_1_afternoon", "temporal_relation": {"follows_scene": scene_ids[1]}, "pov_character_id": "Inez Vale",
        "participants": ["Inez Vale", "Nessa Flores"],
        **action(
            goal="Find whether the measured water leaves through a visible physical route.",
            obstacle="Warm air can cause evaporation, and a small drop alone cannot establish where water went.",
            turn="A paper wick darkens at the fracture beneath the overflow before the surrounding gravel changes.",
            impact="The test identifies a local seep while leaving the earlier interval and any human activity unresolved.",
            choice="Record the physical path and stop the conclusion at what the test can establish.",
            result="success", added=[facts["drop_without_rain"]["what"], facts["wick_fracture"]["what"], facts["seep_path"]["what"]],
            consequences=["The notice can explain the observed seep without assigning cause to the earlier interval."],
            emotional_shift="confidence in the local finding settles beside caution about everything beyond it",
        ),
        "entry_state": state(f03, "patient and attentive", "moderate", "A measured refill and starting mark allow a limited comparison."),
        "exit_state": state(f04, "confident about the seep, cautious about inference", "high", "The wick and gravel show a route beneath the overflow, not a person or past act."),
        "notes": "Keep the physical finding distinct from the unexplained earlier interval; no culprit or motive is supported.",
        "tags": ["physical-evidence", "bounded-inference", "reveal"],
    },
    {
        "id": scene_ids[3], "chapter_id": "chapter_01", "status": "ready", "narrative_position": 4,
        "story_time": "day_1_late_afternoon", "temporal_relation": {"follows_scene": scene_ids[2]}, "pov_character_id": "Inez Vale",
        "participants": ["Inez Vale", "Nessa Flores", "Ren Ito"],
        **action(
            goal="Leave a useful public record without exposing a resident or promising future work.",
            obstacle="A complete explanation of the earlier interval is unavailable, and the record could turn uncertainty into accusation.",
            turn="Ren reads the posted physical-test note and sees what it distinguishes from the open interval.",
            impact="The garden has a bounded finding that no longer depends on Ren's continued verification.",
            choice="Post the measured seep and covered dates, keep the name field blank, and let the one-day offer end.",
            result="success", added=[facts["bounded_finding"]["what"], facts["offer_ends"]["what"]],
            consequences=["Any repair or later inspection must begin with a new request."],
            emotional_shift="a useful answer is possible without closing the part that remains unknown",
        ),
        "entry_state": state(f04, "confident about the seep, cautious about inference", "high", "The physical test explains the observed water path but not earlier human activity."),
        "exit_state": state(f05, "settled and willing to leave the interval open", "moderate", "The public note preserves the finding, privacy, and the end of permission."),
        "notes": "Ren reads the record; do not add another date check, resident identity, repair, future duty, or ongoing access.",
        "tags": ["record", "privacy", "permission-closed", "resolution"],
    },
]

scene_root = project / "chapters" / "01" / "scenes"
require(not scene_root.exists() or not any(scene_root.glob("scene_01_*.yaml")), "Book 7 Scene Realizations already exist; inspect before continuing")
loader = SceneLoader()
artifact_store = ArtifactStore(project)
accepted_realizations = []
previous_exit: set[str] = set()
for spec in specs:
    model = SceneOutline.model_validate(spec)
    validation = KnowledgeValidator().validate_scene(model)
    require(validation.is_valid, f"Scene {model.id} has knowledge violations: {[item.message for item in validation.violations]}")
    entry = {item.what for item in (model.entry_state.knowledge if model.entry_state else [])}
    require(previous_exit.issubset(entry), f"Scene {model.id} does not carry forward the preceding Scene's accepted knowledge")
    path = scene_root / f"{model.id}.yaml"
    loader.save_scene(model, str(path))
    preflight = artifact_store.status(path, "scene_realization")
    require(preflight.health == "valid", f"Scene {model.id} failed Layer 3 preflight: {preflight.invalid_reasons}")
    accepted = artifact_store.accept(path, "scene_realization", accepted_by="Delegated simulated author", rationale="Accept the authored, outline-aligned Scene Realization for the disposable Book 7 project.")
    status = artifact_store.status(path, "scene_realization")
    require(accepted is not None and accepted.lifecycle is Lifecycle.ACCEPTED, f"Scene {model.id} did not reach accepted lifecycle")
    require(status.health == "valid" and status.freshness == "fresh", f"Scene {model.id} is not valid and fresh: {status.invalid_reasons}")
    accepted_realizations.append({
        "scene_id": model.id,
        "artifact_revision": accepted.revision,
        "content_hash": accepted.content_hash,
        "health": status.health,
        "freshness": status.freshness,
        "dependency_ids": [item.artifact_id for item in accepted.dependencies],
        "entry_knowledge_count": len(model.entry_state.knowledge if model.entry_state else []),
        "exit_knowledge_count": len(model.exit_state.knowledge if model.exit_state else []),
    })
    previous_exit = {item.what for item in (model.exit_state.knowledge if model.exit_state else [])}

expression_store = ExpressionStore(project)
accepted_expressions = []
constraints = {
    "pov": "Inez Vale",
    "tense": "past",
    "content_boundaries": [
        "Do not identify the unnamed resident or assign them responsibility for earlier water loss.",
        "Do not treat the earlier Book 6 invitation as current permission.",
        "The fresh offer covers one inspection only; do not imply repair or future access.",
        "Ren confirms one date and takes no future checking duty.",
    ],
}
for model, prose in zip([SceneOutline.model_validate(spec) for spec in specs], segments, strict=True):
    require(prose.strip(), f"Scene {model.id} has no accepted prose")
    scene_path = scene_root / f"{model.id}.yaml"
    candidate = expression_store.generate(scene_path, prose, constraints=constraints, executor={"kind": "human-authored"})
    status = expression_store.status(candidate.candidate_id)
    require(status["health"] == "valid" and status["freshness"] == "fresh", f"Scene Expression {candidate.candidate_id} failed validation: {status}")
    accepted = expression_store.accept(candidate.candidate_id, accepted_by="Delegated simulated author")
    accepted_expressions.append({
        "scene_id": model.id,
        "candidate_id": accepted.candidate_id,
        "revision": accepted.revision,
        "content_hash": accepted.content_hash,
        "word_count": len(re.findall(r"\b[\w’'-]+\b", prose, flags=re.UNICODE)),
        "source_realization_revision": accepted.source_scene.revision,
        "health": status["health"],
        "freshness": status["freshness"],
        "finding_count": len(candidate.validation_findings),
    })

from auteur.expression.composition import ChapterExpressionStore

composition = ChapterExpressionStore(project)
transitions = {}
for index in range(1, 4):
    before = f"scene_01_{index:02d}"
    after = f"scene_01_{index + 1:02d}"
    transitions[f"{before}->{after}"] = {
        "transition_id": f"transition_{index:02d}_{index + 1:02d}",
        "before_scene": before,
        "after_scene": after,
        "revision": 1,
        "lifecycle": "accepted",
        "text": "* * *",
    }
composition.save_transitions("chapter_01", transitions)

receipt = {
    "evidence_type": "disposable_book7_scene_realization_and_expression_owner_use",
    "recorded_at": datetime.now(timezone.utc).isoformat(),
    "source": {
        "git_head": source_head,
        "python": sys.version,
        "python_executable": sys.executable,
        "source_root": str(source_root),
        "package_import": str(Path(auteur.__file__).resolve()),
    },
    "project": str(project),
    "accepted_chapter_outline": {
        "artifact_id": outline_status.artifact_id,
        "revision": outline_status.revision,
        "content_hash": outline_status.content_hash,
        "scene_order": scene_ids,
    },
    "accepted_scene_realizations": accepted_realizations,
    "accepted_scene_expressions": accepted_expressions,
    "scene_boundary_transitions": transitions,
    "accepted_chapter_draft_sha256": sha256(draft_path),
    "source_scene_word_counts": [item["word_count"] for item in accepted_expressions],
    "acceptance_authority": "Delegated simulated author, via Scene Realization ArtifactStore and Scene ExpressionStore owner interfaces",
}
(evidence / "book7-scene-realization-and-expression.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(receipt, ensure_ascii=False, indent=2))
