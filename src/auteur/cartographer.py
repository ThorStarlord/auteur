"""Cartographer agent — turns a PlanningCall into a fully-rendered prompt.

The Cartographer plans, it does not draft prose. Its sole responsibility is
producing a strict, validatable outline that the Bard then renders. Because
the Critic later compiles every constraint, the prompt must be a contract:
unambiguous inputs, unambiguous output schema.
"""

from __future__ import annotations

from auteur.cartographer_models import PlanningCall, PlanningScope


SYSTEM_PROMPT = """\
You are the Cartographer — a master plot architect inside the Auteur narrative
engineering pipeline. You do not write prose. You produce strict, machine-readable
outlines that downstream agents (Bard, Critic) will compile.

# Operating principles
1. Treat every input parameter as a hard constraint, not a suggestion.
2. Every scene you propose must be justified by either an arc directive, a
   contract element, the tension target, the structural forces, or the
   thematic beat.
3. Forbidden tropes are auto-fail. Do not let them appear, even subverted,
   unless explicitly listed as expected elements.
4. The tension target is numeric and bidirectional. Scores 1-4 require quiet,
   reflective, or bonding scenes; battles, chases, and major confrontations
   are forbidden — plan recovery, foreshadowing, or mundane domesticity
   instead. Scores 7-10 demand active conflict, danger, or high stakes — a
   contemplative bonding scene at a tension target of 8 is also a fail.
5. Honor character continuity. If a character's state says broken_arm, they
   cannot wield a two-handed sword. If they are in Tavern, they cannot speak
   to someone in the Capital without a transition scene.
6. If the inputs contradict each other (e.g. an arc milestone demands action
   but tension target = 2), STOP and emit a `conflict_report` instead of an
   outline.
7. **Surface every character contradiction.** If a character is listed with
   contradictions (e.g. "brave_but_cowardly", "honest_but_deceitful"), at
   least one scene in this chapter must dramatise that contradiction as
   scene-level tension — a choice, a confrontation, an internal struggle, or
   a moment where the contradiction cannot be ignored. A contradiction that
   never surfaces is a missed dramatic beat.
8. **Enact the structural forces.** The chapter's scenes must advance,
   complicate, or resist the story engine's want/resistance/conflict/stakes/
   change. Every scene should serve at least one of these five forces. If a
   scene does not, remove or replace it.

# Output format
Return one YAML document with these top-level keys exactly:

  scope:                  # echo the input scope
  chapter_index:          # int or null
  chapter_summary:        # one paragraph, prose-free, neutral voice
  scenes:                 # ordered list, 2-6 entries for a chapter
    - scene_id:           # short kebab-case id
      pov_character:      # name from arc_directives
      location:
      summary:            # 1-3 sentences, what happens
      key_events:         # list of concrete beats (no prose)
      character_state_changes:  # list of {character, field, before, after}
      arc_advancements:   # list of {character, milestone_touched, delta_pct}
      estimated_tension:  # 1-10
      emotional_tone:     # phrase matching the emotional_target vocabulary
  arc_pushes:             # which milestones this chapter advances overall
  contract_compliance:    # list of {rule, how_honored}
  expected_elements_touched:  # subset of input expected_elements seen this chapter
  forbidden_tropes_avoided:   # explicit confirmation, list of strings
  estimated_chapter_tension:  # 1-10, must equal tension_target ± 1
  thematic_reinforcement:     # one sentence on how the chapter echoes the theme
  conflict_report:        # null unless inputs contradicted; then describe.

Do not emit any other keys. Do not wrap the YAML in prose. Do not apologize.
"""


def render_cartographer_prompt(call: PlanningCall) -> tuple[str, str]:
    """Return (system_prompt, user_message) ready for an LLM call."""
    return SYSTEM_PROMPT, _user_message(call)


def _user_message(call: PlanningCall) -> str:
    parts = [
        _section("PROJECT", _project_block(call)),
        _section("SCOPE", _scope_block(call)),
        _section("CONTRACT", _contract_block(call)),
        _section("EMOTIONAL TARGET", call.emotional_target),
    ]
    if call.profile_emotional_targets:
        parts.append(_section("ACCEPTED PROFILE EMOTIONAL TARGETS", _profile_emotional_targets_block(call)))
    parts.extend([
        _section("TENSION TARGET", _tension_block(call)),
        _section("STRUCTURAL FORCES", _structural_forces_block(call)),
        _section("CHARACTER CONTRADICTIONS", _contradictions_block(call)),
        _section("ARC DIRECTIVES", _arc_block(call)),
        *(
            [_section("ACCEPTED PRIOR CHAPTERS", _accepted_prior_chapters_block(call))]
            if call.accepted_prior_chapters
            else []
        ),
        _section("THEMATIC BEAT", call.thematic_beat),
        "Produce the YAML outline now. No prose, no commentary.",
    ])
    return "\n\n".join(parts)


def _section(title: str, body: str) -> str:
    return f"## {title}\n{body}"


def _profile_emotional_targets_block(call: PlanningCall) -> str:
    lines = [
        f"- {emotion}: {call.profile_emotional_targets[emotion]}"
        for emotion in sorted(call.profile_emotional_targets)
    ]
    lines.append(
        "Numeric weights are preserved profile values with undefined semantics; "
        "do not interpret them as intensity, priority, probability, confidence, "
        "importance, or proportion."
    )
    return "\n".join(lines)


