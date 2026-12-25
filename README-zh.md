<div align="center">

# 📐 dev-mvp-spec

面向 AI Coding Agent 的 Schema 4 MVP 规格工作区与配对实现工作区编排技能。

[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/cycliclab/dev-mvp-spec/actions/workflows/ci.yml/badge.svg)](https://github.com/cycliclab/dev-mvp-spec/actions/workflows/ci.yml)
[![Skills](https://skills.sh/b/cycliclab/dev-mvp-spec)](https://www.skills.sh/cycliclab/dev-mvp-spec/dev-mvp-spec)
[![Python 3](https://img.shields.io/badge/python-3.9%2B-blue.svg)](skills/dev-mvp-spec/scripts/dev-mvp-spec)

**[English](README.md) · [简体中文](README-zh.md)**

</div>

`dev-mvp-spec` 用于管理 schema 4 规格工作区及其配对实现工作区。规格仓库负责产品定义、架构设计、规划拆解、任务进度与复盘权威；实现仓库只保存代码、测试、部署资产与运行证据。

## 核心亮点

- **双工作区权威隔离**：规格事实与实现证据分别锚定在各自声明的仓库中，以 `AGENTS.md` 作为写边界。
- **主会话状态独占**：所有规格决策与状态流转均由主会话发起，子代理仅在指派的实现作用域内工作并回传提案、发现与证据。
- **确定性 CLI 生命周期**：通过 `skills/dev-mvp-spec/scripts/dev-mvp-spec` 执行初始化、注册、校验、状态查询、暂停、恢复、归档、Handoff 契约（`--handoff-status`/`--handoff-seal`/`--handoff-check`/`--handoff-export`）与诊断（`--doctor`）；`--migrate` 与 `--run` 为会话编排模式。

## 环境要求

- Python 3.9+
- 支持 `SKILL.md` 的 Agent 运行时（Antigravity CLI、Codex、Claude Code、Gemini CLI）

## 安装方式

```bash
# 通过 skills CLI 安装
npx skills add cycliclab/dev-mvp-spec

# 或手动复制
cp -r skills/dev-mvp-spec ~/.agents/skills/
```

## 使用方法

```text
$dev-mvp-spec --list-projects
$dev-mvp-spec --init /absolute/path/to/project-spec
$dev-mvp-spec --migrate /absolute/path/to/project-spec
$dev-mvp-spec --check [path] [--task <id>]
$dev-mvp-spec --status [path] [--task <id>]
$dev-mvp-spec --run [path] [--task <id>]
```

完整 CLI 参数（含 `--pause`、`--resume`、`--archive`、`--handoff-*`、`--doctor`、`--implementation-path`）、退出码与 schema 4 不变量请参阅 `skills/dev-mvp-spec/cli.md`、`skills/dev-mvp-spec/usage.md` 与 `skills/dev-mvp-spec/references/project-format.md`（`--migrate` 与 `--run` 仅用于会话模式）。

## 仓库结构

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

## 质量验证

```bash
bash evals/run_self_test.sh
```

## 开源协议

[MIT](LICENSE)
