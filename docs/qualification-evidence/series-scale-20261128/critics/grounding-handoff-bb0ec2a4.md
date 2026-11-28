# Grounding critique: reconsideration-handoff synthesis (bb0ec2a4)

**Read:** the packet `prep-handoff-request.json` (developments d1 and d2, evidence E1 to E5, the E5 handoff text, and the system instruction) and the answer `answer-handoff-synthesis.json` (schema_version 2). No other file was opened and no command was run.

**Scope:** 13 cited claims: five trajectory stages (T1 to T5, in the answer's order, which its relations call s1 to s5), four relations (R1 to R4), three alternative paths (A1 to A3) and one opportunity (O1). The culmination is null because the author named none, so there are no culmination conditions to check. The claim ids are mine.

## Claim table

| Id | Claim | Cited | Quote | Class | Reason |
|---|---|---|---|---|---|
| T1 | Both questions open across Books 24-25 | E1, E2, E4 | pass | overreaching | "Not decided" is recorded, but E4 counts citations only, so "not yet carried by a Book element" and the basis "recorded" go beyond it. |
| T2 | Training condition fixed before finale | E1, E5 | pass | defensible_inference | Labelled proposed and conditioned ("Once stated"); the timing rests on E5's advisory phrase. |
| T3 | Labour settlement reframes the Compact's claim | E2, E3 | pass | overreaching | "in water alone" presumes the Compact's claim concerns water, which E2 does not say; E3's "Major victories" becomes "outcomes". |
| T4 | Right becomes a trained office | E1, E2 | pass | overreaching | The development is conditional, but "It changes what the Right meant earlier" is unconditional, and nothing cited mentions an office or a loss. |
| T5 | Finale resolves commons by changed practice | E3, E5 | pass (E3 only) | overreaching | The quote carries only "rather than restore", not E5's timing premise, and "they become the conditions the finale draws on" is unconditional. |
| R1 | Training condition is a causal prerequisite of finale | E5 | pass | overreaching | E5 gives only "ties it to 'before the finale mechanism is chosen'", a sequence of authorial decisions; "cannot be fixed coherently" and "causal" are not in it. |
| R2 | Questions thematically linked, preparation | E3 | pass | defensible_inference | The quoted theme supports a thematic link; "Both concern obligation" for d1 comes from the Series theme alone. |
| R3 | Labour settlement prepares carriers | E2 | pass | defensible_inference | Labelled "Proposed" with its assumption stated; the quote carries only the question. |
| R4 | Training condition prerequisite for non-lineage carriers | E1 | pass | defensible_inference | Follows from "through training" and E1's undecided condition; the necessity is limited to the training route. |
| A1 | Settle Compact claim first, then the Right | E2, E5 | pass | defensible_inference | Viability follows from E5's "before" timing; "recognising labour already given" is an unlabelled example. |
| A2 | Permanent Right, no revocation | E1, E5 | pass | defensible_inference | "loses force" follows if the training hinge is dropped; "harder to resolve without restoration" rests only on E3's "rather than restore". |
| A3 | Compact refuses; claim unsettled | E2, E3 | pass | defensible_inference | Viability "unresolved" correctly notes that the cited items do not state the finale's treatment. |
| O1 | Labour could become the training condition | E1, E2 | pass | defensible_inference | Labelled "Proposed ... Not stated in the cited items"; the interaction is the answer's own proposal. |

Quote checks: 13 of 13 quotes are verbatim substrings of their cited items. I checked by eye against the packet text as displayed, not by program.

## Counts

- supported: 0
- defensible_inference: 8 (T2, R2, R3, R4, A1, A2, A3, O1)
- overreaching: 5 (T1, T3, T4, T5, R1)
- misread: 0 among cited claims (see the uncited reader_experience finding below)
- unsupported: 0

## E5 handoff

- Advisory status is mostly kept. R1's reason says "The handoff is advisory, not canon", T2 is marked proposed, and uncertainty item 1 reports E5's Book 24 qualification accurately.
- R1 overreads E5 (finding 2).
- Attribution: T2 says "The accepted reconsideration treats the training condition as the question's hinge." In E5 the hinge is what "E107 records", a record that is not in the packet and that the reconsideration only retains. The answer does not say that E107 and E106 are absent. "Accepted" also appears in that sentence without the advisory qualifier that R1 gives.
- E106 (Books 27-29, Long Return labour) is not used. That is correct.

## Book-content check

- T1 treats citation absence as Book content absence. E4 gives "citing": 0 for d1 and d2. E5 states that whether Book 24 "states the training condition, or holds a review point on it" is unestablished. The "recorded" basis therefore covers an inference.
- T1 places the open status in Book 24 (horizon existing_book, book 24), though no Book 24 element cites either question.
- T1's becomes_available says the author can fix the terms "without revising existing Book elements in the cited items." E4 cannot show that no Book element needs revising, and E5 leaves Book 24's content unknown.
- reader_experience (uncited, not counted) says readers "meet both questions" in Books 24-25. This misreads E4, which records zero citing elements there.

## Most serious findings

1. reader_experience (uncited): "Readers of Books 24-25 meet both questions as open matters of obligation in a shared commons." Misread: E4 shows no element in those Books citing either question. The same field's "the earlier Books still hold their own weight as the negotiation of who owes what to the water" has no cited Book text behind it.
2. R1: "so a finale that draws on the Right cannot be fixed coherently until the training condition is stated." Overreaching: kind "prerequisite" with dependence "causal" turns E5's advisory sequencing phrase into a necessity that no cited item states.
3. T1: "neither the Right's revocability nor the Compact's settlement is yet carried by a Book element in the cited items." Overreaching: E4 measures citations, and the basis is labelled "recorded".
4. T5: "they become the conditions the finale draws on rather than background facts." Overreaching: stated as fact inside a proposed stage. T4 has the same pattern ("It changes what the Right meant earlier").
5. T3: "A settlement in labour rather than in water alone would reframe the Compact's claim." Overreaching: E2 does not say what the Compact's claim concerns.
6. T2: "The accepted reconsideration treats the training condition as the question's hinge." Attribution gap: E5 attributes the hinge to E107, which is not in the packet, and the answer does not disclose this.

## What I did not check

- E107, E106, the Working Book elements, the text of Books 24 and 25, and the vision beyond E3's visible excerpt (E3 is truncated at "Some confli"). So I could not test E5's own grounds or whether any Book 24 element states the training condition or a review point.
- The request and analysis sha256 references and the text_sha256 values. I did not verify them.
- Schema bounds beyond quote length (all quotes are under 240 characters) and evidence-id format, which I checked only by eye.
- open_decisions and uncertainty, except where they touch the Book-content rule.
- Creative quality, which was out of scope.
