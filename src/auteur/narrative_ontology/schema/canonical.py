"""Opt-in L0 collections. No discovery, inference or project adoption."""

from typing import Annotated, Literal, Self, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

Text = Annotated[str, Field(pattern=r"\S")]
_KEY = r"[A-Za-z][A-Za-z0-9_]*"
_ROLE = r"[a-z][a-z0-9_]*"
Key = Annotated[str, Field(pattern=rf"^{_KEY}$")]
Role = Annotated[str, Field(pattern=rf"^{_ROLE}$")]
SlotPath = Annotated[str, Field(pattern=rf"^{_ROLE}\.{_ROLE}$")]
Ref = Annotated[str, Field(pattern=rf"^(concept|configuration|claim|profile):{_KEY}$")]
ConceptRef = Annotated[str, Field(pattern=rf"^concept:{_KEY}$")]
ConfigurationRef = Annotated[str, Field(pattern=rf"^configuration:{_KEY}$")]
Modality = Literal["necessary", "possible", "impossible", "contingent", "unspecified"]
T = TypeVar("T")
Items = Annotated[list[T], Field(min_length=1)]


def _closed_map(schema: dict) -> None:
    # JSON Schema permits unmatched keys alongside patternProperties by default.
    schema["additionalProperties"] = False


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Metadata(Record):
    id: Text
    schema_version: Literal["0.1"]
    version: Text
    origin: Text


class Concept(Record):
    name: Text
    definition: Text
    kind: Text | None = None
    constitution: Text | None = None
    distinction: Text | None = None
    example: Text | None = None
    counterexample: Text | None = None
    aliases: Items[Text] = Field(default_factory=list)
    terminology: dict[Key, Items[Text]] = Field(default_factory=dict, json_schema_extra=_closed_map)
    senses: Items[ConceptRef] = Field(default_factory=list)
    slots: Items[Role] = Field(default_factory=list, json_schema_extra={"uniqueItems": True})

    @model_validator(mode="after")
    def unique_slots(self) -> Self:
        if len(set(self.slots)) != len(self.slots):
            raise ValueError("duplicate slot")
        return self


class Diagnosis(Record):
    observation: Text
    hypothesis: Text
    alternative: Text | None = None
    discriminate: Text | None = None


class Claim(Record):
    basis: Text
    domain: Text | None = None
    applicability: Items[Text] = Field(default_factory=list)
    conditions: Items[Text] = Field(default_factory=list)
    explanation: Text | None = None
    function: Text | None = None
    guidance: Text | None = None
    via: ConfigurationRef | None = None
    candidate: ConfigurationRef | None = None


class RelationalClaim(Claim):
    subject: Ref
    relation: Role
    object: Ref
    modality: Modality
    subject_binding: Role | None = None
    object_binding: Role | None = None

    @model_validator(mode="after")
    def binding_context(self) -> Self:
        if (self.subject_binding or self.object_binding) and not self.via:
            raise ValueError("claim bindings require via")
        return self


class DescriptiveClaim(Claim):
    statement: Text
    references: Items[Ref]
    modality: Modality | None = None


class AssessmentClaim(Claim):
    subject: Ref
    assessment: Text
    diagnosis: Diagnosis | None = None
    modality: Modality | None = None


class Transition(Record):
    before: SlotPath
    after: SlotPath
    reference: SlotPath
    compare: Literal["ordinal_shortfall"]


class Transformation(Record):
    from_: Text = Field(alias="from")
    to: Text


class Generativity(Record):
    scope: Text
    continuation: Text
    exhaustion: Text
    fiction: Text | None = None
    composition: Text | None = None
    experience: Text | None = None


