---
name: orchestrate
description: >-
  Coordinate engineering work across agents in Codex, Antigravity, or Claude
  Code when the user requests delegation or the work spans modules or business
  flows. Handle small edits and ordinary questions directly.
---

# Orchestrate

1. **拆分。** 主控先看仓库规则、工作区状态和依赖。共享接口先明确契约，再派发依赖任务。按用户指定分工或参考 [路由](references/routing.md) 选 worker，用 [任务模板](references/task-template.md) 定义范围和可验证的结果。
2. **派发。** 将任务单写入 Git 元数据目录的 `orchestrate/`（`git rev-parse --path-format=absolute --git-path orchestrate`）。运行 `acpx-dispatch run <worker> <task> <绝对任务单路径> --repo <仓库>`。PATH 中找不到时用本 skill 的 `scripts/acpx-dispatch`。按需查 [客户端](references/hosts.md) 或 [远程执行](references/remote-executor.md)。
3. **跟进。** 保留任务名、负责人、工作区和后台命令 ID。独立任务可并行推进。短任务由主控通过完成通知或 `progress` 跟进。长任务、多路并发或缺少可靠通知时，可安排一个轻量 subagent 只读巡检整批任务。用户纠正方向时，停止偏离的工作并通知受影响的 worker。遇到阻塞、变更分工或完成验收时简短汇报。
4. **验收。** 主控取真实退出码，按 [验收与合入](references/review.md) 核对结果并亲自验证。缺口明确时用 `revise`，否则根据证据换人或接手。接手前确认旧写入已停止。交付时说明结果、分工、验证和未验证项。

**写入边界。** 并发写入用从 HEAD 创建的独立 worktree，分配互不重叠的范围。依赖未提交改动时，优先用 `claude --mode in-place` 在原工作区串行写入。只读任务用 `--mode read-only`。原地和只读任务先记录工作区基线。未经授权，不暂存、提交、推送、发布或 stash 用户改动。
