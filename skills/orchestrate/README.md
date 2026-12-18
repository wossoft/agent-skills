# orchestrate

主控根据每项任务的复杂度、风险和所需能力自主[选择 worker](references/routing.md)，并独立验收。Codex、Antigravity 和 Claude Code 优先直接后台派发。Codex 缺少完成通知通道时用原生 subagent 中转。完整流程见 [SKILL.md](SKILL.md)。

## 安装

在仓库根目录运行，按需保留对应客户端的 `--agent` 参数。 [安装目标列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)

```bash
npx skills add . --skill orchestrate --agent codex --agent antigravity-cli --agent claude-code --global --yes
```

执行机需要 `acpx`、`jq` 和 `git`。按 [适配器说明](references/routing.md) 配置 worker。可直接调用 `scripts/acpx-dispatch`，或用 `scripts/acpx-dispatch --install` 链接到 `~/.local/bin`。

## 使用

下例从执行端运行 ACP 作业。`T` 是按 [任务模板](references/task-template.md) 准备的任务单绝对路径。

```bash
acpx-dispatch run claude "$TASK" "$T" --repo "$REPO" --timeout 900
acpx-dispatch report "$TASK" --repo "$REPO"
```

常规任务默认在独立的可写 worktree 中执行。等待命令退出后，用 `report` 查看退出码、耗时和报告。到期或异常时用 `progress` 排查。

编排者独立核对产物和验证结果，通过后运行 `acpx-dispatch accept "$TASK" --repo "$REPO"`（需要 Python 3）。该命令只记录最近一轮的验收结果，不会合入改动。续派后需重新验收。

脚本回归测试使用假的 `acpx`，无需模型调用。

```bash
python3 -m unittest discover -s skills/orchestrate/tests
```

## 常驻查看 ACP 进度

在派发仓库另开终端分屏，运行 `acpx-dispatch watch`。默认每 3 秒自动发现新任务，只读刷新当前仓库的运行中任务和最近 5 分钟结束或失去进程的任务。Ctrl+C 只退出监控。Codex 可用它补充后台任务展示，Claude Code 和 AGY 仍可使用原生列表。

```bash
acpx-dispatch list
acpx-dispatch watch --interval 5
acpx-dispatch list --all --repo /path/to/repo
acpx-dispatch watch --all
```

- 两个命令需要 Python 3 标准库。使用与派发端相同的执行机和记录目录（`ACPX_DISPATCH_HOME` 或相同的 `TMPDIR`）。仅显示经此脚本派发的 ACP 作业，每个任务显示最新一轮。历史范围限于仍保留的记录。
- `run` 可加 `--title "套餐管理页面"`，列表同时显示任务说明和最近计划或工具调用。尚未发出提示词的任务不会显示。长时间无输出仍会检查派发进程；进程消失且没有结束记录时标为待核实。
- 成功结束的任务显示「待验收」，确认后显示「已验收」。旧记录没有退出码，模型不支持等已知错误可从报告识别。用 `progress` 查详情、`report` 看报告，最终以实际产物与验证为准。
