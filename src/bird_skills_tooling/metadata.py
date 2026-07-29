"""Release metadata synchronization."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date
from pathlib import Path

import tomlkit

from bird_skills_tooling.constants import BUNDLE_DESCRIPTION, PACKAGE_NAME, ROOT_VERSION_PATHS
from bird_skills_tooling.io import atomic_write, dump_json, load_json
from bird_skills_tooling.marketplaces import plan_marketplace_sync
from bird_skills_tooling.models import Change
from bird_skills_tooling.repository import Repository

SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)


def project_version(repository: Repository) -> str:
    """Read the canonical release version from ``pyproject.toml``."""
    document = tomlkit.parse((repository.root / "pyproject.toml").read_text(encoding="utf-8"))
    return str(document["project"]["version"])


def _frontmatter_version(content: str, version: str) -> str:
    if not content.startswith("---\n"):
        msg = "SKILL.md must begin with YAML frontmatter"
        raise ValueError(msg)
    closing = content.find("\n---\n", 4)
    if closing < 0:
        msg = "SKILL.md frontmatter is not closed"
        raise ValueError(msg)
    frontmatter = content[4:closing]
    pattern = re.compile(r"(?m)^(\s+version:\s*)[\"']?[^\"'\n]+[\"']?\s*$")
    rendered, count = pattern.subn(rf'\g<1>"{version}"', frontmatter, count=1)
    if count != 1:
        msg = "SKILL.md metadata.version is missing or ambiguous"
        raise ValueError(msg)
    return f"---\n{rendered}\n---\n{content[closing + 5 :]}"


def _json_change(path: Path, mutator: Callable[[dict[str, object]], None]) -> Change:
    before = path.read_text(encoding="utf-8")
    data = load_json(path)
    mutator(data)
    return Change(path=path, before=before, after=dump_json(data))


def _lock_change(repository: Repository, version: str) -> Change:
    path = repository.root / "uv.lock"
    before = path.read_text(encoding="utf-8")
    document = tomlkit.parse(before)
    packages = document.get("package")
    if not isinstance(packages, list):
        msg = "uv.lock does not contain a package list"
        raise ValueError(msg)
    matches = [
        package
        for package in packages
        if package.get("name") == PACKAGE_NAME and package.get("source", {}).get("editable") == "."
    ]
    if len(matches) != 1:
        msg = f"uv.lock must contain exactly one editable {PACKAGE_NAME} package"
        raise ValueError(msg)
    matches[0]["version"] = version
    return Change(path=path, before=before, after=tomlkit.dumps(document))


def plan_metadata_sync(
    repository: Repository,
    *,
    version: str | None = None,
    release_date: date | None = None,
) -> list[Change]:
    """Plan a repository-wide, internally consistent metadata synchronization."""
    release_version = version or project_version(repository)
    if SEMVER.fullmatch(release_version) is None:
        msg = f"version must be valid SemVer: {release_version}"
        raise ValueError(msg)
    changes: list[Change] = []

    pyproject_path = repository.root / "pyproject.toml"
    before = pyproject_path.read_text(encoding="utf-8")
    document = tomlkit.parse(before)
    document["project"]["version"] = release_version
    changes.append(Change(path=pyproject_path, before=before, after=tomlkit.dumps(document)))
    changes.append(_lock_change(repository, release_version))

    skill_directories = repository.skill_directories()
    skill_names = [directory.name for directory in skill_directories]
    for directory in skill_directories:
        directory_name = directory.name
        skill_path = directory / "SKILL.md"
        skill_before = skill_path.read_text(encoding="utf-8")
        changes.append(
            Change(
                path=skill_path,
                before=skill_before,
                after=_frontmatter_version(skill_before, release_version),
            )
        )

        def update_metadata(
            data: dict[str, object],
            *,
            directory_name: str = directory_name,
        ) -> None:
            data["name"] = directory_name
            data["version"] = release_version
            if release_date is not None:
                data["date"] = release_date.isoformat()

        def update_plugin(
            data: dict[str, object],
            *,
            directory_name: str = directory_name,
        ) -> None:
            data["name"] = directory_name
            data["version"] = release_version

        changes.append(_json_change(directory / "metadata.json", update_metadata))
        changes.append(_json_change(directory / "plugin.json", update_plugin))

    for relative_path in ROOT_VERSION_PATHS:
        path = repository.root / relative_path

        def update_root(data: dict[str, object], *, relative_path: Path = relative_path) -> None:
            data["version"] = release_version
            data["description"] = BUNDLE_DESCRIPTION
            if relative_path == Path("plugin.json"):
                data["skills"] = [f"./{name}" for name in skill_names]
                data["agents"] = [f"./{name}/agents" for name in skill_names]

        changes.append(_json_change(path, update_root))

    changes.extend(plan_marketplace_sync(repository, version=release_version))
    return changes


def apply_changes(changes: list[Change]) -> list[Path]:
    """Atomically apply changed replacements and return their paths."""
    changed_paths: list[Path] = []
    for change in changes:
        if change.changed:
            atomic_write(change.path, change.after)
            changed_paths.append(change.path)
    return changed_paths
