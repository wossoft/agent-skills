---
name: orchestrate
description: >
  Make Antigravity the single user-facing orchestrator for non-trivial work:
  Antigravity scopes, decomposes, defines cross-module contracts, dispatches
  tasks in parallel to local ACP workers (codex, claude, agy) via
  acpx-dispatch, tracks asynchronous progress, verifies diffs and checks
  hands-on, integrates patches, and delivers the final report. Handle small
  clear edits (single file, roughly 20 lines or fewer) and pure Q&A directly.
---

# Orchestrate

Antigravity 是用户唯一对接的总控，负责需求范围、任务拆分、跨模块契约、本机并发派发、异步跟踪、实证验收、补丁合入与最终交付。用户在执行过程中补充的新要求，由 Antigravity 同步给受影响的 worker。

## 总控定位与“克制代写”铁律

**默认派发原则**：遇到非平凡任务时，先问“交给哪个 worker”，而不是“自己怎么写”。Antigravity 只保留以下 4 类工作：

1. **需求澄清、任务拆解、架构决策与跨模块契约定义**（整理后写入任务单）。
2. **验收审查、补丁合入、主工作区复验与最终汇报**（亲自看 diff、亲自跑检查）。
3. **改起来比写任务单更快的极小改动**：单文件、约 20 行以内、意图完全清晰。只要涉及跨文件（≥2 个文件）或超过约 20 行，即便处于连续多轮追改且主工作区已有未提交改动，也应派发（优先串行走 `claude --mode in-place`），不得借口“已有未提交改动”而滑向主控代写。
4. **必须由主控接手的收尾**：强依赖对话隐含上下文且无法落盘的任务，或同一 worker 连续两次修订仍失败后的接手修复。

动手修改任何业务代码前，必须对照上述 4 条自检；只要不符合，立即写任务单派发。若因特殊情况主控自行编写了实质性代码，最终交付汇报中必须说明未派发原因。

## Worker 能力路由与并发分工

按专长派给本机 ACP worker，适配器权限与模型档位详见 [适配器权限与模型档位](references/routing.md)：

| Worker | 定位 | 适用任务与默认档位 |
| --- | --- | --- |
| `codex` | 主力复杂后端 & 第二大脑 | 复杂后端实现（默认 `complex`/`high`：核心业务逻辑、状态机/权限/并发、数据库与迁移、服务端重构、疑难根因诊断、核心规则测试）；高风险架构审查、计划交叉复核或只读第二意见（`hard`/`xhigh` + `--mode read-only`）。 |
| `claude` | 主力工程实现（默认执行者，`cc-api`） | **默认承接所有边界清晰的工程编码任务**：常规前端工程实现（页面/组件业务逻辑、状态管理、表格/表单交互、API 契约绑定、类型修复、多文件批量改动与文案/枚举/变体联动）、中大型模块实现与重构、常规后端 CRUD、测试补齐、脚本与配置整理（默认 adapter default，复杂任务 `--effort high`）。**原地续改首选**：唯一可安全走 `--mode in-place` 的 worker，依赖主工作区未提交改动的连续追改默认派给 `claude`。 |
| `agy` | 主力视觉设计与文档 | **聚焦强审美/视觉与写作任务**：高保真新页面视觉还原、设计系统与配色方案、复杂响应式/CSS 动效与排版调优、视觉走查、文档/README/`DESIGN.md`/Skill 与提示词撰写（常规 `--effort medium`，复杂视觉 `--effort high`）。**反过载约束**：纯前端逻辑、API 绑定、常规表单表格页、跨文件批量替换**不派给 `agy`**，改派 `claude`。**硬限制**：可写任务只能走默认 `worktree`（拒绝 `in-place`），且**禁止传 `--model`**。 |

### 路由决策顺序（按任务性质优先，避免 `agy` 过载与 `claude` 空转）

派发前按以下顺序自上而下匹配，命中即定，不再只凭“前端/后端”粗粒度归类：

