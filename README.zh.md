# BIRD.skills（Agent Skills）

[English](./README.md) | 中文

[![License](https://img.shields.io/github/license/bird-chinese-community/BIRD.skills)](./LICENSE) [![GitHub stars](https://img.shields.io/github/stars/bird-chinese-community/BIRD.skills)](https://github.com/bird-chinese-community/BIRD.skills/stargazers)

> 面向 BIRD 2/3 项目发现、编辑器工具链、CI/CD、源码追踪和故障诊断的 Agent Skills；BIRD 1 仅按旧版目标提供尽力而为的支持。

## 按场景选择 Skill

| 使用场景                                                               | 推荐 Skill                               |
| ---------------------------------------------------------------------- | ---------------------------------------- |
| 需要编写或修复 `bird.conf`、`bird2.conf`、`bird3.conf` 或 `bird6.conf`     | [`bird-agent`](./bird-agent)                 |
| 想了解 BIRD 内部实现原理                                               | [`bird-source-explorer`](./bird-source-explorer) |
| 需要诊断 BIRD 守护进程崩溃或运行时异常                                 | [`bird-troubleshooting`](./bird-troubleshooting) |
| 需要安装编辑器支持或 `birdcc` 命令行工具                               | [`birdcc-installer`](./birdcc-installer)     |
| 想在 GitHub Actions 中校验或格式化 BIRD 配置                           | [`birdcc-cicd`](./birdcc-cicd)               |

### Skill 简介

- **[`bird-agent`](./bird-agent)** — 发现项目入口、生成或迁移 `bird.config.json`，并 lint、format 或原生验证 BIRD 2/3 配置。
- **[`bird-source-explorer`](./bird-source-explorer)** — 在精确源码版本上，从 parser/registry 定义一路追踪到运行时 dispatch 与测试。
- **[`bird-troubleshooting`](./bird-troubleshooting)** — 在故障中分离项目发现、静态诊断、原生解析、在线守护进程状态与源码证据。
- **[`birdcc-installer`](./birdcc-installer)** — 安装经过上游验证的 VS Code 扩展、`BIRD.nvim`、`BIRD.vim`、JetBrains TextMate bundle 或 `@birdcc/cli`，并处理旧仓库名迁移。
- **[`birdcc-cicd`](./birdcc-cicd)** — 按当前 `setup-birdcc` 契约构建 GitHub Actions，避免重复 checkout、CLI 实际缺失和过时缓存输入。

## 什么是 Agent Skills？

[Agent Skills](https://agentskills.io/) 是可复用、可被 Agent 读取的能力包。每个 skill 包含 `SKILL.md` 清单、`agents/openai.yaml` 元数据、可选的仅使用 Python 标准库的 PEP 723 辅助脚本，以及聚焦的参考指南。

## 给 AI Agent 的快速上手

安装 skills 后，将 Agent 放入包含 BIRD 配置文件的工作区，并用自然语言提问：

```text
"发现这个 BIRD 项目并检查所有入口"
"为我的编辑器安装 BIRD 支持"
"给 GitHub Actions 工作流加上 BIRD 校验"
"按对应源码版本追踪这个 BGP 行为"
```

Agent 会自动匹配对应 Skill，按需运行 `birdcc lint` / `fmt`、通过 `bird -p` 验证，或生成 CI 配置片段。

## 安装方式

```prompt
运行 `npx skills add "https://github.com/bird-chinese-community/BIRD.skills" --skill '*'` 并立即为我的 Agent 平台安装 BIRD skills。请读取完整输出（如有必要，先重定向到临时文件再阅读）。如果我的平台支持插件市场，请改为阅读 https://raw.githubusercontent.com/bird-chinese-community/BIRD.skills/main/INSTALL.zh.md 并优先使用 Plugin 安装。
```

## 安全提示

BIRD 配置通常包含敏感的 AS 号、对端 IP 等信息。请勿将生产环境机密提交到仓库，或在未脱敏的情况下公开分享配置。

## 贡献

开发约定请参阅 [`AGENTS.md`](./AGENTS.md)。新增 skill 时，请按现有结构创建文件夹，包含 `SKILL.md`、`agents/openai.yaml` 以及必要的 references/scripts。

仓库维护工具采用 Python 3.14 与 uv：

```bash
uv sync --locked --group dev
uv run bird-skills check
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

统一 CLI 可同步版本元数据与所有 Marketplace、以安全方式链接本地 Skills，并生成或执行与
Agent 平台无关的评测计划。外部 Agent Runner 协议详见
[`docs/evaluation.md`](./docs/evaluation.md)。

## 开源协议

本项目以 [MIT](./LICENSE) 协议开源。
