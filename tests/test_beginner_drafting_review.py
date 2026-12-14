import hashlib
import json
import threading
from pathlib import Path

import pytest

from auteur.beginner.drafting import review_candidate_chapter
from auteur.beginner.post_draft import chapter_review_upstream_fingerprint, project_draft_review
from auteur.blueprint import StoryBlueprint
from auteur.llm import LLMResponse
from auteur.llm.fake import FakeClient
from auteur.project import Project


_BLUEPRINT = Path(__file__).parent.parent / "examples" / "sample_blueprint.yaml"


def _candidate_project(tmp_path: Path) -> tuple[Project, Path]:
    project = Project.init(tmp_path / "project", StoryBlueprint.from_yaml(_BLUEPRINT))
    project.bible.save()
    project.write_outline(
        1,
        {
            "scope": "chapter",
            "chapter_index": 1,
            "chapter_summary": "The investigator records the limits of a new clue.",
            "scenes": [{"scene_id": "scene-01-01", "pov_character": "Mara"}],
        },
    )
    draft = project.write_draft(1, 1, "Mara recorded the clue without claiming what it proved.")
    (project.chapter_dir(1) / "draft_v1.meta.json").write_text(
        json.dumps({
            "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "upstream_fingerprint": chapter_review_upstream_fingerprint(project.path, 1),
            "status": "working",
        }),
        encoding="utf-8",
    )
    return project, draft


def _review_client() -> FakeClient:
    return FakeClient([
        LLMResponse(text="findings: []", input_tokens=3, output_tokens=2)
        for _ in range(5)
    ])


def test_review_candidate_runs_existing_critics_and_records_exact_fresh_artifact(tmp_path: Path) -> None:
    project, draft = _candidate_project(tmp_path)
    client = _review_client()
    candidate_sha = hashlib.sha256(draft.read_bytes()).hexdigest()
    assert project_draft_review(project.path, 1).review_action_ready is True

    result = review_candidate_chapter(
        project.path,
        1,
        draft_version=1,
        candidate_sha256=candidate_sha,
        llm=client,
    )

    assert result.reused is False
    assert len(client.calls) == 5
    assert result.validation_path == project.chapter_dir(1) / "validation_v1.json"
    report = json.loads(result.validation_path.read_text(encoding="utf-8"))
    assert report["chapter_index"] == 1
    assert report["iteration"] == 1
    assert report["passed"] is True
    assert (project.chapter_dir(1) / "final.md").is_file() is False
    review = project_draft_review(project.path, 1)
    assert review.review_available is True
    assert review.review_artifact == "validation_v1.json"
    assert review.stale is False
    assert review.review_stale is False
    assert review.review_action_ready is False


def test_review_candidate_rejects_stale_hash_before_provider_calls(tmp_path: Path) -> None:
    project, _draft = _candidate_project(tmp_path)
    client = _review_client()

    with pytest.raises(ValueError, match="candidate changed"):
        review_candidate_chapter(
            project.path,
            1,
            draft_version=1,
            candidate_sha256="0" * 64,
            llm=client,
        )

    assert client.calls == []
    assert not (project.chapter_dir(1) / "validation_v1.json").exists()


def test_review_candidate_requires_current_source_freshness_metadata(tmp_path: Path) -> None:
    project, draft = _candidate_project(tmp_path)
    metadata_path = project.chapter_dir(1) / "draft_v1.meta.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata.pop("upstream_fingerprint")
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    client = _review_client()

    with pytest.raises(ValueError, match="stale against the current story context"):
        review_candidate_chapter(
            project.path,
            1,
            draft_version=1,
            candidate_sha256=hashlib.sha256(draft.read_bytes()).hexdigest(),
            llm=client,
        )

    assert client.calls == []
    assert not (project.chapter_dir(1) / "validation_v1.json").exists()


