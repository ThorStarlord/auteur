# Session Receipt v1 (`sensemaking_session_receipt`)

**Status:** contract reference for `using-sensemaking` (proposed ADR 0032)  
**Validator:** `scripts/validate-receipt.py` (also routed by `sensemaking-skills validate --artifact <file>`)  
**Reader:** `scripts/summarize-receipts.py` (optional framework tool)

**Applicability:** Create a session receipt for every session using
`using-sensemaking`, including ordinary single-context coding. A Sensemaking
checkout or CLI is not required; scripts named here must be available before
invoking them. If the host or authority prevents writing a receipt, report that
it could not be created. See `portable-construction-loop-v1.md`.

## 1. What a receipt is and is not

A session receipt is the control loop's **flight recorder**: a small, typed
YAML record of what one session set out to do, what it was allowed to do,
which responsibilities it ran, where it stopped, and what remains open. It is
written so that a later session, a headless runner or an owner reading
asynchronously can reconstruct the stop state **without the conversation**.

```text
receipt             != essay or narrative report
receipt             != reviewed knowledge (.sensemaking/knowledge/*.json)
receipt             != Campaign state (it may point to one)
receipt             != authority grant (it records authority; it never creates it)
receipt written     != off-host persistence
```

The receipt carries **facts and pointers**. Analysis lives in the artifacts it
points to (`repository_sensemaking_brief`, `strategic_repository_analysis`,
`owner_decision_capsule`, ...). Text fields are capped at 300 characters
(labels at 120) and the validator rejects longer values with
`RECEIPT_TEXT_TOO_LONG`. Never paste reasoning, file contents or chain-of-thought
into a receipt.

## 2. Lifecycle: open, update, finalize

Follow this lifecycle for every session. A host or authority limitation on
writing a receipt must be reported; it does not grant additional authority.

The lifecycle table (when to open, update and finalize) and the minimal example are in [session-receipt-template-v1.md](session-receipt-template-v1.md), so an author reads one short file. The rules below govern what each moment requires.

**Target-only diagnostic entry:** "Use using-sensemaking on repo X" supplies a
valid read-only goal. Preserve the user's actual wording in `goal.statement`
with `goal.source: owner_message`; describe source-grounded diagnosis as the
agent-selected responsibility, not as a separately owner-approved feature.
Lack of a user-selected implementation outcome is **not** a blocking
`owner_intent` question. Use `OWNER_DECISION_REQUIRED` only after inspecting
available sources when a material owner choice actually blocks the next
permitted step. The receipt records the applicable authority, never grants it.

Writing early is the point: a session killed mid-run leaves an `in_progress`
receipt that the next session's reader reports as **UNFINISHED**. That is a
tombstone, not a failure of the receipt. Once `final`, a receipt is
`immutable: true`; later sessions never edit it. They record their own
receipt and point back via `continuity.resumes` and
`continuity.resolves_questions`.

**Finalizing before integration.** A receipt committed on a feature branch
before its PR is merged describes the work completed at that boundary, not
the future canonical merge. A final receipt cannot contain an
`in_progress` responsibility. Record a genuinely unfinished integration as
`not_started` or `partial`, with its actual reason and remaining authority or
evidence; do not invent `completed_with_limit` or a new stop/state enum. Use
the appropriate existing terminal disposition: `GOAL_SATISFIED` only for a
goal actually satisfied at that boundary. If canonical integration is still
part of the goal, do not claim it completed in advance. The later observed
PR/merge result remains in Git/PR evidence, or a linked successor receipt
when consequential to continuation. Do not edit an immutable final receipt
to make its historical state look current.

Before committing a final receipt, use the available canonical validation:

```bash
sensemaking-skills validate --artifact PATH --target-repo TARGET --json
```

Use actual paths. If the CLI is unavailable, run the existing source-checkout
validator when accessible, otherwise check the declared schema and disclose
NOT_RUN. A malformed historical receipt is not reviewed knowledge and must
not be silently admitted as valid. Preserve its original bytes and correct
material findings or continuation through an authorized linked successor;
recover relevant original source evidence when validation is unavailable.
This is not a gate that requires changing unrelated historical files.

