# orchestrate

由 Claude 担任调度者，负责任务拆分、派发、验收与集成。执行者是另一台**执行机**上的 coding agent，分工如下：

| Worker | 优先级 | 负责 |
| --- | --- | --- |
| `codex` | 主力 | 后端：API、数据库、迁移、核心业务逻辑、诊断与业务测试；`hard` 档做只读第二意见 |
| `agy` | 主力 | 前端与文字工作：页面、组件、样式、前端接口绑定、文档、README、报告、提示词、调研、视觉审查 |
| `claude`（即 cc-api，Claude Code API 模式） | 低 | 临时杂活：批量机械修改、重命名、fixture、配置整理、小脚本、日志汇总 |
| `grok` | 低 | 临时杂活，以及需要实时网络 / X 信息的查询（包版本、API 现状） |

Claude 通过 computer MCP 的 `run_command` / `command_job` 在执行机上调用 **`acpx`（Agent Client Protocol）**，并配合 `git worktree` 按职责和难度派发任务。附带的薄封装脚本 `scripts/acpx-dispatch` 负责建 worktree 与会话、切换适配器权限模式、校验每一步，并提取 `stopReason` 与最终汇报。验收与合入由 Claude 完成（当前配方基于 `acpx 0.22.0` 验证）。

## 拓扑

| | Claude 所在主机 | 执行机 |
| --- | --- | --- |
| 项目目录 | 同一绝对路径挂载（共享） | 原始目录 |
| `acpx`、worker CLI、项目工具链 | 不需要 | 需要 |
| worktree（`$REPO-wt/<task>`）、`/tmp`、派发产物 | 看不到 | 存放在这里 |
| 任务文件 `$REPO/.git/orchestrate/<task>.md` | 用 Write 写入 | 由 `acpx-dispatch` 读取 |

`git`、`acpx`、`acpx-dispatch` 与项目检查命令一律在执行机上执行。长任务用后台 `run_command` 启动。后台任务结束时不会通知会话，所以每个派发任务都配一个 haiku 监视子代理，循环调用 `command_job`，任务结束就返回，由此唤醒 Claude 去验收；中途可以用 `acpx-dispatch progress` 查看进度。

## 安装

Claude 所在主机：

```bash
npx skills add wossoft/agent-skills --skill orchestrate --agent claude-code --global --yes
```

并确保 Claude 已接入 computer MCP，且项目目录已挂载到相同路径。

执行机：
- `git`、`jq`、Node.js >= 22.13、`acpx`（已验证 `0.22.0`）与官方 ACP 适配器：

```bash
npm install -g acpx@0.22.0 @agentclientprotocol/codex-acp@latest @agentclientprotocol/claude-agent-acp@latest
```

- 软链辅助脚本：`<本仓库>/skills/orchestrate/scripts/acpx-dispatch --install`（链接到 `~/.local/bin/acpx-dispatch`）。
- 在 `~/.acpx/config.json` 中注册 `codex-acp`、`claude-agent-acp`、`grok agent stdio`、`agy acp`，格式见 [references/routing.md](references/routing.md)。
- Claude Code 的 API 配置（`ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN` 等）写在执行机 `~/.claude/settings.json` 的 `env` 中。`acpx` 默认不加载用户级设置，`acpx-dispatch` 会为 `claude` 自动设置 `ACPX_CLAUDE_INCLUDE_USER_SETTINGS=1`。因此执行机的用户级 Claude 设置里不要放会触发再派发的 hooks、插件或全局 `CLAUDE.md`。

在 Claude 的全局规则（如 `~/.claude/CLAUDE.md`）中加一行指针，可选附上个人 tier 模型映射（格式见 [references/routing.md](references/routing.md)）：

```markdown
- 非一两行的实现、诊断、调研或批量杂活，先加载 `orchestrate` skill，按其中的分工通过执行机派发与验收。
```

## 使用示例（以下命令都在执行机上，经 `run_command` 执行）

```bash
REPO="/path/to/repo"
TASK="fix-paging"
T="$REPO/.git/orchestrate/$TASK.md"   # Claude 在本机用 Write 写入

# 1. 可写任务：worktree 隔离 + 持久 ACP 会话（run_command background: true）
acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --effort high

# 返工续聊（复用记录的 worker、目录和权限参数，不重复传 --model）
acpx-dispatch revise "$TASK" "$REPO/.git/orchestrate/$TASK-rev.md" --repo "$REPO"

# 重新查看最近一轮的 stopReason、改动与最终汇报
acpx-dispatch report "$TASK" --repo "$REPO"

# 运行中的进度：已运行时长、最近活动、worker 计划、最近工具调用、最新输出、当前改动
acpx-dispatch progress "$TASK" --repo "$REPO"

# 运行中按需查看状态或取消（WT 为脚本输出的 worktree 路径）
acpx --cwd "$WT" codex status -s "$TASK"
acpx --cwd "$WT" codex cancel -s "$TASK"

# 验收通过后生成补丁、合入主仓库并跑检查；全部成功后才关闭会话与清理 worktree
git -C "$WT" add -A &&
git -C "$WT" diff --cached --binary "$BASE" > "/tmp/$TASK.patch" &&
git -C "$REPO" apply --3way "/tmp/$TASK.patch" &&
acpx --cwd "$WT" codex sessions close "$TASK" &&
git -C "$REPO" worktree remove --force "$WT" &&
git -C "$REPO" branch -D "agent/$TASK"

# 2. 只读任务（诊断 / 审查 / 调研）：无状态 exec，并切到适配器自身的只读模式；改动工作区则退出 6
acpx-dispatch run codex review-paging "$REPO/.git/orchestrate/review-paging.md" --repo "$REPO" --mode read-only --effort xhigh
```

单测（使用假 acpx，不调用模型，在执行机上运行）：`python3 -m unittest discover -s skills/orchestrate/tests`

## 从旧版迁移

- 分工调整：后端归 `codex`，前端与文档等文字工作改归 `agy`（只能用 worktree 可写），`claude` 与 `grok` 降为低优先级的临时杂活 worker。
- `cc-api` 就是执行机上的 `claude` worker，派发时 worker 名写 `claude`（`acpx-dispatch` 不接受 `cc-api` 这个名字）。旧的 `cc-api-acp` 包装已不再需要，可删除 `~/.acpx/config.json` 中的 `cc-api` 条目和 `~/.local/bin/cc-api-acp`。
- 调度者固定为 Claude，worker 统一在执行机上运行。任务文件从 `/tmp/<task>.md` 改到 `$REPO/.git/orchestrate/<task>.md`，以便两台机器都能看到。
- 更早的 `scripts/agent-run` 已由 `scripts/acpx-dispatch` 取代，产物目录为 `${TMPDIR:-/tmp}/acpx-dispatch/`。
