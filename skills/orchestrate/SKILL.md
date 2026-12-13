---
name: orchestrate
description: >-
  Delegate, hand off, or parallelize on request, or coordinate engineering
  across modules or business flows in Codex, Antigravity (agy), and Claude Code.
  In Codex, list subagents and report worker assignments and progress
  (list subagent、查看分工、谁在做什么、派工进度).
---

# Orchestrate

用户只查分工或进度时，直接按[客户端执行](references/hosts.md#codex)只读查询，不新建或唤醒任务。

1. **选择执行方式。** 遵循用户指定的分工。没有指定时，由编排者按弹性 Tech Lead 原则判断：仅 1–2 个文件的集中改动或强耦合单点任务可自行完成并验证；跨模块、多业务流、前后端边界或 ≥3 个独立文件的功能改造优先委派，不得仅以「同仓库」「存在公共依赖」或「交接成本高」为由直接自做。存在公共底座（如路由、公共类型/配置）时，先由主控或串行 worker 落定底座与契约，再将路径互斥的业务模块并行派发（或将整块实现交单个 worker，主控专注方案、验收与合入）。进入编码前须简短亮明本次分工（拆单、worker、串/并行；若确需自做亦须说明理由）。
2. **写任务书。** 每个委派任务都使用[任务模板](references/task-template.md)，写明目标、绝对工作区、允许范围、依赖、交付物、可观察的验收条件和时限。任务书存入 `git rev-parse --path-format=absolute --git-path orchestrate` 指向的目录。并发写入从 HEAD 建独立 worktree，原地或只读先记基线。暂存、提交、推送、发布或 stash 用户改动须经授权。
3. **派发并接收报告。** 默认优先将可独立验收的实现交给 `claude`，主控负责方案和独立验收。按[客户端执行](references/hosts.md)直接后台运行 `acpx-dispatch`，Codex 仅在缺少后台完成通知能力时用轻量 subagent 中转。主控可继续独立工作，交付前收齐所有报告。
4. **验收并交付。** 编排者收到终态报告后按任务书逐项核对实际产物与验证证据。按[验收与合入](references/review.md)处理补验、返工和合入。ACP 任务验收通过后执行 `acpx-dispatch accept <task> --repo <仓库>`。最终向用户汇总已验收的结果、验证情况和仍阻塞的事项。

## Codex 派工与进度

- 派发前读[客户端执行](references/hosts.md#codex)。每批派发或续派返回后立即在主会话列出实际派发结果，写清后台任务或 subagent、任务 ID、目标 worker、具体职责和主控自留工作。worker 尚未确认启动时标为待确认。
- 用户说「list subagent」或询问进度时，从本轮派发记录列出直派任务，有原生代理时再用 `list_agents`，结合 `acpx-dispatch progress` 和报告列出实际执行者、当前动作及阻塞。失败、转派、接手时主动更新，交付时逐项说明谁实现、谁验收、主控补改了什么。
- 主控与 subagent 都不得悄悄接手已派实现。确认原作业停止后，先告知原因和新分工，再重派或接手。

## 快速派发速查

- `run` 可带 `--title "<简短职责>"`。用 `acpx-dispatch list --repo <仓库>` 查快照。Codex 并行派发后提示可在仓库分屏运行 `acpx-dispatch watch`，不自动开窗口。Claude Code 和 AGY 沿用原生展示。

- 命令：`acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库> --timeout <秒>`（常规派发默认使用可写 worktree，仅只读任务加 `--mode read-only`；依赖未提交改动优先 `claude --mode in-place` 串行；验收取报告用 `acpx-dispatch report <task> --repo <仓库>`）。
- [路由](references/routing.md)：前后端、测试、文档、批量修改及原地续改优先 `claude`，可并行派多单。疑难排查、深度复核优先 `codex`，视觉多模态优先 `agy`。主控必须审查实际 diff 并独立验证关键行为，不能仅凭 worker 自报通过。