class Configuration(Record):
    model_config = ConfigDict(
        json_schema_extra={
            "anyOf": [
                {"required": ["structure"]},
                {"required": ["operation"]},
                {"required": ["transformation"], "properties": {"transformation": {"type": "object"}}},
            ]
        }
    )
    name: Text
    about: Items[ConceptRef]
    structure: Items[Text] = Field(default_factory=list)
    operation: Items[Text] = Field(default_factory=list)
    transformation: Transformation | None = None
    roles: dict[Role, ConceptRef] = Field(default_factory=dict, json_schema_extra=_closed_map)
    same: Items[Annotated[list[SlotPath], Field(min_length=2, max_length=2)]] = Field(default_factory=list)
    transition: Transition | None = None
    conditions: Items[Text] = Field(default_factory=list)
    uses: Items[ConfigurationRef] = Field(default_factory=list)
    outcome: Text | None = None
    limit: Text | None = None
    preserve: Text | None = None
    recheck: Text | None = None
    realizes: ConceptRef | None = None
    generativity: Generativity | None = None

    @model_validator(mode="after")
    def check_structure(self) -> Self:
        if not (self.structure or self.operation or self.transformation):
            raise ValueError("expected structure, operation or transformation")
        if (self.same or self.transition) and not self.roles:
            raise ValueError("slot paths require roles")
        if self.generativity and not (self.operation and self.realizes):
            raise ValueError("generativity requires operation and realizes")
        if self.realizes == "concept:NarrativeEngine" and not self.generativity:
            raise ValueError("engine realization requires generativity")
        return self


class Member(Record):
    ref: Ref
    role: Text
    rationale: Text | None = None


class Profile(Record):
    name: Text
    organizing_interest: Text
    includes: Items[Member]


class Collection(Record):
    model_config = ConfigDict(
        json_schema_extra={
            "anyOf": [
                {"required": [family], "properties": {family: {"minProperties": 1}}}
                for family in ("concepts", "claims", "configurations", "profiles")
            ]
        }
    )
    metadata: Metadata
    concepts: dict[Key, Concept] = Field(default_factory=dict, json_schema_extra=_closed_map)
    claims: dict[Key, RelationalClaim | DescriptiveClaim | AssessmentClaim] = Field(
        default_factory=dict, json_schema_extra=_closed_map
    )
    configurations: dict[Key, Configuration] = Field(default_factory=dict, json_schema_extra=_closed_map)
    profiles: dict[Key, Profile] = Field(default_factory=dict, json_schema_extra=_closed_map)

    @model_validator(mode="after")
    def nonempty(self) -> Self:
        if not (self.concepts or self.claims or self.configurations or self.profiles):
            raise ValueError("empty collection")
        return self

    def validate_links(self) -> None:
        """Resolve declared references within a self-contained collection."""
        families = {
            "concept": self.concepts,
            "configuration": self.configurations,
            "claim": self.claims,
            "profile": self.profiles,
        }

        def check(owner: str, *refs: str | None) -> None:
            for ref in refs:
                if ref:
                    family, key = ref.split(":")
                    if key not in families[family]:
                        raise ValueError(f"{owner}: unresolved {ref}")

        for key, concept in self.concepts.items():
            check(f"concept:{key}", *concept.senses)
        for key, profile in self.profiles.items():
            check(f"profile:{key}", *(m.ref for m in profile.includes))
        for key, config in self.configurations.items():
            owner = f"configuration:{key}"
            check(owner, *config.about, *config.uses, config.realizes, *config.roles.values())
            paths = [path for pair in config.same for path in pair]
            if t := config.transition:
                paths.extend([t.before, t.after, t.reference])
            for path in paths:
                role, slot = path.split(".")
                target = config.roles.get(role)
                if not target or slot not in self.concepts[target.removeprefix("concept:")].slots:
                    raise ValueError(f"{owner}: unknown slot path {path}")
        for key, claim in self.claims.items():
            owner = f"claim:{key}"
            check(owner, claim.via, claim.candidate)
            if isinstance(claim, DescriptiveClaim):
                check(owner, *claim.references)
                continue
            check(owner, claim.subject)
            if isinstance(claim, RelationalClaim):
                check(owner, claim.object)
                if claim.via:
                    roles = self.configurations[claim.via.removeprefix("configuration:")].roles
                    for label, role, endpoint in (
                        ("subject_binding", claim.subject_binding, claim.subject),
                        ("object_binding", claim.object_binding, claim.object),
                    ):
                        if role and roles.get(role) != endpoint:
                            raise ValueError(f"{owner}: {label} {role} does not bind {endpoint}")


class _Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise yaml.constructor.ConstructorError(
                    "L0 mapping", node.start_mark, f"duplicate or non-string key {key!r}", key_node.start_mark
                )
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def parse_collection(text: str) -> Collection:
    """Read a single YAML collection without silently replacing repeated keys."""
    return Collection.model_validate(yaml.load(text, Loader=_Loader))