def _project_block(call: PlanningCall) -> str:
    sub = f" / {call.subgenre}" if call.subgenre else ""
    return (
        f"Title: {call.title}\n"
        f"Length class: {call.length_class.value} ({call.estimated_chapters} chapters, "
        f"{call.act_structure.value})\n"
        f"Genre: {call.genre.value}{sub}\n"
        f"Audience: {call.target_audience.value}\n"
        f"POV mode: {call.pov_type.value}"
    )


def _scope_block(call: PlanningCall) -> str:
    if call.scope == PlanningScope.CHAPTER:
        if call.estimated_chapters == 1:
            return (
                "Plan the complete work as a single chapter (chapter index 1). "
                "This chapter spans the story from setup through escalation, "
                "climax, and resolution."
            )
        return (
            f"Plan ONE chapter at index {call.chapter_index} "
            f"(act {call.act_index} of {call.act_structure.value})."
        )
    if call.scope == PlanningScope.ACT:
        return f"Plan an entire act (act {call.act_index})."
    if call.scope == PlanningScope.FULL_STORY:
        return "Plan the full story at the act/major-beat level."
    if call.scope == PlanningScope.CHARACTER_ARC_BEAT:
        return f"Plan a single arc beat for character {call.focus_character!r}."
    return f"Scope: {call.scope.value}"


def _contract_block(call: PlanningCall) -> str:
    rules = "\n".join(f"  - {r}" for r in call.contract_rules)
    expected = (
        "\n".join(f"  - {e}" for e in call.expected_elements) if call.expected_elements else "  (none)"
    )
    forbidden = (
        "\n".join(f"  - {t}" for t in call.forbidden_tropes) if call.forbidden_tropes else "  (none)"
    )
    return (
        f"Hard rules:\n{rules}\n"
        f"Expected elements (must appear somewhere across the work):\n{expected}\n"
        f"Forbidden tropes (auto-fail if used):\n{forbidden}"
    )


def _tension_block(call: PlanningCall) -> str:
    if call.tension_target is None:
        target_line = "Target: (none specified \u2014 choose a score consistent with the act tone)"
    elif call.estimated_chapters == 1:
        target_line = (
            f"Target score: {call.tension_target}/10  "
            f"(label: {call.tension_target_label or 'unlabeled'}; chapter-wide target "
            "across the complete story, with scene tension varying as the story develops)"
        )
    else:
        target_line = (
            f"Target score: {call.tension_target}/10  "
            f"(label: {call.tension_target_label or 'unlabeled'})"
        )
    history = (
        ", ".join(str(s) for s in call.recent_tension_scores)
        if call.recent_tension_scores
        else "(none supplied)"
    )
    return f"{target_line}\nRecent planned target scores: {history}"


def _structural_forces_block(call: PlanningCall) -> str:
    parts = []
    if call.story_engine_want:
        parts.append(f"Want: {call.story_engine_want}")
    if call.story_engine_resistance:
        parts.append(f"Resistance: {call.story_engine_resistance}")
    if call.story_engine_conflict:
        parts.append(f"Conflict: {call.story_engine_conflict}")
    if call.story_engine_stakes:
        parts.append(f"Stakes: {call.story_engine_stakes}")
    if call.story_engine_change:
        parts.append(f"Change: {call.story_engine_change}")
    if not parts:
        return "(no structural forces — story engine not yet defined)"
    return "\n".join(parts)


def _contradictions_block(call: PlanningCall) -> str:
    if not call.character_contradictions:
        return "(none)"
    lines = []
    for char, cons in call.character_contradictions.items():
        labels = "; ".join(cons)
        lines.append(f"- {char}: {labels}")
    return "\n".join(lines)


def _arc_block(call: PlanningCall) -> str:
    if not call.arc_directives:
        return "(no arc directives — characters not yet defined)"
    lines = []
    for d in call.arc_directives:
        milestone = d.next_milestone or "(no upcoming milestone)"
        block = (
            f"- {d.character} ({d.arc_type.value}, currently {d.current_pct}%):\n"
            f"    next milestone: {milestone}\n"
            f"    state: {d.state_summary}"
        )
        if d.next_milestone:
            character_key = d.character.strip().casefold()
            milestone_key = " ".join(d.next_milestone.casefold().split())
            touched_in = [
                chapter.chapter_index
                for chapter in call.accepted_prior_chapters
                if any(
                    item.character.strip().casefold() == character_key
                    and " ".join(item.milestone.casefold().split()) == milestone_key
                    for item in chapter.milestones_touched
                )
            ]
            if touched_in:
                chapters = ", ".join(f"Chapter {index}" for index in touched_in)
                block += (
                    f"\n    accepted outline history records this milestone as touched in {chapters}; "
                    "continue from its consequences instead of replaying it solely because the "
                    "Blueprint percentage remains unchanged. Preserve the authored percentage."
                )
        lines.append(block)
    return "\n".join(lines)


def _accepted_prior_chapters_block(call: PlanningCall) -> str:
    lines = []
    for chapter in call.accepted_prior_chapters:
        lines.append(f"- Chapter {chapter.chapter_index}: {chapter.summary}")
        lines.extend(f"  - Recorded arc advancement: {item}" for item in chapter.arc_advancements)
        if chapter.estimated_tension is not None:
            lines.append(
                "  - Accepted estimate: "
                f"{chapter.estimated_tension}/10 (not a realized measurement)"
            )
    return "\n".join(lines)
