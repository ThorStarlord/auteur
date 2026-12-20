# Discovery methodology

Adapted from `lucasgaravelli/pm-skills-claude-code/.claude/commands/discovery.md` at commit `21cbb2903d740d10fc65c667aea97d3ee8657349` (MIT, Flowgrammers 2026).

Start with problem framing. Prefer a JTBD-compatible sentence such as `When [context], the user needs [job] so that [outcome]`.

Generate root-cause hypotheses rather than feature proposals. For each, record supporting and contradictory evidence, uncertainty/risk, affected outcome, the cheapest credible way to learn more, observable success/refutation criteria, and which decision changes under each result.

Sequence learning so the highest-consequence or cheapest-to-disambiguate uncertainty is addressed first. A calendar is optional; causal and decision ordering matters more than inventing a fixed schedule. Do not default to interviews: choose the evidence source appropriate to the uncertainty, including repository inspection, analytics, interviews, surveys, session evidence, experiments, or owner decision.


## Reconsider a shared or changed evidential premise

Use this focused move when a consequential discovery finding, hypothesis or
learning priority relies on a disputed, superseded or potentially shared
observation. Skip it when a direct check settles the relevant claim.

- Identify what the actual observation supports for each affected claim:
  necessary premise, supporting context, independent witness, or no direct
  support. Classify its role (customer behavior, product constraint, owner
  intent, market or operational evidence). Multiple documents repeating the
  same observation are not independent corroboration.
- Contrast retaining, weakening and withdrawing that premise. Preserve
  separately supported findings; narrow or reopen only claims whose actual
  support changes. Keep dated findings and untested hypotheses distinct.
- Update the affected learning question or decision criterion, not an
  entire discovery backlog automatically. Name the smallest appropriate
  additional evidence that could change the decision. Repository evidence
  of an integration gap or a sequencing recommendation is not evidence of
  customer need, frequency, preference or realized impact.

For example, a roadmap may recommend deferring provider selection and also
describe two unresolved user-facing gaps. Revising that sequencing
recommendation need not remove independent evidence that quality remains
unqualified; neither statement validates the user-facing hypotheses.
This is agent judgment, not an automatic status change, new artifact
field, validation result or permission to obtain customer data.
