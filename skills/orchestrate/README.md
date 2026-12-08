# orchestrate

Antigravity 直接与用户对接，担任唯一入口总控，负责需求拆解、跨模块契约、通过本机 `acpx-dispatch` 并发派发给 ACP worker、异步跟踪进度、实证验收（亲自审 diff 与跑检查）、补丁合入与最终交付。仅单文件约 20 行以内的极小改动或纯问答由 Antigravity 直接完成。

| Worker | 定位与适用任务 |
| --- | --- |
| `codex` | 主力复杂后端 & 第二大脑：核心业务逻辑、数据库/迁移、疑难排障与核心测试、高风险架构交叉复核与只读第二意见 |
| `claude`（cc-api） | 主力工程实现（默认执行者）：常规前端工程（页面/组件逻辑、状态、API 绑定、跨文件批量改造）、中大型模块实现与重构、常规后端、测试补齐、脚本整理，以及依赖主工作区未提交改动的 `--mode in-place` 连续追改 |
| `agy` | 主力视觉设计与文档：高视觉要求的新页面还原、配色与设计系统、复杂响应式/CSS 动效、视觉走查及文档/README/Skill 撰写（仅走 `worktree`，不传 `--model`；纯前端逻辑与批量改动不派给 `agy`） |

## 安装与前置检查

在本仓库根目录为 Antigravity 安装当前检出的版本（推荐用软链 `ln -s "$(pwd)/skills/orchestrate" ~/.gemini/skills/orchestrate`，便于配合受控自进化将实战经验直接沉淀到 [references/lessons.md](references/lessons.md) 并通过 Git 留痕；也可复制或使用 [`skills add`](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add)）：

```bash
ln -s "$(pwd)/skills/orchestrate" ~/.gemini/skills/orchestrate
# 或使用 CLI 安装
npx skills add ./skills/orchestrate --agent antigravity --global --yes
```

在本机检查 `command -v acpx jq git` 和 `acpx --version`。现有适配器配方以 `acpx 0.22.0` 为基准，注册方式和 API 模式说明见 [适配器配置](references/routing.md)。可以直接调用 `scripts/acpx-dispatch`，也可在获准后使用 `scripts/acpx-dispatch --install` 将它链接到 `~/.local/bin`。

本机是默认执行环境。注意在 Antigravity 沙箱模式下，调用 `acpx-dispatch`、`acpx` 及操作同级 worktree（`$REPO-wt/<task>`）时需放行非沙箱执行（授权一次命令前缀后即可流畅自动运行）。仓库或工具链只在另一台机器上可用时，使用 [远程执行说明](references/remote-executor.md)。

## 运行与跟踪机制

- **原生后台事件唤醒（主路径）**：Antigravity 通过异步 `run_command` 并发启动 `acpx-dispatch run` / `revise`，派发后结束当前回合，等待任务完成自动唤醒，或根据超时提醒调用 `acpx-dispatch progress` 汇报进展（无需 `sleep` 轮询）。
- **轻量 Subagent 巡检（多任务/长链路可选）**：同时运行 ≥3 个长任务时，主控可启动基于 `self` + `flash_lite`/`flash` 的后台巡检 subagent，汇总 `acpx-dispatch progress` / `report` 与 worktree diff 摘要；最终验收放行、合入与取消仍由主控亲自执行。

## 使用示例

向 Antigravity 提出需要拆解与多人协作的任务时，明确期待的结果、范围和验证要求即可。Antigravity 按 [任务模板](references/task-template.md) 准备任务文件并写入 `.git/orchestrate/`，再调用派发脚本（下例中的 `T` 为任务文件绝对路径）。

```bash
acpx-dispatch run codex "$TASK" "$T" --repo "$REPO"
# 运行中随时查看进度
acpx-dispatch progress "$TASK" --repo "$REPO"
# 任务结束后重读报告
acpx-dispatch report "$TASK" --repo "$REPO"
```

可写任务使用独立 worktree 和命名会话。需要返工时，将 `T` 指向修订提示，用 `acpx-dispatch revise "$TASK" "$T" --repo "$REPO"` 续跑。只读复核可执行 `acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --mode read-only`。

Antigravity 按 [验收与合入](references/review.md) 核验 worktree、生成补丁并在主工作区预检。补丁应用到工作区后，主控再检查 diff、确认暂存状态并运行相关项目检查。只有主工作区验证成功，才关闭会话并清理已确认可丢弃的临时产物。

派发脚本的回归测试使用假的 `acpx`，无需模型调用。

```bash
python3 -m unittest discover -s skills/orchestrate/tests
```
