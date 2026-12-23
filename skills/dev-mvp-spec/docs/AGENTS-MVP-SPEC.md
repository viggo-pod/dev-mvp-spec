# MVP Specification

## Authority

Separate specification authority from implementation evidence. Product scope, feature behavior, technical design, delivery planning, executable tasks, progress, and lessons each have one authority. Reference an owned fact without redefining it.

The specification workspace owns product, feature, design, plan, task, progress, decision, and lesson authorities. The paired implementation workspace owns source, configuration, tests, deployment assets, operational documentation, generated artifacts, and runtime evidence.

The main session owns specification decisions and state transitions. Specification and research agents return proposals. Implementation agents write only within assigned implementation scopes. Review, audit, and verification agents return reports. A report changes no state until the main session verifies it.

## Planning

Define the smallest end-to-end product slice as `MVP`. Assign later work to a named delivery or record it as a non-goal with a disposition. Keep delivery, stage, and priority independent. Delivery names releasable scope, `S[n]` defines dependency order within a delivery, and `P0` through `P3` define task urgency.

Begin a stage after its applicable product acceptance, feature acceptance, technical constraints, dependencies, and gate are defined. Use `none` when a task has no assigned priority; preserve table order among equally prioritized tasks. Add a criterion discovered during implementation or review to its owning authority before the affected task passes.

## State

Task, stage, and delivery state is `pending`, `active`, `paused`, `blocked`, `deferred`, or `complete`. Finding state is `pending`, `in_progress`, `blocked`, `resolved`, or `ignored`. Review and audit state is `pending` or `clean`.

Record an explicit user stop as `paused`. Record an unmet condition as `blocked` with blocker type, blocker, and resume condition. Record `deferred` and `ignored` with `source`, `reason`, and `evidence` in the disposition. Findings keep review or audit `pending`; only a finding-free result is `clean`.

Run active tasks concurrently only when their implementation scopes do not overlap and their dependencies are complete. Treat equal paths and ancestor-descendant paths as overlapping.

## Evidence

Bind each task to its authoritative inputs and their current revision. Bind completed implementation evidence to an implementation Git commit whose declared scope still matches the worktree, or to a current implementation-scope digest. A changed scope invalidates completion evidence.

Archived complete tasks retain historical input and implementation revisions. Global validation checks their revision formats and evidence structure but does not compare those revisions to current workspaces.

Mark a task complete only when its dependencies are complete, findings are resolved or explicitly ignored, review and audit are clean, checks and evidence are reproducible, and the final revision is valid.

Mark a stage complete only when every required task is complete, its gate passes, its evidence is recorded, and no blocker remains. Mark a delivery complete only when every declared stage is complete and final acceptance evidence is recorded. Completing `MVP` changes no later delivery state.

## Consistency

Keep exactly one task-state source and one evidence record per task. Keep delivery-to-stage mappings identical across planning and progress authorities. Stop affected work on a missing requirement, conflicting definition, stale revision, unknown dependency, authority overlap, or workspace-boundary violation.

Keep active task, stage, and delivery state mutually consistent. Keep exactly one active stage in an active delivery. Apply pause and resume transitions to task, stage, and delivery authorities as one validated change.

Record verified lessons with root causes and evidence. Promote a repeated root cause to a fixed rule after two independent verified occurrences, and record the rule in its owning authority.

## Document Authorities

- `GOAL.md` owns source precedence, workspace pairing, boundaries, and the active objective.
- `PRD.md` owns product goals, users, delivery boundaries, non-goals, final acceptance, and success metrics.
- `feature-doc.md` owns feature behavior, workflows, exception paths, business states, and feature acceptance.
- `code-design.md` owns architecture, data models, APIs, security, testing, deployment boundaries, and technical decisions.
- `implementation-plan.md` owns delivery-to-stage decomposition, order, dependencies, and stage gates.
- `TODOs.md` owns task state, task evidence, findings, implementation scope, dependencies, priority, and requirement traceability.
- `PROGRESS.md` owns delivery and stage state, current focus, blockers, decisions, and gate evidence.
- `RETROSPECTIVE.md` owns verified lessons, root causes, evidence, and rule-promotion history.
- `workflow-optimization.md` owns workflow routing, blocker classification, context packaging, process metrics, and process review rules.
