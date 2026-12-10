---
name: orchestrate
description: >-
  Delegate, hand off, or parallelize on request, or coordinate engineering
  across modules or business flows in Codex, Antigravity (agy), and Claude Code.
---

# Orchestrate

1. **选择执行方式。** 遵循用户指定的分工。没有指定时，由编排者判断：范围集中、步骤紧密依赖或交接成本高的任务自行完成并验证。能独立交付、单独验收，且委派有收益的部分才拆出。可保留一部分自己做。并行写入须范围互斥，有前置依赖的任务等上游验收后再派。
2. **写任务书。** 每个委派任务都使用[任务模板](references/task-template.md)，写明目标、绝对工作区、允许范围、依赖、交付物、可观察的验收条件和时限。任务书存入 `git rev-parse --path-format=absolute --git-path orchestrate` 指向的目录。并发写入从 HEAD 建独立 worktree，原地或只读先记基线。暂存、提交、推送、发布或 stash 用户改动须经授权。
3. **派发并接收报告。** Codex 编排者为每份任务书调用一个轻量原生 subagent，传入任务 ID、任务书绝对路径、仓库绝对路径、worker、模式和时限，由 subagent 通过 `acpx-dispatch` 交给 ACP worker 执行并回传报告；Antigravity（AGY）和 Claude Code 编排者直接后台调用 `acpx-dispatch` 派发并等待完成通知。编排者可继续独立工作，随后等候所有待验收结果。各客户端命令见[客户端执行](references/hosts.md)。
4. **验收并交付。** 编排者收到终态报告后按任务书逐项核对实际产物与验证证据。按[验收与合入](references/review.md)处理补验、返工和合入。最终向用户汇总已验收的结果、验证情况和仍阻塞的事项。
