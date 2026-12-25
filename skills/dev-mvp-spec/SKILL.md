---
name: dev-mvp-spec
description: Initialize, register, migrate, check, inspect, run, pause, resume, archive, or orchestrate a schema 4 MVP specification workspace and its paired implementation workspace.
license: MIT
metadata:
  author: cycliclab
  category: workflow-orchestration
  tags: [MVP, Specification, Schema4, Orchestration]
---

# Dev MVP Spec

Apply the specification workspace's nearest `AGENTS.md` as the authority for documents, states, transitions, stage gates, and completion. Apply the implementation workspace's pointer `AGENTS.md` as its write boundary. This skill supplies the protocol and holds no project state.

## Authority

- Keep specification facts and implementation evidence in their declared workspaces.
- Keep each fact in one designated authority and reference it elsewhere.
- Let the main session originate every specification decision and state transition.
- Let agents modify only assigned implementation scopes or return proposals, findings, and evidence.
- Verify reports against authorities, revisions, worktrees, and reproducible checks before recording state.

Read [project format](references/project-format.md) before initialization, migration, or repair. Read [agent contracts](references/agent-contracts.md) before the first dispatch in a run.

## Modes

- With no mode flag, do not inspect or modify a project. Explain agent-session and CLI modes, path resolution, task selection, and schema migration.
- `--list-projects` runs the CLI without resolving the current project and reports every registered workspace pair and current schema.
- `--init <spec-path> [--implementation-path <path>]` initializes an existing empty specification directory (creating the paired implementation directory if absent) or refreshes schema 4 managed blocks. Existing older schemas or unmanaged authorities require migration.
- Session-only `--migrate <spec-path>` migrates an existing project to schema 4. For schema 3, preserve task, evidence, finding, and progress facts; back up the pre-migration authority files under `.dev-mvp-spec/migrations/schema3/`; update schema markers and managed blocks in both workspaces; run the global check; then register the pair. Archived task revisions remain unchanged and are checked as historical metadata. This is not a CLI flag. Abort on ambiguous mappings or backup conflicts.
- `--check [spec-path] [--task <id>] [--implementation-path <path>]` uses the explicit path or nearest managed specification workspace. The unfiltered check is the only structural completion gate; task filtering diagnoses the selected task, its dependency closure, owning stage and delivery, and evidence.
- `--status [spec-path] [--task <id>]` reports task metadata and every Task, Finding, Review, and Audit status count, including zero values.
- `--archive <spec-path> --task <id> [--implementation-path <path>]` archives a complete task's Task, Evidence, and Finding rows into `archive/TODOs-<id>.md`; global validation includes archived records for dependency and progress checks.
- Session-only `--run [spec-path] [--task <id>]` lists eligible active tasks when omitted, then reconciles and continues the selected task. It is not a CLI flag.
- `--pause` and `--resume` list eligible tasks when the identifier is omitted. Persist the selected Task transition and affected Stage and Delivery states as one validated change; resume reconciles revisions, dependencies, blockers, and both worktrees before execution.
- `--handoff-seal [spec-path] --task <id>` is a main-session authority operation. Require cross-platform safe handoff identifiers and clean specification and implementation Git worktrees outside handoff infrastructure. Seal `issued` before dispatch and seal `verified` after the external receipt is written. Store anchors outside both project workspaces. Dispatch implementation agents with a filesystem capability limited to their implementation scope and return file; a same-user unrestricted process is outside this authority model.
- `--handoff-status`, `--handoff-check`, and `--handoff-export` read schema 2 records from `handoffs/*.json`; they never dispatch agents or modify project state. Check or export requires `--task`. Reject records without a matching out-of-project authority anchor.
- A `verified` handoff requires a separate main-session receipt at `handoffs/verifications/<handoff-id>.json` and a sealed receipt digest; never accept verification embedded in the handoff file. Keep the receipt outside every implementation scope.
- `--doctor [spec-path]` reports package, documentation, compilation, tests, registry, framework-boundary, and handoff defects without repairing them.

Resolve the CLI from this skill's own `scripts/dev-mvp-spec` path. CLI modes require an explicit specification path except `--list-projects` and pathless `--doctor`. Agent-session modes may resolve the nearest registered pair.

## Run

1. Resolve both roots and run the global structural check.
2. Select the active delivery, earliest ready stage, then highest-priority ready task with complete dependencies; preserve Task-table order among equal priorities and tasks with priority `none`.
3. Build a minimal packet from authority inputs, current revisions, acceptance, scope, blockers, applicable findings, checks, and allowed writes.
4. Dispatch implementation only within the declared scope and verify its report against the worktree.
5. Dispatch independent review and audit against the same authority packet and implementation revision.
6. Normalize supported findings in the Finding table, keep review or audit pending, repair, and repeat verification.
7. Record clean review and audit only when no supported finding remains at the recorded revision.
8. Apply Task, Stage, and Delivery gates in order, then run the global check.

## State Discipline

The main session is the sole writer of specification authorities. A helper may persist an authorized transition but never chooses it. Agents return reports and do not edit task, evidence, finding, progress, or decision state.
