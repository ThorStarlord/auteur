from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import pytest
import yaml

import auteur.beginner.chapter_planning as chapter_planning
from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.chapter_generation import (
    complete_chapter_generation,
    main as chapter_generation_main,
    prepare_accepted_chapter_plan_structure_projection,
    prepare_chapter_generation,
)
from auteur.beginner.application import BeginnerWorkspaceApplication
from auteur.beginner.chapter_planning import (
    _accepted_prior_pov_context,
    _accepted_source_manifest,
    accept_chapter_plan,
    complete_chapter_plan,
    prepare_chapter_plan,
    project_chapter_planning,
)
from auteur.beginner.continuation import (
    ContinuationState,
    OutlineChapter,
    OutlineProposal,
    accepted_milestone_fingerprint,
    build_contextual_chapter_plan,
)
from auteur.beginner.contracts import AcceptedMilestoneReference, RevisionRef, SessionEnvelope
from auteur.beginner.literary_formalization import (
    build_literary_source_manifest,
    persist_literary_source,
    source_chapter_sections,
)
from auteur.beginner.persistence import BeginnerSessionStore
from auteur.beginner.studio_store import CanvasItem, CanvasPosition, WorkingCanvas
from auteur.beginner.post_draft import accept_latest_chapter
from auteur.beginner.scene_realization_handoff import prepare_scene_realization_handoff
from auteur.expression import BookExpressionStore, ChapterExpressionStore, ExpressionStore
from auteur.expression.pilot import build_scene_prompt
from auteur.host_agent import (
    build_host_agent_response,
    load_host_agent_request,
    write_host_agent_response,
)
from auteur.pipeline.runner import _accepted_prior_chapters
from auteur.project import Project
from auteur.provenance import ArtifactStore, Lifecycle
from auteur.narrative_realization.schema.scene_outline import SceneOutline, SceneStatus

ROOT = Path(__file__).resolve().parents[1]

