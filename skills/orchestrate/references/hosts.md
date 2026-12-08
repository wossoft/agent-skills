# 客户端执行指南

只读当前客户端对应的一节。客户端工具负责后台执行与巡检，任务单、执行模式、`acpx-dispatch` 命令和验收标准见 [主流程](../SKILL.md)。

## Codex

- **后台派发**。用 `exec_command` 设置短 `yield_time_ms`，保留返回的命令会话 ID，通过 `write_stdin` 取输出和真实退出码。其他 Codex 客户端按当前工具接口调用对应的后台终端能力。
- **巡检**。用 `spawn_agent` 启动巡检。工具允许按次选模型时，优先用当前可用的轻量模型（如 `gpt-6-luna` 等），支持时设 `fork_turns: "none"`。CLI 如果只提供已配置的角色，选用可执行 shell 的轻量角色。已有自定义角色可通过 `model` 指定轻量模型。巡检按 30–60 秒间隔轮询 `acpx-dispatch progress`，收到停止通知后退出。 [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

## Antigravity（agy）

- **后台派发**。用 `run_command` 异步启动，支持 `WaitMsBeforeAsync` 时可设为 `500`。编排者记录任务 ID，收到完成或超时事件后按需用 `manage_task` 核对输出和退出码。按当前沙箱和权限设置执行。 [Antigravity 后台命令工具](https://antigravity.google/docs/sdk/tools/)
- **巡检**。用 `invoke_subagent` 启动具备 `run_command` 权限的轻量 subagent。支持临时指定模型时，用 `self` 类型并优先选当前工具提供的 `flash_lite`，否则选 `flash`。也可调用已配置的同档自定义 subagent。由于 `self` 继承完整工具权限，派发提示中须明确约束巡检保持只读（禁止修改文件或调用 `report`/修订/取消），并用 `schedule` 定时等待而非 shell `sleep` 轮询；后台命令的管理留给编排者。 [Antigravity subagents](https://antigravity.google/docs/subagents/?app=cli) · [模型档位](https://antigravity.google/docs/build-plugins/)
- **编排者模式**。在已知会注入只读计划协议的 Orchestrator（Neon）模式下，执行派发需要回到可调用后台工具的常规模型会话。现场特征见 [实战经验](lessons.md)。

## Claude Code

- **后台派发**。用 `Bash` 设置 `run_in_background: true`，记录返回的任务 ID，读取任务完成通知中的退出码与输出。若客户端只提供任务摘要，可让 Bash 在命令返回时额外打印实际退出码，并原样返回该退出码。Claude Code 作为编排者派发 `claude` worker 时，若适配器因嵌套会话环境变量（如 `CLAUDECODE`）拒绝启动，按需在当前命令环境清理或记录到 [实战经验](lessons.md)。 [Claude Code Bash 后台命令](https://code.claude.com/docs/en/tools-reference#background-commands)
- **巡检**。用 `Agent` 以后台方式启动有 `Bash` 权限的 subagent，按次选择 `model: "haiku"`，或复用已配置为轻量模型的巡检角色，按 30–60 秒间隔轮询 `acpx-dispatch progress`。使用 API 兼容供应商时选取已映射且可用的轻量模型。`claude` / `cc-api` 的 ACP worker 配置见 [适配器说明](routing.md)，巡检沿用当前客户端的 subagent 工具。 [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)

## 工具受限时

有后台命令和轻量 subagent 就按上述路径执行。巡检缺少读取 ACP 状态的权限，或当前会话没有可用的轻量 subagent 时，由编排者巡检并说明原因。客户端缺少异步命令时，编排者仍使用 `acpx-dispatch`，结合已授权的后台执行工具，或用前台串行派发并记录退出码。跨机器时遵循 [远程执行说明](remote-executor.md)。