def test_review_candidate_reuses_existing_matching_report_without_second_provider_call(tmp_path: Path) -> None:
    project, draft = _candidate_project(tmp_path)
    client = _review_client()
    args = {
        "draft_version": 1,
        "candidate_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
        "llm": client,
    }

    first = review_candidate_chapter(project.path, 1, **args)
    second = review_candidate_chapter(project.path, 1, **args)

    assert first.reused is False
    assert second.reused is True
    assert len(client.calls) == 5


def test_review_candidate_becomes_stale_when_upstream_outline_changes(tmp_path: Path) -> None:
    project, draft = _candidate_project(tmp_path)
    client = _review_client()
    review_candidate_chapter(
        project.path,
        1,
        draft_version=1,
        candidate_sha256=hashlib.sha256(draft.read_bytes()).hexdigest(),
        llm=client,
    )
    outline_path = project.chapter_dir(1) / "outline.yaml"
    outline_path.write_text(outline_path.read_text(encoding="utf-8") + "# changed\n", encoding="utf-8")

    projection = project_draft_review(project.path, 1)

    assert projection.stale is True
    assert projection.review_available is False
    assert projection.review_error == "The draft was prepared against an older story plan."



@pytest.mark.parametrize("mutation", ["replace", "newer", "accept"])
def test_review_discards_results_when_candidate_changes_during_critics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    import auteur.beginner.drafting as drafting

    project, draft = _candidate_project(tmp_path)
    candidate_sha = hashlib.sha256(draft.read_bytes()).hexdigest()

    def mutate(**_kwargs):
        if mutation == "replace":
            draft.write_text("New prose arrived during review.", encoding="utf-8")
        elif mutation == "newer":
            project.write_draft(1, 2, "A newer draft arrived during review.")
        else:
            (project.chapter_dir(1) / "final.md").write_bytes(draft.read_bytes())
        return drafting.ValidationReport(chapter_index=1, iteration=1, passed=True, findings=[])

    monkeypatch.setattr(drafting, "_run_critics_via_runtime", mutate)
    with pytest.raises(RuntimeError, match="changed while its review was running"):
        review_candidate_chapter(
            project.path, 1, draft_version=1, candidate_sha256=candidate_sha, llm=_review_client()
        )
    assert not (project.chapter_dir(1) / "validation_v1.json").exists()
    metadata = json.loads((project.chapter_dir(1) / "draft_v1.meta.json").read_text(encoding="utf-8"))
    assert "reviewed_candidate_sha256" not in metadata


def test_duplicate_review_waits_without_blocking_project_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import auteur.beginner.drafting as drafting
    from auteur.beginner.persistence import _FilesystemLock

    project, draft = _candidate_project(tmp_path)
    candidate_sha = hashlib.sha256(draft.read_bytes()).hexdigest()
    critic_started = threading.Event()
    release_critic = threading.Event()
    calls = 0
    results = []

    def critics(**_kwargs):
        nonlocal calls
        calls += 1
        critic_started.set()
        assert release_critic.wait(timeout=5)
        return drafting.ValidationReport(chapter_index=1, iteration=1, passed=True, findings=[])

    monkeypatch.setattr(drafting, "_run_critics_via_runtime", critics)
    request = dict(project_root=project.path, chapter_index=1, draft_version=1,
                   candidate_sha256=candidate_sha, llm=_review_client())
    first = threading.Thread(target=lambda: results.append(review_candidate_chapter(**request)))
    second = threading.Thread(target=lambda: results.append(review_candidate_chapter(**request)))
    first.start()
    assert critic_started.wait(timeout=5)
    # Authoring can still acquire the project mutation lock while a review is waiting on its provider.
    with _FilesystemLock(project.path / ".auteur" / "beginner" / "chapter-review.lock"):
        pass
    second.start()
    release_critic.set()
    first.join(timeout=5)
    second.join(timeout=5)
    assert not first.is_alive() and not second.is_alive()
    assert calls == 1
    assert len(results) == 2
    assert sorted(result.reused for result in results) == [False, True]
