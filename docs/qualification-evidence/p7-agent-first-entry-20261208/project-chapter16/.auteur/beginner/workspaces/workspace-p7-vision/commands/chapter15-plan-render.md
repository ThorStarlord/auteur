--- SYSTEM PROMPT ---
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


--- USER MESSAGE ---
## PROJECT
Title: The unraveling case
Length class: novel (25 chapters, three_act)
Genre: mystery
Audience: adult
POV mode: third_person_limited_single

## SCOPE
Plan ONE chapter at index 15 (act 2 of three_act).

## CONTRACT
Hard rules:
  - content_rating = R
  - explicit_violence = implied_only
  - explicit_sex = fade_to_black
  - profanity = moderate
  - on_page_torture = False
  - child_harm = False
  - mandatory_ending_tone = bittersweet
Expected elements (must appear somewhere across the work):
  (none)
Forbidden tropes (auto-fail if used):
  (none)

## EMOTIONAL TARGET
Rising: Rising conflict driven by the core resistance: The truth is buried under misdirection and self-protection..

## TENSION TARGET
Target: (none specified — choose a score consistent with the act tone)
Recent planned target scores: (none supplied)

## STRUCTURAL FORCES
Want: Uncover what actually happened.
Resistance: The truth is buried under misdirection and self-protection.
Conflict: The need for certainty against the cost of exposure.
Stakes: The protagonist's judgment of someone they trusted.
Change: The protagonist accepts an unwelcome truth and acts on it.

## CHARACTER CONTRADICTIONS
(none)

## ARC DIRECTIVES
- Detective (flat, currently 0%):
    next milestone: Commitment to search.
    state: location=start_location, physical=healthy, emotional=determined
- Culprit (flat, currently 0%):
    next milestone: (no upcoming milestone)
    state: location=start_location, physical=intact, emotional=unyielding

## ACCEPTED PRIOR CHAPTERS
- Chapter 1: Turn the premise into an active problem: Before the winter ferry launches at dusk, apprentice watchkeeper Iri finds that the harbor wind chart gives two neighboring inlets the same safe crossing window. The harbor master relies on it to send a rescue skiff toward a stranded school; Iri wants to learn whether she copied an old tide marker, misread the chart, or someone used her name to alter it. I want a fair-clue mystery where uncertainty changes whether people can act together, and where the town must decide what to tell families before the truth is settled. Keep the culprit, exact chart mechanics, and outcome open.
- Chapter 2: Iri carries the bounded chart account into the town, where the still-open rescue decision gives uncertainty immediate social consequences. She then commits to investigate how the matching entries came to be without selecting a cause or deciding whether the skiff should sail.
  - Recorded arc advancement: Iri, designated here as the named protagonist corresponding to the Blueprint's generic Detective role from the accepted Vision and Chapter 1, begins the Commitment to search milestone.
  - Recorded arc advancement: character: Iri; milestone_touched: Commitment to search
  - Recorded arc advancement: character: Iri; milestone_touched: Commitment to search
  - Accepted estimate: 5/10 (not a realized measurement)
- Chapter 3: Iri compares the harbor chart with an earlier tide record. The older record distinguishes the inlets, but it predates the latest chart and cannot establish which window is safe. She records the discrepancy and asks for a direct comparison before anyone treats it as an explanation.
  - Recorded arc advancement: Iri moves from general inquiry to a dated comparison without assigning a cause.
  - Accepted estimate: 5/10 (not a realized measurement)
- Chapter 4: Iri and the harbor master obtain a present observation of both inlets. The observation records current conditions but does not explain the chart revision or establish which crossing window is safe. Iri preserves the time, source, and limits of the reading and continues seeking the update note.
  - Recorded arc advancement: Iri sustains a bounded inquiry under pressure without taking the harbor master's crossing authority.
  - Accepted estimate: 6/10 (not a realized measurement)
- Chapter 5: Iri follows the missing chart-update note into the records room. A register locates a revision packet sent to the harbor office but has no attached table or receipt, so she records the gap without turning it into proof of a cause and asks to trace the next handoff.
  - Recorded arc advancement: Iri continues the committed search by tracing the update packet's custody without selecting a cause or taking the harbor master's crossing authority.
  - Accepted estimate: 6/10 (not a realized measurement)
- Chapter 6: Iri and the harbor master inspect the office receiving book and find an entry for the winter revision packet bearing the harbor master's initials. He recognizes the initials but cannot recall the packet's contents or whether he reviewed them, so Iri records the delivery and his limited recollection separately and asks to trace the routing reference.
  - Recorded arc advancement: Iri extends the committed search into the harbor office while preserving source limits and the harbor master's decision authority.
  - Accepted estimate: 6/10 (not a realized measurement)
- Chapter 7: Iri and the harbor master consult the winter-series routing index and find a route entry sending the revision packet to the North Signal Station log. The entry identifies a destination and date but names no recipient and says nothing about the packet's contents or review, so they agree to seek the station record before drawing a conclusion.
  - Recorded arc advancement: Iri extends the committed search from the harbor office to the station log while preserving the difference between destination, receipt, review, and approval.
  - Accepted estimate: 6/10 (not a realized measurement)