def _accept_chapter(
    root: Path,
    chapter_index: int,
    prose: str,
    *,
    pov_character: str = "Mara",
    arc_advancements: list[dict[str, object]] | None = None,
) -> None:
    chapter_id = f"chapter_{chapter_index:02d}"
    scene_id = f"scene_{chapter_index:02d}_01"
    chapter_dir = root / "chapters" / f"{chapter_index:02d}"
    outline = chapter_dir / "outline.yaml"
    outline.parent.mkdir(parents=True, exist_ok=True)
    outline.write_text(
        yaml.safe_dump(
            {
                "id": chapter_id,
                "chapter_id": chapter_id,
                "chapter_index": chapter_index,
                "chapter_summary": f"Carry the story through Chapter {chapter_index}.",
                "scenes": [
                    {
                        "scene_id": scene_id,
                        "pov_character": pov_character,
                        "summary": prose,
                        "key_events": [prose],
                        "emotional_tone": "resolve",
                        "arc_advancements": arc_advancements or [],
                    }
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    ArtifactStore(root).accept(outline, "chapter_outline")

    scene = chapter_dir / "scenes" / f"{scene_id}.yaml"
    scene.parent.mkdir(parents=True, exist_ok=True)
    scene.write_text(
        yaml.safe_dump(
            {
                "id": scene_id,
                "chapter_id": chapter_id,
                "participants": ["protagonist"],
                "pov_character_id": "protagonist",
                "outcome": f"Accepted outcome for {scene_id}.",
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    ArtifactStore(root).accept(scene, "scene_realization")
    expressions = ExpressionStore(root)
    candidate = expressions.generate(scene, prose)
    expressions.accept(candidate.candidate_id, accepted_by="simulated-author")
    chapters = ChapterExpressionStore(root)
    assembly = chapters.compose(chapter_id)
    chapters.accept(assembly.artifact_id, accepted_by="simulated-author")


def _project(
    root: Path,
    *,
    generic_archetypes: bool = False,
    pov_character: str = "Mara",
    accepted_arc_milestone: str | None = None,
) -> None:
    from auteur.blueprint import StoryBlueprint

    blueprint = StoryBlueprint.from_yaml(ROOT / "examples" / "sample_blueprint.yaml")
    if generic_archetypes:
        for character in blueprint.characters:
            if character.role.value == "protagonist":
                character.name = "Detective"
                if accepted_arc_milestone and character.key_milestones:
                    character.key_milestones[0].description = f"{accepted_arc_milestone}."
                    character.current_arc_percentage = 0
            elif character.role.value == "antagonist":
                character.name = "Culprit"
    Project.init(root, blueprint)
    _accept_chapter(
        root,
        1,
        "Mara copied the ledger entry before the ferry left.",
        pov_character=pov_character,
        arc_advancements=(
            [
                {
                    "character": pov_character,
                    "milestone_touched": accepted_arc_milestone,
                    "delta_pct": 0,
                }
            ]
            if accepted_arc_milestone
            else None
        ),
    )


def _chapter_two_plan() -> str:
    return yaml.safe_dump(
        {
            "scope": "chapter",
            "chapter_index": 2,
            "chapter_summary": "Mara tests what the ledger can prove before naming a cause.",
            "scenes": [
                {
                    "scene_id": "scene-02-01",
                    "pov_character": "Mara",
                    "summary": "Mara compares the copied mark with the fixed datum.",
                    "key_events": ["The references do not align."],
                    "emotional_tone": "concern",
                },
                {
                    "scene_id": "scene-02-02",
                    "pov_character": "Mara",
                    "summary": "Mara records what remains uncertain and asks for a controlled test.",
                    "key_events": ["The next step is a test, not an accusation."],
                    "emotional_tone": "resolve",
                },
            ],
            "arc_pushes": ["Evidence is useful only when its reference is known."],
            "contract_compliance": [],
            "expected_elements_touched": [],
            "forbidden_tropes_avoided": [],
            "estimated_chapter_tension": 4,
            "thematic_reinforcement": "A record should name what it proves and what it leaves open.",
            "conflict_report": None,
        },
        sort_keys=False,
    )


def _source_bound_workspace(root: Path) -> str:
    workspace_id = "observatory-source"
    manuscript = "\n\n".join(
        f"## {roman}. Chapter {roman}\n\nUnique source passage for division {roman}."
        for roman in ("I", "II", "III", "IV", "V")
    )
    canvas = WorkingCanvas(
        canvas_id="observatory-canvas",
        revision=1,
        items=[CanvasItem(id="observatory-manuscript", title="Observatory", content=manuscript)],
        positions={"observatory-manuscript": CanvasPosition(x=0, y=0)},
    )
    manifest = build_literary_source_manifest(
        canvas, expected_revision=1, item_ids=["observatory-manuscript"], scope="book"
    )
    persist_literary_source(root, workspace_id, manifest)
    accepted = [
        AcceptedMilestoneReference(
            milestone_id="story_identity",
            revision=RevisionRef(artifact_id="identity", revision=1),
            fingerprint="identity-v1",
        ),
        AcceptedMilestoneReference(
            milestone_id="whole_story_structure",
            revision=RevisionRef(artifact_id="structure", revision=1),
            fingerprint="structure-v1",
        ),
    ]
    chapters = tuple(
        OutlineChapter(
            chapter_index=alignment.chapter_index,
            role=f"Role {alignment.chapter_index}",
            purpose=f"Purpose {alignment.chapter_index}",
            character_pressure=f"Pressure {alignment.chapter_index}",
            reader_after=f"Reader change {alignment.chapter_index}",
            source_heading=alignment.source_heading,
            source_item_id=alignment.source_item_id,
            source_section_sha256=alignment.source_section_sha256,
            source_evidence=f"Division {alignment.chapter_index} evidence",
        )
        for alignment, _section in source_chapter_sections(manifest)
    )
    proposal = OutlineProposal(
        proposal_id="outline:observatory-source:1",
        title="Observatory",
        source_refs=("story_identity", "whole_story_structure", "studio-source:observatory-manuscript"),
        chapters=chapters,
        source_manifest_sha256=manifest.manifest_sha256,
        accepted_inputs_fingerprint=accepted_milestone_fingerprint(accepted),
    )
    session = SessionEnvelope.new("observatory-source", "fantasy", "A source-grounded undertaking.").model_copy(
        update={
            "accepted_milestones": accepted,
            "continuation": ContinuationState(outline_proposal=proposal, outline_accepted=True),
        }
    )
    BeginnerSessionStore(root, workspace_id).create(session)
    return workspace_id


def _source_derived_workspace(root: Path) -> str:
    workspace_id = "light-behind-fold"
    canvas = WorkingCanvas(
        canvas_id=workspace_id,
        revision=20,
        items=[
            CanvasItem(
                id="story-vision",
                title="Story Vision",
                content="A fair tactile mystery follows hinge wear, pigment, light, and shadow; preserve each resident's independent future.",
            ),
            CanvasItem(
                id="room-at-four",
                title="The Room at Four",
                content="Inez sees the screen's changed arrangement and asks, 'May I look at the hinge?'",
            ),
            CanvasItem(
                id="mara-pale-seam",
                title="A Softer Light",
                content="Mara tests her repair in afternoon light; the seam holds for now, while future use remains open.",
            ),
            CanvasItem(
                id="tomas-sharp-flight",
                title="The Branch in Shadow",
                content="Tomas practices making a paper bird's shadow meet the painted branch for his own pleasure.",
            ),
        ],
        positions={
            "story-vision": CanvasPosition(x=0, y=0),
            "room-at-four": CanvasPosition(x=1, y=0),
            "mara-pale-seam": CanvasPosition(x=2, y=0),
            "tomas-sharp-flight": CanvasPosition(x=3, y=0),
        },
    )
    manifest = build_literary_source_manifest(
        canvas,
        expected_revision=20,
        item_ids=[item.id for item in canvas.items],
        scope="book",
    )
    persist_literary_source(root, workspace_id, manifest)
    accepted = [
        AcceptedMilestoneReference(
            milestone_id="story_identity",
            revision=RevisionRef(artifact_id="identity", revision=1),
            fingerprint="identity-v1",
        ),
        AcceptedMilestoneReference(
            milestone_id="whole_story_structure",
            revision=RevisionRef(artifact_id="structure", revision=1),
            fingerprint="structure-v1",
        ),
    ]
    evidence = {
        "room-at-four": "May I look at the hinge?",
        "mara-pale-seam": "Mara tests her repair in afternoon light; the seam holds for now, while future use remains open.",
        "tomas-sharp-flight": "Tomas practices making a paper bird's shadow meet the painted branch for his own pleasure.",
        "story-vision": "preserve each resident's independent future.",
    }
    chapters = tuple(
        OutlineChapter(
            chapter_index=index,
            role=role,
            purpose=purpose,
            character_pressure=pressure,
            reader_after=reader_after,
            source_item_id=item_id,
            source_evidence=evidence[item_id],
            source_interpretation=interpretation,
            proposed_developments=(development,),
        )
        for index, role, purpose, pressure, reader_after, item_id, interpretation, development in (
            (1, "A changed view becomes a question", "Inez notices the changed screen and asks to inspect its hinge.", "Inez asks without accusation.", "The trace establishes movement, not a hand.", "room-at-four", "The request begins inquiry without naming a responsible person.", "Inez can compare what visible wear supports."),
            (2, "A seam passes its test", "Mara tests the repair in afternoon light on her own terms.", "Mara decides what counts as a sufficient repair.", "Her repair succeeds locally while future use remains open.", "mara-pale-seam", "The source presents a complete repair accomplishment apart from Inez's inquiry.", "The repair may encounter later use without becoming a clue service."),
            (3, "The shadow finds its branch", "Tomas refines a paper bird's shadow for the pleasure of exact visual craft.", "Tomas chooses whether to alter the paper or wait for the light.", "The image depends on conditions without proving who moved the screen.", "tomas-sharp-flight", "Tomas's experiment is a distinct artistic purpose.", "His craft may continue independently of the investigation."),
            (4, "Recognition leaves futures open", "Inez develops an account that preserves the residents' separate uses and the unresolved arrangement.", "Inez distinguishes explanation from accusation.", "The screen has several worthwhile possible arrangements.", "story-vision", "The author asks to preserve independent futures and leave the final arrangement open.", "Recognition can clarify use without fixing one permanent arrangement."),
        )
    )
    proposal = OutlineProposal(
        proposal_id="outline:light-behind-fold:1",
        title="The Light Behind the Fold",
        source_refs=("story_identity", "whole_story_structure", "studio-source:story-vision"),
        chapters=chapters,
        source_manifest_sha256=manifest.manifest_sha256,
        accepted_inputs_fingerprint=accepted_milestone_fingerprint(accepted),
    )
    session = SessionEnvelope.new(
        workspace_id,
        "mystery",
        "A fair tactile mystery where hinge wear, light, and shadow clarify use without accusation.",
    ).model_copy(
        update={
            "accepted_milestones": accepted,
            "continuation": ContinuationState(outline_proposal=proposal, outline_accepted=True),
        }
    )
    BeginnerSessionStore(root, workspace_id).create(session)
    return workspace_id


def test_chapter_n_plan_uses_only_its_accepted_studio_source_division(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    workspace_id = _source_bound_workspace(root)

    prepared = prepare_chapter_plan(
        root, 2, command_id="chapter-two-source-plan", workspace_id=workspace_id
    )
    request = load_host_agent_request(prepared.request_path)
    assert "Unique source passage for division II." in request.user
    assert "Unique source passage for division I." not in request.user
    assert "Unique source passage for division III." not in request.user
    assert "not accepted native Chapter events or facts" in request.system

    completed = complete_chapter_plan(
        root,
        2,
        command_id=prepared.command_id,
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    assert completed.status == "proposed"
    accept_chapter_plan(
        root,
        2,
        candidate_id=completed.candidate_id,
        command_id="accept-chapter-two-source-plan",
    )
    prepare_accepted_chapter_plan_structure_projection(root, 2)
    projected_scene = root / "chapters" / "02" / "scenes" / "scene-02-01.yaml"
    assert "Unique source passage for division II." in projected_scene.read_text(encoding="utf-8")
    assert "Unique source passage for division I." not in projected_scene.read_text(encoding="utf-8")
    assert any(
        item["chapter_index"] == 2 for item in _accepted_prior_pov_context(root, 3)
    )

    prepared_draft = prepare_chapter_generation(
        root, 2, command_id="chapter-two-source-draft"
    )
    draft_request = load_host_agent_request(prepared_draft.request_path)
    prose = (
        "Mara compares the copied mark with the fixed datum. The entries do not align. "
        "She records the discrepancy and asks to keep both pages together for another reading."
    )
    complete_chapter_generation(
        root,
        2,
        command_id="chapter-two-source-draft",
        response_payload=build_host_agent_response(draft_request, prose).model_dump(),
    )
    accept_latest_chapter(
        root,
        2,
        command_id="accept-chapter-two-source-draft",
    )

    app = BeginnerWorkspaceApplication(root, workspace_id)
    handoff = prepare_scene_realization_handoff(
        app,
        chapter_index=2,
        scene_id="scene_02_01",
        command_id="chapter-two-source-scene",
        source_excerpt="Mara compares the copied mark with the fixed datum. The entries do not align.",
    )
    scene_request = load_host_agent_request(root / handoff["request_path"])
    assert "Unique source passage for division II." in scene_request.user
    assert "Unique source passage for division I." not in scene_request.user
    assert "Unique source passage for division III." not in scene_request.user
    assert '"purpose": "Purpose 2"' in scene_request.user
    assert '"purpose": "Purpose 1"' not in scene_request.user
    assert "not accepted native Chapter content" in scene_request.user


def test_chapter_n_plan_uses_its_source_derived_outline_entry_and_exact_item(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    workspace_id = _source_derived_workspace(root)

    prepared = prepare_chapter_plan(
        root, 2, command_id="chapter-two-source-derived-plan", workspace_id=workspace_id
    )
    request = load_host_agent_request(prepared.request_path)
    assert "A Softer Light" in request.user
    assert "Mara tests her repair in afternoon light" in request.user
    assert "A seam passes its test" in request.user
    assert "A changed view becomes a question" not in request.user
    assert "Tomas practices making a paper bird" not in request.user
    assert "source_kind: source_derived_outline" in request.user
    assert "not accepted native Chapter events or facts" in request.system

    completed = complete_chapter_plan(
        root,
        2,
        command_id=prepared.command_id,
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    accepted = accept_chapter_plan(
        root,
        2,
        candidate_id=completed.candidate_id,
        command_id="accept-chapter-two-source-derived-plan",
    )
    provenance = yaml.safe_load(accepted.canonical_outline_path.read_text(encoding="utf-8"))["source_provenance"]
    assert provenance["studio_source_context"]["source_kind"] == "source_derived_outline"
    assert provenance["studio_source_context"]["source_item_id"] == "mara-pale-seam"


def test_chapter_n_source_derived_plan_refuses_changed_source_evidence(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    workspace_id = _source_derived_workspace(root)
    prepared = prepare_chapter_plan(
        root, 2, command_id="chapter-two-source-derived-stale", workspace_id=workspace_id
    )
    request = load_host_agent_request(prepared.request_path)

    source_path = root / ".auteur" / "beginner" / "workspaces" / workspace_id / "literary-source.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    source["items"][2]["canvas_item"]["content"] += " Mara changes her mind about the repair."
    source_path.write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="source changed"):
        complete_chapter_plan(
            root,
            2,
            command_id=prepared.command_id,
            response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
        )


def test_source_free_chapter_n_planning_ignores_optional_workspace_identity(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(
        root, 2, command_id="source-free-plan", workspace_id="canvas-without-literary-source"
    )
    request = load_host_agent_request(prepared.request_path)
    assert "SELECTED STUDIO SOURCE DIVISION" not in request.user


def test_chapter_n_source_bound_response_is_stale_after_working_outline_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    workspace_id = _source_bound_workspace(root)
    prepared = prepare_chapter_plan(
        root, 2, command_id="chapter-two-stale-source-plan", workspace_id=workspace_id
    )
    request = load_host_agent_request(prepared.request_path)
    store = BeginnerSessionStore(root, workspace_id)
    session = store.load()
    continuation = session.continuation
    proposal = continuation.outline_proposal
    updated_chapters = (
        proposal.chapters[0],
        proposal.chapters[1].model_copy(update={"purpose": "Revised author-reviewed purpose."}),
        *proposal.chapters[2:],
    )
    updated_proposal = proposal.model_copy(update={"chapters": updated_chapters})
    store.update(
        session.session_version,
        lambda current: current.model_copy(
            update={"continuation": current.continuation.model_copy(update={"outline_proposal": updated_proposal})}
        ),
    )
    with pytest.raises(ValueError, match="stale"):
        complete_chapter_plan(
            root,
            2,
            command_id=prepared.command_id,
            response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
        )


def test_chapter_n_acceptance_refuses_a_changed_working_outline(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    workspace_id = _source_bound_workspace(root)
    prepared = prepare_chapter_plan(
        root, 2, command_id="chapter-two-acceptance-stale-plan", workspace_id=workspace_id
    )
    request = load_host_agent_request(prepared.request_path)
    completed = complete_chapter_plan(
        root,
        2,
        command_id=prepared.command_id,
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    store = BeginnerSessionStore(root, workspace_id)
    session = store.load()
    continuation = session.continuation
    proposal = continuation.outline_proposal
    revised = proposal.chapters[1].model_copy(update={"purpose": "A changed reviewed purpose."})
    updated_proposal = proposal.model_copy(
        update={"chapters": (proposal.chapters[0], revised, *proposal.chapters[2:])}
    )
    store.update(
        session.session_version,
        lambda current: current.model_copy(
            update={"continuation": current.continuation.model_copy(update={"outline_proposal": updated_proposal})}
        ),
    )
    with pytest.raises(ValueError, match="stale"):
        accept_chapter_plan(
            root,
            2,
            candidate_id=completed.candidate_id,
            command_id="accept-stale-studio-plan",
        )
    assert not (root / "chapters" / "02" / "outline.yaml").exists()

def test_accepted_chapter_plan_projects_through_scene_chapter_and_book_expression_owners(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = tmp_path / "project"
    _project(root)

    prepared_plan = prepare_chapter_plan(root, 2, command_id="chapter-2-plan-for-expression")
    request = load_host_agent_request(prepared_plan.request_path)
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="chapter-2-plan-for-expression",
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-chapter-2-plan-for-expression",
    )
    accepted_outline = root / "chapters" / "02" / "outline.yaml"
    accepted_outline_bytes = accepted_outline.read_bytes()

    projected = prepare_accepted_chapter_plan_structure_projection(root, 2)
    cli_result = chapter_generation_main(
        ["--project", str(root), "--chapter", "2", "project-structure"]
    )
    cli_projection = json.loads(capsys.readouterr().out)

    assert cli_result == 0
    assert Path(cli_projection["chapter_outline_path"]) == accepted_outline
    assert cli_projection["scene_id_map"] == projected.scene_id_map
    assert projected.chapter_outline_path == accepted_outline
    assert accepted_outline.read_bytes() == accepted_outline_bytes
    assert projected.scene_id_map == {
        "scene-02-01": "scene_02_01",
        "scene-02-02": "scene_02_02",
    }
    artifacts = ArtifactStore(root)
    expressions = ExpressionStore(root)
    prose_by_scene = {
        "scene-02-01": "Mara compares the copied mark with the fixed datum before deciding what it can establish.",
        "scene-02-02": "Mara records what remains uncertain and asks for a controlled test.",
    }
    summary_by_scene = {
        "scene-02-01": "Mara compares the copied mark with the fixed datum.",
        "scene-02-02": "Mara records what remains uncertain and asks for a controlled test.",
    }
    for source_scene_id, prose in prose_by_scene.items():
        scene_path = root / "chapters" / "02" / "scenes" / f"{source_scene_id}.yaml"
        scene = SceneOutline.model_validate(yaml.safe_load(scene_path.read_text(encoding="utf-8")))
        assert scene.status is SceneStatus.DRAFT
        assert scene.id == projected.scene_id_map[source_scene_id]
        prompt = build_scene_prompt(scene_path)
        assert source_scene_id in prompt
        assert "Mara" in prompt
        assert summary_by_scene[source_scene_id] in prompt
        artifacts.accept(
            scene_path,
            "scene_realization",
            accepted_by="simulated-author",
            rationale="Accept the Working Scene projection of the accepted Chapter plan.",
        )
        candidate = expressions.generate(scene_path, prose)
        expressions.accept(candidate.candidate_id, accepted_by="simulated-author")

    chapters = ChapterExpressionStore(root)
    chapter = chapters.compose("chapter_02")
    assert chapter.source_order == ["scene-02-01", "scene-02-02"]
    chapters.accept(chapter.artifact_id, accepted_by="simulated-author")

    books = BookExpressionStore(root)
    book = books.compose(["chapter_01", "chapter_02"], title="A Working Book")
    export_path = books.export(book["book_expression_id"], tmp_path / "working-book.md")
    exported = export_path.read_text(encoding="utf-8")
    assert "Mara copied the ledger entry" in exported
    assert "Mara compares the copied mark" in exported
    assert books.inspect(book["book_expression_id"])["freshness"] == "fresh"


def test_chapter_n_structure_projection_maps_descriptive_scene_ids_by_plan_order(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="descriptive-scene-plan")
    request = load_host_agent_request(prepared.request_path)
    outline = yaml.safe_load(_chapter_two_plan())
    outline["scenes"][0]["scene_id"] = "records-check"
    outline["scenes"][1]["scene_id"] = "charted-test"
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="descriptive-scene-plan",
        response_payload=build_host_agent_response(
            request,
            yaml.safe_dump(outline, sort_keys=False),
        ).model_dump(),
    )
    accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-descriptive-scene-plan",
    )

    projected = prepare_accepted_chapter_plan_structure_projection(root, 2)

    assert projected.scene_id_map == {
        "records-check": "scene_02_01",
        "charted-test": "scene_02_02",
    }
    assert all(path.is_file() for path in projected.scene_paths)


def test_chapter_n_plan_rejects_response_after_accepted_context_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="stale-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())

    blueprint_path = root / "blueprint.yaml"
    blueprint_path.write_text(
        yaml.safe_dump(
            {
                **yaml.safe_load(blueprint_path.read_text(encoding="utf-8")),
                "theme": {
                    **yaml.safe_load(blueprint_path.read_text(encoding="utf-8"))["theme"],
                    "central_question": "A changed whole-story question after planning.",
                },
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="stale"):
        complete_chapter_plan(
            root,
            2,
            command_id="stale-chapter-2-plan",
            response_payload=response.model_dump(),
        )
    assert not (root / "chapters" / "02" / "outline.yaml").exists()


def test_chapter_n_plan_rejects_response_after_a_prior_accepted_event_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    bible_path = root / "bible.json"
    bible = json.loads(bible_path.read_text(encoding="utf-8"))
    bible["events"].append(
        {"chapter_index": 1, "summary": "The first accepted event remains current.", "deltas": {"test": "before"}}
    )
    bible_path.write_text(json.dumps(bible, indent=2), encoding="utf-8")

    prepared = prepare_chapter_plan(root, 2, command_id="stale-chapter-2-event-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())
    bible["events"][-1]["deltas"]["test"] = "changed"
    bible_path.write_text(json.dumps(bible, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="stale"):
        complete_chapter_plan(
            root,
            2,
            command_id="stale-chapter-2-event-plan",
            response_payload=response.model_dump(),
        )
    assert not (root / "chapters" / "02" / "outline.yaml").exists()


def test_chapter_plan_uses_named_pov_from_accepted_prior_outline(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root, generic_archetypes=True)

    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-named-pov")
    request = load_host_agent_request(prepared.request_path)

    assert "Mara" in request.user
    assert "chapters/01/outline.yaml" in request.user
    assert "generic Blueprint archetype" in request.system
    assert "accepted prior Chapter POV evidence" in request.system
    assert "target was supplied" in request.system


def test_generic_protagonist_arc_recognizes_accepted_named_pov_milestone(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    _project(
        root,
        generic_archetypes=True,
        pov_character="Mara",
        accepted_arc_milestone="Commitment to search",
    )

    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-arc-crosswalk")
    request = load_host_agent_request(prepared.request_path)

    assert "planning-only protagonist arc crosswalk" in request.user.lower()
    assert "detective" in request.user.lower()
    assert "mara" in request.user.lower()
    assert "commitment to search" in request.user.lower()
    assert "touched in chapter 1" in request.user.lower()
    assert "preserve the authored blueprint label and percentage" in request.user.lower()
    assert "does not rename the blueprint or identify the culprit" in request.user.lower()


def test_chapter_plan_reuses_prior_freshness_within_single_operation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "project"
    _project(root)

    for chapter_index in (2, 3):
        command_id = f"accepted-chapter-{chapter_index}-plan"
        prepared = prepare_chapter_plan(root, chapter_index, command_id=command_id)
        request = load_host_agent_request(prepared.request_path)
        outline = yaml.safe_load(_chapter_two_plan())
        outline["chapter_index"] = chapter_index
        for scene_index, scene in enumerate(outline["scenes"], start=1):
            scene["scene_id"] = f"scene-{chapter_index:02d}-{scene_index:02d}"
        proposed = complete_chapter_plan(
            root,
            chapter_index,
            command_id=command_id,
            response_payload=build_host_agent_response(
                request,
                yaml.safe_dump(outline, sort_keys=False),
            ).model_dump(),
        )
        accept_chapter_plan(
            root,
            chapter_index,
            candidate_id=proposed.candidate_id,
            command_id=f"accept-chapter-{chapter_index}-plan",
        )

    real_build = chapter_planning.build_contextual_chapter_plan
    calls: dict[int, int] = {}
    real_status = ArtifactStore.status
    direct_status_calls = 0

    def count_context_builds(project_root: Path, chapter_index: int, **kwargs: object):
        calls[chapter_index] = calls.get(chapter_index, 0) + 1
        return real_build(project_root, chapter_index, **kwargs)

    def count_status(store: ArtifactStore, path: Path, artifact_type: str):
        nonlocal direct_status_calls
        direct_status_calls += 1
        return real_status(store, path, artifact_type)

    monkeypatch.setattr(chapter_planning, "build_contextual_chapter_plan", count_context_builds)
    monkeypatch.setattr(ArtifactStore, "status", count_status)

    prepared = chapter_planning.prepare_chapter_plan(
        root,
        4,
        command_id="chapter-4-context-cache",
    )

    assert prepared.request_path.is_file()
    assert calls == {2: 1, 3: 1, 4: 1}
    assert direct_status_calls == 0


def test_chapter_plan_response_is_stale_after_accepted_prior_pov_changes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    context = build_contextual_chapter_plan(root, 2).context["author_context"]
    before = _accepted_source_manifest(
        root,
        context,
        chapter_index=2,
        accepted_prior_pov_context=_accepted_prior_pov_context(root, 2),
    )
    outline_path = root / "chapters" / "01" / "outline.yaml"
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    outline["scenes"][0]["pov_character"] = "Lena"
    outline_path.write_text(yaml.safe_dump(outline, sort_keys=False), encoding="utf-8")
    ArtifactStore(root).accept(
        outline_path,
        "chapter_outline",
        accepted_by="simulated-author",
        rationale="Revise the accepted POV evidence through its owner.",
    )
    after = _accepted_source_manifest(
        root,
        context,
        chapter_index=2,
        accepted_prior_pov_context=_accepted_prior_pov_context(root, 2),
    )

    assert "chapters/01/outline.yaml" in before["file_hashes"]
    assert before["file_hashes"]["chapters/01/outline.yaml"] != after["file_hashes"]["chapters/01/outline.yaml"]


def test_generic_prior_pov_label_is_not_promoted_to_a_character_name(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root, pov_character="protagonist")

    assert _accepted_prior_pov_context(root, 2) == []


def test_stale_accepted_plan_does_not_supply_current_prior_pov_evidence(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    bible_path = root / "bible.json"
    bible = json.loads(bible_path.read_text(encoding="utf-8"))
    bible["events"].append(
        {"chapter_index": 1, "summary": "The accepted event before planning.", "deltas": {}}
    )
    bible_path.write_text(json.dumps(bible, indent=2), encoding="utf-8")
    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-pov-freshness")
    request = load_host_agent_request(prepared.request_path)
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="chapter-2-pov-freshness",
        response_payload=build_host_agent_response(request, _chapter_two_plan()).model_dump(),
    )
    accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-chapter-2-pov-freshness",
    )

    bible["events"][-1]["summary"] = "The accepted event changed after planning."
    bible_path.write_text(json.dumps(bible, indent=2), encoding="utf-8")
    outline_path = root / "chapters" / "02" / "outline.yaml"
    assert ArtifactStore(root).status(outline_path, "chapter_outline").freshness == "fresh"

    current_povs = _accepted_prior_pov_context(root, 3)
    assert [item["chapter_index"] for item in current_povs] == [1]

def test_chapter_plan_conflict_response_is_idempotent_and_cannot_be_replaced(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="conflicting-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    conflict_payload = build_host_agent_response(
        request,
        yaml.safe_dump({
            "scope": "chapter",
            "chapter_index": 2,
            "conflict_report": "The accepted context does not establish the next point of view.",
        }),
    )

    first = complete_chapter_plan(
        root,
        2,
        command_id="conflicting-chapter-2-plan",
        response_payload=conflict_payload.model_dump(),
    )
    repeated = complete_chapter_plan(
        root,
        2,
        command_id="conflicting-chapter-2-plan",
        response_payload=conflict_payload.model_dump(),
    )
    assert first.status == repeated.status == "conflict"
    assert first.conflict_report == repeated.conflict_report
    assert not (root / "chapters" / "02" / "outline.yaml").exists()

    replacement = build_host_agent_response(request, _chapter_two_plan())
    with pytest.raises(ValueError, match="different response"):
        complete_chapter_plan(
            root,
            2,
            command_id="conflicting-chapter-2-plan",
            response_payload=replacement.model_dump(),
        )


def test_chapter_n_plan_is_proposed_then_explicitly_accepted_before_drafting(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    accepted_prior = _accepted_prior_chapters(root, 2)
    assert [chapter.chapter_index for chapter in accepted_prior] == [1]

    prepared = prepare_chapter_plan(root, 2, command_id="chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    assert request.role == "chapter_planning"
    assert "Carry the story through Chapter 1." in request.user
    assert not (root / "chapters" / "02" / "outline.yaml").exists()

    response = build_host_agent_response(request, _chapter_two_plan())
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="chapter-2-plan",
        response_payload=response.model_dump(),
    )
    assert proposed.status == "proposed"
    assert proposed.candidate_id == "chapter-2-plan"
    assert not (root / "chapters" / "02" / "outline.yaml").exists()
    assert ArtifactStore(root).status(proposed.candidate_path, "chapter_outline").lifecycle is not Lifecycle.ACCEPTED

    accepted = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-chapter-2-plan",
    )
    repeated_acceptance = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="retry-accept-chapter-2-plan",
    )
    outline_path = root / "chapters" / "02" / "outline.yaml"
    status = ArtifactStore(root).status(outline_path, "chapter_outline")
    outline = yaml.safe_load(outline_path.read_text(encoding="utf-8"))
    assert accepted.status == "accepted"
    assert accepted.accepted_snapshot_path == repeated_acceptance.accepted_snapshot_path
    assert hashlib.sha256(accepted.accepted_snapshot_path.read_bytes()).hexdigest() == accepted.content_hash
    assert accepted.canonical_outline_path == outline_path
    assert repeated_acceptance.command_id == accepted.command_id
    assert status.lifecycle is Lifecycle.ACCEPTED
    assert outline["chapter_summary"].startswith("Mara tests what the ledger")
    assert outline["source_provenance"]["accepted_chapter_refs"] == [
        "chapters/01/expression/chapter_v001.md"
    ]

    prepared_draft = prepare_chapter_generation(root, 2, command_id="chapter-2-draft")
    draft_request = load_host_agent_request(prepared_draft.request_path)
    assert draft_request.role == "chapter_generation"
    assert "Mara tests what the ledger" in draft_request.user
    assert "Mara copied the ledger entry" in draft_request.user
    assert not (root / "chapters" / "02" / "final.md").exists()

    draft_response = build_host_agent_response(
        draft_request,
        "Mara laid the copy beside the datum and found the marks did not share a reference.",
    )
    completed = complete_chapter_generation(
        root,
        2,
        command_id="chapter-2-draft",
        response_payload=draft_response.model_dump(),
    )
    assert completed.draft_version == 1
    assert (root / "chapters" / "02" / "draft_v1.md").is_file()
    assert not (root / "chapters" / "02" / "final.md").exists()

    acceptance = accept_latest_chapter(
        root,
        2,
        command_id="accept-chapter-2-after-plan",
    )
    assert (root / "chapters" / "02" / "final.md").is_file()
    assert acceptance.authority_result.is_success
    projected = prepare_accepted_chapter_plan_structure_projection(root, 2)
    assert projected.scene_id_map == {
        "scene-02-01": "scene_02_01",
        "scene-02-02": "scene_02_02",
    }


def test_chapter_plan_proposal_receipt_cannot_redirect_to_an_external_file(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="contained-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())
    complete_chapter_plan(
        root,
        2,
        command_id="contained-chapter-2-plan",
        response_payload=response.model_dump(),
    )

    receipt_path = prepared.request_path.with_name("contained-chapter-2-plan.receipt.json")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["candidate_path"] = "../../outside.yaml"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="inside the project"):
        complete_chapter_plan(
            root,
            2,
            command_id="contained-chapter-2-plan",
            response_payload=response.model_dump(),
        )


def test_changed_accepted_chapter_context_blocks_drafting_from_old_plan(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = tmp_path / "project"
    _project(root)
    prepared = prepare_chapter_plan(root, 2, command_id="context-bound-chapter-2-plan")
    request = load_host_agent_request(prepared.request_path)
    response = build_host_agent_response(request, _chapter_two_plan())
    proposed = complete_chapter_plan(
        root,
        2,
        command_id="context-bound-chapter-2-plan",
        response_payload=response.model_dump(),
    )
    accepted = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="accept-context-bound-chapter-2-plan",
    )

    prior_scene = root / "chapters" / "01" / "scenes" / "scene_01_01.yaml"
    expressions = ExpressionStore(root)
    revised_prior = expressions.generate(
        prior_scene,
        "Mara copied the ledger entry, then added the fixed datum and its date beside it.",
    )
    expressions.accept(revised_prior.candidate_id, accepted_by="simulated-author")
    chapter_expressions = ChapterExpressionStore(root)
    revised_chapter = chapter_expressions.compose("chapter_01")
    chapter_expressions.accept(revised_chapter.artifact_id, accepted_by="simulated-author")

    projection = project_chapter_planning(root, 2)
    assert projection["outline_status"] == "accepted"
    assert projection["outline_source_current"] is False
    assert projection["outline_freshness"] == "stale"
    assert projection["outline_ready"] is False

    repeated_acceptance = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="retry-accept-after-context-change",
    )
    assert repeated_acceptance.status == "accepted"
    assert repeated_acceptance.command_id == accepted.command_id
    assert repeated_acceptance.content_hash == accepted.content_hash

    cli_result = chapter_generation_main(
        ["--project", str(root), "--chapter", "2", "prepare", "--command-id", "stale-cli-draft"]
    )
    assert cli_result == 2
    assert "stale" in capsys.readouterr().err.casefold()
    assert not (root / ".auteur" / "beginner" / "chapter_generation" / "chapter-02" / "stale-cli-draft.request.json").exists()

    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        generation_request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/chapters/2/generation/prepare",
            data=b'{"command_id":"stale-context-draft"}',
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with pytest.raises(HTTPError) as error:
            urlopen(generation_request)
        assert error.value.code == 422
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()

    replacement_request = prepare_chapter_plan(root, 2, command_id="replacement-chapter-2-plan")
    replacement_host_request = load_host_agent_request(replacement_request.request_path)
    replacement_response = build_host_agent_response(replacement_host_request, _chapter_two_plan())
    replacement = complete_chapter_plan(
        root,
        2,
        command_id="replacement-chapter-2-plan",
        response_payload=replacement_response.model_dump(),
    )
    assert replacement.status == "proposed"
    assert project_chapter_planning(root, 2)["outline_ready"] is False
    replaced = accept_chapter_plan(
        root,
        2,
        candidate_id=replacement.candidate_id,
        command_id="accept-replacement-chapter-2-plan",
    )
    assert replaced.status == "accepted"
    replacement_projection = project_chapter_planning(root, 2)
    assert replacement_projection["outline_ready"] is True
    assert ArtifactStore(root).status(replaced.canonical_outline_path, "chapter_outline").revision == 2
    replayed_original = accept_chapter_plan(
        root,
        2,
        candidate_id=proposed.candidate_id,
        command_id="retry-original-plan-after-replacement",
    )
    assert replayed_original.accepted_snapshot_path == accepted.accepted_snapshot_path
    assert replayed_original.content_hash == accepted.content_hash
    assert hashlib.sha256(replayed_original.accepted_snapshot_path.read_bytes()).hexdigest() == accepted.content_hash
    assert replayed_original.canonical_outline_path == replaced.canonical_outline_path
    assert hashlib.sha256(replayed_original.canonical_outline_path.read_bytes()).hexdigest() != accepted.content_hash


def test_chapter_plan_projection_rejects_outline_symlink_before_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "project"
    _project(root)
    outside = tmp_path / "outside.yaml"
    outside.write_text(_chapter_two_plan(), encoding="utf-8")
    outline_path = root / "chapters" / "02" / "outline.yaml"
    outline_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        outline_path.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"creating a file symlink is unavailable: {exc}")

    original_read_text = Path.read_text

    def reject_outside_read(path: Path, *args: object, **kwargs: object) -> str:
        if path.resolve() == outside.resolve():
            raise AssertionError("the Chapter planning projection read an external outline")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", reject_outside_read)
    with pytest.raises(ValueError, match="inside the project"):
        project_chapter_planning(root, 2)


def test_served_chapter_n_plan_and_draft_handoff_uses_existing_owners(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _project(root)
    workspace_id = _source_bound_workspace(root)
    (root / "chapters" / "2").mkdir()
    server = BeginnerWorkspaceServer(root, port=0)
    thread = server.start_in_thread()
    try:
        with urlopen(f"http://127.0.0.1:{server.port}/api/beginner/chapters/2/plan") as response:
            context = yaml.safe_load(response.read().decode("utf-8"))
        assert context["planning"]["context"]["author_context"]["evidence_index"]["accepted_chapter_refs"]

        prepare_request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/chapters/2/plan/prepare",
            data=json.dumps(
                {"command_id": "served-chapter-2-plan", "workspace_id": workspace_id}
            ).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urlopen(prepare_request) as response:
            prepared = yaml.safe_load(response.read().decode("utf-8"))
        host_request = load_host_agent_request(root / prepared["request_path"])
        assert "Unique source passage for division II." in host_request.user
        assert "Unique source passage for division I." not in host_request.user
        assert "Unique source passage for division III." not in host_request.user
        response_payload = build_host_agent_response(host_request, _chapter_two_plan())
        write_host_agent_response(root / prepared["response_path"], response_payload)
        completed = complete_chapter_plan(
            root,
            2,
            command_id=prepared["command_id"],
            response_payload=response_payload.model_dump(),
        )
        assert completed.status == "proposed"

        with urlopen(f"http://127.0.0.1:{server.port}/api/beginner/chapters/2/plan") as response:
            proposal = yaml.safe_load(response.read().decode("utf-8"))["planning"]
        assert proposal["latest_plan"]["status"] == "proposed"
        assert proposal["candidate"]["chapter_summary"].startswith("Mara tests what the ledger")

        accept_request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/chapters/2/plan/accept",
            data=b'{"candidate_id":"served-chapter-2-plan","command_id":"served-accept-chapter-2-plan"}',
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urlopen(accept_request) as response:
            accepted = yaml.safe_load(response.read().decode("utf-8"))
        assert accepted["status"] == "accepted"
        assert accepted["accepted_snapshot_path"] == (
            ".auteur/beginner/chapter_planning/chapter-02/served-chapter-2-plan.candidate.yaml"
        )
        assert accepted["canonical_outline_path"] == "chapters/2/outline.yaml"
        snapshot_bytes = (root / accepted["accepted_snapshot_path"]).read_bytes()
        assert hashlib.sha256(snapshot_bytes).hexdigest() == accepted["content_hash"]
        accepted_plan = project_chapter_planning(root, 2)
        assert accepted_plan["outline_ready"], {
            key: accepted_plan[key]
            for key in ("outline_status", "outline_health", "outline_freshness", "outline_source_current")
        }

        generation_request = Request(
            f"http://127.0.0.1:{server.port}/api/beginner/chapters/2/generation/prepare",
            data=b'{"command_id":"served-chapter-2-draft"}',
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urlopen(generation_request) as response:
                generation = yaml.safe_load(response.read().decode("utf-8"))
        except HTTPError as error:
            pytest.fail(f"generation prepare returned {error.code}: {error.read().decode('utf-8')}")
        draft_request = load_host_agent_request(root / generation["request_path"])
        assert draft_request.role == "chapter_generation"
        assert "Mara copied the ledger entry" in draft_request.user
    finally:
        server.stop()
        thread.join(timeout=2)
        assert not thread.is_alive()
