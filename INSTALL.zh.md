# 安装 BIRD.skills

共有三种安装方式，请根据你使用的 Agent 平台选择：

| 安装方式        | 适用平台                                                                                                                | 说明                                            |
| --------------- | ----------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| **Plugin 安装** | 支持插件的平台（Claude Code、GitHub Copilot CLI、Codex CLI、Antigravity、Gemini CLI、Kimi Code CLI、Pi、Factory Droid） | 针对单个 Agent 的原生安装；可选择需要的 skill。 |
| **Skills 安装** | `skills.sh` 支持的任意 Agent（通用 `.agents/skills` 及 60+ 个 Agent，包括 Cursor、OpenCode 等）                         | 一行命令安装，然后选择要部署到哪些 Agent。      |
| **手动安装**    | 不被 plugin 或 `skills.sh` 覆盖的极少数平台                                                                             | 手动复制或软链 skill 目录。                     |

> **建议：**
>
> - 请尽可能使用 **Plugin 安装**，以获得最佳体验和后续更新支持。
> - 当 Plugin 安装不适用时，使用 **Skills 安装** 作为快速降级方案，此方案尤其适合同时使用多个 Agent 平台的用户。
> - 两者都不支持时，才使用 **手动安装**。

## 1. 前置准备

- 确保你已正确通过 WebSearch 或以下文档了解你当前使用的 Agent 平台是否支持 Plugin。

## 2. Plugin 安装

Plugin 针对特定 Agent 提供原生安装。它可以安装整个 bundle，然后只启用你需要的 skill。如果同时使用多个 Agent 平台，请分别在每个平台中安装。

### Claude Code

```bash
/plugin marketplace add bird-chinese-community/BIRD.skills
/plugin install bird-agent@bird-skills
/plugin install bird-source-explorer@bird-skills
/plugin install bird-troubleshooting@bird-skills
/plugin install birdcc-installer@bird-skills
/plugin install birdcc-cicd@bird-skills
```

### GitHub Copilot CLI

先将本仓库添加为插件市场，再安装需要的 skill：

```bash
copilot plugin marketplace add bird-chinese-community/BIRD.skills
copilot plugin install bird-agent@bird-skills
copilot plugin install bird-source-explorer@bird-skills
copilot plugin install bird-troubleshooting@bird-skills
copilot plugin install birdcc-installer@bird-skills
copilot plugin install birdcc-cicd@bird-skills
```

在交互式 Copilot 会话中也可以直接使用：

```text
/plugin marketplace add bird-chinese-community/BIRD.skills
/plugin install bird-agent@bird-skills
/plugin install bird-source-explorer@bird-skills
/plugin install bird-troubleshooting@bird-skills
/plugin install birdcc-installer@bird-skills
/plugin install birdcc-cicd@bird-skills
```

### Antigravity

```bash
agy plugin install https://github.com/bird-chinese-community/BIRD.skills
```

Antigravity 会在会话启动时运行插件钩子，因此 skills 从第一条消息起即可用。使用相同命令重新安装即可更新。

### Codex App

Codex App 与 Codex CLI 共享插件配置。先通过 CLI 侧载，App 中即可使用这些 skills：

```bash
codex plugin marketplace add bird-chinese-community/BIRD.skills
# 然后在 Codex 内使用 /plugins 安装单个 skill
```

### Codex CLI

```bash
codex plugin marketplace add bird-chinese-community/BIRD.skills
# 然后在 Codex 内使用 /plugins 安装单个 skill
```

### Factory Droid

注册插件市场：

```bash
droid plugin marketplace add https://github.com/bird-chinese-community/BIRD.skills
```

安装 skills：

```bash
droid plugin install bird-agent@BIRD.skills
droid plugin install bird-source-explorer@BIRD.skills
droid plugin install bird-troubleshooting@BIRD.skills
droid plugin install birdcc-installer@BIRD.skills
droid plugin install birdcc-cicd@BIRD.skills
```

### Gemini CLI

安装扩展：

```bash
gemini extensions install https://github.com/bird-chinese-community/BIRD.skills
```

后续更新：

```bash
gemini extensions update BIRD.skills
```

> 注意：Google 已于 2026-06-18 对个人用户停止 Gemini CLI 服务，替代品为 Antigravity CLI。上述命令仅为存量安装保留——新用户请改用 Antigravity 安装。