1. **需要基于主工作区未提交改动做增量追改（`--mode in-place`）** → 直接派给 **`claude --mode in-place`**（串行；`agy` 禁止 `in-place`，`codex` 原地写存在绕过策略风险）。
2. **强视觉/审美/复杂 CSS 响应式与动效设计、视觉走查，或文档/规范/Skill/提示词撰写**（且可走 `worktree`）→ 派给 **`agy`**。
3. **复杂后端业务、数据库迁移、疑难根因排障，或高风险只读架构审查/第二意见** → 派给 **`codex`**。
4. **其余所有边界清晰的编码实现（含绝大多数前端页面逻辑、API 绑定、跨文件批量改动、重构、常规后端、测试与脚本）** → 默认派给 **`claude`**。

### 并发与解耦规则

- **先查现场再派发**：先读仓库规则并查看 `git status`，确定依赖、已有未提交改动和项目验证要求。每份任务单写明目标、允许修改的文件范围、基线、禁令、验收标准和允许执行的验证命令。
- **跨模块契约先行**：派发接口绑定前，先核对请求/响应结构（含分页、错误码）及适用的生成客户端和类型，写入每份相关任务单。契约尚未敲定时，可先并行派发不依赖该契约的路由、布局、页面骨架或独立后端模型。
- **独立边界才并发**：只有可独立验收的任务才同一回合并发派发。同一仓库的并发写任务必须各占独立 `worktree`，并明确互不重叠的文件所有权。
- **前端大任务按视觉/工程并行拆单**：同一前端需求若同时包含视觉/样式重构与数据接入或多页适配，优先按互不重叠的文件边界拆成 `agy`（核心 UI 组件视觉与响应式样式）+ `claude`（状态逻辑、API 绑定、其余页面批量适配）双路并发，避免 `agy` 单点积压、`claude` 空转。
- **高风险任务交叉印证**：面对复杂架构拍板或疑难排障，可同一回合并行派发两个 `--mode read-only` worker（例如 `codex` `hard` + `claude` 或 `agy`）交叉对比结论。
- **故障降级**：某个 worker 不可用或失败时，保留其已有产出，按能力邻近降级切换替代 worker，最后才由 Antigravity 接手。
- **严禁递归派发**：worker 只完成自己的任务并直接向主控回报。每份任务单底部必须完整保留 [任务模板](references/task-template.md) 中的 `Worker 契约`。

## 本机派发与沙箱约定

1. **会话前置检查**：每次新会话首次编排执行一次 `command -v acpx jq git && acpx --version`，确认目标 worker 可用且 `acpx-dispatch` 可调用（优先 PATH 中的 `acpx-dispatch`，否则直接调用本 skill 下的 `scripts/acpx-dispatch`）。只有仓库或工具链位于远程机器时才阅读 [远程执行说明](references/remote-executor.md)。遇到复杂路由或易踩坑的派发前，按需查阅 [实战经验沉淀](references/lessons.md)。
2. **落盘任务单**：通过 `git -C "$REPO" rev-parse --path-format=absolute --git-path orchestrate` 获取任务单目录（主 worktree 下通常为 `$REPO/.git/orchestrate/`）。为任务取短 slug 名称 `TASK`（匹配 `^[a-z0-9][a-z0-9._-]*$`，不含 `/`），基于 [任务模板](references/task-template.md) 用 `write_file` 直接写入 `$TASK.md`（无需为此走非沙箱 shell）。
3. **按需选择执行模式**：

   ```bash
   # 1. 可写任务（默认）：基于 HEAD 创建独立 worktree 与持久会话
   acpx-dispatch run codex <task> <abs-task-file> --repo <repo>

   # 2. 原地可写（仅当任务强依赖主工作区未提交改动时；严格串行，agy 禁止）
   acpx-dispatch run claude <task> <abs-task-file> --repo <repo> --mode in-place

   # 3. 只读诊断 / 审查 / 调研：无状态 exec + 适配器自身只读模式
   acpx-dispatch run codex <task> <abs-task-file> --repo <repo> --mode read-only
   ```

   - `worktree` 只包含 `HEAD` 上的版本，不包含主工作区未提交改动。**严禁**为了凑 `worktree` 而擅自 `git commit` 或 `git stash` 用户现有改动；可将所需上下文写入任务单，或确认安全后串行使用 `--mode in-place`。
   - 原地模式下 `codex` 原生写路径可能绕过权限策略，边界敏感时一律用 `worktree`。