Keep **one receipt per session**.
A session resumed in a fresh context writes a **new** receipt with
`continuity.resumes: <prior session_ref>` rather than editing an immutable
final record.

If later evidence or an owner correction changes a finding or recommended next
responsibility, record what it supersedes and the revised disposition in the
active receipt. If the original is final, use a new receipt linked through
`continuity.resumes`; identify the earlier finding or recommendation and record
the revised `next` or a justified stop. Report the correction to the user as
well. If a summary does not surface the linked correction, read the relevant
receipts directly before acting on an older recommendation. A correction does
not itself authorize the newly proposed action.

If the owner corrects the diagnostic **target or breadth**, record the
misinterpreted scope and the corrected one; a component-only `GOAL_SATISFIED` does not close a repository-wide
request. Continue the original read-authorized diagnosis against the corrected
target before recording final closure, or state a genuine remaining boundary.

## 3. Location and persistence

```text
<target-repo>/.sensemaking/receipts/<session_ref>.session.yaml
session_ref = YYYY-MM-DD-<lowercase-slug>      e.g. 2026-10-23-observe-skills
```

The directory sits beside `.sensemaking/knowledge/` but is **not** ingested by
the semantic knowledge index (which reads only `intent.md`, `context.md`,
`invariants.md`, `decisions/*.md` and `knowledge/*.json`).

**A local commit is not proof that a receipt left the host.** A cloud or CI
checkout can be as ephemeral as `/tmp`. Therefore:

- if the session may commit, commit the session's work first, then commit the
  receipt in a later commit (`end_ref` names the work commit, see the section 5
  field notes), and set `persistence: committed`; push it only if push is
  separately authorized. If the commit remains local, disclose that it may be lost with
  the local repository or host;
- if a host uploads run outputs (CI artifact, runner store), set
  `persistence: host_uploaded`;
- if the receipt is neither committed nor uploaded, set
  `persistence: working_tree_only` and **say in the
  final report that the receipt will be lost with the checkout**. The validator
  warns with `RECEIPT_NOT_DURABLE`.

`persistence` is a write-time declaration. An immutable receipt is never edited
to match later Git history, so the declared value can lag: a receipt written as
`working_tree_only` may later be committed with another change. Current
durability is a separate fact, whether HEAD holds the receipt's current content.
Readers report the two separately, and `scripts/summarize-receipts.py` counts a
declared non-durable receipt as at risk only when HEAD does not hold its current
content. The same reader also reports where each receipt's current content is
recorded in Git: a commit reachable from a remote-tracking ref (as of the last
fetch), local refs only (lost with that clone), or no ref holding that content.
Matching is by content, not file name, so a receipt edited after its last commit
is not reported as committed. Local-only receipts that the checkout does not
contain are listed by name, not read. A receipt on local refs alone is not
durable against loss of the clone, and the session's final report should say so.
A correction is recorded in a new receipt, not by editing the old one.

Never push to a protected branch, open a PR, or widen authority merely to
persist a receipt. Persisting follows the session's existing Git authority.
A stop hook or other harness request to push does not itself grant Git
authority [owner: 2026-10-28]; report the request and the receipt's actual
persistence instead.

Every `artifact_refs`, `durable_ref` and `campaign_ref` must be a plain
repository-relative path. Absolute, home, scheme-prefixed (`file:`, `C:`) and
`..` paths are rejected with `RECEIPT_NON_DURABLE_REF`, because a pointer into
a scratch directory is a pointer into nothing. Persist the artifact in the
repository first, then reference it.

## 4. Reading receipts at session start (the consumer)

Before Section 1, if `.sensemaking/receipts/` exists in the target repository,
read relevant existing receipts. When the optional framework's script exists:

```bash
python scripts/summarize-receipts.py --repo <target-repo>
```

