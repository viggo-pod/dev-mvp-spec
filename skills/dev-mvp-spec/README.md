# Dev MVP Spec

`dev-mvp-spec` 管理 schema 4 规格工作区及其配对实现工作区。规格仓库拥有产品、设计、计划、任务、进度和复盘权威；实现仓库只保存代码、测试、部署资产和运行证据。

## Documents

- [`usage.md`](usage.md)：Agent 会话模式与任务生命周期。
- [`cli.md`](cli.md)：CLI 参数、路径规则、行为和退出码。
- [`references/project-format.md`](references/project-format.md)：schema 4 格式与不变量。

## Agent 会话模式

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

空调用只解释使用方法。省略路径时，Skill 使用当前目录所属的已注册规格/实现工作区。`--run` 和 `--migrate` 是 session-only 会话编排模式；它们不是 CLI 参数。CLI 不直接执行实现或语义迁移。

## CLI 模式

```bash
scripts/dev-mvp-spec --list-projects
scripts/dev-mvp-spec --init /absolute/path/to/project-spec
scripts/dev-mvp-spec --check /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --status /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --pause /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --resume /absolute/path/to/project-spec [--task <id>]
scripts/dev-mvp-spec --archive /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --handoff-status /absolute/path/to/project-spec
scripts/dev-mvp-spec --handoff-seal /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --handoff-check /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --handoff-export /absolute/path/to/project-spec --task <id>
scripts/dev-mvp-spec --doctor [/absolute/path/to/project-spec]
```

除 `--list-projects` 和不带路径的 `--doctor` 外，CLI 必须显式提供规格路径。默认 `--check` 验证整个双工作区；`--task` 验证指定任务、依赖闭包、所属 Stage、Delivery 和 Evidence。`--implementation-path` 可用于 `--init`、`--check` 和 `--archive`，显式指定配对实现工作区；未指定时，目录名以 `-spec` 结尾则配对同级去掉该后缀的目录，否则配对同级 `<规格目录名>-implementation`。成功初始化或迁移后，项目登记在 `${XDG_STATE_HOME:-~/.local/state}/codex/dev-mvp-spec/projects.json`（历史默认目录名，可用 `DEV_MVP_SPEC_STATE_DIR` 覆盖），跨不同 Agent profile 且可从任意目录执行 `--list-projects`。

`--status` 固定显示 Task、Finding、Review 和 Audit 的全部状态计数，包括值为零的状态。

`--archive` 只接受通过全局完成校验的 complete Task。它将该任务的 Task、Evidence、Finding 行写入 `archive/TODOs-<task-id>.md` 并从活动 `TODOs.md` 移除；全局 checker 仍合并归档记录以校验依赖、Finding、Stage 和 Delivery 映射。归档任务的输入与实现 revision 保持历史语义：校验格式和证据字段，但不与当前 authority 或实现工作区比较；活动任务仍执行当前 revision 校验。

`handoffs/*.json` 使用 handoff schema 2。主会话在派发前及写入最终验证回执后执行 `--handoff-seal`，将 authority 摘要写入规格目录之外的全局状态。状态、检查和导出模式只读；未封存、封存内容漂移或双工作区存在 handoff 基础设施之外的未提交修改时校验失败。`--doctor` 不执行修复。

Windows PowerShell 直接调用 `scripts\dev-mvp-spec.cmd`；项目注册表与 WSL 侧相互独立。

## 状态模型

- Task、Stage、Delivery：`pending`、`active`、`paused`、`blocked`、`deferred`、`complete`。
- Finding：`pending`、`in_progress`、`blocked`、`resolved`、`ignored`。
- Finding source：`review`、`audit`、`verification`。
- Review、Audit：`pending`、`clean`。
- Priority：`none`、`P0`、`P1`、`P2`、`P3`。

`deferred` 和 `ignored` 的 disposition 使用 `source=<来源>; reason=<理由>; evidence=<证据>`。Review 或 Audit 发现问题时保持 `pending`，问题进入 Finding 表；不存在稳定的 `findings` 状态。

## 完成门禁

未归档 Task 完成要求输入 revision 当前、依赖完成、Finding 全部终态、Review/Audit clean、检查与证据可复现，并绑定仍与声明 scope 一致的 `git:<commit>` 或当前 `sha256:<scope-digest>`。归档 Task 保留归档时的输入和实现 revision；checker 校验 revision 格式及完整证据，不要求它们匹配当前工作区。Stage 完成要求其任务与 gate 全部通过；Delivery 完成要求其 Stage 和最终 acceptance 全部通过。

## 双工作区规则

规格仓库部署完整 managed `AGENTS.md`；实现仓库部署指针型 managed `AGENTS.md`。实现仓库不复制规格权威。主会话是规格状态的唯一写入者，Agent 只修改获准的 implementation scope 或返回报告。

## 文件

- [`SKILL.md`](SKILL.md)：模式与执行协议。
- [`references/project-format.md`](references/project-format.md)：schema 4 格式与不变量。
- [`references/agent-contracts.md`](references/agent-contracts.md)：Agent 报告契约。
- [`scripts/dev-mvp-spec`](scripts/dev-mvp-spec)：确定性 CLI。
- [`scripts/handoff_contract.py`](scripts/handoff_contract.py)：handoff schema 2、状态链、签发摘要与返回证据校验。
- [`docs/AGENTS-MVP-SPEC.md`](docs/AGENTS-MVP-SPEC.md)：规格工作区规则模板。
- [`docs/AGENTS-MVP-IMPLEMENTATION.md`](docs/AGENTS-MVP-IMPLEMENTATION.md)：实现工作区规则模板。

schema 3 项目需由主会话通过 `$dev-mvp-spec --migrate` 更新 managed schema 标记到 schema 4；迁移前备份 authority 文件，保留已有任务和证据事实，并按新的归档历史 revision 规则重新执行全局检查。只有主会话签发交接时才创建 `handoffs/`；没有 handoff 的项目继续按原流程运行。
