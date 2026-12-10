# 客户端执行

## Codex

- Codex 编排者用 `spawn_agent` 启动派发用的轻量 subagent（显式指定当前环境可用的低成本轻量模型与低思考档位，如 `reasoning_effort: "low"`，避免继承高配主模型；若已配置专用轻量 agent 角色则直接选用），用完成通知或 `wait_agent` 接收终态报告。续派用 `followup_task`。
- subagent 使用下方命令运行指定任务书。记录实际退出码，读取 `acpx-dispatch report <task> --repo <仓库>`，向编排者回传任务 ID、实际工作区、产物位置、验证结果和未完成项。派发失败、作业失败或超时则回传错误和已有成果，重派前确认原作业已停止写入。

## Antigravity 与 Claude Code（直接后台运行）

编排者直接通过后台命令调用 `acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库> --timeout <秒>`，无需额外套一层派发 subagent。PATH 中找不到时用本技能的 `scripts/acpx-dispatch`。只读用 `--mode read-only`，依赖未提交改动时优先用 `claude --mode in-place` 串行执行。按需查 [路由](routing.md) 和 [远程执行](remote-executor.md)。作业退出后取实际退出码并运行 `acpx-dispatch report <task> --repo <仓库>` 验收；异常或超时用 `progress` 排查，接手或重派前确认原作业已停止写入。

| 客户端 | 启动与等待 |
| --- | --- |
| Antigravity | 用 `run_command` 设短 `WaitMsBeforeAsync` 后台启动并配 `NotificationTimeoutSeconds`，完成时由系统自动唤醒回传结果；仅超时、异常排查或中止时用 `manage_task`。Neon 只读计划模式下改用可执行命令的会话。 |
| Claude Code | `Bash` 设置 `run_in_background: true`，从完成通知取结果。 |

Claude Code 遇到嵌套会话拒绝时，仅在该命令环境中清理触发变量（如 `CLAUDECODE`）。