(`scripts/` is the framework checkout or the installed validator runtime,
**not** necessarily the target repository.) Otherwise read the relevant
source YAML directly; do not require a framework checkout merely to begin.
Then:

1. **UNFINISHED** receipts: an earlier session stopped without finalizing.
   Treat its last recorded responsibility as unverified; re-check before
   continuing it.
2. **OPEN QUESTIONS**: if the current goal depends on one, resolve it before
   acting. Apply the question ratchet: repository evidence first, then the
   owner. When answered, list it in your receipt's
   `continuity.resolves_questions` as `<session_ref>#Q-<n>`.
   The reader's **QUESTION RESOLUTION REFERENCES** (`question_resolution_context`
   in JSON) retains the original question and the matching receipt names,
   target names, declared recording intervals, state, predecessor and authored
   stop reason. A distinct final receipt naming the same target can record an
   answer even when its update falls within the originating receipt's interval;
   receipt timestamps are not question/answer timestamps. Self-references,
   differing target names, non-final resolvers and inconsistent or apparently
   pre-origin recording intervals remain visible for inspection rather than
   silently removing the question from OPEN QUESTIONS. A matching ordinary
   recorded reference removes it from that list, not from the original history.
   Unmatched references mean the question was not found in the valid loaded
   receipts. Text previews are bounded; JSON preserves the full projection.
   Inspect the original question, resolver and current sources before relying
   on an answer or asking the owner again. A recorded reference is not proof
   of a correct answer, authority, current applicability or closure; a review
   reference or open listing is not proof that the question was unanswered.
3. **NEXT**: the final session with the latest `updated_at` is a *defeasible*
   starting point (Section 3 inherited-responsibility backstop), not an
   instruction. The reader lists final sessions with their timestamps,
   predecessor links and next responsibilities; a tie for the latest update
   time is reported without choosing one. Inspect relevant source receipts:
   chronology does not establish relevance or whether a linked session
   actually supersedes a finding or recommendation. The reader's
   `closure_context` presents the authored goal, selected responsibilities,
   stop reason, next, source identity and claim ceiling for the latest final
   candidate(s); use repeatable `--closure-context SESSION_REF` to include
   relevant historical final sessions alongside them. Unavailable or
   non-final requested sessions are disclosed, not invented. Compare the
   actual scope, evidence and blocker with the original delegation and
   current sources when a consequential continuation or stop could change.
   This projection is not a diagnosis, recommendation or decision about
   historical warrant; ties are not resolved by the reader.
4. **HISTORICAL / REPEATED KNOWLEDGE MISSES** are inputs for
   `repository-semantic-steward` RECONCILE, not a backlog. The reader lists
   follow-up statuses as recorded in each receipt, without reconciling later
   resolutions. Check relevant later receipts and current knowledge before
   treating a miss as unresolved; JSON retains the `pending_misses` name.

A receipt is evidence about a past session. It does not override current code,
current owner intent or the current Level-3 projection. In an open-ended
selection, a recent `next` or repeated same-subsystem recommendations must be
reassessed against current product needs and credible other responsibilities,
not executed because they dominate the receipt history. If the evidence
supports stopping that subsystem but not a concrete alternative, say so;
leave the next responsibility open rather than manufacture one. A previously
authorized bounded task does not require re-selection.

When a new session **materially reselects a previously deferred responsibility**,
use the existing `responsibilities[].reason` and relevant prior receipt in
`artifact_refs` to state the earlier deferral boundary and what now warrants
the choice: a newly observed condition, revised owner intent, or a dated,
explicit reassessment of product value. Keep it brief and within the existing
text caps; longer analysis belongs in an already authorized source/PR note.
A prior condition that was not observed must not be reported as fulfilled.
A later final receipt establishes what was **authored**, not when the model
internally considered alternatives or which hidden thought caused its choice.
If no contemporaneous record or host events exist, leave that chronology
`NOT_ASSESSED`. This adds no new receipt field, mandatory reasoning log or
authority to act.

