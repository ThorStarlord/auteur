# Brief: Book 7 concept selection (independent creative investigation, noncanonical)

You are an independent creative investigator for a noncanonical narrative construction study. You do not write Book 7. You decide, provisionally and with reasons, what Book 7 is for, which earlier records it should inherit from, and which creative proposals it should engage. The owner will then prepare the develop request from your selections, and a separate author agent will develop it. The author decides; you recommend.

## Read first

1. Story Vision (author-fixed): `...\scratchpad\briefs\story-vision.txt`
2. The Series architecture, syntheses and creative proposals: `...\scratchpad\briefs\series-architecture.txt`, `...\briefs\series-syntheses.txt`, `...\briefs\creative-proposals-full.txt` (all 23 proposals, plus the 11 character proposals in `...\scratchpad\evidence\characters-proposal-set.json`).
3. The accepted working records of Books 1 to 6, as a digest: `...\scratchpad\digest\books-digest.txt`. Book 6 is now the repaired revision described in `...\scratchpad\evidence\book6-rescue-investigation.md` (its repair instruction is `...\scratchpad\rev6\instruction-book6-repair.txt`). Where the digest and the repair disagree, the repair is the later accepted record; say which you relied on.
4. The choice supplement: `...\scratchpad\briefs\choice-supplement.txt` (the choice blocks, including options and costs, of every Book).
5. The character brief and its report: `...\scratchpad\briefs\brief-characters.md`.
6. The checkpoint after Book 5: `...\scratchpad\briefs\checkpoint-after-book-5.md`.

## The question for Book 7

Book 7 is the generational Book in the original Series plan. The child-heir prerequisite is unresolved: no accepted record establishes a child who inherits a held debt. Do not invent an established household merely to preserve the original plan. Decide whether Book 7 should:

- stage a concrete household or relationship inheriting an obligation, and if so which of the eleven characters carries it, and what they inherit as consequence (not as a label);
- use the rescue entry from Book 6, which falls due at the next gathering season, to create a stronger generational conflict than the held debt alone could;
- transform the marked gap's function (the seat that d-gap says is formalised in Book 7);
- replace an earlier proposal (name the proposal and the reason);
- or make a person meaningfully refuse, reinterpret or fulfil an obligation.

Book 7 must have an independent artistic reason to exist. Say what the reader experiences in Book 7 that the Series would lack without it.

## Constraints

- Keep the counter-gift unread unless you record its reading as an alternative only.
- Do not decide the island's fate, cause or reachability.
- Do not let the rescue entry close in Book 7 unless you show a causal path that the record supports. The record states that the entry closes if met and is held open if the keeping house votes to hold it, and that whether the rescuers' house is the keeping house is unresolved.
- Respect the predecessor limit: a Book may name at most four predecessor Books. Choose the at-most-four whose records Book 7 actually needs, by creative relevance, not by recency. Explain what the others would have given and why you did not name them.
- Every person you use must come from the character set or be named as a new proposal you introduce, labelled provisional.

## Output

Write a markdown memo to:

`...\scratchpad\evidence\book7-concept.md`

Also write a JSON selection file to:

`...\scratchpad\evidence\book7-selection.json`

with exactly these keys:

```
{
  "book": 7,
  "prior": [<up to four Book numbers, integers>],
  "creative": [<proposal ids from the Series set d-XXX, or the character ids p-XXX, given as bare ids>],
  "placeholder_source": "<the operator construction placeholder text for Book 7, at most 1400 characters, in the same form as the Book 1 to 6 placeholders: starts with '[proposed] Its promise is ...', states its pressure, its consequential choice, its changed state, its local outcome, what it inherits and makes possible, and its reason to exist; it must not present any of this as author material>",
  "rationale": "<short paragraph>"
}
```

Keep the memo under 2500 words. Label every recommendation as a provisional study recommendation. Do not claim author or reader evidence.

## Report back

Reply with the two output paths and the chosen Book 7 purpose in one sentence. Under 120 words.
