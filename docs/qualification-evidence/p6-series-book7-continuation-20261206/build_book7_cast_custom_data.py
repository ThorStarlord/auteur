from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml
from auteur.blueprint import (
    ArcMilestone, ArcType, Character, CharacterRole, CharacterState,
    Relationship, StoryBlueprint,
)
from auteur.character.models import (
    ArcChange, ArcEngine, CharacterIdentity, IdeologicalProfile,
    PsychologicalLayer, TextureLayer, TextureVoice,
)
from auteur.identity import StoryIdentity

root = Path(__file__).parent
project = Path(r"C:\Users\Admin\AppData\Local\Temp\auteur-series-book7-bookproject-c1475eeba913496aad7c3d1b586c7464")
identity_path = root / "book7-identity-candidate.yaml"
blueprint_path = project / "blueprint.yaml"
identity = StoryIdentity.from_yaml(identity_path)

specs = {
    "Inez Vale": {
        "location": "courtyard rain garden",
        "emotional": "curious, careful with evidence",
        "desire": "Find the basin's physical water path without assigning an unexplained interval to a neighbor.",
        "fear": "That a public explanation based on a gap will damage the trust the garden needs.",
        "contradictions": ["She wants exact evidence but is tempted to treat a missing date as evidence about a person."],
        "worldview": "A date bounds a claim; it does not name a cause.",
        "from": "A dated absence is enough to ask who might have acted.",
        "to": "The interval is only a boundary; the physical path must carry the explanation.",
        "voice": "precise, observant, economical",
        "habit": "Marks the basin level before naming a cause.",
        "milestones": [
            "Keeps seep, evaporation, rain and unrecorded use as distinct explanations.",
            "Requests fresh, one-day permission before inspecting the overflow.",
            "Uses a measured refill to trace water beneath the stone lip.",
            "Records the seep and the observed interval without naming a resident or claiming more.",
        ],
    },
    "Nessa Flores": {
        "location": "courtyard rain garden",
        "emotional": "protective, practical, attentive to the garden",
        "desire": "Keep the garden useful while protecting the unnamed resident's choice.",
        "fear": "That a useful shared record will turn a private offer into public access or a permanent duty.",
        "contradictions": ["She protects privacy while refusing to let the garden become unusable through silence."],
        "worldview": "A useful invitation can be narrow, fresh and complete without becoming ongoing access.",
        "from": "Keeping people safe means keeping the garden closed to inspection.",
        "to": "A one-day offer can allow a fair observation while preserving privacy and an ending boundary.",
        "voice": "direct, concrete, gently exact",
        "habit": "Leaves the resident-name field blank and checks the garden's usable water first.",
        "milestones": [
            "States what the garden needs without identifying the resident.",
            "Seeks a fresh one-day offer instead of relying on an earlier open invitation.",
            "Keeps the inspection within the resident's stated scope.",
            "Posts only the measured seep and interval, then lets the offer end.",
        ],
    },
    "Ren Ito": {
        "location": "courtyard notice board",
        "emotional": "precise, willing to help within a clear boundary",
        "desire": "Confirm one requested posted date and avoid becoming the record's continuing verifier.",
        "fear": "That one helpful check will be treated as a standing responsibility.",
        "contradictions": ["He values accurate shared information but resists being made its permanent source."],
        "worldview": "A bounded answer can help when the record carries its own evidence and limits.",
        "from": "A useful date check risks making me responsible for the next one.",
        "to": "One requested confirmation can be a complete contribution when the physical evidence stands on its own.",
        "voice": "brief, exact, unembellished",
        "habit": "Repeats the date he can confirm, then states what he cannot infer from it.",
        "milestones": [
            "Confirms only the one requested posted date.",
            "Declines an ongoing watch or repeated verification.",
            "Sees the physical test distinguish seep from the interval's other possibilities.",
            "Leaves the dated card with Inez and Nessa without claiming responsibility for future checks.",
        ],
    },
}

relationships = {
    "Inez Vale": [
        Relationship(other="Nessa Flores", kind="careful collaboration", intensity=0.45),
        Relationship(other="Ren Ito", kind="bounded trust", intensity=0.50),
    ],
    "Nessa Flores": [
        Relationship(other="Inez Vale", kind="working trust", intensity=0.45),
        Relationship(other="Ren Ito", kind="neighborly confidence", intensity=0.40),
    ],
    "Ren Ito": [
        Relationship(other="Inez Vale", kind="bounded trust", intensity=0.50),
        Relationship(other="Nessa Flores", kind="neighborly confidence", intensity=0.40),
    ],
}

characters = []
for declaration in identity.characters:
    spec = specs.get(declaration.name)
    if spec is None or declaration.structural_role is None or declaration.arc_type is None:
        raise ValueError(f"No complete author-declared character mapping for {declaration.name!r}")
    arc_type = ArcType(declaration.arc_type.value)
    arc_end = 100 if arc_type.value != "flat" else 0
    character_identity = CharacterIdentity(
        psychology=PsychologicalLayer(
            desire=spec["desire"], fear=spec["fear"], contradictions=spec["contradictions"]
        ),
        texture=TextureLayer(
            voice=TextureVoice(cadence=spec["voice"]), habits=[spec["habit"]]
        ),
        ideology=IdeologicalProfile(worldview=spec["worldview"]),
        arc=ArcEngine(positive_change=ArcChange(from_=spec["from"], to=spec["to"]))
        if arc_type.value == "growth" else None,
    )
    character = Character(
        name=declaration.name,
        role=CharacterRole(declaration.structural_role.value),
        arc_type=arc_type,
        arc_start_percentage=0,
        arc_end_percentage=arc_end,
        current_arc_percentage=0,
        key_milestones=[
            ArcMilestone(at_percentage=25, description=spec["milestones"][0]),
            ArcMilestone(at_percentage=50, description=spec["milestones"][1]),
            ArcMilestone(at_percentage=75, description=spec["milestones"][2]),
            ArcMilestone(at_percentage=100, description=spec["milestones"][3]),
        ],
        current_state=CharacterState(
            location=spec["location"], physical="uninjured", emotional=spec["emotional"],
            relationships=relationships[declaration.name],
        ),
        identity=character_identity.model_dump(mode="json"),
    )
    characters.append(character.model_dump(mode="json"))

patch = {"characters": characters}
current = StoryBlueprint.from_yaml(blueprint_path)
merged = current.model_dump(mode="json")
merged.update(patch)
validated = StoryBlueprint.model_validate(merged)
rendered = yaml.safe_dump(patch, sort_keys=False, allow_unicode=True, width=100)
project_target = project / "structure" / "book7-cast-custom-data.yaml"
evidence_target = root / "book7-cast-custom-data.yaml"
project_target.write_text(rendered, encoding="utf-8")
evidence_target.write_text(rendered, encoding="utf-8")
metadata = {
    "authority": "author-authored custom data / not applied",
    "identity_candidate_sha256": hashlib.sha256(identity_path.read_bytes()).hexdigest(),
    "blueprint_before_sha256": hashlib.sha256(blueprint_path.read_bytes()).hexdigest(),
    "custom_data_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
    "character_names": [character.name for character in validated.characters],
    "excluded_compiler_placeholder": "Culprit (not declared in the accepted StoryIdentity and inconsistent with the no-culprit constraint)",
    "schema_validation": "StoryBlueprint.model_validate passed after applying the custom-data patch in memory; no project artifact was changed by this validation.",
}
(root / "book7-cast-custom-data-provenance.json").write_text(
    json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(json.dumps(metadata, indent=2, ensure_ascii=False))
