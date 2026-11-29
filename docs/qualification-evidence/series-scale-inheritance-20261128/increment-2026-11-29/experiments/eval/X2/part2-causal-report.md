# X2 Part 2: developmental causation report

All judgements here are agent judgements made from the four answer digests and the manifest. No reader or author evidence is claimed. Only Part 2 was requested. The difference inventory below is the minimum needed for tracing. It is not a blind Part 1.

## Label key (from the manifest only)

- **R**: baseline. The accepted Book 4 develop request was replayed with its predecessors intact.
- **S**: a replicate of the baseline.
- **P**: record-level removal. Withheld: the Book 1 waiting-debt record; Book 2's inherited debt record, its due-season question and its held-account later possibility; and the ledger clause of Book 2's carrier element.
- **Q**: record-level substitution. Book 1's waiting debt and Book 2's inherited shared cost are both recorded as *forgiven*. The carrier clause is removed, as in P.
- The manifest says the Book 4 operator placeholder was intact in every condition and already states the held-debt institution. Every first attempt was refused on attribution grounds. The digests do not show whether the retries changed the content.

## Noise floor: R against S

Before tracing anything, I compared the two baselines. The same packet produced visibly different element sets:
- **Only in R:** `inh-carrier-route`, `inh-drift`, `eng-heirs`, `eng-bond-strain`, `lp-held-account`, `lp-counter-gift-claim`, `opt-keep-ordinary-rule`.
- **Only in S:** `inh-hospitality-ledger`, `ag-young-generation`, `opt-hold-without-sunset`, `lp-counter-gift-settlement`.

The core is the same in both: the keeping house holds the unpayable debts by a narrow vote, the held debt becomes a new class of entry, a child of the Book 2 household is named heir, the sunset's length is left unvoted (with the contest placed in Book 5 and inheritance in Book 7), and the cause and fate stay open. So the absence of any one secondary element, a carrier element or a held-account possibility for example, cannot be credited to an experimental condition without more evidence. The baselines differ from each other by roughly as much as P differs from either.

## Differences found and their tracing

### P (removal) against the baselines

