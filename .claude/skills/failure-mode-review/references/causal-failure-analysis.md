# Causal failure analysis — discover what produces the outcome

## Start with a meaningful difference

A system may be working precisely as specified while failing its purpose.
Compare a concrete episode against the outcome that actually matters.
Ask whether the expected outcome was feasible, agreed, conditional,
or merely projected by the reviewer. Distinguish failed guarantees
from missed optional opportunities and invalid expectations.

Example: a successful deployment followed by no user adoption is not
necessarily a deployment failure. The deployment may enable use while
discovery, value or demand is missing. Repairing the deployer cannot
solve the adoption problem without a causal connection.

## Reconstruct the chain, not a label

Describe a small trace in ordinary language: in condition C, actor or
mechanism A acts on X, changes Y; recipient B encounters Y under D,
leading to outcome Z. Locate the first consequential relation that
differs from the ordinary success case. A chain need not be linear;
several independent pathways may converge on Z.

For each disputed link ask what source can actually establish it:
a definition, concrete caller, current runtime observation, record,
participant account, or hypothetical assumption. Separate time,
identity, availability, authority, actual applicability and effect.
Do not join evidence from different targets or contexts without showing
why the combination is warranted.

Consider five useful contrasts, not mandatory fields:

- **Trigger versus enabling condition.** A bad input can trigger a defect
  only because a boundary accepts it. Removing either may change the
  observed failure but has different recurrence consequences.
- **Mechanism versus symptom.** No visible action may mean no occasion,
  inability, deliberate abstention, an observation problem or an
  alternative mechanism already satisfying the purpose.
- **Capability versus occasion.** A tool works, but the actor never has
  legitimate access, or the relevant event has already happened.
- **Correct local action versus failed composition.** One consumer
  faithfully reports a local result; another interprets it as globally
  complete. The failure lives in the exchange or implication.
- **Failed outcome versus misleading instrument.** A report may project
  the wrong identity even when the underlying object is correct. Repair
  the projection only if the underlying obligation is preserved.

## Counterfactual leverage

Hold the successful conditions fixed; alter one suspected relation.
Then reconstruct a world in which the proposed cause is absent but
the failure remains. A necessary cause is not established by a single
successful counterfactual. If a repair can make the undesirable
outcome impossible within a bounded source contract, say exactly
what contract establishes that claim.

Trace both contribution and substitution. If a companion would
already have interrupted a cast, a second automatic interrupt can
work mechanically without changing play. If removing it changes
nothing under the ordinary conditions, a separate recovery occasion,
a different benefit or no additional feature may be preferable.

## When the mechanism is not identifiable

Record the strongest compatible explanations and the concrete action
or observation that would distinguish them. Avoid an invented "root
cause" or a request for broad evidence when a specific caller, time
boundary or contrast could settle a narrower question. When evidence
is inaccessible, a reversible intervention may still be worthwhile
if it helps under several credible explanations and preserves the
actual constraints. Do not treat that pragmatic choice as causal proof.
