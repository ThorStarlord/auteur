from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable

import yaml

from auteur.artifact_schema import require_supported_schema
from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class Lifecycle(str, Enum):
    DRAFT = "draft"
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REPLACED = "replaced"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class ReviewState(str, Enum):
    NONE = "none"
    REVIEW_REQUIRED = "review_required"
    ACKNOWLEDGED_DIVERGENCE = "acknowledged_divergence"


class DependencyKind(str, Enum):
    SEMANTIC = "semantic"
    STRUCTURAL = "structural"
    STATE_ORDER = "state_order"


class DependencySource(str, Enum):
    DECLARED = "declared"
    INFERRED = "inferred"
    GENERATED = "generated"
    SUGGESTED = "suggested"


class Projection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    version: int = 1
    fields: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class DependencySpec:
    artifact_id: str
    artifact_type: str
    path: Path
    kind: DependencyKind
    source: DependencySource
    fields: list[str] = field(default_factory=list)
    projection: Projection | None = None


class DependencyRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    artifact_id: str
    artifact_type: str
    path: str
    kind: DependencyKind
    source: DependencySource
    projection: Projection = Field(default_factory=lambda: Projection(id="full", fields=[]))
    projected_hash: str | None = Field(default=None, validation_alias=AliasChoices("projected_hash", "content_hash"), serialization_alias="projected_hash")
    full_content_hash: str | None = None
    # Compatibility field retained for existing consumers.
    fields: list[str] = Field(default_factory=list)
    revision: int | None = None

    @property
    def content_hash(self) -> str | None:
        return self.projected_hash


class StaleReason(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    dependency_id: str
    previous_revision: int | None = None
    current_revision: int | None = None
    affected_fields: list[str] = Field(default_factory=list)
    recommended_action: str = "review"
    severity: str = "review_required"
    summary: str = ""


class ArtifactMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    artifact_id: str
    artifact_type: str
    schema_version: int = 1
    revision: int = 1
    authority: str = "canonical"
    lifecycle: Lifecycle = Lifecycle.DRAFT
    review_state: ReviewState = ReviewState.NONE
    content_hash: str
    dependencies: list[DependencyRecord] = Field(default_factory=list)
    stale_reasons: list[StaleReason] = Field(default_factory=list)
    invalid_reasons: list[str] = Field(default_factory=list)
    provenance_state: str = "tracked"
    accepted_at: str | None = None
    accepted_by: str | None = None
    rationale: str | None = None
    # Computed status; never serialized into the sidecar.
    health: str = "valid"
    freshness: str = "fresh"
    summary: str = ""
    recommended_action: str = ""


def _normalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _normalize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, Enum):
        return value.value
    return value


