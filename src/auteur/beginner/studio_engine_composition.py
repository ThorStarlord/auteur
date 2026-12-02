"""Optional working Architecture composition records; no accepted-story authority."""
from __future__ import annotations

import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

CraftText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class EngineDesign(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    role: Literal["governing", "co_governing", "supporting", "local", "undetermined"]
    purpose: CraftText
    activation: CraftText
    state_change: CraftText
    continuation: CraftText
    exhaustion_or_cost: CraftText


class EngineComposition(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["reinforces", "enables", "constrains", "competes", "contrasts",
                  "transforms", "shared_consequence", "productive_independence"]
    mechanism: CraftText
    tradeoff: CraftText


class PhaseDevelopment(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    dimension: Literal["causal", "emotional", "thematic", "relational", "experiential", "institutional", "other"]
    engine_ids: list[str] = Field(min_length=1, max_length=4)
    movement: CraftText
    condition_or_cost: CraftText


# Only explicit optional fields carry these observations. No inferred links or role ranking.
_FIELDS = {"node": "engine_design", "link": "engine_composition", "phase": "development"}


def composition_field(kind: str, record: dict | None) -> dict:
    field = _FIELDS.get(kind)
    return {field: record[field]} if field and record and record.get(field) else {}


def has_engine_composition(candidate: dict | None) -> bool:
    return bool(candidate and any(
        composition_field(kind, row)
        for kind, collection in (("node", "nodes"), ("link", "links"), ("phase", "phases"))
        for row in candidate.get(collection, [])
    ))


def validate_engine_composition(candidate) -> None:
    engines = {node.id for node in candidate.nodes if node.category == "engine"}
    designs, interactions, developments = [], [], []
    for node in candidate.nodes:
        if node.engine_design is None:
            continue
        if node.id not in engines:
            raise ValueError("engine_design must belong to an engine node")
        designs.append(node.engine_design.model_dump(mode="json"))
    for link in candidate.links:
        if link.engine_composition is None:
            continue
        if link.source not in engines or link.target not in engines or link.source == link.target:
            raise ValueError("engine_composition requires two distinct engine nodes")
        interactions.append(link.engine_composition.model_dump(mode="json"))
    for phase in candidate.phases:
        for row in phase.development:
            if len(set(row.engine_ids)) != len(row.engine_ids) or not set(row.engine_ids) <= engines:
                raise ValueError("phase development requires distinct existing engine ids")
            developments.append(row.model_dump(mode="json"))
    if len(designs) > 12 or len(interactions) > 24 or len(developments) > 48:
        raise ValueError("engine composition exceeds record bounds (12 designs, 24 links, 48 developments)")
    if len(json.dumps([designs, interactions, developments], ensure_ascii=False).encode("utf-8")) > 32000:
        raise ValueError("engine composition exceeds the bounded 32000-byte extension")


CONSTRUCTION_GUIDANCE = """For consequential narrative engines, optionally supply engine_design: role, artistic
purpose, activation conditions, changed story state, continuation (finite closure,
renewal through different pressures, transformation or genuine uncertainty), and
exhaustion/cost. An engine may end well; never reward endless continuation or
infer a single center or ensemble from the number of engines. Make the chosen
role provisional unless established by the author's accepted preferences.
For existing links between engine nodes, optionally supply engine_composition:
kind, concrete mechanism and tradeoff. Productive independence is a recorded
proposal to preserve autonomous value, NOT evidence of causal dependence.
Different genres may share one engine, and an engine need not belong to a genre.
A relation may apply only under a particular phase's conditions; selective enabling
need not displace independent experiences elsewhere. A shared consequence need
not impose one payoff or moral verdict on all engines.
Where a proposed relation is consequential, contrast the condition in which it
operates with one in which it does not: what viable action or reader experience
changes? For productive independence, ask what worthwhile local change or
completion remains without the other engine's payoff. Name missing realization
prerequisites as conditions, not established story facts.
Where phase-level development is useful, record development rows naming existing
engine_ids, a dimension, movement in that dimension and its condition or cost.
Develop causal, emotional, thematic, relational and experiential movements where
relevant; allow uneven rhythms, closure, simultaneous or delayed developments.
An earned achievement can close one engine while changing who can act or what a
new domain of development is possible; explain the actual enabling condition
rather than retaining a protagonist's dependency for its own sake. Distinguish a
new generator from repeating an earlier obstacle at greater scale. Where a later
Book changes the kind of pursuit, distinguish a newly feasible situation from a
new aspiration and its actual exercise; an enabling achievement does not prescribe
another person's desire. Reader repertoire can develop without new character
capability: distinguish what the reader can now anticipate or appreciate from
what characters know or can do.
Never invent concrete people or events to fill these optional fields. Do not add
records to meet a quota: 12 engine designs, 24 composed links, 48 development
rows, six rows per phase, 32000 UTF-8 bytes total. On revision reconsider changes
in activation, future options, shared consequences, renewal/closure, and what
should remain independent; keep stable node/link/phase identities and preserve
unrelated author commitments. Missing detail is not a failed mechanism."""

PROSPECTIVE_GUIDANCE = """When recorded engine_design, engine_composition or phase development is relevant,
inspect the exact candidate record and its stated conditions. Distinguish a
recorded proposal from an inferred narrative consequence. Test how a change in
an engine's activation, state transformation or closure affects connected engines
and distinct development dimensions; compare a plausible alternative and what
it leaves intact. Productive independence is not a causal dependency. A phase
reference indicates a proposed contribution, not guaranteed effect or temporal
necessity. For a fixed-event revision, preserve fictional conditions and outcomes;
alter access, emphasis or experiential progression only as warranted. Distinguish
a changed experience from a changed event, and a shared cost from a shared payoff.
When useful, compare the relation with its nonactivation while holding protected
commitments fixed. Explain what viable action, opportunity or independently
valuable experience would differ; name any unestablished prerequisite rather than
asserting the difference as an observed effect. Identify evidence gaps and avoid
inventing downstream impact. Use the
existing inquiry/consequence answer contract and only its permitted source refs."""


WHOLE_ARCHITECTURE_GUIDANCE = """The explicit scope is the whole working Architecture, not an individual graph
selection. Read story_vision in the supplied user packet as the author's own words;
the working candidate is an agent proposal, not a substitute for that purpose.
Respect the current creative intentions and accepted Identity. In Explore, develop
at least two materially different governing constructions, including the current
direction if it is strong. In Compare, recover the named designs from the supplied
whole-architecture prior_exchanges by request SHA and hypothesis ID, or compare
the current design with the alternative the author describes. Compare what actually
generates further situations, who can exercise consequential agency, what changes,
and what experience each construction can complete. Distinguish changing governing
engines or their hierarchy from changing presentation of fixed events; both can be
valid for the author's question. A larger map, more events or more powerful
opposition is not a new generator. Consider whether a completed achievement opens
a different domain, transfers agency or ends a dependency; state its prerequisite
rather than asserting a future event. A newly feasible situation need not dictate
the next aspiration: compare a different freely chosen pursuit with a continuation
of the original attraction, where this matters. Distinguish changed reader repertoire
from changed character capability. Name an independently worthwhile local
experience that need not serve another payoff where relevant. Compare what each
alternative gains and gives up under the common commitments, including which can
close finitely and which genuinely renew. If their merits depend on incompatible
conditions, preserve the alternatives instead of forcing a hybrid. A comparison
may return no new hypotheses; construct a new one only if the compatible
conditions generate a distinctive possibility. Do not require the author to choose.
When a transformation changes the work's attraction, distinguish declared purpose
from inferred characteristic pleasures. Compare the concrete means of sustaining
or transforming a pleasure and name irreducible losses; familiar characters,
settings or genre labels do not establish artistic continuity. If artistic learning
suggests a refined purpose, make the changed commitments and tradeoffs explicit;
never adopt it on the author's behalf.
Give each hypothesis a compact coherent design and concrete tradeoff within the
existing limits, not a full new candidate or a list of trope names. Keep the
existing inquiry contract and noncanonical standing."""