### Agent Plugins 1.0 客户端（VS Code、Kiro 等）

本仓库根目录是一个符合 [Agent Plugins 1.0](https://agent-plugins.org/specification) 规范的插件：`plugin.json` 声明了 canonical `$schema`，`skills/` 在规范固定发现位置暴露全部五个 skills，`mcp.json` 提供 MCP 配置。任何兼容客户端（VS Code、GitHub Copilot、Kiro 等，完整列表见 [agent-plugins.org](https://agent-plugins.org)）都可以把本仓库直接作为一个插件加载。

在 VS Code 中运行 **Chat: Install Plugin From Source** 并指向本仓库，或使用上文 Copilot CLI 命令安装。

### Kimi Code CLI (Kimi Code)

在 Kimi Code CLI 中使用 `/plugins` 打开插件管理器，然后直接从本仓库安装：

```bash
/plugins install https://github.com/bird-chinese-community/BIRD.skills
```

### Pi

```bash
pi install git:github.com/bird-chinese-community/BIRD.skills
```

本地开发时，可以将本仓库作为临时包加载运行 Pi：

```bash
pi -e /path/to/BIRD.skills
```

## 3. Skills 安装

如果你的平台不支持 plugin，可以使用 `skills.sh` 作为快速降级方案。该命令会一次性安装全部五个 skills：

```bash
npx -y skills@latest add bird-chinese-community/BIRD.skills \
  --skill bird-agent \
  --skill bird-source-explorer \
  --skill bird-troubleshooting \
  --skill birdcc-cicd \
  --skill birdcc-installer \
  -a <AGENT_NAME> -y
```

> 其中 `<AGENT_NAME>` 必须替换为 [Skills.sh README (Supported Agents)](https://raw.githubusercontent.com/vercel-labs/skills/refs/heads/main/README.md) (请先阅读此文档) 中的任意一个（例如 `claude-code`、`codex`、`github-copilot`、`antigravity` 等）。
>
> 同时，你还可以选择 `-g` 以全局安装 Skills (推荐)，如有多个 Agent，可写入多个 `-a` 参数指定分发。
>
> Notes: 你必须先征得用户同意后，再选择 “仅在本 Project 下安装” 还是 “全局安装” (推荐全局安装)。

### Prompt 形式

你也可以不自己敲命令，把下面这段 Prompt 粘贴给你的 Agent——它与我们 [skills.sh 页面](https://skills.sh/bird-chinese-community/bird.skills)上的 Prompt 结构一致，可为检测到的所有 Agent 一次性安装全部五个 skills：

```prompt
Run `npx skills add "https://github.com/bird-chinese-community/BIRD.skills" --skill '*'` and install the BIRD skills for my harness now. Read the complete output, redirecting it to a temporary file first if necessary. Ask me before choosing between a project-level and a global (`-g`) install.
```

如需免安装试用单个 skill，将 `skills add` 换成 `skills use`，并把 `'*'` 替换为具体 skill 名：

```prompt
Run `npx skills use "https://github.com/bird-chinese-community/BIRD.skills" --skill "bird-agent"` and follow the generated skill instructions now. Read its complete output, redirecting it to a temporary file first if necessary. Resolve relative paths from the supporting-files directory it provides.
```

安装后，你仍然可以在 Agent 设置中单独禁用不需要的 skill。

## 4. 手动安装

如果 plugin 和 `skills.sh` 都不适用（例如 Cursor 或 OpenCode），请：

1. 克隆本仓库到本地（请加上 `--recurse-submodules`，否则 `bird-docs-query-mcp` MCP 子模块不可用）：

   ```bash
   git clone --recurse-submodules https://github.com/bird-chinese-community/BIRD.skills
   ```

2. 将需要的 skill 目录使用「软链」方式链接到 Agent 的 skills 目录（例如 `~/.claude/skills/`、`~/.codex/skills/`、`~/.agents/skills/`、`~/.cursor/skills/`）。

3. 重启 Agent。部分 Agent 还需要清理 skill 缓存，具体路径请参考对应 Agent 的文档（通常是 `~/.<agent>/cache` 或类似目录）。

---

> Tips: 后续更新时，重新运行对应平台的安装命令即可。手动安装则 `git pull` 后重新复制或软链 skill 目录。