def canonical_content_hash(path: Path, fields: list[str] | None = None) -> str:
    """Hash semantic YAML/JSON content, independent of formatting and key order."""
    if path.suffix.lower() in {".yaml", ".yml", ".json"}:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if fields and isinstance(data, dict):
            projected = {}
            for field in fields:
                value: Any = data
                for part in field.split("."):
                    value = value.get(part) if isinstance(value, dict) else None
                projected[field] = value
            data = projected
        payload = json.dumps(_normalize(data), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    else:
        text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        text = "\n".join(line.rstrip(" ") for line in text).rstrip("\n") + "\n"
        payload = unicodedata.normalize("NFC", text)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ArtifactStore:
    """File-backed sidecar metadata store for the StoryIdentity pilot chain."""

    def __init__(self, project: Path):
        self.project = Path(project)
        self.root = self.project / ".auteur" / "state" / "artifacts"

    def sidecar_path(self, artifact_id: str) -> Path:
        return self.root / f"{artifact_id}.yaml"

    def _artifact_id(self, path: Path) -> str:
        path = Path(path)
        if path.name == "outline.yaml" and path.parent.name.isdigit():
            return f"chapter_{path.parent.name}"
        return path.stem

    def artifact_id_for(self, path: Path) -> str:
        """Return the stable artifact identifier for a project path."""
        return self._artifact_id(path)

    def _stored_path(self, path: Path) -> str:
        try:
            return str(Path(path).resolve().relative_to(self.project.resolve()))
        except ValueError:
            return str(path)

    def _resolved_path(self, stored_path: str) -> Path:
        candidate = Path(stored_path)
        return candidate if candidate.is_absolute() else self.project / candidate

    def _knowledge_invalid(self, path: Path, metadata: ArtifactMetadata) -> list[str]:
        """Adapt Layer 3 validation into provenance health without owning its rules."""
        if metadata.artifact_type != "scene_realization":
            return []
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            previous_record = next((item for item in metadata.dependencies if item.kind is DependencyKind.STATE_ORDER), None)
            if previous_record and isinstance(raw, dict) and isinstance(raw.get("entry_knowledge"), list):
                previous_raw = yaml.safe_load(self._resolved_path(previous_record.path).read_text(encoding="utf-8")) or {}
                known = {item.get("what") for item in previous_raw.get("exit_knowledge", []) if isinstance(item, dict)}
                return [
                    f"knowledge:impossible_knowledge:{item.get('what')}"
                    for item in raw["entry_knowledge"]
                    if isinstance(item, dict) and item.get("source") == "chapter_position" and item.get("what") not in known
                ]
            # Older realization artifacts contain only scene intent fields and
            # have no Layer 3 knowledge contract to validate.
            has_structured_knowledge = isinstance(raw, dict) and (
                isinstance(raw.get("entry_state"), dict)
                or isinstance(raw.get("exit_state"), dict)
                or isinstance(raw.get("entry_knowledge"), list)
                or isinstance(raw.get("exit_knowledge"), list)
            )
            if isinstance(raw, dict) and not has_structured_knowledge:
                return []
            from auteur.narrative_realization.loader.scene_loader import SceneLoader
            from auteur.narrative_realization.validator.knowledge_validator import KnowledgeValidator
            scene = SceneLoader().load_scene(str(path))
            result = KnowledgeValidator().validate_scene(scene)
            reasons = [f"knowledge:{violation.violation_type.value}:{violation.fact_what}" for violation in result.violations]
            previous = next((item for item in metadata.dependencies if item.kind is DependencyKind.STATE_ORDER), None)
            if previous and scene.entry_state:
                predecessor_path = self._resolved_path(previous.path)
                predecessor = SceneLoader().load_scene(str(predecessor_path))
                known = {fact.what for fact in (predecessor.exit_state.knowledge if predecessor.exit_state else [])}
                for fact in scene.entry_state.knowledge:
                    if fact.source == "chapter_position" and fact.what not in known:
                        reasons.append(f"knowledge:impossible_knowledge:{fact.what}")
            return reasons
        except (OSError, yaml.YAMLError):
            # Parsing failures are represented by the existing malformed-source
            # check; do not allow them to masquerade as valid knowledge state.
            return ["knowledge:validation_unavailable"]
        except (TypeError, ValueError, AttributeError, KeyError):
            # A structurally unexpected scene is unsafe to promote until the
            # owning Layer 3 validator can inspect it deterministically.
            return ["knowledge:validation_unavailable"]

    def content_hash(self, path: Path, fields: list[str] | None = None) -> str:
        return canonical_content_hash(Path(path), fields)

    def _load(self, artifact_id: str) -> ArtifactMetadata | None:
        sidecar = self.sidecar_path(artifact_id)
        if not sidecar.exists():
            return None
        raw = yaml.safe_load(sidecar.read_text(encoding="utf-8")) or {}
        require_supported_schema(raw)
        return ArtifactMetadata.model_validate(raw)

    def current(self, artifact_id: str) -> ArtifactMetadata | None:
        return self._load(artifact_id)

    def _revision_dir(self, artifact_id: str) -> Path:
        return self.root / "revisions" / artifact_id

    def list_revisions(self, artifact_id: str) -> list[int]:
        directory = self._revision_dir(artifact_id)
        return sorted(int(p.stem) for p in directory.glob("*.yaml") if p.stem.isdigit()) if directory.exists() else []

    def get_revision(self, artifact_id: str, revision: int) -> ArtifactMetadata:
        path = self._revision_dir(artifact_id) / f"{revision:06d}.yaml"
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        require_supported_schema(raw)
        return ArtifactMetadata.model_validate(raw)

    def _write(self, metadata: ArtifactMetadata, *, snapshot: bool = True) -> ArtifactMetadata:
        self.root.mkdir(parents=True, exist_ok=True)
        payload = metadata.model_dump(mode="json", exclude={"health", "freshness", "summary", "recommended_action"})
        rendered = yaml.safe_dump(payload, sort_keys=False)
        current = self.sidecar_path(metadata.artifact_id)
        temporary = current.with_suffix(".tmp")
        temporary.write_text(rendered, encoding="utf-8")
        temporary.replace(current)
        if snapshot:
            directory = self._revision_dir(metadata.artifact_id)
            directory.mkdir(parents=True, exist_ok=True)
            revision = directory / f"{metadata.revision:06d}.yaml"
            if not revision.exists():
                revision.write_text(rendered, encoding="utf-8")
        return metadata

    def _records(self, specs: list[DependencySpec]) -> list[DependencyRecord]:
        records: list[DependencyRecord] = []
        for spec in specs:
            dependency = self._load(spec.artifact_id)
            records.append(
                DependencyRecord(
                    artifact_id=spec.artifact_id,
                    artifact_type=spec.artifact_type,
                    path=self._stored_path(spec.path),
                    kind=spec.kind,
                    source=spec.source,
                    projection=spec.projection or Projection(id="full", fields=spec.fields),
                    fields=spec.fields,
                    revision=dependency.revision if dependency else None,
                    projected_hash=self.content_hash(spec.path, spec.fields) if spec.path.exists() else None,
                    full_content_hash=self.content_hash(spec.path) if spec.path.exists() else None,
                )
            )
        return records

    def _infer_dependencies(self, path: Path, artifact_type: str) -> list[DependencySpec]:
        specs: list[DependencySpec] = []
        identity = self.project / "story_identity.yaml"
        blueprint = self.project / "blueprint.yaml"
        semantic_fields = ["genre", "emotional_core", "target_experience", "story_type", "central_engine", "core_answer", "not_this", "open_questions", "recommendation_mode", "best_basis", "why_this_is_best", "rejected_directions", "author_overrides", "characters", "genre_contract_snapshot"]
        identity_projection = Projection(id="story_identity.structural", version=1, fields=semantic_fields)
        if artifact_type == "blueprint" and identity.exists():
            specs.append(DependencySpec("story_identity", "story_identity", identity, DependencyKind.SEMANTIC, DependencySource.INFERRED, semantic_fields, identity_projection))
        elif artifact_type == "chapter_outline":
            chapter_id = self._artifact_id(path)
            if identity.exists():
                specs.append(DependencySpec("story_identity", "story_identity", identity, DependencyKind.SEMANTIC, DependencySource.INFERRED, semantic_fields, identity_projection))
            if blueprint.exists():
                fields = [f"chapters.{chapter_id}"]
                specs.append(DependencySpec("blueprint", "blueprint", blueprint, DependencyKind.STRUCTURAL, DependencySource.INFERRED, fields, Projection(id="blueprint.chapter", version=1, fields=fields)))
        elif artifact_type == "scene_realization":
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                chapter_id = data.get("chapter_id") or data.get("chapter")
                if blueprint.exists() and data.get("blueprint_fields"):
                    fields = list(data["blueprint_fields"])
                    specs.append(DependencySpec("blueprint", "blueprint", blueprint, DependencyKind.SEMANTIC, DependencySource.INFERRED, fields, Projection(id="blueprint.scene", version=1, fields=fields)))
                elif blueprint.exists() and chapter_id:
                    fields = [f"chapters.{chapter_id}"]
                    specs.append(DependencySpec("blueprint", "blueprint", blueprint, DependencyKind.STRUCTURAL, DependencySource.INFERRED, fields, Projection(id="blueprint.chapter", version=1, fields=fields)))
                if chapter_id:
                    chapter_path = next((candidate for candidate in (self.project / f"{chapter_id}.yaml", self.project / "chapters" / str(chapter_id) / "outline.yaml") if candidate.exists()), None)
                    chapter_number = str(chapter_id).removeprefix("chapter_")
                    if chapter_path is None and chapter_number.isdigit():
                        chapter_path = next((
                            candidate for candidate in self.project.glob("chapters/*/outline.yaml")
                            if candidate.parent.name.isdigit() and int(candidate.parent.name) == int(chapter_number)
                        ), None)
                    if chapter_path:
                        specs.append(DependencySpec(self._artifact_id(chapter_path), "chapter_outline", chapter_path, DependencyKind.STRUCTURAL, DependencySource.INFERRED))
                follows = ((data.get("temporal_relation") or {}).get("follows_scene"))
                if follows:
                    previous = next((candidate for candidate in (path.parent / f"{follows}.yaml", self.project / "scenes" / f"{follows}.yaml") if candidate.exists()), None)
                    if previous is None:
                        matches = []
                        for candidate in path.parent.glob("*.yaml"):
                            if candidate.resolve() == path.resolve():
                                continue
                            try:
                                candidate_data = yaml.safe_load(candidate.read_text(encoding="utf-8"))
                            except (OSError, yaml.YAMLError):
                                continue
                            if isinstance(candidate_data, dict) and candidate_data.get("id") == follows:
                                matches.append(candidate)
                        if len(matches) == 1:
                            previous = matches[0]
                    if previous:
                        specs.append(DependencySpec(str(follows), "scene_realization", previous, DependencyKind.STATE_ORDER, DependencySource.INFERRED))
            except (OSError, yaml.YAMLError):
                pass
        return specs

    def adopt(self, path: Path, artifact_type: str) -> ArtifactMetadata:
        artifact_id = self._artifact_id(path)
        return self._write(
            ArtifactMetadata(
                artifact_id=artifact_id,
                artifact_type=artifact_type,
                content_hash=self.content_hash(path),
                provenance_state="tracked",
                lifecycle=Lifecycle.DRAFT,
            )
        )

    def accept(
        self,
        path: Path,
        artifact_type: str,
        dependencies: list[DependencySpec] | None = None,
        *,
        accepted_by: str = "author",
        rationale: str | None = None,
        acknowledge_divergence: bool = False,
        record_accepted_at: bool = False,
    ) -> ArtifactMetadata | None:
        artifact_id = self._artifact_id(path)
        previous = self._load(artifact_id)
        if previous and previous.lifecycle is Lifecycle.ARCHIVED:
            return None
        if dependencies is not None:
            records = self._records(dependencies)
        elif previous and acknowledge_divergence:
            records = self._records(self._infer_dependencies(path, artifact_type))
        elif previous:
            records = self._records(self._infer_dependencies(path, artifact_type))
        else:
            records = self._records(self._infer_dependencies(path, artifact_type))
        acknowledged_reasons = self.status(path, artifact_type).stale_reasons if acknowledge_divergence and previous else []
        metadata = ArtifactMetadata(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            schema_version=previous.schema_version if previous else 1,
            revision=(previous.revision + 1) if previous else 1,
            authority="canonical",
            lifecycle=Lifecycle.ACCEPTED,
            review_state=ReviewState.ACKNOWLEDGED_DIVERGENCE if acknowledge_divergence else ReviewState.NONE,
            content_hash=self.content_hash(path),
            dependencies=records,
            stale_reasons=acknowledged_reasons,
            provenance_state="tracked",
            accepted_at=(
                datetime.now(timezone.utc).isoformat()
                if record_accepted_at
                else None
            ),
            accepted_by=accepted_by,
            rationale=rationale,
        )
        return self._write(metadata)

    def status(self, path: Path, artifact_type: str) -> ArtifactMetadata:
        return self._status(path, artifact_type, self._project_artifact_id_counts())

    def status_many(
        self,
        artifacts: Iterable[tuple[Path, str]],
    ) -> dict[Path, ArtifactMetadata]:
        """Project artifact statuses with one duplicate-ID scan for this snapshot."""
        requested = list(artifacts)
        if not requested:
            return {}
        artifact_id_counts = self._project_artifact_id_counts()
        return {
            path: self._status(path, artifact_type, artifact_id_counts)
            for path, artifact_type in requested
        }

    def _project_artifact_id_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for candidate in self.project.rglob("*.yaml"):
            if ".auteur" in candidate.parts:
                continue
            # Chapter planning retains this pre-provenance copy beside the live outline.
            if candidate.name == "chapter_outline_before_source_provenance.yaml":
                continue
            try:
                candidate_data = yaml.safe_load(candidate.read_text(encoding="utf-8"))
            except (OSError, yaml.YAMLError):
                continue
            candidate_id = self._artifact_id(candidate)
            if isinstance(candidate_data, dict) and candidate_data.get("id"):
                candidate_id = str(candidate_data["id"])
            counts[candidate_id] = counts.get(candidate_id, 0) + 1
        return counts

    def _status(
        self,
        path: Path,
        artifact_type: str,
        artifact_id_counts: dict[str, int],
    ) -> ArtifactMetadata:
        artifact_id = self._artifact_id(path)
        metadata = self._load(artifact_id)
        if metadata is None:
            metadata = ArtifactMetadata(
                artifact_id=artifact_id,
                artifact_type=artifact_type,
                content_hash=self.content_hash(path) if path.exists() else "",
                provenance_state="unknown",
                health="valid" if path.exists() else "invalid",
                freshness="unknown",
            )
        reasons: list[StaleReason] = []
        invalid: list[str] = []
        if not path.exists():
            invalid.append("artifact_missing")
        else:
            try:
                yaml.safe_load(path.read_text(encoding="utf-8"))
                if artifact_id_counts.get(artifact_id, 0) > 1:
                    invalid.append("duplicate_artifact_id")
            except (OSError, yaml.YAMLError):
                invalid.append("malformed_schema")
        for dependency in metadata.dependencies:
            dep_path = self._resolved_path(dependency.path)
            dep_meta = self._load(dependency.artifact_id)
            if dep_meta and dep_meta.lifecycle is Lifecycle.ARCHIVED:
                invalid.append(f"archived_dependency:{dependency.artifact_id}")
                continue
            if not dep_path.exists():
                invalid.append(f"missing_dependency:{dependency.artifact_id}")
                continue
            projection_fields = dependency.projection.fields or dependency.fields
            current_hash = self.content_hash(dep_path, projection_fields)
            current_revision = dep_meta.revision if dep_meta else None
            projection_changed = dependency.projection.version != 1
            if current_hash != dependency.projected_hash or projection_changed:
                reasons.append(StaleReason(code="UPSTREAM_DEPENDENCY_CHANGED" if not projection_changed else "PROJECTION_VERSION_CHANGED", dependency_id=dependency.artifact_id, current_revision=current_revision, previous_revision=dependency.revision, affected_fields=projection_fields, summary=f"{dependency.artifact_id} changed in fields: {', '.join(projection_fields) or 'content'}"))
        invalid.extend(self._knowledge_invalid(path, metadata))
        metadata.health = "invalid" if invalid else "valid"
        metadata.freshness = (
            "unknown"
            if metadata.provenance_state == "unknown"
            else "stale"
            if reasons or (metadata.review_state is ReviewState.ACKNOWLEDGED_DIVERGENCE and metadata.stale_reasons)
            else "fresh"
        )
        metadata.summary = (
            f"{artifact_id} is invalid and needs correction."
            if invalid else
            f"{artifact_id} is stale because an upstream dependency changed."
            if metadata.freshness == "stale" else
            f"{artifact_id} is not yet tracked by provenance."
            if metadata.freshness == "unknown" else
            f"{artifact_id} is aligned with its recorded dependencies."
        )
        metadata.recommended_action = "Correct the source or dependency, then revalidate." if invalid else "Review and accept, or acknowledge the divergence." if metadata.freshness == "stale" else "No action required."
        metadata.invalid_reasons = invalid
        metadata.stale_reasons = reasons if reasons else metadata.stale_reasons
        if reasons and metadata.review_state in {ReviewState.NONE, ReviewState.ACKNOWLEDGED_DIVERGENCE}:
            # An acknowledgement applies only to the exact snapshot it reviewed.
            if metadata.review_state is ReviewState.ACKNOWLEDGED_DIVERGENCE:
                metadata.review_state = ReviewState.REVIEW_REQUIRED
            elif metadata.review_state is ReviewState.NONE:
                metadata.review_state = ReviewState.REVIEW_REQUIRED
        return metadata

    def archive(self, path: Path, artifact_type: str, *, reason: str, by: str, replaced_by: str | None = None) -> ArtifactMetadata:
        current = self._load(self._artifact_id(path))
        if current is None:
            current = self.adopt(path, artifact_type)
        else:
            current.revision += 1
        current.lifecycle = Lifecycle.ARCHIVED
        current.rationale = f"{reason} (archived by {by})" + (f"; replaced by {replaced_by}" if replaced_by else "")
        return self._write(current)

    def affected_by(self, artifact_id: str) -> set[str]:
        dependents: dict[str, set[str]] = {}
        for sidecar in self.root.glob("*.yaml") if self.root.exists() else []:
            metadata = self._load(sidecar.stem)
            if not metadata:
                continue
            for dependency in metadata.dependencies:
                if dependency.source is not DependencySource.SUGGESTED:
                    dependents.setdefault(dependency.artifact_id, set()).add(metadata.artifact_id)
        affected: set[str] = set()
        frontier = [artifact_id]
        while frontier:
            current = frontier.pop()
            for dependent in dependents.get(current, set()):
                if dependent not in affected:
                    affected.add(dependent)
                    frontier.append(dependent)
        return affected

    def impact(self, artifact_id: str) -> list[dict[str, Any]]:
        dependents: dict[str, set[str]] = {}
        for sidecar in self.root.glob("*.yaml") if self.root.exists() else []:
            metadata = self._load(sidecar.stem)
            if not metadata:
                continue
            for dependency in metadata.dependencies:
                if dependency.source is not DependencySource.SUGGESTED:
                    dependents.setdefault(dependency.artifact_id, set()).add(metadata.artifact_id)
        result = []
        frontier = [(artifact_id, True)]
        seen = set()
        while frontier:
            source, direct = frontier.pop(0)
            for dependent in sorted(dependents.get(source, set())):
                if dependent in seen:
                    continue
                seen.add(dependent)
                metadata = self._load(dependent)
                result.append({
                    "artifact_id": dependent,
                    "direct": direct,
                    "transitive": not direct,
                    "health": metadata.health if metadata else "unknown",
                    "freshness": metadata.freshness if metadata else "unknown",
                    "review_state": metadata.review_state.value if metadata else "unknown",
                    "reason": f"direct dependency on {source}" if direct else f"transitive impact through {source}",
                })
                frontier.append((dependent, False))
        return result

    def explain(self, path: Path, artifact_type: str) -> list[dict[str, Any]]:
        metadata = self.status(path, artifact_type)
        explanations = []
        for reason in metadata.stale_reasons:
            summary = reason.summary or f"Upstream artifact {reason.dependency_id} changed in a dependency of {metadata.artifact_id}."
            explanations.append({
                **reason.model_dump(mode="json"),
                "summary": summary,
                "status": "stale",
                "acknowledged": metadata.review_state is ReviewState.ACKNOWLEDGED_DIVERGENCE,
                "next_action": "Review and accept the artifact, or acknowledge the divergence with a rationale.",
            })
        for code in metadata.invalid_reasons:
            explanations.append({
                "code": code,
                "summary": f"{metadata.artifact_id} cannot be trusted because {code.replace('_', ' ')}.",
                "status": "invalid",
                "acknowledged": False,
                "next_action": "Restore or correct the source or dependency, then revalidate.",
            })
        return explanations
