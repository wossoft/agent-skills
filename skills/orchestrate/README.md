# orchestrate

在 Codex、Antigravity 或 Claude Code 发起编排时，与你对话的会话就是编排者。它负责拆解、定义契约、通过 `acpx-dispatch` 派发给 ACP worker，并亲自验收、处理返工和交付。纯问答和写任务单反而更慢的局部小改动由编排者直接完成。 [客户端执行指南](references/hosts.md)

| Worker | 定位与适用任务 |
| --- | --- |
| `codex` | 主力复杂后端 & 第二大脑：核心业务逻辑、数据库/迁移、疑难排障与核心测试、高风险架构交叉复核与只读第二意见 |
| `claude`（cc-api） | 主力工程实现（默认执行者）：常规前端工程（页面/组件逻辑、状态、API 绑定、跨文件批量改造）、中大型模块实现与重构、常规后端、测试补齐、脚本整理，以及依赖主工作区未提交改动的 `--mode in-place` 连续追改 |
| `agy` | 主力视觉设计与文档：高视觉要求的新页面还原、配色与设计系统、复杂响应式/CSS 动效、视觉走查及文档/README/Skill 撰写（仅走 `worktree`，不传 `--model`；纯前端逻辑与批量改动不派给 `agy`） |

## 安装与前置检查

在本仓库根目录安装当前检出的版本。只用其中一个客户端时，保留对应的 `--agent` 参数。 [安装目标列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)

```bash
npx skills add . --skill orchestrate --agent codex --agent antigravity-cli --agent claude-code --global --yes
```

在本机检查 `command -v acpx jq git` 和 `acpx --version`。现有适配器配方以 `acpx 0.22.0` 为基准，注册方式和 API 模式说明见 [适配器配置](references/routing.md)。可以直接调用 `scripts/acpx-dispatch`，也可在获准后使用 `scripts/acpx-dispatch --install` 将它链接到 `~/.local/bin`。

默认在本机派发。仓库或工具链只在另一台机器上可用时，见 [远程执行说明](references/remote-executor.md)。

## 运行与跟踪机制

每批 `acpx-dispatch run` 或 `revise` 启动后，编排者按需启动低成本 subagent 通过 `progress` 巡检（并行批次或预计耗时较长的任务必启）。编排者保留后台命令会话，拿到真实退出码后用只读的 `report` 核对 ACP 产物、审查改动并亲自运行相关检查。验收有缺口时，由编排者决定用 `revise` 打回，或接手修复并复验。

## 使用示例

向当前客户端提出需要拆解与协作的任务时，明确期待的结果、范围和验证要求。编排者按 [任务模板](references/task-template.md) 准备任务文件并写入 Git 元数据目录下的 `orchestrate/`，再调用派发脚本。下例中的 `T` 为任务文件绝对路径。

```bash
acpx-dispatch run codex "$TASK" "$T" --repo "$REPO"
# 运行中随时查看进度
acpx-dispatch progress "$TASK" --repo "$REPO"
# 任务结束后重读报告
acpx-dispatch report "$TASK" --repo "$REPO"
```

可写任务使用独立 worktree 和命名会话。需要返工时，将 `T` 指向修订提示，用 `acpx-dispatch revise "$TASK" "$T" --repo "$REPO"` 续跑。只读复核可执行 `acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --mode read-only`。

编排者按 [验收与合入](references/review.md) 核验 worktree、生成补丁并在主工作区预检。补丁应用到工作区后，检查 diff、确认暂存状态并运行相关项目检查。主工作区验证成功后关闭会话并清理已确认可丢弃的临时产物。

派发脚本的回归测试使用假的 `acpx`，无需模型调用。

```bash
python3 -m unittest discover -s skills/orchestrate/tests
```
