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
