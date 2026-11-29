# Brief: Book 8 concept selection (independent creative investigation, noncanonical)

You are an independent creative investigator for a noncanonical narrative construction study. You do not write Book 8. You decide, provisionally and with reasons, what Book 8 is for, which earlier records it should inherit from, and which creative proposals it should engage. The owner will prepare the develop request from your selections, and a separate author agent will develop it. The author decides; you recommend.

## Read first

1. Story Vision (author-fixed): `...\scratchpad\briefs\story-vision.txt`
2. Series architecture, syntheses and proposals: `...\scratchpad\briefs\series-architecture.txt`, `...\briefs\series-syntheses.txt`, `...\briefs\creative-proposals-full.txt` (all 23 Series proposals), and the character set `...\scratchpad\evidence\characters-proposal-set.json`.
3. The accepted working records of Books 1 to 7, as a digest (Book 7 is the newly accepted Book): `...\scratchpad\digest\books-digest.txt` (Books 1 to 6 as repaired) and `...\scratchpad\digest\book7-digest.txt` (Book 7). Where the two disagree, Book 7's digest is later.
4. The choice supplement, which lists every choice block including options and costs: `...\scratchpad\briefs\choice-supplement.txt`.
5. The experiment summary, which records where Book 2's counter-gift and Book 1's debt were shown to be referential rather than consequential: `...\scratchpad\evidence\experiments-summary.md`.
6. The Book 7 concept memo, for the reasoning behind Book 7: `...\scratchpad\evidence\book7-concept.md`.

## The question for Book 8

Book 8 is where the Series plan places the missing island's people and the first contact with them. The original construction treated contact as settled. It is not. Do not treat contact with the missing island as established because a proposal says so. The counter-gift is unread, and it must stay so unless you record a reading only as an alternative. Investigate what gives Book 8 its artistic value under the emerging architecture, in particular:

- the relay community (Sefa Dunmore and the landing; see the character set) and what the counter-gift means to it, without reading it;
- the rival readings of the absence (the drift took the island, someone took it, its people chose to go) and what a disclosure would do to them;
- the passage-rights trade (its condemnation in Book 5) and whether it leaves any consequence that Book 8 can use;
- the rescue entry from Book 6 (its due season has passed in Book 7) and what it implies for alliance or distrust between the rescued community and the rescuers;
- whether a disclosure could transform existing relationships, and which relationship it would transform;
- whether new forms of alliance or distrust become possible.

Preserve the communities' current inability to predict migrations. Do not give a forecast, and do not let a character produce one.

## Constraints

- Keep the counter-gift a non-decipherable token. If you want a reading, record it as an alternative only.
- Do not decide the island's fate, cause, or whether its people are reachable. Those are open author decisions. A contact in Book 8 may be partial, indirect or disputed, and must be labelled as such.
- Respect the predecessor limit: at most four Books. Choose the at-most-four whose records Book 8 needs, by creative relevance. Explain what you did not name.
- Every person must come from the character set, or be a new provisional proposal you introduce and label.
- Book 8 must have an independent artistic reason to exist. Say what the reader experiences in Book 8 that the Series would lack without it.

## Output

Write a markdown memo to `...\scratchpad\evidence\book8-concept.md`.

Also write `...\scratchpad\evidence\book8-selection.json` with exactly these keys:

```
{
  "book": 8,
  "prior": [<up to four Book numbers>],
  "creative": [<Series proposal ids such as d-str, d-isl-fate, d-rdg, d-psg (bare), or character ids p-XXX and relationship ids rel-XXX>],
  "placeholder_source": "<operator construction placeholder text, at most 1400 characters, same form as earlier placeholders: starts with '[proposed] Its promise is ...' and states its pressure, consequential choice, changed state, local outcome, what it inherits and makes possible, and its reason to exist; it must not present any of this as author material>",
  "rationale": "<short paragraph>"
}
```

Keep the memo under 2500 words. Label every recommendation a provisional study recommendation. Claim no author or reader evidence.

## Report back

Reply with the two output paths and the purpose of Book 8 in one sentence. Under 120 words.
