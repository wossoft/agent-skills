---
name: orchestrate
description: >
  Coordinate delegated work when the user asks Codex to split work, dispatch
  it, and verify the results. Use for independent implementation tasks, delegated
  diagnosis, or a requested second opinion. Handle small edits and direct
  questions yourself.
---

# Orchestrate

Codex 直接与用户对接，负责范围、任务拆分、跨模块契约、派发、验收、合入和交付。用户在执行中补充的要求由 Codex 同步给受影响的 worker。小而明确的改动由 Codex 直接完成。被派发的 worker 只完成自己的任务并回报主 agent。

## 拆分与分工

- 先读仓库规则并查看 `git status`，确定依赖、已存在的改动和项目验证要求。每个任务写明范围、允许修改的文件、验收标准和验证命令。可独立验收的任务才并行。同一仓库的并行写任务使用独立 worktree，并明确各自拥有的文件。
- 跨模块契约和高风险业务决策由 Codex 确认。派发接口绑定前核对请求、响应（含分页）及适用的生成客户端和类型。契约待定时，可以先派发独立的路由、布局等工作。
- 有边界清楚的实现或批量工作时派给 `cc-api`（ACP 名称为 `claude`）。前端界面和文档可派给 `agy`。可独立验收的复杂后端工作可派给 `codex`，必要时也可用它取得只读第二意见。`grok` 按需处理实时网络、X 信息或补充第二意见。见 [适配器权限与模型档位](references/routing.md)。

## 本机派发与跟进

1. 通过当前 shell 检查 `command -v acpx jq git` 和 `acpx --version`，并确认目标 worker 可用。优先调用 `acpx-dispatch`，也可从此 skill 的 `scripts/` 目录直接调用。某个 worker 失败时，保留其已产出的工作，评估合适的替代 worker 或由 Codex 完成。只有执行确实依赖远程机器时才读 [远程执行说明](references/remote-executor.md)。
2. 按 [任务模板](references/task-template.md) 准备交接内容。对已授权的 ACP 派发，将提示写入 `git -C "$REPO" rev-parse --path-format=absolute --git-path orchestrate` 指定的目录（主 worktree 通常为 `$REPO/.git/orchestrate/`）。用唯一任务名 `TASK`，将任务文件的绝对路径传为 `T`。

   ```bash
   # 可写任务，基于 HEAD 创建独立 worktree 和命名会话
   acpx-dispatch run claude "$TASK" "$T" --repo "$REPO"
   # 只读诊断或验收辅助，使用适配器支持的只读模式
   acpx-dispatch run codex "$TASK" "$T" --repo "$REPO" --mode read-only
   ```

   worktree 仅包含选定基线上的版本。任务依赖未提交改动时，先判断能否传递所需上下文或在隔离 worktree 补齐。只有确需操作原工作区、能保住已存在的改动且权限适合时才考虑 `--mode in-place`，并串行执行。`agy` 的可写任务使用 worktree。Worktree 隔离 Git 工作区，适配器权限和文件系统权限仍需单独核对。
3. 长任务用 shell 工具启动，保留执行会话和任务名。Codex 可用 `exec_command` 启动，用返回的 `session_id` 调用 `write_stdin` 轮询并读取退出码。用 `acpx-dispatch progress "$TASK" --repo "$REPO"` 查看轮次、最近活动和改动，继续处理独立工作并向用户报告有意义的进展。Codex 持续跟进到验收完成或出现需要用户处理的具体阻塞。
4. 如果需要取消持久会话，用 `acpx --cwd "$CWD" "$WORKER" cancel -s "$TASK"`，其中 `CWD` 和 `WORKER` 来自该次派发记录。等任务结束再查看改动。超时或权限拒绝时先读退出码、`stopReason` 和已有结果，再判断能否修复原因。`acpx-dispatch report` 可重读结果，实际退出码以启动任务的 shell 返回值为准。

## 验收与合入

- Codex 亲自审查实际 diff、核对任务范围和验收标准，并在授权范围内运行相关检查。结合实际退出码和 ACP 报告判断是否遗漏工作。严重缺口交回 worker，附失败证据和明确的修订目标。持久会话可用 `acpx-dispatch revise "$TASK" "$T" --repo "$REPO"` 续跑，修订提示重申关键限制。两次修订仍失败时，先诊断原因再决定由 Codex 接手或交回用户。
- 按 [验收与合入](references/review.md) 在主工作区预检补丁，通过后将其应用到工作区，保留用户的暂存状态。涉及用户现有改动或有冲突时在隔离 worktree 核对和处理，再验证能否安全合入。主工作区复验通过后，才清理本任务已确认可以丢弃的临时产物。
- 报告交付结果、各方分工、实际验证和未验证项。提交、推送和发布须有用户授权。
