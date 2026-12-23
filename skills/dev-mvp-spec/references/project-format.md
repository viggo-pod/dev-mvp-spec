# Dev MVP Spec Project Format

Read this reference before initialization, migration, or schema repair.

## Schema

Schema 4 uses managed `AGENTS.md` blocks in both workspaces and machine-readable markers in `GOAL.md`, `implementation-plan.md`, `TODOs.md`, and `PROGRESS.md`. Project-specific prose remains outside managed blocks and canonical tables.

The workspace record in `GOAL.md` declares `Specification root: .` and one relative sibling `Implementation root`. Both paths resolve reciprocally through the implementation workspace pointer block.

## Task Authority

The marked Task table uses these exact columns:

```text
ID | Task | Delivery | Stage | Priority | State | Dependencies | Authority inputs | Implementation scope | Acceptance | Blocker type | Blockers | Resume condition | Disposition
```

`Dependencies`, `Authority inputs`, and `Implementation scope` are JSON string arrays. Authority paths resolve from the specification root. Implementation paths resolve from the implementation root. `external:<identifier>` records an external boundary.

Task state is `pending`, `active`, `paused`, `blocked`, `deferred`, or `complete`. Priority is `none`, `P0`, `P1`, `P2`, or `P3`; `none` preserves source order without inventing urgency. Blocker type is `none`, `task`, `shared`, `external`, or `decision`.

The marked Evidence table has one row per task:

```text
Task ID | Input revision | Review | Audit | Final revision | Checks | Evidence
```

Input revisions use `sha256:<digest>`. Final revisions use `git:<commit>` or `sha256:<scope-digest>`. A Git revision is valid only while every declared scope path matches that commit and contains no untracked artifact. Review and Audit use `pending` or `clean`.

The marked Finding table uses:

```text
ID | Task ID | Source | Status | Expected | Actual | Scope | Evidence | Resolution | Disposition
```

Finding status is `pending`, `in_progress`, `blocked`, `resolved`, or `ignored`. `resolved` requires resolution evidence. `ignored` uses `source=<source>; reason=<reason>; evidence=<evidence>`.

Finding source is `review`, `audit`, or `verification`. Review and audit reports identify both the authoritative-input revision and implementation revision they inspected.

The marked Task table is the sole task-state source. Additional canonical Task tables and Markdown task checkboxes are invalid.

## Planning and Progress

The stage plan table uses `Delivery | Stage | Order | Dependencies | Gate`. The progress authority contains one Delivery table and one Stage table. Every planned delivery-stage pair has exactly one progress row and every task references a planned pair.

Unarchived complete tasks require current input revisions, complete dependencies, terminal findings, clean review and audit, checks, evidence, and a final revision matching the declared implementation scope. Archived complete tasks retain historical input and final revisions; validate their revision syntax and all task/evidence/dependency invariants without comparing those revisions to current workspaces. Complete stages require all stage tasks and gate evidence. Complete deliveries require all declared stages and final acceptance evidence.

An active task belongs to an active stage. An active stage belongs to an active delivery, and an active delivery has exactly one active stage. Pause and resume update the selected task and any affected stage and delivery together.
