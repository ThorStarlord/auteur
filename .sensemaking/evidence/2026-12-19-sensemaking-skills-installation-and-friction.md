# sensemaking-skills external installation and friction log (Auteur, 2026-12-19)

Target repository: `ThorStarlord/auteur`
Target base: `1aea7da2f2af6c3115f53f356480c927f0a47ade` (main after PR #863)
Tool source: `ThorStarlord/sensemaking-skills` at `82ee4b921507bd6c8534dd88721d66a3fc15f332`

## Installation performed

Existing installation observed in the user Claude skills root
`C:\Users\Admin\.claude\skills`:

- The root's `.sensemaking-skills-install.json` recorded the old install from
  source commit `49dd30a2deef18a658c51d4d75125ade7d241c25`.
- `owner-intent-reconstruction`, `domain-understanding-development`,
  `product-design-construction`, `product-design-adequacy-assessment`,
  `product-architecture-alignment-review` and `development-strategy-review` were
  absent.
- The installed `using-sensemaking` tree did not contain
  `forward-logical-causal-v1.md`, `adaptive-stage-selection-v1.md` or
  `fresh-context-substantive-review-v1.md`.

Auteur has no project-local `.claude/skills`, `.agents/skills` or `.codex/skills`
tree; its existing `skills/` directory is a separately curated vendored subset
(`skills/VENDORED.yaml`, pinned to `1458f9210c79336175878b8527ed7ecba1e0b6a3`).
The setup-skills target used for this cycle was therefore the existing Claude
user root:

```text
python -m sensemaking_skills.cli setup-skills --target claude --scope user --update
```

Observed result:

```text
Status: SUCCESS
```

The command copied the previously missing Forward/Adaptive/owner-intent Skills
and updated `using-sensemaking`. Its install record now reports:

```json
{
  "action": "replaced",
  "package_version": "1.0.0rc5.dev0",
  "source": "source_checkout",
  "source_commit": "82ee4b921507bd6c8534dd88721d66a3fc15f332"
}
```

The requested installed paths resolve:

- `using-sensemaking/SKILL.md`
- `using-sensemaking/references/forward-logical-causal-v1.md`
- `using-sensemaking/references/adaptive-stage-selection-v1.md`
- `using-sensemaking/references/fresh-context-substantive-review-v1.md`
- `owner-intent-reconstruction/SKILL.md`
- `domain-understanding-development/SKILL.md`
- `product-design-construction/SKILL.md`
- `product-design-adequacy-assessment/SKILL.md`
- `product-architecture-alignment-review/SKILL.md`
- `development-strategy-review/SKILL.md`

The three new `using-sensemaking` references have no broken relative Markdown
links in the installed tree.

## Observed friction and packaging gaps

1. **Ambient CLI mismatch.** A fresh shell's `sensemaking-skills` command resolves
   to a different checkout and an older commit:

   ```text
   sensemaking-skills, version 1.0.0rc5.dev0
   code: H:\GithubRepositories\sensemaking-skills-reconcile\src\sensemaking_skills
   code commit: ed7deba5b460530ea8a02f82bf239ca05b696221 (Git checkout, package directory unchanged)
   ```

   That ambient CLI's `semantic --help` lists `continuity-prepare` and
   `continuity-render` but not `forward-render` or `adaptive-render`, and its
   `knowledge-query` operation list lacks `adaptive-context`. The installed
   Skills are at `82ee4b92`, but the ambient CLI is not. All commands in this
   cycle therefore used the `82ee4b92` checkout explicitly via its `src` path.
   `setup-skills` warns about this dependency but does not install or pin a CLI.

2. **The user-level Skills and CLI are not version-pinned by Auteur.** Updating
   the shared Claude user root changed the installed Skills for every project
   using that root. Auteur's repository contains no record pinning its expected
   `sensemaking-skills` tool revision. A future agent can therefore load the
   updated Skills and invoke an older ambient CLI, as observed here.

3. **Auteur's repository-local curated Skills are separate from the setup-skills
   install.** `skills/` remains the pinned curated subset from
   `VENDORED.yaml`; it does not contain the new Forward/Adaptive specialists or
   references. The new tools are available through the global Claude install,
   not through Auteur's tracked `skills/` directory. This is a pre-existing
   two-channel arrangement, not a missing file in the setup-skills install.

4. **Pre-existing broken relative documentation links in the installed tree.**
   The requested new files link cleanly, but the broader installed
   `using-sensemaking` tree contains 56 unresolved relative Markdown links, mainly
   optional framework links such as
   `../../docs/adr/0034-ontology-first-adaptive-sensemaking.md`,
   `../../docs/adr/0036-adaptive-metareasoning-system.md` and
   `../../docs/semantic-architecture/cognitive-orientation-crosswalk-v1.md`.
   Installed `development-strategy-review/references/focused-review-methods.md`
   also has one unresolved link to
   `../../../docs/normal-use/2026-12-08-capability-realization-assessment.md`.
   The new Forward/Adaptive/fresh-context references themselves have no broken
   relative links. These optional framework links may be expected to be
   unavailable in a standalone install, but they are unresolved paths in the
   delivered tree.

5. **The task referred to `adaptive-context --complete` as a CLI entry point.**
   The installed `82ee4b92` CLI exposes no such subcommand. The actual operation
   is:

   ```text
   semantic knowledge-query --operation adaptive-context --complete
   ```

   `adaptive-render` is a separate CLI command. This naming mismatch is easy to
   hit in external use.

6. **Upgrading the projection renderer changes existing generated view bytes.**
   `docs/living-owner-intent.md` was generated by the older projection and still
   used the label `Pinned original sources`; the `82ee4b92` renderer emits
   `Pinned sources`. Regenerating the unchanged owner-intent records changes the
   committed Markdown view. This is expected when renderer wording changes, but
   it means an upgrade can require unrelated-looking projection refresh.

7. **Adaptive selection object identity is sticky across supersession.** The
   first selection used object_id `auteur-series-authority-disclosure`. After the
   owner overruled that selection and named a different product responsibility,
   the CLI rejected a new selection with a new object_id and `previous_state`
   pointing at the old selection with `continuity predecessor object mismatch`.
   The record contract requires a successor's `record_type`, `object_id` and
   target fields to match its predecessor. Because the gate forbids overwriting
   history, the single-chain remedy was to keep the old object_id on the
   superseding selection and state the changed responsibility in the statement.
   The generated view now shows a Series-named object_id carrying a
   Studio-to-Project selection. Adaptive-selection identifiers therefore do not
   reliably describe the selected work after responsibility changes; a new
   object_id would require leaving the old selection current or deleting history.

8. **The first Forward chain omitted the evidence that decided a failing-test
   question.** The producer treated two failures in
   `tests/test_series_productization.py` as a product authority/provenance defect,
   but had not consulted the owner-merged October vocabulary pass
   (`9e393e09`, `docs/product-validation/2026-10-03-beginner-interface-vocabulary-audit.md`)
   or the owner-authored `STATUS.md` entries recording the same failures as stale
   test expectations. The independent fresh-context review caught the omission and
   raised an Owner Confirmation item. The owner selected the current plain Series
   wording, test-only reconciliation and a different next product priority. The
   review gate worked, but the initial responsibility selection was wrong.

9. **The first Forward chain over-attributed product direction.** It described
   "owner-selected Unified Author UI follow-ons" and named Investigation
   Notebooks and a Relationship Navigator as if they were in repository evidence.
   They were not. The review flagged the unsupported feature names and the
   attribution; the revised chain removed them and uses only the
   owner-authored next responsibility in `STATUS.md`, the selected design
   document's Guided Project formation, and actual owner statements.

10. **Forward pack growth approaches the 512 KiB per-pack bound.**
    `.sensemaking/knowledge/forward-stages.json` grew from 130,995 bytes after the
    first Forward pass to 486,544 bytes after owner-resolution and review-driven
    supersession layers (38 claims, 346 relations), leaving 37,744 bytes below the
    512 KiB (524,288-byte) bound. The final chain retains superseded active records
    and alternatives for audit and adds implementation pins. The build and renders
    still pass, but substantial further Forward growth should move to a new pack
    before the limit. This is a pack-sizing risk, not a current validation failure.

11. **Downstream construction/verification states that consume Forward stage records
    break the next stage's handoff check.** In Cycle 2 the first Build and Verification
    developmental states consumed the active Stage 2-5 records to show traceability.
    `forward-render` then rejected existing handoffs with messages such as
    `product-design must consume all current findings for the product-definition stage`
    (and the same through the later stages), because the new current construction and
    verification states looked like new findings for those earlier stages. The remedy was
    to have downstream construction and verification consume the current Adaptive selection
    and final review rather than the Forward stages directly, and to supersede the
    verification record without re-consuming the stages. This required extra supersession
    records and made the Forward trace less direct. The contract could either exclude
    downstream construction/verification states from the "findings" that later Forward
    stages must consume, or document that downstream work should consume the Adaptive
    selection rather than the Forward stage records.