- Chapter 8: Iri and the harbor master inspect the North Signal Station winter log. It records the revision packet's arrival and a later request bearing the harbor master's initials for clarification of the duplicated crossing window, but it does not preserve what the station returned. He recognizes his request without recalling the answer; Iri records his involvement and they seek the return register, leaving the chart's cause, safe window, and crossing outcome open.
  - Recorded arc advancement: Iri's search reaches a station entry that places the harbor master's own clarification request inside the packet's history.
  - Recorded arc advancement: The inquiry now carries a cost to Iri's judgment of someone she trusts; the record still does not establish what the station returned or who altered the chart.
  - Accepted estimate: 7/10 (not a realized measurement)
- Chapter 9: Iri and the harbor master trace the North Signal Station return reference through the station register and harbor office receiving book. Matching entries show an envelope was dispatched and received but identify neither its contents nor a reader; Iri records the office's link without deciding whether the chart was changed or who knew what.
  - Recorded arc advancement: Iri closes one custody link: station and office records match a return envelope, but establish neither its contents nor who read it.
  - Recorded arc advancement: The harbor master's office is now part of the documented return route; Iri records that fact without deciding he knew what the envelope contained.
  - Accepted estimate: 7/10 (not a realized measurement)
- Chapter 10: Iri and the harbor master trace the station return reference into the office correspondence file. A retained station copy asks the office to compare the duplicated crossing windows with a source tide table, but the file does not show who received or read it, what comparison followed, or why the chart came to carry the duplicate windows.
  - Recorded arc advancement: A retained station copy establishes that the duplicated windows prompted a request for comparison, but not that the source table was checked or a correction was made.
  - Recorded arc advancement: Iri continues the search while preserving the difference between evidence about the harbor master's office and evidence of his personal knowledge.
  - Accepted estimate: 7/10 (not a realized measurement)
- Chapter 11: At the North Signal Station, Iri and the harbor master locate the dated source tide table named in the retained station copy. Its two inlet entries are distinct, and a separate copying instruction says to preserve them independently; the table does not show when the office chart acquired duplicate windows or who prepared the later chart.
  - Recorded arc advancement: The source tide table distinguishes the inlet entries and specifies that they should be preserved separately, narrowing the evidence without explaining how the office chart came to duplicate them.
  - Recorded arc advancement: Iri moves the inquiry from the station's requested comparison to the office-side chart-copy trail while preserving uncertainty about personal knowledge and responsibility.
  - Accepted estimate: 7/10 (not a realized measurement)
- Chapter 12: Iri and the harbor master trace the source-table reference into the harbor office chart-copy and transfer record. The record identifies a route into the office but not who prepared or checked the chart, so the duplicate windows remain unexplained. When an inquiry from the families presses for certainty, Iri records what the records establish and what they do not, leaving the crossing decision with the harbor master and following the transfer trail onward.
  - Recorded arc advancement: Iri advances the committed search from the source tide table to the office chart-copy and transfer trail.
  - Recorded arc advancement: The inquiry now names an office route without establishing an individual reader, preparer, motive, or chart cause.
  - Recorded arc advancement: Iri and the harbor master face the cost of giving families an honest answer that cannot yet resolve the crossing decision.
  - Recorded arc advancement: character: Iri; milestone_touched: Continue the committed search by tracing the office-side copy and transfer record.
  - Recorded arc advancement: character: Iri; milestone_touched: Continue the search while accepting the relational cost of recording evidence that touches a trusted person's office.
  - Recorded arc advancement: character: Iri; milestone_touched: Act on the evidence's limits without converting an unresolved chart into a safe instruction.
  - Accepted estimate: 7/10 (not a realized measurement)
- Chapter 13: Iri follows the office transfer entry to its linked copy-preparation register. The order lists the two inlet labels separately, but the file contains no completed chart comparison, named preparer, recipient, or copy, narrowing the inquiry to work after the order without establishing who introduced the duplicate windows or why. When the harbor master worries that the surviving order will be heard as proof of his personal involvement, Iri records the boundary between a documented instruction and an undocumented result, and requests the linked receipt counterfoil.
  - Recorded arc advancement: Iri continues the committed search from office transfer to preparation and receipt records.
  - Recorded arc advancement: The evidence narrows what the office ordered while leaving the finished chart, individual handling, cause, and intent unresolved.
  - Recorded arc advancement: character: Iri; milestone_touched: Continue the committed search by tracing the office copy-preparation record and its linked receipt.
  - Recorded arc advancement: character: Iri; milestone_touched: Continue the search while preserving the difference between an office instruction and a verified chart.
  - Recorded arc advancement: character: Iri; milestone_touched: Extend the search from preparation to receipt without deciding who handled the chart.
  - Accepted estimate: 7/10 (not a realized measurement)
- Chapter 14: Iri and the clerk locate the preparation order's receipt counterfoil in the weekly outgoing bundle. Its serial matches the order and a dated office-received mark records the paper's return to harbor-office custody, but no individual recipient, finished chart, or comparison is named. Iri records the mark's limited meaning and asks to inspect the corresponding return-book folio, leaving the chart's handling and the crossing decision unresolved.
  - Recorded arc advancement: Iri continues the committed search from the preparation order to a dated office-received counterfoil.
  - Recorded arc advancement: The matching serial narrows the custody trail while leaving the recipient, chart contents, comparison, cause, and intent unresolved.
  - Recorded arc advancement: character: Iri; milestone_touched: Commitment to search.
  - Recorded arc advancement: character: Iri; milestone_touched: Commitment to search.
  - Recorded arc advancement: character: Iri; milestone_touched: Commitment to search.
  - Accepted estimate: 7/10 (not a realized measurement)

## THEMATIC BEAT
What is the true cost of pursuing Uncover what actually happened?

Produce the YAML outline now. No prose, no commentary.
