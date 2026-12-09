# Worker 路由

优先遵循用户指定的分工、模型和档位，再按任务及适配器支持的选项选择。下表的档位用于 `--effort`，留空则沿用适配器默认值。

| Worker | 优先任务 | 常规 / 复杂 / 深度复核 |
| --- | --- | --- |
| `codex` | 复杂后端、疑难排查、高风险只读复核 | `medium` / `high` / `xhigh` |
| `claude`（cc-api） | 常规工程实现、原地串行续改 | 默认 / `high` / — |
| `agy` | 视觉与多模态、大范围调研、文档、独立 worktree 并发实现 | `medium` / `high` / `high` |

只有用户或仓库明确指定模型时才传 `--model`。`agy` 由客户端配置模型，可写任务只支持 worktree。

## 权限与排障

用 `acpx-dispatch` 设置 ACP 权限、适配器模式、JSON 输出和会话参数。仅设置 ACP 权限拦不住适配器原生工具。需要排查时，以 [脚本](../scripts/acpx-dispatch) 中的 `perm_flags`、`mode_option` 和会话调用为准，现有配方基于 `acpx 0.22.0`。

| Worker | 只读适配器模式 | 原地写入 |
| --- | --- | --- |
| `codex` | `read-only` | 原生写入可能绕过权限策略，需要隔离时用 worktree |
| `claude` | `default` | `default` 配合脚本权限策略，允许编辑并禁用 shell |
| `agy` | `plan`，可能在 `~/.gemini` 写入计划 | 脚本拒绝 |

适配器 MCP 工具的严格隔离需要 OS 沙箱。

## 适配器配置

在执行机的 `~/.acpx/config.json` 注册适配器，仓库的 `.acpxrc.json` 优先。派发使用下表中的名字。

| 名字 | `argv` |
| --- | --- |
| `codex` | `["codex-acp"]` |
| `claude` | `["claude-agent-acp"]` |
| `agy` | `["agy", "acp"]` |

`claude` 报 `Authentication required` 时，检查执行机的 API 配置和 `ACPX_CLAUDE_INCLUDE_USER_SETTINGS`。脚本默认设为 `1`，以加载 `~/.claude/settings.json` 中的 API 设置。
