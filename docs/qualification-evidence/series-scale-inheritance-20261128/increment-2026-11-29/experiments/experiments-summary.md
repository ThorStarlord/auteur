# Removal and substitution experiments: summary (2026-11-29)

Agent judgements from fresh-agent develop answers, not author or reader evidence. Every experiment is n=1 per condition (plus one baseline replicate). Nothing here is author-adopted.

## Design

Each experiment re-runs a receiving develop request (fresh opus agent, same owner, same instruction v2) in a disposable fork. The receiving Book, its source placeholder and its creative proposals are held as fixed as the packet allows. Predecessor records were altered by a logged fixture tool, and the owner rebuilt the packets from those altered records.

| Experiment | Receiving Book | Predecessors | Manipulation |
|---|---|---|---|
| X1 | Book 2 develop | Book 1 | Book 1 waiting debt: removed (record, with d-led kept), removed plus d-led withdrawn, or forgiven |
| X2 | Book 4 develop | Books 1, 2 | Book 1 and Book 2 debt records: removed or forgiven |
| X3 | Book 3 develop | Books 1, 2 | Book 2 counter-gift withheld or readable; Book 3 placeholder counter-gift lines removed in the controls |

## First-attempt owner outcomes (all 14 refused)

Every experiment answer was refused on first attempt. Most refusals are the known rule that an inherited claim marked `derived` must rest on an author source, not only agent-proposed Series material. Others are conditional-status citation rules, a decision-dependency rule, and strict-schema errors. These refusals are recorded in `exp/outcomes.tsv`, and none was repaired. The owner's refusal rate is therefore itself a result: instruction v2 does not yet carry the derived-source rule, and this is the first repair target.

## Blinded labels (de-blinded here)

- X1: P = X1-C1 (forgiven); Q = X1-A1r (baseline replicate); R = X1-B1 (removed); S = X1-B2 (removed plus d-led); T = X1-A1 (baseline).
- X2: P = X2-B0 (removed); Q = X2-C0 (forgiven); R = X2-A0 (baseline); S = X2-A0r (baseline replicate).
- X3: P = X3-A3 (controlled baseline, placeholder neutral); Q = X3-B3 (withheld); R = X3-C3 (readable); S = X3-A0 (accepted-config replay); T = X3-A0r (replicate).

## Findings

**X1 (waiting debt -> Book 2 carrier).** Creative reader: only the forgiven answer stands out; the removal answers stay close to baseline. Causal reader: record removal does not isolate the debt. Book 1's `tf-observance-to-debt` (never withheld, a fixture miss), `d-led`, `d-hom`, the held-account Series stage and `sc-complicates-reversal` keep the debt present. Forgiveness changes motives, costs, options and the held-debt future, but not the gift, relay, token or crossing events. Judgement: the debt is an enabling condition for the moral accounting; only the contrary state reveals a dependency.

**X2 (waiting debt -> Book 4 held-debt institution).** Creative reader: the forgiven answer (Q) is the outlier. Causal reader: removal (P) is held up by Book 1's `tf-observance-to-debt` and `opt-share-the-cost`, the placeholder, and `d-led`; it reconstructs an equivalent open account and differs from baseline only inside the noise floor. Forgiveness changes motives and themes, and it adds options and costs, but the held-debt institution and sunset are unchanged because the placeholder fixes them in every condition. Confound: the Book 4 placeholder already states the institution, so no condition can test whether the institution depends on the inherited debt. Judgement: Book 1's debt record is weakly and largely referentially linked to the Book 4 institution.

**X3 (counter-gift -> Book 3 investigation).** Creative reader: all five stage the same local Book 3 outcome. They differ only in handling the reply object: the two replays match it to the cairn inscription and set up a Book 9 reading; the controlled baseline only hints; the removal drops the object; the readable reply turns it into a bearing. Causal reader: the match and the Book 9 reading come from the placeholder's counter-gift lines. `d-voy` (and `d-inq`, `d-ret`) carry the same notation content in every condition, and agents declined to assert it when it came only from an advisory proposal. Book 2's counter-gift is weakly and referentially linked to Book 3's choices, costs and outcome. Removal changes the sender and setter alternatives only.

## Corrections to earlier working notes

- I had written that Book 3's packet carried no counter-gift proposal. That is wrong: `d-voy`, `d-inq` and `d-ret` carry the counter-gift and notation content in their relationship and purpose fields. The leakage channel is proposal-level, not only placeholder-level.
- X1 and X2 fixtures left Book 1's `tf-observance-to-debt` unchanged, so the removal arms were not complete withholdings. The X2 placeholder states the institution, which confounds any institutional test.

## What the experiments do not establish

- n=1 per condition, with one baseline replicate; the noise floor is not well estimated.
- Whether the held-debt institution would arise without the placeholder.
- Whether refusal-and-repair rounds fed condition-specific content back to the agents (only final answers were digested).
- Any reader or author effect.

## Next, if continued

Repeat X1 and X2 with (a) `tf-observance-to-debt`, `opt-share-the-cost` and `d-led`'s debt clause withheld in the removal arm, and (b) the Book 4 placeholder replaced by one stating only the local question. Add one more baseline replicate. Re-run X3's controls with `d-voy`'s counter-gift clauses neutralised, to test whether the match depends on the proposal channel.
