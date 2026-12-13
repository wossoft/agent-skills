# 客户端执行

## Codex

**按当前工具能力选通道。** 支持后台执行并向当前主会话回传事件时，主控直接派发，不创建跟进用的 subagent。仅有后台终端、桌面提醒或进程 ID 时，不能假定退出会唤醒主控。

- 有 `functions.exec` 和 `notify` 时，每单独立启动一个 cell，首行用 `// @exec: {"yield_time_ms": 1}`。在 cell 内 await `tools.exec_command` 执行派发命令。若返回 session_id，循环 await `tools.write_stdin`（空输入，长等待，如 30000 ms）直到退出。累积必要输出，退出或异常时用 `notify` 回传任务 ID、worker、实际退出码或异常，随后返回摘要。不要让未 await 的任务随 cell 销毁。
- 记录任务 ID 与 cell ID 的对应关系。主控继续独立工作，收到通知或无其他工作时用 `functions.wait` 收齐各 cell 的结果。仍在运行就继续等，不提前结束主会话。异常时先核查原进程，不能凭 cell 结束判定 worker 已停。
- 缺少上述通知通道时，每单用 `spawn_agent` 启动一个轻量 subagent，传入任务 ID、任务书和仓库绝对路径、worker、模式及时限。用完成通知或 `wait_agent` 收结果，续派用 `followup_task`。
  用有业务含义的 `task_name`。派发消息写明「只派发、跟踪和回报。确认 worker 开始工作或遇到阻塞时用 `send_message` 通知主控，未经主控重新分工不得自行实现」。

每批调用返回后，主控立即用下表告知用户，包括创建失败的任务。另写一行主控自留范围。

| 通道 / 任务 ID | 目标 worker → 实际执行者 | 职责 | 状态与最近动作 |
| --- | --- | --- | --- |
| 后台 / bill-ui | claude → 待确认 | 套餐与订单页面 | 等待 worker 启动 |
| 后台 / bill-orders | claude → claude | 订单查询 API | 正在跑订单筛选测试 |

### 跟踪与验收

1. 主控或中转 subagent 运行 `acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库> --timeout <秒>`，带上任务指定的模式。PATH 中找不到时用技能内的 `scripts/acpx-dispatch`。记录实际退出码，读取 `acpx-dispatch report <task> --repo <仓库>`，回传任务 ID、实际执行者、工作区、产物、验证结果和未完成项。
2. 查询时从本轮派发记录列出所有直派任务，另用 `list_agents` 补齐原生代理，按任务 ID 去重。对未结束的 ACP 作业在执行机查 `acpx-dispatch progress <task> --repo <仓库>`，按最近工具调用、计划或输出更新上表。已结束的对照本轮报告和验收结果，区分「待验收」和「已验收」。无活动任务就直说。查不到时标注「未知」和最后证据，不能把 subagent 存活当成 worker 正在执行。平时等通知，不循环调用 progress。
3. 即使退出码为 0 且 `stopReason=end_turn`，报告显示模型不支持、鉴权失败等错误时也要报失败。缺少交付证据时标为待核实。主控立即说明影响，同一会话内暂停复用已知失败的配置。确认原作业停止写入后按[路由](routing.md)选择可用 worker，或明确改派原生 subagent 实现。遵守用户指定的执行者和权限。接手后在表中保留原 worker 和实际接手人，按[验收与合入](review.md)核对产物。

## Antigravity 与 Claude Code（直接后台运行）

编排者直接通过后台命令调用 `acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库> --timeout <秒>`，无需额外套一层派发 subagent。PATH 中找不到时用本技能的 `scripts/acpx-dispatch`。只读用 `--mode read-only`，依赖未提交改动时优先用 `claude --mode in-place` 串行执行。按需查 [路由](routing.md) 和 [远程执行](remote-executor.md)。作业退出后取实际退出码并运行 `acpx-dispatch report <task> --repo <仓库>` 验收；异常或超时用 `progress` 排查，接手或重派前确认原作业已停止写入。

| 客户端 | 启动与等待 |
| --- | --- |
| Antigravity | 用 `run_command` 设短 `WaitMsBeforeAsync` 后台启动并配 `NotificationTimeoutSeconds`，完成时由系统自动唤醒回传结果；仅超时、异常排查或中止时用 `manage_task`。Neon 只读计划模式下改用可执行命令的会话。 |
| Claude Code | `Bash` 设置 `run_in_background: true`，从完成通知取结果。 |

Claude Code 遇到嵌套会话拒绝时，仅在该命令环境中清理触发变量（如 `CLAUDECODE`）。
