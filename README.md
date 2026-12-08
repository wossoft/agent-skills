# Wossoft Agent Skills

Wossoft 维护的 Agent Skills，适用于 Antigravity、Codex、Claude Code 等支持 skill 的 agent。

## Skills

| Skill | 用途 |
| --- | --- |
| [abp-ddd-module-designer](skills/abp-ddd-module-designer/SKILL.md) | ABP DDD 业务模块设计、实现、审查与重构。 |
| [seo-content-architect](skills/seo-content-architect/SKILL.md) | 在 UI 设计与开发前，完成基于真实 SERP 的网站身份、内容架构、页面规划与内部链接设计。 |
| [orchestrate](skills/orchestrate/SKILL.md) | 当前与你对话的 Codex、Antigravity 或 Claude Code 担任编排者，通过 `acpx-dispatch` 派发，启动低成本 subagent 巡检，并负责验收、返工和合入。 |
| [page-blueprint](skills/page-blueprint/SKILL.md) | 新页面从 0 到 1 时，用目录 + Markdown/YAML 描述页面布局、跳转与弹层（组件直接使用 shadcn/ui 等组件库名称）；已有页面的迭代直接改代码。 |
| [product-screenshot](skills/product-screenshot/SKILL.md) | 纯 Playwright MCP 驱动本地产品页与落地页截图，支持非破坏性 DOM 清理、焦点隔离、尺寸与格式控制及视觉自检。 |

## 安装

使用 [`npx skills`](https://github.com/vercel-labs/skills) 安装，`--skill` 指定要安装的 skill，`--agent` 指定目标 agent：

```bash
npx skills add wossoft/agent-skills --skill orchestrate --agent codex --agent antigravity-cli --agent claude-code --global --yes
```

查看仓库中可安装的 skill：

```bash
npx skills add wossoft/agent-skills --list
```

安装后重新开启 agent 会话即可使用。

- `orchestrate` 的 `acpx` 安装、适配器配置与个人模型映射说明见 [skills/orchestrate/README.md](skills/orchestrate/README.md)。
- `page-blueprint` 的格式示例见 [skills/page-blueprint/references/example/](skills/page-blueprint/references/example/)。

## License

[MIT](LICENSE)