4. **Antigravity 沙箱与命令形态规范**：
   - `acpx-dispatch` 需要创建同级目录 worktree（`$REPO-wt/<task>`）、写入 `$TMPDIR/acpx-dispatch`、读取 `~/.acpx/config.json` 并调用本机 ACP 进程/网络，因此调用 `acpx-dispatch`、`acpx` 以及针对 `$WT` 的 `git`/验证命令时设置 `BypassSandbox: true`。
   - 保持单条非沙箱命令职责单一，使用字面参数直接调用（如 `acpx-dispatch run ...`、`acpx-dispatch progress ...`、`acpx-dispatch report ...`），避免 `$(...)`、`env` 或用 `&&` 把无关步骤拼进同一条命令，确保命令前缀稳定可自动放行。

## 异步跟踪、进度管控与 Subagent 协同

### 全局进度看板

编排启动时立即调用 `update_steps` 建立清晰阶段清单（例如：拆解与契约确认 → 并发派发 → 进度跟踪 → 逐项验收与验证 → 合入主工作区并复验 → 清理与交付），每完成一个阶段同步刷新状态并简短告知用户。

### 模式 A：原生后台事件唤醒（默认主路径）

1. 启动 `acpx-dispatch run` 或 `revise` 时，使用 `run_command` 的后台参数：`WaitMsBeforeAsync: 500`、`NotificationTimeoutSeconds: 300`（5 分钟巡检提醒）、`BypassSandbox: true`。可独立验收的多个任务在同一回合内并发调用 `run_command` 启动。
2. 并发派发完成后，若当前没有其他可并行处理的独立工作，**立即结束本回合等待系统自动唤醒**。**严禁**使用 `sleep` 或死循环轮询。
3. **唤醒处理**：
   - 任务结束时，系统自动把退出码与汇总输出推送回主会话并唤醒你。
   - 若任务运行超过 `NotificationTimeoutSeconds` 仍未完成，系统会触发超时提醒；此时对仍在运行的任务执行一次 `acpx-dispatch progress <task> --repo <repo>`，依据真实输出（轮次、已耗时、距上次活动秒数、最新计划、最近工具调用、当前改动文件）向用户汇报进展并判断健康度。
   - 若某任务超过 15 分钟无新事件活动，调用 `acpx --cwd <wt> <worker> status -s <task>` 检查会话状态；确需终止时使用 `acpx --cwd <wt> <worker> cancel -s <task>` 协作取消，等待后台任务退出后再检查已有成果。

### 模式 B：轻量 Subagent 巡检与初审（多任务 / 长链路可选）

当同时运行 ≥3 个长任务，或用户要求专人持续聚合多 worker 进度与预审材料时，可用 `invoke_subagent` 启动轻量跟踪助手：

- **调用方式**：`TypeName: "self"`、`Model: "flash_lite"`（需阅读大段 diff 摘要时用 `"flash"`），分配清晰 `Role`（如 `Dispatch Progress Tracker`）。
- **职责范围**：对指定任务列表运行 `acpx-dispatch progress` / `report`，或只读收集 `$WT` 的 `git status` / `git diff --stat` 摘要，整理成结构化简报回传主控。若需周期性巡检，必须使用 `schedule` 工具而非 shell `sleep`。注意后台 `run_command` 任务的 `manage_task` 归属主会话，subagent 通过 `acpx-dispatch progress/report` 与产物目录读取状态。
- **权限边界**：Subagent 绝不能替代主控做最终验收放行、合入补丁、取消活跃会话或修改业务代码。

