# orchestrate

Codex 直接与用户对接，负责拆分、派发、验收、合入和交付。小而明确的任务由 Codex 直接完成。可独立验收的子任务通过本机 `acpx-dispatch` 交给 ACP worker，实质性改动由 Codex 亲自审 diff、跑检查。

| Worker | 适用任务 |
| --- | --- |
| `claude`（cc-api） | 边界清楚的普通实现和批量工作 |
| `agy` | 前端界面、文档和内容 |
| `codex` | 可独立验收的复杂后端实现、只读复核 |
| `grok` | 按需查询实时网络和 X 信息，补充第二意见 |

## 安装与前置检查

在本仓库根目录为 Codex 安装当前检出的版本。[`skills add` 参数说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add)

```bash
npx skills add ./skills/orchestrate --agent codex --global --yes
```

在运行工作树和 Git 命令的机器上检查 `command -v acpx jq git` 和 `acpx --version`。现有适配器配方以 `acpx 0.22.0` 为基准，注册方式和 API 模式说明见 [适配器配置](references/routing.md)。可以直接调用 `scripts/acpx-dispatch`，也可在获准后使用 `scripts/acpx-dispatch --install` 将它链接到 `~/.local/bin`。

本机是默认执行环境。仓库或工具链只在另一台机器上可用时，使用 [远程执行说明](references/remote-executor.md)。

## 使用示例

请 Codex 负责一项可拆分工作时，明确期待的结果、范围和验证要求。Codex 按 [任务模板](references/task-template.md) 准备任务文件，再调用派发脚本。下例中的 `T` 是准备好的任务文件绝对路径。

```bash
acpx-dispatch run claude "$TASK" "$T" --repo "$REPO"
# 运行中从另一个 shell 查看进展
acpx-dispatch progress "$TASK" --repo "$REPO"
# 任务结束后重读报告
acpx-dispatch report "$TASK" --repo "$REPO"
```

可写任务使用独立 worktree 和命名会话。需要返工时，将 `T` 指向修订提示，用 `acpx-dispatch revise "$TASK" "$T" --repo "$REPO"` 续跑。只读复核可执行 `acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --mode read-only`。

Codex 按 [验收与合入](references/review.md) 核验 worktree、生成补丁并在主工作区预检。补丁应用到工作区后，Codex 再检查 diff、确认暂存状态并运行相关项目检查。只有主工作区验证成功，才关闭会话并清理已确认可丢弃的临时产物。

派发脚本的回归测试使用假的 `acpx`，无需模型调用。

```bash
python3 -m unittest discover -s skills/orchestrate/tests
```
