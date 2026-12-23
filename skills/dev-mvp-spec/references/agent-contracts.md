# Agent Contracts

## Handoff contract

The main session writes one `handoffs/<handoff-id>.json` record before implementation and seals it into the project-external authority store before dispatch. A handoff ID contains only ASCII letters, digits, `.`, `_`, and `-`, starts with a letter or digit, does not end in `.`, is at most 128 characters, and is not a Windows reserved device name. The orchestrator excludes the global authority store from every implementation-agent filesystem capability. JSON is the canonical YAML 1.2-compatible encoding. An implementation session reads the record without changing task, stage, or delivery state and returns evidence under its `return` field.

```json
{
  "handoff_schema": 2,
  "handoff_id": "H-DEV-SKILL-20261027-01",
  "framework": "dev-mvp-spec",
  "project_path": "/absolute/path/to/spec",
  "implementation_path": "/absolute/path/to/implementation",
  "task_id": "S7-07",
  "delivery_id": "V1",
  "stage_id": "S7",
  "task_state": "active",
  "priority": "P0",
  "input_revision": {"path:PRD.md": "sha256:<digest>"},
  "implementation_scope": ["path:exact/scope"],
  "dependencies": ["S7-06"],
  "blockers": [],
  "required_checks": ["exact command"],
  "acceptance_criteria": ["exact criterion"],
  "base_commit": "0123456789abcdef0123456789abcdef01234567",
  "handoff_state": "issued",
  "issued_by": "main-session",
  "issued_at": "2026-10-28T00:00:00Z",
  "issued_digest": "sha256:<canonical-issued-envelope-digest>",
  "state_history": [{"state": "issued", "actor": "main-session", "at": "2026-10-28T00:00:00Z"}]
}
```

The implementation return contains the issued digest, implementation commit, scope digest, exact Git range file set, every required check with exit code/output digest/revision, findings (must be `[]` with zero non-terminal Findings in `TODOs.md` for return acceptance), and summary. Return acceptance requires clean specification and implementation worktrees outside the exact handoff and verification-receipt paths. The handoff file cannot attest its own verification. The main session writes `handoffs/verifications/<handoff-id>.json` outside the implementation scope with the handoff ID, issued digest, project path, task ID, `verified_by`, `verified_at`, canonical return digest, and evidence digest, then seals its digest into the project-external authority store.

Allowed transitions are `issued -> accepted -> working -> returned -> verified`, `issued -> expired`, `accepted -> conflict`, and `working -> blocked`. The main session alone creates `issued`, records `expired`, and records `verified`. Implementation sessions report `accepted`, `working`, `returned`, `conflict`, or `blocked`; those reports do not change task state. Revision, scope, dependency, or acceptance drift makes the handoff expired. A task has at most one handoff in `issued`, `accepted`, or `working`. `conflict`, `expired`, and `blocked` handoffs cannot support completion.

Load this reference before dispatching the first agent in a run.

## Shared packet

Every packet identifies:

- role, task identifier, delivery, stage, priority, and objective;
- specification and implementation roots;
- authoritative inputs and source precedence;
- applicable non-goals and boundaries;
- allowed reads, allowed writes, and forbidden writes;
- acceptance checks, evidence requirements, and stop conditions.

## Research and specification analysis

Grant read-only access to specification authorities. Permit external research only within the task's authorization.

Require:

```text
Role: research | specification-analysis
Task: <id>
Result: sufficient | gaps | conflict | decision-required
Authorities inspected: <paths>
Evidence: <sources or observations>
Proposed authority update: <owner document and exact semantic change>
Impacted tasks and gates: <ids>
Open questions: <items>
```

The main session decides and writes every authority update.

## Implementation

Grant writes only inside the assigned implementation scope.

Require:

```text
Role: implementation
Task: <id>
Delivery: <delivery>
Stage: <stage>
Priority: none | P0 | P1 | P2 | P3
Result: completed | partial | blocked | failed
Changed paths: <paths>
Requirement traceability: <authority -> change>
Checks: <command or check -> result>
Evidence: <artifacts or observations>
Deviations: <items>
Open risks and blockers: <items>
```

A discovered requirement or design change is a proposal, not implementation authority.

## Review and audit

Grant read-only access unless a separate repair task is assigned. Review actual changes against the authoritative packet, trust boundaries, regressions, and task scope.

Require one record per finding:

```text
Role: review | audit
Task: <id>
Input revision: <sha256:digest>
Implementation revision: <git:commit or sha256:scope-digest>
Result: clean | findings | blocked
Finding: <stable id>
Severity: <level>
Expected: <authority or invariant>
Actual: <observed behavior>
Evidence: <source or reproduction>
Affected scope: <paths or behavior>
Acceptance check: <binary check>
```

A clean result states inspected scope and residual gaps.

## Verification

Verify declared acceptance and stage gates against the current implementation and reproducible evidence.

Require:

```text
Role: verification
Task: <id>
Input revision: <sha256:digest>
Implementation revision: <git:commit or sha256:scope-digest>
Gate: <task or stage criterion>
Result: pass | fail | blocked
Check: <command or observation>
Evidence: <output or artifact>
Coverage: <scope proved>
Gap: <scope not proved>
```

## Main-session handling

- Match every report to its role, task, stage, and dispatched scope.
- Inspect reported changes and verify cited evidence.
- Keep unsupported claims, partial coverage, skips, and platform limits open.
- Route supported findings to repair before completion.
- Write specification and state authorities only after verification.
