# 客户端执行

## Codex 原生子代理

用 `spawn_agent` 交给子代理直接执行，传入任务单、绝对工作区路径、允许写入的范围、验收条件和截止时间。并发写入前由主控准备独立 worktree 并记录起始 HEAD。子代理遇到需要主控决策的阻塞时主动回报，完成时提交最终报告。

主控保持当前轮次，使用运行环境允许的 `wait_agent` 时长等待终态通知。单次等待到期且任务仍在预算内时，继续等待即可。任务截止仍未结束时可用 `interrupt_agent` 中断，接手前确认写入已停止。

## Antigravity 原生子代理

用 `invoke_subagent` 后台派发，子代理完成或阻塞时由系统自动唤醒主控，无需轮询。多文件/跨模块只读调研优先派 `research` 子代理，避免污染主上下文；非跨 CLI 的独立实现或并行复核派 `self` 子代理，并发写入时设 `Workspace: "branch"` 或 `"share"` 隔离，并在验收后合入改动再清理（`manage_subagents`）。续做已有子代理任务时用 `send_message` 复用其会话。

## ACP 后台作业

主控直接启动 `acpx-dispatch`，保留作业 ID，等待退出并取实际退出码和报告。用 `--timeout <秒>` 设置单轮超时。仅在到期或出现异常时用 `progress` 或客户端作业状态排查。超时后需要接手时，先确认原会话已停止写入，必要时取消仍在运行的请求。

| 客户端 | 启动与等待 |
| --- | --- |
| Codex | 需要并行时用 `exec_command` 短暂等待后交还命令会话 ID，再用 `write_stdin` 等退出。等待调用提前返回且任务仍在预算内时，继续等待。 |
| Antigravity | 用 `run_command` 设短 `WaitMsBeforeAsync` 后台启动并配 `NotificationTimeoutSeconds`，完成时由系统自动唤醒回传结果；仅超时、异常排查或中止时用 `manage_task`。Neon 只读计划模式下改用可执行命令的会话。 |
| Claude Code | `Bash` 设置 `run_in_background: true`，从完成通知取结果。 |

Claude Code 派发 `claude` 遇到嵌套会话拒绝时，仅在该命令环境中清理触发拒绝的变量（如 `CLAUDECODE`）。缺少直接等待能力时可前台等待。若外部作业需要异步运行，且原生子代理可可靠回报终态，可让轻量代理启动一次命令、等待退出并转交退出码和报告。
