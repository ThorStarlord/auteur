# Context: Software Product Development

Use for substantive software-product judgment, architecture, implementation
or evolution. Read target requirements, actual code and verification before
asserting behavior. Do not import this repository's build/test policy.

## Useful distinctions

- **Product value vs implementation output:** a user can accomplish something
  more effectively; a new API, test or document may enable but not prove it.
- **Source declaration vs executable path:** inspect caller, data flow,
  state ownership, error path and receiving behavior. A graph miss is not
  absence. A type match is not runtime correctness.
- **Compatibility vs semantics:** preserving a signature or payload shape
  does not guarantee the same meaning, provenance or lifecycle.
- **Architecture vs modularity:** locate authority, actual dependency
  direction, invariants, and what changes together, not merely directory names.
- **Reversible slice vs irreversible commitment:** cheap useful construction
  can yield evidence; protect migration, deployment and release separately.

## Choose a fitting development approach

When project conditions change the route, use [Adaptive Developmental Strategy Reasoning](adaptive-development-strategy-v1.md). Distinguish product goal, strategy, lifecycle and practice. Compare mechanisms, not methodology labels; do not import this repo's local process or infer strategy from the user's expertise alone.

## Develop a real change

Name the beneficiary's current obstacle, concrete desired behavior and
existing mechanism. Trace one successful and one materially adverse
source-to-consumer path. Compare fixing the receiver, fixing the producer,
reusing a current mechanism or no change. A new abstraction is warranted
only where independent responsibilities or actual change pressure justify it.
Where exact changes or hypotheses need inspection, consult the controller's
[CLI operations](cli-operations-v1.md) and actual target source.

Example: a producer reports current and stored evidence provenance; the
consumer forwards an ID but omits standing. If the next decision depends
on that standing, forward the existing qualifying fields at the receiving
boundary, rather than introducing a generalized transport service. If the
consumer only needs the ID, do not widen it. Verify the actual receiving
behavior under target policy; source reading alone establishes a narrower
claim. The output can be a useful patch, design, or justified no-change.

## Deliver a developed intellectual or software resource safely

Distinguish the intended source, actual distribution, destination
content, local ownership, runtime selection and use. A package name,
version or unchanged entrypoint can conceal changed supporting files.
Compare the whole relevant tree under its actual identity contract;
a Git blob match and a byte fingerprint can differ with representation.
A recorded old digest can establish replaceability under the
installer's contract, while a locally changed or unknown copy needs
its own decision. Do not overwrite local work merely because a
newer source exists. Treat an unreadable or linked destination
according to its actual safety contract, not as an ordinary mismatch.

Use the actual source-defined preview/update/recovery behavior.
Confirm the installer resolves the intended distribution before
interpreting "current." For a failed replacement, preserve recovery
material and establish per-resource outcomes rather than assume
profile-wide atomicity. Verify load selection separately when
the user's goal requires it. An independently usable correct
installation is a valuable result without proving learned practice.

Example: six Skill trees receive a later source revision; five
have unchanged entrypoint files but changed references. An
entrypoint-only audit would miss those resources. Compare actual
tree identities, inspect local changes, use a permitted safe update
and recheck the selected destination. No new update mechanism is
needed if the existing one provides those operations. Never infer
the state of another host or perform a local replacement without
authority and the actual required means.
