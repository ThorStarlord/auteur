# Auteur Forward/Adaptive fresh-context review 1 (2026-12-19)

Reviewed chain: the first Series authority/provenance selection for Auteur.
Reviewer: independent fresh-context subagent using `fresh-context-substantive-review-v1.md`
(adversarial, architectural and repository-semantic-steward scrutiny). The reviewer did not
produce the chain.

## Blocking finding

The two failing tests in `tests/test_series_productization.py` were stale expectations left
after the owner-merged October vocabulary pass (`9e393e09`,
`docs/product-validation/2026-10-03-beginner-interface-vocabulary-audit.md`) changed
`src/auteur/series/vertical_slice_formatters.py` from `PROVENANCE` to `SOURCE HISTORY` and
from "No narrative authority has changed." to "No accepted story material has changed." The
formatter still rendered `report.provenance`; there was no missing disclosure. The review
found the earlier chain had misclassified the test mismatch as a product-code defect, and
that the selected restoration would partially reverse owner-selected wording. It raised a
required plain-language Owner Confirmation item before merge.

## Other findings

- The Stage 3 design, Stage 5 roadmap and Adaptive selection embedded the old test strings as
  a product requirement.
- The chain named "owner-selected Unified Author UI follow-ons" and specific Investigation
  Notebook / Relationship Navigator features that were not present in repository evidence.
- The Stage 4 claim ceiling wrongly said independent review was recorded separately; no
  such typed record existed.
- The chain omitted commit `9e393e09`, the vocabulary audit and `STATUS.md:157`, which
  already recorded the failures as known stale formatter assertions.
- The generated Forward roadmap competed with the owner-authored `STATUS.md` next
  responsibility; the review said not to rewrite the owner status and to let the owner
  decide priority.
- Stage 3 alternatives were partly weak: the generic-chat alternative was easy to reject and
  the ordinary/simpler baseline was not represented.
- The Stage 4 same-owner claim lacked implementation pins.

## Sound conclusions retained

The 14 MISSION-derived owner-intent records and Stage 1 re-check were sound; Stage 2 was
faithful to MISSION and README; the overall author-loop design was concrete; the five-layer
architecture description and formatter localization were correct; pins, context queries and
render checks passed; the installation/friction evidence was accurate; and the two failing
tests really failed for the stale wording reason.

## Owner resolution

The owner answered the Owner Confirmation item by selecting the current plain Series wording,
directing the two stale tests to be reconciled as maintenance, and naming the
Studio-to-Project transition as the next product priority. The direct selection and option
description are retained in
`.sensemaking/evidence/2026-12-19-owner-confirmation-series-wording-and-next-work.md`.