### 退出码判读

- `0` 正常结束（仍需检查是否存在部分权限被拒）
- `1` 执行错误
- `2` 参数错误
- `3` 单轮超时
- `4` 无对应会话
- `5` 权限请求全部被拒
- `6` 只读任务越权修改了工作区
- `130` 中断

遇到 `3`、`5`、`6` 时**严禁盲目自动重试**，必须先读取产物日志和改动现场查明原因再决策。

## 实证验收、打回修订与合入

严格执行 [验收与合入](references/review.md) 流程。

### 反盲信铁律

**绝不只凭退出码 `0` 或 worker 的自述汇总就判定通过**。主控必须逐项核验：
1. 实际退出码、`stopReason` 与 ACP 错误/拒绝统计（可用 `acpx-dispatch report <task> --repo <repo>` 重读）。
2. `git -C <wt> status --short`、`git -C <wt> rev-parse HEAD` 是否仍等于 `BASE`，以及所有修改/新增文件的完整 diff 与内容。
3. 由 Antigravity 在 `$WT`（原地任务在 `$REPO`）内亲自运行相关构建、类型检查或测试命令。

### 决策与收尾

- **验收通过（PASS）**：
  1. 先核对主工作区 `git status --short` 与暂存/未暂存 diff，确认无冲突后再在 `$WT` 生成 `--binary --full-index` 补丁。
  2. 在主工作区执行 `git apply --check` 和 `git apply`（保留用户已有 Git index，不隐式动暂存区）。
  3. 在主工作区复验检查通过后，**先**执行 `acpx --cwd <wt> <worker> sessions close <task>` 关闭命名会话，**再**移除临时 worktree、临时分支、`orchestrate/` 任务单与临时补丁。
- **打回修订（REVISION）**：
  - 存在实质缺口、遗漏或检查失败时，写入 `$REPO/.git/orchestrate/<task>-rev-1.md`，附上失败证据、未满足的验收项，并**重申允许修改的文件范围、禁令与验收标准**，使用 `acpx-dispatch revise <task> <abs-rev-file> --repo <repo>` 在原 worktree 与原会话中后台续跑。
  - 若同一任务**连续两次修订仍失败**，必须停止继续派发，先关闭会话并诊断根因，再决定切换 worker、主控接手修复或向用户反馈阻塞。
- **交付汇报**：报告必须明确列出（1）交付结果摘要、（2）各 worker 与主控的分工（若主控写了实质性代码须说明原因）、（3）实际执行的检查命令、执行目录与结果、（4）未验证的运行时/浏览器/设备行为及残余风险。未经用户明确授权，绝不执行 `git commit`、`git push` 或发布操作。

## 复盘与受控自进化

- **触发信号**：仅当本轮编排出现以下任一情况时触发，顺利完成的常规任务不额外展开：
  1. 同一任务返工 ≥ 2 次；
  2. 路由选错 worker 或任务拆分粒度失衡，导致明显返工或阻塞；
  3. 遇到新的 `acpx`、权限模式、`worktree` 或沙箱相关问题；
  4. 用户在执行过程中明确纠正了拆解、派发或验收流程。
- **提议而非静默改写**：触发时在交付汇报末尾附 **1–3 条最小改动建议**（写清问题现象、根因与拟修改文件），等待用户确认后再执行编辑。**严禁未经用户确认自动修改 skill 文件，也严禁软化主控“默认派发 / 反盲信验收”等核心红线。**
- **分层沉淀**：可跨项目复用的路由经验、提示词避坑与环境备忘，优先精炼写入 [实战经验沉淀](references/lessons.md)（写入前合并去重、清理过时条目，不记录一次性业务项目细节）；仅当核心流程或红线规则本身需要调整时才修改本 `SKILL.md`。用户也可随时通过 `/learn` 触发经验沉淀。
