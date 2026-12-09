---
name: orchestrate
description: >-
  Coordinate engineering work across agents in Codex, Antigravity, or Claude
  Code when the user requests delegation or the work spans modules or business
  flows. Handle small edits and ordinary questions directly.
---

# Orchestrate

1. **判断是否派发。** 先看仓库规则、工作区状态和依赖，权衡派发节省的时间、模型成本或独立复核的价值，以及交接、等待、验收和返工的开销。值得派发的独立调研，在问题和证据要求明确后尽早派发，主控同时推进其他必要工作。可并行的独立实现，在文件归属、验收条件及相关共享契约明确后立即派发。若派发会重复主控即将做的工作，或交接与复核成本超过收益，由主控直接做。同一条链路上的集中小修和已定位改动也由主控处理。遵循用户指定的执行者。
2. **派发。** 按 [任务模板](references/task-template.md) 写明范围、可验证结果和预计时限。任务单放在 Git 元数据目录的 `orchestrate/`（`git rev-parse --path-format=absolute --git-path orchestrate`）。在主对话简报任务、执行者、范围、验收条件和任务单路径。Codex、Antigravity 可将独立调研或非跨 CLI 的独立实现直接委派给原生子代理（见 [客户端](references/hosts.md)）。指定 cc-api 或其他 ACP worker 时，由主控直接调用 `acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库> --timeout <秒>`。PATH 中找不到时用本 skill 的 `scripts/acpx-dispatch`。按需查 [客户端](references/hosts.md)、[ACP 路由](references/routing.md) 或 [远程执行](references/remote-executor.md)。
3. **等回报。** 记录工作区、代理或作业 ID 和截止时间。主控推进其他独立工作，或等待完成通知或命令退出。过程更新只在收到阻塞、失败、方向变更或到期需处理时发出。省去例行状态查询和巡检代理。到期或异常时才查状态，必要时停止任务。
4. **验收。** 收到原生子代理终态和报告，或取得 ACP 作业的实际退出码和报告后，按 [验收与合入](references/review.md) 核对改动并亲自验证。已定位的小修由主控收尾，仍适合交给原执行者的修订续用原会话。接手前确认旧写入已停止。交付时说明结果、分工、验证和未验证项。

**写入边界。** 并发写入用从 HEAD 创建的独立 worktree，分配互不重叠的范围。依赖未提交改动时，优先用 `claude --mode in-place` 在原工作区串行写入。只读任务用 `--mode read-only`。原地和只读任务先记录工作区基线。未经授权，不暂存、提交、推送、发布或 stash 用户改动。
