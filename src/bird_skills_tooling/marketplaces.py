"""Deterministic marketplace manifest generation."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

from bird_skills_tooling.constants import (
    BUNDLE_DESCRIPTION,
    MARKETPLACE_CATALOG_VERSION,
    MARKETPLACE_PATHS,
)
from bird_skills_tooling.io import dump_json, load_json
from bird_skills_tooling.models import Change
from bird_skills_tooling.repository import Repository, Skill


def _category(skill: Skill) -> str:
    return "integration" if skill.name == "birdcc-cicd" else "development"


def _plugin(skill: Skill, path: Path, version: str) -> dict[str, Any]:
    common = {
        "name": skill.name,
        "description": skill.plugin.description,
        "version": version,
    }
    if path.parts[:2] == (".agents", "plugins"):
        return {
            "name": skill.name,
            "source": {"source": "local", "path": f"./{skill.root.name}"},
            "policy": {"installation": "AVAILABLE"},
            "category": "Coding",
            "description": skill.plugin.description,
            "version": version,
        }
    if path.parts[:2] == (".claude-plugin", "marketplace.json"):
        return {
            **common,
            "source": f"./{skill.root.name}",
            "category": _category(skill),
        }
    if path.parts[:2] == (".github", "plugin"):
        return {
            **common,
            "source": f"./{skill.root.name}",
            "license": skill.plugin.license,
            "category": _category(skill),
        }
    return {**common, "source": f"./{skill.root.name}"}


def render_marketplace(
    repository: Repository,
    relative_path: Path,
    *,
    version: str,
) -> str:
    """Render one marketplace while preserving platform-specific catalog metadata."""
    absolute_path = repository.root / relative_path
    data = deepcopy(load_json(absolute_path))
    skills = repository.skills()
    if relative_path.parts[:2] == (".agents", "plugins"):
        data["version"] = MARKETPLACE_CATALOG_VERSION
        data["interface"]["shortDescription"] = BUNDLE_DESCRIPTION
    else:
        data["metadata"]["version"] = MARKETPLACE_CATALOG_VERSION
        data["metadata"]["description"] = BUNDLE_DESCRIPTION
    data["plugins"] = [_plugin(skill, relative_path, version) for skill in skills]
    return dump_json(data)


def plan_marketplace_sync(repository: Repository, *, version: str) -> list[Change]:
    """Return complete marketplace replacements needed for the current skill set."""
    changes: list[Change] = []
    for relative_path in MARKETPLACE_PATHS:
        absolute_path = repository.root / relative_path
        before = absolute_path.read_text(encoding="utf-8")
        changes.append(
            Change(
                path=absolute_path,
                before=before,
                after=render_marketplace(repository, relative_path, version=version),
            )
        )
    return changes
