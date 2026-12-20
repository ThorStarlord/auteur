# Session Receipt Template (v1)

Companion to [session-receipt-v1.md](session-receipt-v1.md). That reference defines every field, allowed value, persistence rule and validator code. This file holds what an author copies when opening or finalizing a receipt: when to write it, how to write its values, and a minimal example. Read the reference only at the triggers it names.

## When to write

| Moment | What to do | `state` | `stop.disposition` | `persistence` |
|---|---|---|---|---|
| After goal and authority are established | **Open** the receipt | `in_progress` | `IN_PROGRESS` | `pending` |
| After each responsibility completes, or a finding or question appears | **Update** it in place | `in_progress` | `IN_PROGRESS` | `pending` |
| At any stop (Skill section 8) | **Finalize** it | `final` | terminal value | how it was persisted |

Finalizing before a PR merges, and correcting an earlier receipt, are covered in `session-receipt-v1.md` section 2.

## Writing the values

- Replace every value in the example with this session's actual facts. `delegation` is what you were allowed to do, `source_identity` is the real commit, and each `validation` result is what you actually ran (`NOT_RUN` if you did not run it).
- Quote any text value that contains `: ` or ` #`, or that begins with a YAML special character. An unquoted colon in a `reason` or `responsibility` is a parse error. For example: `reason: "Owner asked for one README edit: one line appended."`
- `target_repository` must have the form `owner/repository`; the validator rejects other forms.
- Commit order: `end_ref` names the commit before the receipt's own commit. Commit the work first and the receipt after it, or leave the receipt uncommitted and declare `persistence: working_tree_only`.
- Allowed values (`state`, `disposition`, status, authority, persistence and epistemic status) are listed in `session-receipt-v1.md` section 5. Check there only for a value the example does not already show.

## Minimal example (a narrow task)

```yaml
artifact_id: sensemaking_session_receipt
schema_version: 1
session_ref: 2026-10-24-rename-config-field
state: final
created_at: "2026-10-24T09:00:00Z"
updated_at: "2026-10-24T09:12:00Z"
target_repository: example/app
source_identity:
  start_ref: 1111111111111111111111111111111111111111
  end_ref: 2222222222222222222222222222222222222222
  worktree_clean_at_end: true
skill_identity:
  load_mode: harness_discovered
  sensemaking_source_ref: null
goal:
  statement: Rename config field retry_max to max_retries and update its two tests.
  source: owner_message
  source_ref: null
delegation:
  granted: [read, local_write, run_local_commands, commit, push]
  withheld: [merge, release]
continuity:
  resumes: null
  campaign_ref: null
  resolves_questions: []
responsibilities:
  - id: R-1
    responsibility: ordinary implementation
    capability: ordinary_coding
    status: completed
    reason: Task was mechanically narrow and locally evidenced; repository sensemaking not warranted.
    artifact_refs: []
    validation:
      - command: pytest tests/test_config.py -q
        result: PASS
findings: []
open_questions: []
stop:
  disposition: GOAL_SATISFIED
  reason: Field renamed, tests pass, change pushed to the feature branch.
next:
  warranted_responsibility: null
  blocked_on: [authority:merge]
persistence: committed
claim_ceiling: Local tests only; hosted CI not observed.
action_authorized_by_receipt: false
immutable: true
```

A narrow task produces a narrow receipt. Empty lists are valid and expected.
