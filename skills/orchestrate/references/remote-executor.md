# 远程执行机

当仓库、适配器或项目工具链只在远程执行机可用时，使用当前会话已有授权的远程工具。先核对仓库路径、挂载方式和 `command -v acpx jq git`、`acpx --version`。软件安装和凭据变更需要用户授权。

此前的 Claude Code 环境通过 computer MCP 的 `run_command` 和 `command_job` 访问执行机。若仍使用该环境，主机与执行机共享项目目录且绝对路径一致时，可在主机写入 Git 元数据目录中的任务文件。执行机创建的同级 worktree、临时目录及 ACP 运行产物须通过执行机读取。若路径不共享，先通过已授权的方式把任务文件放到执行机，再传执行机上的绝对路径。

在执行机运行 `git`、`acpx-dispatch` 和项目检查。`run_command` 可用 `background: true` 启动 `run` 或 `revise`，主调度员保留 job ID，通过 `command_job` 获取结果，或用 `acpx-dispatch progress` 查看进度。旧版 Claude Code 曾使用 Haiku watcher 等待这类后台任务并回报，只有该宿主有相应工具且确实需要唤醒机制时才采用。Codex 在当前任务内跟进派发、验收和合入。

远程入口不可用时，评估是否可在本机完成已授权的工作，或交付已核实的部分并说明仍依赖远端的步骤。
