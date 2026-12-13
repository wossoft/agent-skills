# 验收与合入

## 验收

- 原生子代理以终态通知和最终报告为交付信号。ACP 作业读取实际退出码、`stopReason`、ACP 错误和报告。退出 `0` 时仍可能有部分权限请求被拒绝。超时或失败时先查原因和部分成果。
- 在任务所在机器检查实际改动，包括未跟踪文件。可写 worktree 确认 HEAD 等于创建时的 `BASE`（见派发输出或运行记录）。原地和只读任务对照派发前的 HEAD、暂存及未暂存 diff、未跟踪文件哈希。只读任务须单独核对暂存区。
- 编排者逐项对照任务书检查实际产物，独立检查 diff、接口契约、权限和边界条件，运行能覆盖关键行为的构建或测试。无法运行时说明缺口，不能只凭 worker 自报判定通过。证据不足时补验，结果不符时将失败证据和修订目标写入任务书，按客户端派发方式续派（直派由主控后台执行修订命令，中转由原 subagent 续派），再次验收。需要调整交付范围时先取得用户确认。

ACP 任务通过独立验收后，在执行机运行 `acpx-dispatch accept "$TASK" --repo "$REPO"`。该命令仅标记最新一轮，续派后重新验收。旧记录缺少退出码时保留未知状态，单独说明验证证据。

## 合入

仅从已验收的 worktree 导出补丁。`WT` 为 worker worktree，`REPO` 为交付工作区。`ACCEPTED_PATHS` 是非空 Bash 数组，列出确认接受的仓库相对路径，重命名时包含新旧路径。

```bash
(( ${#ACCEPTED_PATHS[@]} > 0 )) &&
PATCH=$(mktemp "${TMPDIR:-/tmp}/orchestrate-${TASK}.XXXXXX") &&
git --literal-pathspecs -C "$WT" add -A -- "${ACCEPTED_PATHS[@]}" &&
git --literal-pathspecs -C "$WT" diff --cached --binary --full-index "$BASE" -- "${ACCEPTED_PATHS[@]}" > "$PATCH"
```

应用前审阅补丁，并检查交付工作区的状态、暂存及未暂存 diff。触及用户已有改动时，先在隔离环境处理重叠并保全用户内容。

```bash
git -C "$REPO" apply --check "$PATCH" &&
git -C "$REPO" apply "$PATCH"
```

普通 `git apply` 保留用户暂存区。`--3way` 隐式使用 `--index`，仅在隔离环境用。应用失败时保留补丁和 worktree，定位冲突。合入后核对工作区 diff 和暂存状态，按当前客户端的验收规则重跑相关检查。

## 修订与收尾

按客户端派发规则续做。ACP 可写任务用 `acpx-dispatch revise "$TASK" "$T" --repo "$REPO" --timeout "$TIMEOUT"` 复用会话、工作区和权限。换 worker、重派 ACP 只读任务或原会话已关闭时用新任务名。

验收后对 ACP 可写任务运行 `acpx --cwd "$WT" "$WORKER" sessions close "$TASK"`，原地任务的 `WT` 为原工作区。仅清理本任务创建且已确认可丢弃的 worktree、分支和临时文件。先确认有价值的改动已合入，再移除 worktree。删除分支用 `git branch -d`，Git 拒绝时保留。全局 `sessions prune` 跨仓库操作，需另获授权。
