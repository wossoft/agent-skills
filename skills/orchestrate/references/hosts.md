# 客户端执行

## 派发准备

- 将[任务书](task-template.md)放在 `git rev-parse --path-format=absolute --git-path orchestrate` 返回的目录中，注明工作区绝对路径。远程派发见[远程执行](remote-executor.md)。
- 默认从 HEAD 创建独立可写 worktree。只读任务加 `--mode read-only`。依赖未提交改动时，选择[权限合适](routing.md#权限与排障)的 worker，用 `--mode in-place` 串行执行。原地和只读任务先按[验收要求](review.md#验收)记录基线。
- 后台运行 `acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库> --timeout <秒>`，按需追加模式和 `--title "<简短职责>"`。PATH 中找不到时用技能内的 `scripts/acpx-dispatch`。

## 分工与进度

每批派发或续派后立即按下表报告分工，包含创建失败的任务，另列主控自留工作。只读任务可能直到结束才有输出，未确认启动时标「待确认」，继续等待通知。

| 通道 / 任务 ID | 目标 worker → 实际执行者 | 职责 | 状态与最近动作 |
| --- | --- | --- | --- |
| 后台 / bill-ui | claude → 待确认 | 套餐与订单页面 | 等待 worker 启动 |
| 后台 / bill-orders | claude → claude | 订单查询 API | 正在跑订单筛选测试 |

仅在用户询问、出现明确异常或任务到期时按需查询。只查进度时不新建或唤醒任务。

- 从本轮派发记录列出直派任务，结合客户端原生任务列表按任务 ID 去重。无活动任务就直说。无法核实时标「未知」并附最后证据，中转代理存活不能证明 worker 正在执行。
- 对未结束的 ACP 作业在执行机运行 `acpx-dispatch progress <task> --repo <仓库>`，按最近工具调用、计划或输出更新状态和阻塞。已结束的对照报告区分「待验收」和「已验收」。

## 等待与异常处理

- 主控完成独立工作后等待通知。等待工具提前返回且任务未到期时直接续等，不提前结束会话。主控和中转都不得主动轮询或查看中间产物。用户发来消息时优先处理，某单完成时只验收该单。
- 作业结束后记录实际退出码，用 `acpx-dispatch report <task> --repo <仓库>` 取报告。回报任务 ID、实际执行者、工作区、产物、验证结果和未完成项，按[验收与合入](review.md)核对。
- 即使退出码为 0 且 `stopReason=end_turn`，报告显示模型不支持、鉴权失败等错误时也要报失败。证据不足时标「待核实」。立即说明影响，本会话暂停复用已知失败的配置。
- 确认原作业停止写入后，遵守用户指定的执行者和权限，按[路由](routing.md)选择可用 worker 或改派可用的原生代理。先告知原因和新分工，再重派或接手，表中保留原 worker 和实际接手人。

## Codex

**按当前工具能力选通道。** 支持后台执行并向当前主会话回传事件时，主控直接派发，不创建跟进用的 subagent。仅有后台终端、桌面提醒或进程 ID 时，不能假定退出会唤醒主控。

- 有 `functions.exec` 和 `notify` 时，每单独立启动一个 cell，首行用 `// @exec: {"yield_time_ms": 1}`。在 cell 内 await `tools.exec_command` 执行派发命令。若返回 session_id，循环 await `tools.write_stdin`（空输入，长等待，如 30000 ms）直到退出。累积必要输出，退出或异常时用 `notify` 回传任务 ID、worker、实际退出码或异常，随后返回摘要。不要让未 await 的任务随 cell 销毁。
- 记录任务 ID、cell ID 和任务截止时间。收到完成通知时用 `functions.wait` 收取对应 cell 的结果。异常时先核查原进程，不能凭 cell 结束判定 worker 已停。
- 缺少上述通知通道时，每单用 `spawn_agent` 启动一个轻量 subagent，传入任务 ID、任务书和仓库绝对路径、worker、模式及时限。用完成通知或 `wait_agent` 收结果，续派用 `followup_task`。
  用有业务含义的 `task_name`。派发消息写明「只派发、等待和回报。派发输出确认 worker 启动或遇到阻塞时用 `send_message` 通知主控。禁止主动查进度、查看中间产物或自行实现」。
- 查询进度时用 `list_agents` 补齐原生代理。并行派发后提示用户可在仓库分屏运行 `acpx-dispatch watch`，不自动开窗口。
- 主控完成独立工作后，直派用 `functions.wait`，中转用 `wait_agent`。按最近到期任务的剩余毫秒数显式设置 `yield_time_ms` 或 `timeout_ms`，受工具上下限约束。不要为定时汇报设置短等待。

## Antigravity 与 Claude Code（直接后台运行）

主控直接后台派发，使用客户端原生进度展示。

| 客户端 | 启动与等待 |
| --- | --- |
| Antigravity | 用 `run_command` 设短 `WaitMsBeforeAsync` 后台启动并配 `NotificationTimeoutSeconds`，完成时由系统自动唤醒回传结果；仅超时、异常排查或中止时用 `manage_task`。Neon 只读计划模式下改用可执行命令的会话。 |
| Claude Code | `Bash` 设置 `run_in_background: true`，从完成通知取结果。 |

Claude Code 遇到嵌套会话拒绝时，仅在该命令环境中清理触发变量（如 `CLAUDECODE`）。
