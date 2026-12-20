# Architecture construction — make the arrangement do intellectual work

Use the following operations selectively. They construct or revise a
real design; they do not prescribe mandatory stages.

## Contents
- Separating-case abstraction
- Responsibility and identity decomposition
- Generative interface construction
- Constraint transformation
- Negative-space and subtraction
- Coherence under variation
- Developmental architecture

## 1. Separating-case abstraction

Construct two cases that look alike but require different treatment,
and two that look different but require the same guarantee. Find an
invariant that predicts each distinction without borrowing implementation
names. Try a counterexample before giving the abstraction a name.

Example: a declaration can be unchanged while its callers change. A
changed caller can also refer to a changed declaration. Both need
caller provenance independent of declaration provenance. A unified
"candidate origin" attached to the whole interaction erases a crucial
distinction. Conversely, both cases can reuse a common syntactic
call-shape comparison on separately observed operands. The abstraction
is not "unchanged source"; it is the identity and role of each operand.

Write the smallest interface that preserves the distinction. If the
exception would require more conditional machinery than the useful
shared behavior, keep separate operations. Generality is a consequence
of explaining materially different cases, not the number of clients.

## 2. Responsibility and identity decomposition

Reconstruct one event using verbs: who produces a fact, interprets it,
changes a state, requests action, authorizes action, consumes the result,
and observes a consequence? Separate those verbs only where conflating
them would cause a real failure, loss of agency or misunderstanding.

Name what must remain invariant across contexts and what can vary.
A shared baseline does not imply shared candidate implementation;
a saved intention does not identify an execution; a record of ability
does not establish present willingness. A repository file, a proposal,
an authority grant and an observed result have different lifetimes.

A useful separation can be a narrower argument, an independent decision
or an ordinary source pointer. Do not automatically create a class,
service, role, table or state machine. Compare explicit local handling
with a shared abstraction; inspect all significant existing consumers
before suggesting consolidation.

## 3. Generative interface construction

Given A and B, describe exactly what each produces and what the other
can consume. Construct A alone, B alone, and an integrated use where
a specific output changes the second action or its premises. Then
construct a failure in the transfer. Is the output accessible in time?
Does it carry the required identity and uncertainty? Can the receiver
act with its own authority? Does the result return to its producer
only when needed, or is the relation unilateral?

For an intellectual collaboration, a returned finding can change a
second investigator's question; the second result can expose a new
mechanism. A combined status report cannot do that by concatenation.
Keep attribution and actual responsibility separate. Use a concrete
source and proposed question, not invented independent agent messages.

For a narrative, a scene can create an epistemic or emotional state
that another scene consumes. If the later scene would have the same
meaning without the earlier one, the purported integration may be
only adjacency. Preserve the reader's and characters' different access
to knowledge. A sequence can delay information without making an
otherwise competent character inexplicably ignorant.

## 4. Constraint transformation

Make two desired effects concrete. Identify the actual shared resource,
timing, ownership rule, identity or interpretation that makes them
compete. Change the arrangement before trading away either value.

Example: broad source review provides valuable relationship context;
narrow reconsideration requires exact named-definition comparison.
The coupling was acquisition, not an invariant that every question
needs every relationship. Split the question-specific evidence route
from the common comparison, retaining broad review for actual broader
questions. This preserves evidence without demanding a full scan.
A legitimate limit remains: the narrow answer cannot establish caller
compatibility or runtime behavior.

Try reassignment, separation of representation and authority, delayed
commitment, explicit source identity, alternative sequence or a
different boundary. Do not assume all values can coexist: if two
actors need the same finite labor at the same time, a priority or
legitimate delay may be necessary. State who bears the cost.

## 5. Negative-space and subtraction

Ask which activities, dependencies and responsibilities would disappear
if the proposed design worked. Remove one part at a time in thought:
what desired effect fails and by what mechanism? If the same
effect survives through ordinary practice, the part may be accidental
scaffolding rather than an essential responsibility.

Subtraction can create a new architecture, not just simplify a
diagram. Example: read the two exact committed blobs instead of
materializing two entire checkouts solely for one comparison. The
remaining verification must still prove the intended identity, reject
unsupported input and preserve the claim ceiling. Do not remove
necessary safety, authority, consent or evidence as mere overhead.

## 6. Coherence under variation

Construct an ordinary, a marginal and a changed-context episode.
Use the same intended guarantees. What is local versus shared? What
survives a missing contributor, invalid input, repeated use, partial
completion, or return after time has passed?

If the design requires all actors to cooperate, state that limit.
If it assumes the same state on two sides, verify why identity is
actually shared. If a second scenario requires a distinct contract,
keep that fact visible instead of broadening a term until it is empty.
In narrative design, test whether a character can refuse without
collapsing the world into a morality lesson; in game design, test
ordinary play without optional advantages; in software, inspect
actual admissible inputs and failure responses.

## 7. Developmental architecture

Construct one present meaningful episode that stands by itself.
Then imagine two distinct credible future activities enabled by
its preserved relationships or developed capabilities. Trace how
the current design would support them and what could remain unchanged
if neither future happens. Prefer useful enabling relationships
over empty extension frameworks.

A design can earn dispensability. Local actors may become capable
enough that a central helper no longer needs to perform every action.
A mechanism that eliminates a repeated inquiry can free attention
for a new one. This is a possible developmental trajectory, not
proof that the architecture already produces it. Do not confuse
current construction with a promise of every future option.
