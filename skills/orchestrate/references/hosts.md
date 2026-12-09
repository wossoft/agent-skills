# 客户端执行

按当前客户端启动后台命令并保留 ID，由主控读取实际退出码。需要巡检时，用可执行当前环境命令的轻量 subagent，仅运行 `acpx-dispatch progress`，回报状态变化、异常或停滞，整批完成后退出。

| 客户端 | 后台命令 | 巡检 |
| --- | --- | --- |
| Codex | `exec_command` 用短 `yield_time_ms`，再用 `write_stdin` 取结果 | `spawn_agent`，选可用的轻量模型或角色 |
| Antigravity | `run_command` 异步启动，按需用 `manage_task` 取结果。Neon 只读计划模式下改用可执行命令的会话 | `invoke_subagent` 选 `flash_lite`，用 `schedule` 等待 |
| Claude Code | `Bash` 设置 `run_in_background: true`，从完成通知取结果 | 后台 `Agent`，选 `haiku` 或已配置的轻量模型 |

Claude Code 派发 `claude` 遇到嵌套会话拒绝时，仅在该命令环境中清理触发拒绝的变量（如 `CLAUDECODE`）。缺少异步工具时可前台串行派发。巡检缺少权限时由主控跟进。
