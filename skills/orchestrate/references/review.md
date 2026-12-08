# 验收与合入

Git、ACP 和项目检查应在 worktree 所在机器上运行。`WT` 为 worker 的 worktree，`BASE` 为创建时的提交，两者均见 `acpx-dispatch` 输出或运行记录的 `CWD`、`BASE`。

## 验收

1. 读取任务的实际退出码、`stopReason`、ACP 错误和报告。退出 `0` 时仍可能有部分权限请求被拒绝。`3` 表示超时，`5` 表示有权限请求且全部被拒绝，`6` 表示脚本检测到只读任务改动了工作区。先检查部分成果和原因，再决定是否继续。
2. 查看实际改动。可写 worktree 执行 `git -C "$WT" status --short`，确认 `git -C "$WT" rev-parse HEAD` 仍等于 `BASE`，并查看已跟踪文件和未跟踪文件的内容。原地和只读任务按派发前记录的 `HEAD`、已暂存和未暂存 diff 以及未跟踪文件哈希核对。只读任务须保留原状态，尤其要检查脚本快照未单独比较的暂存区。
3. 检查范围、用户已有改动、生成文件及验收标准。编排者在 worktree 内运行相关验证，原地任务则在原工作区运行。根据失败证据决定接受、修订或反馈阻塞。

## 应用补丁

验收通过后，确认 worker worktree 中的改动已审查，再在该 worktree 的索引中暂存改动，包括新文件、删除和二进制文件。`ACCEPTED_PATHS` 是非空 Bash 数组，填入相对于仓库根目录的确切文件路径。重命名应填入新旧两条路径。确认 `BASE`、`WT` 和 `REPO` 指向本任务的基线、worker worktree 和交付工作区。

```bash
PATCH=$(mktemp "${TMPDIR:-/tmp}/orchestrate-${TASK}.XXXXXX") &&
git -C "$WT" add -A &&
git --literal-pathspecs -C "$WT" diff --cached --binary --full-index "$BASE" -- "${ACCEPTED_PATHS[@]}" > "$PATCH"
```

应用前检查补丁只覆盖已验收改动，同时用 `git status --short` 和暂存、未暂存 diff 核对主工作区。补丁若触及用户已改动的路径，先在隔离环境核对并形成基于现有内容的补丁。确认已有内容可以保全，再执行以下命令。

```bash
git -C "$REPO" apply --check "$PATCH" &&
git -C "$REPO" apply "$PATCH"
```

保留用户的 Git index。`git apply --3way` 会隐式使用 `--index`，三方冲突留在隔离环境处理。预检或应用失败时，保留 worker worktree 和补丁，明确冲突路径。合入后检查主工作区的 diff 和暂存状态，并运行相关项目检查。

主工作区验证成功后，先关闭当前任务的命名会话，再处理临时 worktree 和分支。

```bash
acpx --cwd "$WT" "$WORKER" sessions close "$TASK"
```

确认 worktree 和分支由当前任务创建，且所有有价值的改动均已合入后，才移除这两个已验收的临时目标。`git worktree remove --force` 仅用于仍包含已集成改动、且已确认可以丢弃的 worker worktree。删除临时分支用 `git branch -d`，Git 拒绝时保留分支。按相同原则清理本次派发产生的提示和补丁文件。全局 ACP 会话维护须另获用户授权，`sessions prune` 会跨仓库匹配该适配器的已关闭记录。

## 修订

用 `acpx-dispatch revise "$TASK" "$T" --repo "$REPO"` 复用可写任务的原 worktree、会话和权限配置。提示里写明失败的检查或验收项，并重申允许修改的文件和限制。底层会话过期后可能失去历史，必要时在修订提示补齐上下文。切换 worker、重新派发只读任务或原会话已关闭时，使用新任务名并明确已有成果的位置。
