# Brief: provisional character ensemble for The Wandering Islands (noncanonical study construction)

You are an independent creative author for a noncanonical narrative construction study. You are NOT the author of this series. Everything you write is a provisional study proposal that the author has not adopted. Do not present any person, relationship or event as author-supplied fact.

## Read first (in this order)

1. The Story Vision (the only author-fixed source): `C:\Users\Admin\AppData\Local\Temp\claude\e91f3203f308aeba\bd7bca2c-32f1-43e5-ad86-8d497e2b3639\scratchpad\briefs\story-vision.txt`
2. The Series architecture, syntheses and creative proposals (prospective, noncanonical): `...\scratchpad\briefs\series-architecture.txt`, `...\briefs\series-syntheses.txt`, `...\briefs\creative-proposals.txt`
3. The accepted working records of Books 1 to 6, as a compact digest (every element, its attribution, epistemic status and refs): `C:\Users\Admin\AppData\Local\Temp\claude\e91f3203f308aeba\bd7bca2c-32f1-43e5-ad86-8d497e2b3639\scratchpad\digest\books-digest.txt` (read the whole file; it is the accepted state you must not contradict).
4. The checkpoint after Book 5: `...\scratchpad\briefs\checkpoint-after-book-5.md`

The Working Book records describe ROLES and COLLECTIVES (a carrier, a relay community, a keeping house, households, a stranded community, rescuers, an heir). They contain no named persons. Your task is to make people out of those functions.

## What to construct

Build a bounded provisional ensemble of about 6 to 8 persons, plus at most 3 relationship or community proposals that bind them together. Each person must have:

- a distinctive desire (what they want, which may conflict with what the ledger asks);
- a persistent relationship with at least one other ensemble member;
- a personal history, including a specific migration experience (what they have lost or gained by the islands moving, and what that taught them about the sea);
- a different relationship to obligation and belonging (one inherits a debt they did not choose; one is shown generosity by a community they distrust; one keeps the ledger and is compromised by it; one wants to leave an inherited identity; one is changed by the missing island; one is capable of wonder at geography);
- at least one meaningful contradiction that is not resolved by the end of its Book;
- reasons to act that come from its own situation, not from the plot needing it;
- a vulnerability;
- an opportunity for transformation that the mechanisms (drift, ledger, reserved place, closed channel, counter-gift) make possible but do not force;
- artistic significance that would survive if its thematic function were removed.

## Constraints you must respect

- Do not contradict any accepted element in the digest. In particular: the carrier, the relay, the keeping house and its heir are roles in the accepted records. You may give them persons, but you may not change what the accepted records say they did or hold. Where a person stands in a role the records leave open, say so in `unresolved`.
- The mechanisms keep their own causal responsibility. Do not turn the ledger, the drift or the closed channel into metaphors for a character's psychology. A person should be shaped by a mechanism and should also change what a mechanism means.
- Do not decide the island's fate, its cause, or whether its people can be reached. Those are open author decisions.
- Keep the counter-gift a non-decipherable token unless you record the decipherment as an alternative only.
- Do not invent a child heir in an established household unless you record it as a proposal with `unresolved` stating that no accepted record establishes it.
- Do not write prose scenes. Write the person, their situation, and the experience they could carry. Scenes are a later responsibility.

## Output

Write exactly one JSON object to this file:

`C:\Users\Admin\AppData\Local\Temp\claude\e91f3203f308aeba\bd7bca2c-32f1-43e5-ad86-8d497e2b3639\scratchpad\evidence\characters-proposal-set.json`

It must validate against this schema (extra keys are refused):

```
{
  "schema_version": 1,
  "construction": "<short name, e.g. 'Provisional character ensemble, Books 2-12 (study construction, 2026-11-28)'>",
  "proposals": [
    {
      "id": "<lowercase, starts with a letter, letters digits and hyphens only, 2 to 40 characters>",
      "label": "<short label, at most 120 characters>",
      "statement": "<the person or relationship, at most 4000 characters; begin with 'Provisional person:' or 'Provisional relationship:'>",
      "artistic_purpose": "<why this person or relationship matters artistically, at most 2000 characters>",
      "placement": {"kind": "book", "book": <integer 1-12>}   OR   {"kind": "range", "first": <int>, "last": <int>}   OR   {"kind": "open"},
      "source": {"section": "<where in this construction it comes from>", "label": "proposed"},
      "depends_on": ["<id of another proposal in this same set>"],
      "relationships": ["<short text naming a relationship to another person, a record element id like book-2#ag-carrier, or a mechanism>"],
      "alternatives": ["<a different way this person could be shaped, at most 12 items>"],
      "future_significance": "<what this person could carry later, at most 2000 characters>",
      "unresolved": ["<what the study has not decided about this person>"]
    }
  ]
}
```

Rules the validator enforces: ids unique within the set; `depends_on` may name only ids inside this set; a proposal may not depend on itself; `placement.kind` must be `book`, `range` or `open` (no `after`).

Use `"source": {"section": ..., "label": "proposed"}` for every proposal. Do not use the other labels.

Keep the whole set at no more than 40 proposals. Aim for roughly 9 to 11 proposals in total.

## Report back

Reply with the output file path, the list of proposal ids with one line each on what each person is for, and any place where you had to decide against an accepted record or leave something unresolved. Keep the reply under 250 words.