## 5. Schema (all fields required unless marked nullable)

```yaml
artifact_id: sensemaking_session_receipt
schema_version: 1
session_ref: 2026-10-23-example            # YYYY-MM-DD-<slug>; must match the file name
state: in_progress | final
created_at: "2026-10-23T06:00:00Z"         # UTC, second precision
updated_at: "2026-10-23T06:40:00Z"
target_repository: owner/repo
source_identity:
  start_ref: <40-hex commit>               # HEAD when the session began
  end_ref: <40-hex commit> | null          # required (non-null) when final
  worktree_clean_at_end: true | false | null
skill_identity:
  load_mode: harness_discovered | manual_explicit_load | unknown
  sensemaking_source_ref: <sha/version> | null
goal:
  statement: <=300 chars, the owner's goal in their terms
  source: owner_message | issue | handoff | prior_receipt | campaign | other
  source_ref: <=200 chars | null           # issue URL/number, handoff path, ...
delegation:
  granted: [read, local_write, ...]        # non-empty; values from the authority list below
  withheld: [merge, release, ...]          # may be empty; must not overlap granted
continuity:
  resumes: <session_ref> | null
  campaign_ref: <repo-relative path> | null
  resolves_questions: ["<session_ref>#Q-1"]
responsibilities:                          # in the order they ran; may be empty
  - id: R-1
    responsibility: <=120 chars            # e.g. repository_sensemaking
    capability: <=120 chars | null         # Skill id or ordinary_coding
    status: in_progress | completed | partial | skipped | blocked | not_started
    reason: <=300 chars                    # why it ran, was skipped or stopped
    artifact_refs: [<repo-relative path>]
    validation:
      - command: <=200 chars
        result: PASS | FAIL | NOT_RUN
findings:                                  # consequential claims only; may be empty
  - id: F-1
    statement: <=300 chars
    epistemic_status: OBSERVED | DERIVED | INFERRED | HYPOTHESIZED | RATIFIED | CONTRADICTED | SUPERSEDED | UNRESOLVED
    evidence_refs: [<file:lines or artifact path>]   # non-empty
    disposition: open | resolved | handed_off | no_action
open_questions:                            # may be empty
  - id: Q-1
    question: <=300 chars
    source: owner_intent | repository_evidence | empirical | external_environment
    blocking: true | false
    options:                               # >=2 required when source is owner_intent
      - option: <=120 chars
        consequence: <=300 chars           # what choosing it leads to
    durable_ref: <repo-relative path> | null   # e.g. an owner_decision_capsule
stop:
  disposition: IN_PROGRESS | GOAL_SATISFIED | NO_FURTHER_WARRANT | OWNER_DECISION_REQUIRED | AUTHORITY_BOUNDARY | EXTERNAL_BLOCKER | SAFETY_STOP | SCOPE_EXHAUSTED | INTERRUPTED
  reason: <=300 chars
next:
  warranted_responsibility: <=300 chars | null
  blocked_on: ["Q-1", "authority:merge"]   # local question ids or authority:<grant>
persistence: pending | committed | working_tree_only | host_uploaded
claim_ceiling: <=300 chars                 # what this session's evidence does NOT establish
action_authorized_by_receipt: false        # must be false
immutable: false | true                    # true exactly when state is final
```

Field notes:

- `end_ref` is the last commit **before** the receipt's own commit. A file
  cannot contain the hash of the commit that adds it, so commit the work first
  and the finalized receipt last.
- `worktree_clean_at_end` ignores the receipt files themselves.
- `delegation` records what this session was actually allowed to do.
  Authority not explicitly granted belongs in `withheld` when it matters to the
  stop (for example `merge` or `knowledge_edit`).

Authority values: `read`, `local_write`, `run_local_commands`, `commit`,
`push`, `open_pr`, `merge`, `release`, `deploy`, `tracker_write`,
`knowledge_edit`, `external_publication`.

