# Dev MVP Spec Usage

## Agent Session

```text
$dev-mvp-spec
$dev-mvp-spec --list-projects
$dev-mvp-spec --init /absolute/path/to/project-spec
$dev-mvp-spec --migrate /absolute/path/to/project-spec
$dev-mvp-spec --check [path] [--task <id>]
$dev-mvp-spec --status [path] [--task <id>]
$dev-mvp-spec --run [path] [--task <id>]
$dev-mvp-spec --pause [path] [--task <id>]
$dev-mvp-spec --resume [path] [--task <id>]
$dev-mvp-spec --archive <path> --task <id>
$dev-mvp-spec --handoff-status [path]
$dev-mvp-spec --handoff-seal [path] --task <id>
$dev-mvp-spec --handoff-check [path] --task <id>
$dev-mvp-spec --handoff-export [path] --task <id>
$dev-mvp-spec --doctor [path]
```

空调用只显示使用说明，不解析项目。会话模式可从当前目录解析最近的已登记工作区；显式规格路径优先。`--list-projects` 从任意目录列出登记项；省略路径的 `--doctor` 检查全部已登记工作区。`--run` 和 `--migrate` 是会话专用模式，不传给 CLI。

## Task Lifecycle

1. 先运行全局结构检查，并选择 active Delivery、最早可运行 Stage、满足依赖且优先级最高的 Task。
2. 实施只修改 Task 声明的 implementation scope；主会话核验实现报告和工作树证据。
3. 对同一 revision 执行独立 review 和 audit；发现项进入 Finding，修复并复验后才记录 clean。
4. 依次验证 Task、Stage 和 Delivery 完成门禁，并重新运行全局检查。

`--run` 省略 Task ID 时列出可运行任务并等待选择。`--pause` 省略 Task ID 时列出 active 任务；`--resume` 省略 Task ID 时列出 paused 或 blocked 任务。恢复 blocked 任务前，主会话确认其恢复条件已有证据满足；状态转换由主会话确认后写入。

`--archive` 只归档全局检查通过的 complete Task。它将 Task、Evidence 和关联 Finding 行移至归档文件；活动 `TODOs.md` 删除这些行，检查器继续读取归档记录。

## Handoff

主会话在派发前封存 issued authority，在最终验证后写入独立回执并再次封存。`--handoff-status`、`--handoff-check` 和 `--handoff-export` 不派发 Agent，也不修改项目状态。