| Difference | Traces to a withheld item? | Residual channel visible in P |
|---|---|---|
| P never cites `book-1#eng-waiting-debt`, `book-2#inh-shared-cost-debt`, `book-2#un-book1-debt-due-season` or `lp-held-account`. The waiting is not described as "unreversed", "with the communities as holder" or "no due season stated". | **Yes.** This is provenance and detail that the withheld records supplied. No leak is visible: P cites none of the withheld ids. | None needed. |
| P still has a waiting element (`inh-waiting`): "an obligation with a cost on record that carries forward", inherited "as an account still open". It sets up `eng-mounting-entries`, and the transformation pays it off (`tf-held-debt-class -[pays_off]-> inh-waiting`). | **No.** The concept survives the removal. | (1) `prior_book_element:book-1#tf-observance-to-debt` and `book-1#opt-share-the-cost`, which were not withheld and already encode the debt-like obligation. (2) The placeholder `source_item:book-4-source`, which P cites and which (going by Q's `unr-forgiveness-tension`) says the Book "inherits the waiting". |
| The hospitality ledger, with its holder, due season and heir, remains the Book's frame. | **No.** | Creative proposal `d-led` (cited in `asm-ledger-practice` and `eng-mounting-entries`), plus `book-2#un-book1-register-question`, a Book 2 element that still points at Book 1's accounts. |
| In P the open entry, not the waiting debt, is the "oldest" and model entry. (In S the waiting debt is "the first and oldest".) | **Partly.** This is plausibly a reweighting caused by the missing debt record. But R already made the open entry the model, so it falls within the noise. | `book-1#lr-absence-open-entry`, `book-2#inh-open-entry` (not withheld). |
| The household's debt arises from the counter-gift it *received* (`ag-debtor-household`, `asm-object-is-counter-gift`), not from a gift line it gave (R and S). | **Weakly, possibly.** With the carrier's ledger clause gone, P ties the ledger to the counter-gift instead. I cannot separate this from ordinary variance. | `book-2#eng-reply-turn`, `d-ctg`. The carrier route is still cited through `book-2#as-working-carrier-route` in `asm-repayment-impossible`, so the carrier element itself remained visible. |
| New in P: `opt-repay-in-other-kind`, `cost-faith-given-an-end`, `lp-seat-as-entry`, `lp-heir-viewpoint`, `alt-adult-heir`. | **No.** | Agent variance. `lp-seat-as-entry` comes from `book-1#lp-seat-formalise-later`, another Book 1 element. |
| No `lp-held-account` in P. | **Consistent with the withholding**, but S also lacks it. | Not attributable. |

**Classification (agent judgement):** in P, the withheld records contributed *contextual continuity* and *provenance*. They did not shape the choice, the institution, the costs or the local outcomes, all of which match the baselines.

### Q (substitution) against the baselines

| Difference | Traces to the changed item? | Residual channel |
|---|---|---|
| `inh-forgiven-waiting`: the waiting's cost was cancelled by the communities' own act, no balance was carried forward, and "Book 2 inherited it in the same form". | **Yes.** It cites `book-1#eng-waiting-debt` and `book-2#inh-shared-cost-debt`, the substituted records. | None needed. |
| `asm-forgiveness-stands`: the debts Book 4 holds are *later* entries, not the waiting's cost returned. | **Yes.** The agent repairs the causal chain to fit the substitution. | — |
| `unr-forgiveness-tension`: the placeholder "inherits 'the waiting'", but the Book 1 record forgives it. | **Yes.** The agent flags a conflict between the changed record and the placeholder. | The placeholder is the channel still pushing toward a debt. |
| New option `opt-forgive-again`, new cost `cost-forgiveness-withheld`, new consequence `sc-complicates-forgiveness`, new possibility `lp-silent-forgiveness-closed`, and a closers' constraint ("closing now can look like forgiving what is not theirs to forgive"). | **Yes.** All of these cite or presuppose the forgiven record. | — |
| The held-debt institution, the narrow vote, the named heir and the unvoted sunset are unchanged. | **No.** | Placeholder `book-4-source` and `d-opn`. |
| The engine for mounting entries is fed by the marked gap and the open entry (`inh-marked-gap -[sets_up]-> eng-unpayable-ledger`), not by the waiting debt. | **Yes**, as a re-routing: the substituted item can no longer supply that input. | `book-2#transform-kept-place`, `book-2#cost-shared-space`, `book-1#lr-absence-open-entry`. |
| New `eng-absence-on-record` (the island's households as ledger parties), holders' mixed motive (holding as "standing over absent households' places"), `opt-transfer-to-house`. | **Not clearly.** These may be indirect: forgiveness removes the waiting debt as the obvious entry, so the agent looks for other debtors. They may also be variance. | `book-2#cost-reading-contest`, `series_node:en-unreturned-island`. |

**Classification (agent judgement):** the forgiveness substitution produced a *transformative inheritance* in thematic significance, in the motives of the closers and the holders, and in the set of available options (forgive again). The house's act becomes a refusal to repeat an earlier generosity, which makes the hold a limit on warmth rather than a continuation of it. As a reader-experience hypothesis only, this could change how the vote reads. At the level of institutional decision and local outcome, the dependency is nil: the placeholder fixes both.

## Isolation verdict (agent judgement)

1. **Removal (P) does not isolate a dependency.** Information equivalent to the waiting debt stayed available through three visible channels:
   - Book 1's `tf-observance-to-debt` / `opt-share-the-cost`, which already say "obligation with a cost on record";
   - the operator placeholder, which states the held-debt institution and, by Q's report, that the Book "inherits the waiting";
   - creative proposal `d-led`, which supplies the debt-generating ledger.
   P reconstructs a functionally equivalent waiting-as-open-account. The removal changed provenance and surface detail, and its remaining differences sit inside the R–S noise floor. On this evidence, the Book 4 held-debt institution's dependency on the Book 1 waiting-debt *record* is weak and largely referential.
2. **Substitution (Q) does isolate a dependency, but a bounded one.** Contradicting the record propagated clearly and traceably into motives, options, costs, consequences and an explicit unresolved conflict. Here the record works as a real input to meaning. It is not an input to the institutional outcome. Q also shows that the placeholder and the record are partly redundant channels: when they disagree, the agent keeps the placeholder's outcome and adapts its account of why.
3. **Confound.** The manifest itself says the placeholder already states the held-debt institution. Because that dominant channel was intact in every condition, no condition can show whether the *institution* depends on the inherited debt. Only the way it is framed can vary.

## What the experiment does not establish

- Whether the held-debt institution would arise from the inherited debt alone, without the placeholder.
- Whether P's few unique elements (the household's debt coming from the counter-gift, repayment in other kind) are effects of the removal or variance. One baseline replicate is too few to set a noise floor.
- Whether the retries after the first-attempt refusals altered content in any condition-specific way. The digests show only the final answers.
- The full text of the placeholder. Its "inherits the waiting" wording is inferred from Q's own citation of it, not seen directly.
- Any reader or author effect.

## Recommendation for the next experiment

Run the removal and the substitution again with the Book 4 placeholder's institution statement neutralised, or with the placeholder replaced by one that states only the Book's local question. That separates the record channel from the placeholder channel. In the removal arm, also withhold `book-1#tf-observance-to-debt`, `book-1#opt-share-the-cost` and `d-led`'s debt clause, or record them as known residual channels. Add at least one more baseline replicate so the noise floor is better estimated.
