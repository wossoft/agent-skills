# orchestrate

编排者按任务决定自行完成或拆分委派。Codex 委派时，由原生 subagent 通过 acpx-dispatch 发送任务书并回传执行报告；Antigravity 和 Claude Code 由编排者直接后台调用 acpx-dispatch。编排者负责验收。完整流程见 [SKILL.md](SKILL.md)。

## 安装

在仓库根目录运行，按需保留对应客户端的 `--agent` 参数。 [安装目标列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)

```bash
npx skills add . --skill orchestrate --agent codex --agent antigravity-cli --agent claude-code --global --yes
```

执行机需要 `acpx`、`jq` 和 `git`。按 [适配器说明](references/routing.md) 配置 worker。可直接调用 `scripts/acpx-dispatch`，或用 `scripts/acpx-dispatch --install` 链接到 `~/.local/bin`。

## 使用

下例从执行端运行 ACP 作业。在 Codex 中，这些命令由原生子代理运行；在 Antigravity 和 Claude Code 中，由编排者直接后台运行。`T` 是按 [任务模板](references/task-template.md) 准备的任务单绝对路径。

```bash
acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --timeout 900
acpx-dispatch report "$TASK" --repo "$REPO"
```

等待命令退出后再验收，用 `report` 重看汇总。到期或异常时用 `progress` 排查。

脚本回归测试使用假的 `acpx`，无需模型调用。

```bash
python3 -m unittest discover -s skills/orchestrate/tests
```
