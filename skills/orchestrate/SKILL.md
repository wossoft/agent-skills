---
name: orchestrate
description: >-
  Delegate, hand off, or parallelize on request, or coordinate engineering
  across modules or business flows in Codex, Antigravity (agy), and Claude Code.
  In Codex, list subagents and report worker assignments and progress
  (list subagent、查看分工、谁在做什么、派工进度).
---

# Orchestrate

用户只查分工或进度时，直接按[分工与进度](references/hosts.md#分工与进度)只读查询，不新建或唤醒任务。

1. **决定分工。** 优先遵循用户指定的分工、模型和档位。否则主控根据任务复杂度、风险、模型能力、成本、可用性和已有执行表现，自主决定自做、串行或并行委派，并选择 [worker 与推理档位](references/routing.md)。编码前简述分工或自做理由。
2. **准备任务。** 先明确共享契约和依赖，按[派发准备](references/hosts.md#派发准备)和[任务模板](references/task-template.md)为每单写明范围和验收条件。并行写入须分离路径并使用独立 worktree。暂存、提交、推送、发布或 stash 用户改动须经授权。
3. **派发与跟踪。** 按[客户端流程](references/hosts.md)派发并报告分工。完成独立工作后等待通知，不主动轮询或查看中间产物。重派或接手前，先确认原作业已停止写入，再告知用户原因和新分工。
4. **验收与交付。** 收到报告后按[验收与合入](references/review.md)逐单审查实际产物和 diff，独立验证关键行为。交付前收齐所有报告，说明实现者、验收者、主控补改、验证结果及未解决事项。