Stop dispositions map onto Section 8 of the Skill ("Continue, stop or escalate"):
`GOAL_SATISFIED`, `NO_FURTHER_WARRANT` (further work unwarranted, or the next
action is stable and remaining uncertainty cannot change it),
`AUTHORITY_BOUNDARY`, `SCOPE_EXHAUSTED`, `SAFETY_STOP`; plus
`OWNER_DECISION_REQUIRED`, `EXTERNAL_BLOCKER`, and `INTERRUPTED` (the session
knows it is being cut off, e.g. budget or time).

## 6. Rules the validator enforces

| Code | Rule |
|---|---|
| `RECEIPT_STATE_CONFLICT` | `final` needs `immutable: true`, a terminal stop, `end_ref`, persistence other than `pending`, and no `in_progress` responsibility; `in_progress` keeps `IN_PROGRESS` and `immutable: false` |
| `RECEIPT_STOP_WITHOUT_QUESTION` | `OWNER_DECISION_REQUIRED` needs at least one **blocking** `owner_intent` question |
| `RECEIPT_OWNER_QUESTION_OPTIONS` | an `owner_intent` question lists at least two options, each with its consequence (neutral clarification: the owner chooses a consequence, not a label) |
| `RECEIPT_UNKNOWN_REF` | `next.blocked_on` entries name an existing question id or `authority:<grant>` |
| `RECEIPT_AUTHORITY_OVERLAP` | nothing is both granted and withheld |
| `RECEIPT_AUTHORITY_CLAIM` | `action_authorized_by_receipt` is `false` |
| `RECEIPT_NON_DURABLE_REF` / `RECEIPT_REF_MISSING` | references are repository-relative; with `--target-repo` they must exist |
| `RECEIPT_TEXT_TOO_LONG` | text fields stay within their caps |
| `RECEIPT_FILENAME` | the file is named `<session_ref>.session.yaml` |
| warnings | `RECEIPT_NOT_FINAL`, `RECEIPT_NOT_DURABLE`, `RECEIPT_LARGE` (over 250 lines) |

Validation proves shape and pointer integrity only. It does not establish that
the recorded decisions were right.

```bash
python scripts/validate-receipt.py .sensemaking/receipts/<session_ref>.session.yaml --target-repo .
sensemaking-skills validate --artifact .sensemaking/receipts/<session_ref>.session.yaml
```

## 7. Relationship to existing durable surfaces

| Need | Surface | Receipt's role |
|---|---|---|
| state must survive many sessions/actors | Campaign | point to it with `continuity.campaign_ref`; do not duplicate it |
| owner choice with real tradeoffs | `owner_decision_capsule` | record the question compactly and set `durable_ref` to the capsule |
| next agent needs a task prompt | `handoff` / `prompt_handoff` | list it in `artifact_refs` |
| Level-3 strategy changed | `STATUS.md`, `strategic_reconciliation` | record a finding; the strategy lives there |
| durable architectural lesson | `.sensemaking/knowledge/*.json` via the Steward | record a finding with `disposition: handed_off` |

The session receipt is the smallest typed continuation record. Other specialized
artifacts remain triggered by need. Creating a receipt does not grant authority
to persist it beyond the checkout.

### Optional decision audit

A maximum-transparency decision audit is a separate human-readable narrative,
not a new receipt field or ontology record. When a report has legitimately
been saved in the target repository, reference its existing repository-relative
path from the relevant responsibility's `artifact_refs`. The pointer must obey
the same existence, confidentiality and persistence rules as other artifact
references. Do not cite a session-only output or inaccessible host log as a
repository file. If an audit or its supporting events exist only in an ephemeral
workspace or host session, state that limit in the session report. No audit
pointer changes the receipt schema or grants write, commit or publication
authority. See `decision-observability-v1.md` for the evidence distinctions.

## 8. Minimal example

Moved to [session-receipt-template-v1.md](session-receipt-template-v1.md), next to the lifecycle table. This reference keeps no second copy of the example.
