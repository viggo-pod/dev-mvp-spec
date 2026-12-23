# Dev MVP Spec CLI

## Commands

```bash
scripts/dev-mvp-spec --list-projects
scripts/dev-mvp-spec --init /absolute/path/to/project-spec [--implementation-path /absolute/path/to/project]
scripts/dev-mvp-spec --check /absolute/path/to/project-spec [--task <id>] [--implementation-path /absolute/path/to/project]
scripts/dev-mvp-spec --status /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --pause /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --resume /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --archive /absolute/path/to/project-spec --task <id> [--implementation-path /absolute/path/to/project]
scripts/dev-mvp-spec --handoff-status /absolute/path/to/project-spec
scripts/dev-mvp-spec --handoff-seal /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --handoff-check /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --handoff-export /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --doctor [/absolute/path/to/project-spec]
```

Windows PowerShell 使用 `scripts\dev-mvp-spec.cmd`。

除 `--list-projects` 和不带路径的 `--doctor` 外，CLI 必须提供已存在的规格目录路径。`--implementation-path` 仅在 `--init`、`--check` 和 `--archive` 模式下生效（`--list-projects` 会拒绝它，其余模式不读取该参数）；未指定时，规格目录名以 `-spec` 结尾则配对同级去掉该后缀的目录，否则配对同级 `<规格目录名>-implementation`。`--list-projects` 不接受 `--task` 或 `--implementation-path`。`--task` 只适用于检查、状态、暂停、恢复、归档和 handoff seal/check/export。

## Behavior

- `--init`：在已存在的空规格目录中初始化权威文档（若配对实现目录不存在则创建），或刷新当前 schema 的托管规则；检查通过后登记工作区对。
- `--list-projects`：从任意目录列出已登记规格/实现工作区对和当前 schema。
- `--check`：不带 `--task` 时执行全局检查；指定任务时诊断该任务、依赖闭包、Stage、Delivery 和 Evidence。
- `--status`：显示 Task、Finding、Review 和 Audit 的全部状态计数，包括零值。
- `--pause`、`--resume`：省略 Task ID 时列出合格任务；指定 Task ID 时执行状态转换并复验规格。
- `--archive`：要求全局检查通过及 complete Task；归档 Task、Evidence 和 Finding 行，并在归档后再次检查。
- `--handoff-status`、`--handoff-check`、`--handoff-export`：读取 handoff 状态、校验或导出，不派发 Agent。
- `--handoff-seal`：封存指定 Task 的 issued authority 或 verified receipt 摘要。
- `--doctor`：只读检查 skill 包、CLI/文档、测试、注册表、项目和框架边界，不执行修复；省略规格路径时检查全部已登记工作区。

## Exit Codes

- `0`：命令成功，或帮助/项目列表正常输出。
- `1`：项目、状态、handoff 或 doctor 检查失败。
- `2`：参数、路径、编码或数据格式错误。

项目注册表默认为 `${XDG_STATE_HOME:-~/.local/state}/codex/dev-mvp-spec/projects.json`，可用 `DEV_MVP_SPEC_STATE_DIR` 覆盖。
