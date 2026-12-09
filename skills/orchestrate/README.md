# orchestrate

在 Codex、Antigravity 或 Claude Code 中评估是否值得拆分任务。可用 Codex 原生子代理直接做，也可用 ACP 派发给指定 worker。完整流程见 [SKILL.md](SKILL.md)。

## 安装

在仓库根目录运行，按需保留对应客户端的 `--agent` 参数。 [安装目标列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)

```bash
npx skills add . --skill orchestrate --agent codex --agent antigravity-cli --agent claude-code --global --yes
```

执行机需要 `acpx`、`jq` 和 `git`。按 [适配器说明](references/routing.md) 配置 worker。可直接调用 `scripts/acpx-dispatch`，或用 `scripts/acpx-dispatch --install` 链接到 `~/.local/bin`。

## 使用

`T` 是按 [任务模板](references/task-template.md) 准备的任务单绝对路径。

```bash
acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --timeout 900
acpx-dispatch report "$TASK" --repo "$REPO"
```

等待命令退出后再验收，用 `report` 重看汇总。到期或异常时用 `progress` 排查。

脚本回归测试使用假的 `acpx`，无需模型调用。

```bash
python3 -m unittest discover -s skills/orchestrate/tests
```
