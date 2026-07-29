"""Repository-wide constants."""

from pathlib import Path

PACKAGE_NAME = "bird-skills-tooling"
CLI_NAME = "bird-skills"
SKILL_TEMPLATE_DIRECTORY = "template"

MARKETPLACE_PATHS = (
    Path(".agents/plugins/marketplace.json"),
    Path(".claude-plugin/marketplace.json"),
    Path(".cursor-plugin/marketplace.json"),
    Path(".github/plugin/marketplace.json"),
)
MARKETPLACE_CATALOG_VERSION = "1.1.0"

ROOT_VERSION_PATHS = (
    Path("package.json"),
    Path("plugin.json"),
    Path(".kimi-plugin/plugin.json"),
)

DEFAULT_LINK_TARGETS = (
    Path("~/.claude/skills"),
    Path("~/.codex/skills"),
)

BUNDLE_DESCRIPTION = (
    "Agent skills for BIRD projects, editor tooling, CI/CD, source research, "
    "and incident diagnosis."
)
