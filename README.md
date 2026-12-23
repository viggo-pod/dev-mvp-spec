<div align="center">

# 📐 dev-mvp-spec

Schema 4 MVP specification workspace & paired implementation orchestrator for AI coding agents.

[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/viggo-pod/dev-mvp-spec/actions/workflows/ci.yml/badge.svg)](https://github.com/viggo-pod/dev-mvp-spec/actions/workflows/ci.yml)
[![Skills](https://skills.sh/b/viggo-pod/dev-mvp-spec)](https://www.skills.sh/viggo-pod/dev-mvp-spec/dev-mvp-spec)
[![Python 3](https://img.shields.io/badge/python-3.9%2B-blue.svg)](skills/dev-mvp-spec/scripts/dev-mvp-spec)

**[English](README.md) · [简体中文](README-zh.md)**

</div>

`dev-mvp-spec` manages a schema 4 specification workspace alongside its paired implementation workspace. The specification repository owns product specs, architecture design, task breakdowns, progress, and retrospectives; the implementation repository stores code, tests, deployment assets, and runtime evidence.

## Highlights

- **Dual-workspace authority separation**: Specification facts and implementation evidence live in clearly bounded repositories governed by `AGENTS.md`.
- **Main-session state ownership**: Only the main session originates specification decisions and state transitions; subagents operate on assigned implementation scopes and return proposals, findings, and evidence.
- **Deterministic CLI lifecycle**: Initialize, register, check, inspect, pause, resume, archive, manage handoffs (`--handoff-status`/`--handoff-seal`/`--handoff-check`/`--handoff-export`), and diagnose (`--doctor`) schema 4 projects via `skills/dev-mvp-spec/scripts/dev-mvp-spec` (`--migrate` and `--run` are session-only modes).

## Requirements

- Python 3.9+
- An agent runtime supporting `SKILL.md` directories (Antigravity CLI, Codex, Claude Code, Gemini CLI)

## Installation

```bash
# Via skills CLI
npx skills add viggo-pod/dev-mvp-spec

# Or copy manually
cp -r skills/dev-mvp-spec ~/.agents/skills/
```

## Usage

```text
$dev-mvp-spec --list-projects
$dev-mvp-spec --init /absolute/path/to/project-spec
$dev-mvp-spec --migrate /absolute/path/to/project-spec
$dev-mvp-spec --check [path] [--task <id>]
$dev-mvp-spec --status [path] [--task <id>]
$dev-mvp-spec --run [path] [--task <id>]
```

For full CLI options (including `--pause`, `--resume`, `--archive`, `--handoff-*`, `--doctor`, `--implementation-path`), exit codes, and schema 4 invariants, see `skills/dev-mvp-spec/cli.md`, `skills/dev-mvp-spec/usage.md`, and `skills/dev-mvp-spec/references/project-format.md` (`--migrate` and `--run` are session-only).

## Repository Structure

```text
dev-mvp-spec/
├── README.md
├── README-zh.md
├── LICENSE
├── .gitignore
├── skills/
│   └── dev-mvp-spec/
│       ├── SKILL.md
│       ├── README.md
│       ├── usage.md
│       ├── cli.md
│       ├── agents/
│       ├── docs/
│       ├── references/
│       └── scripts/
│           ├── dev-mvp-spec
│           ├── dev-mvp-spec.cmd
│           ├── handoff_contract.py
│           └── tests/
└── evals/
    ├── trigger-eval-set.json
    └── run_self_test.sh
```

## Quality Evidence

```bash
bash evals/run_self_test.sh
```

## License

[MIT](LICENSE)
