"""Repository invariant validation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from bird_skills_tooling.io import load_json
from bird_skills_tooling.metadata import plan_metadata_sync, project_version
from bird_skills_tooling.models import ValidationIssue, ValidationReport
from bird_skills_tooling.repository import Repository

LOCAL_LINK = re.compile(r"\[[^\]]+]\((?!https?://|#)([^)]+)\)")


def _issue(code: str, path: Path, message: str, root: Path) -> ValidationIssue:
    try:
        display_path = str(path.relative_to(root))
    except ValueError:
        display_path = str(path)
    return ValidationIssue(code=code, path=display_path, message=message)


def _frontmatter(path: Path) -> dict[str, Any]:
    content = path.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        msg = "missing opening YAML delimiter"
        raise ValueError(msg)
    closing = content.find("\n---\n", 4)
    if closing < 0:
        msg = "missing closing YAML delimiter"
        raise ValueError(msg)
    value = yaml.safe_load(content[4:closing])
    if not isinstance(value, dict):
        msg = "frontmatter must be a mapping"
        raise ValueError(msg)
    return value


def _validate_skill(
    repository: Repository,
    directory: Path,
    version: str,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    skill_path = directory / "SKILL.md"
    try:
        data = _frontmatter(skill_path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return [_issue("frontmatter", skill_path, str(exc), repository.root)]
    for field in ("name", "description", "license", "metadata"):
        if field not in data:
            issues.append(
                _issue("frontmatter-field", skill_path, f"missing {field}", repository.root)
            )
    metadata = data.get("metadata")
    frontmatter_version = metadata.get("version") if isinstance(metadata, dict) else None
    if frontmatter_version != version:
        issues.append(
            _issue(
                "version-drift",
                skill_path,
                f"metadata.version is {frontmatter_version!r}, expected {version!r}",
                repository.root,
            )
        )
    content = skill_path.read_text(encoding="utf-8")
    for target in LOCAL_LINK.findall(content):
        clean_target = target.split("#", maxsplit=1)[0]
        if clean_target and not (directory / clean_target).exists():
            issues.append(
                _issue(
                    "broken-link",
                    skill_path,
                    f"local reference does not exist: {clean_target}",
                    repository.root,
                )
            )
    openai_path = directory / "agents/openai.yaml"
    try:
        openai = yaml.safe_load(openai_path.read_text(encoding="utf-8"))
        interface = openai["interface"]
        prompt = interface["default_prompt"]
        if f"${directory.name}" not in prompt:
            issues.append(
                _issue(
                    "default-prompt",
                    openai_path,
                    f"default_prompt must invoke ${directory.name}",
                    repository.root,
                )
            )
        for icon_field in ("icon_small", "icon_large"):
            icon = interface.get(icon_field)
            if icon and not (directory / icon).is_file():
                issues.append(
                    _issue(
                        "missing-asset",
                        openai_path,
                        f"{icon_field} does not exist: {icon}",
                        repository.root,
                    )
                )
    except (OSError, KeyError, TypeError, yaml.YAMLError) as exc:
        issues.append(_issue("openai-metadata", openai_path, str(exc), repository.root))
    try:
        skill = repository.load_skill(directory)
    except (OSError, ValueError, ValidationError) as exc:
        issues.append(_issue("schema", directory, str(exc), repository.root))
        return issues
    if skill.name != directory.name or skill.plugin.name != directory.name:
        issues.append(
            _issue(
                "name-drift",
                directory,
                "directory, metadata.json, and plugin.json names must match",
                repository.root,
            )
        )
    if skill.metadata.version != version or skill.plugin.version != version:
        issues.append(
            _issue(
                "version-drift",
                directory,
                "metadata.json and plugin.json versions must match pyproject.toml",
                repository.root,
            )
        )
    if skill.eval_suite.skill_name != skill.name:
        issues.append(
            _issue(
                "eval-name",
                directory / "evals/evals.json",
                "skill_name must match metadata.json name",
                repository.root,
            )
        )
    for case in skill.eval_suite.evals:
        for fixture in case.files:
            if not (directory / fixture).is_file():
                issues.append(
                    _issue(
                        "missing-fixture",
                        directory / "evals/evals.json",
                        f"{case.id}: missing fixture {fixture}",
                        repository.root,
                    )
                )
    return issues


def validate_repository(repository: Repository) -> ValidationReport:
    """Validate schemas, references, release versions, catalogs, and eval fixtures."""
    issues: list[ValidationIssue] = []
    try:
        version = project_version(repository)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        return ValidationReport(
            ok=False,
            issues=[
                _issue("pyproject", repository.root / "pyproject.toml", str(exc), repository.root)
            ],
        )
    directories = repository.skill_directories()
    for directory in directories:
        issues.extend(_validate_skill(repository, directory, version))

    try:
        expected_changes = plan_metadata_sync(repository, version=version)
    except (OSError, TypeError, ValueError, ValidationError) as exc:
        issues.append(_issue("sync-plan", repository.root, str(exc), repository.root))
    else:
        for change in expected_changes:
            if change.changed:
                issues.append(
                    _issue(
                        "generated-drift",
                        change.path,
                        "content differs from `bird-skills metadata sync` output",
                        repository.root,
                    )
                )

    skills_sh_path = repository.root / "skills.sh.json"
    try:
        skills_sh = load_json(skills_sh_path)
        grouped = [
            name for grouping in skills_sh["groupings"] for name in grouping.get("skills", [])
        ]
        expected = [directory.name for directory in directories]
        if sorted(grouped) != expected or len(grouped) != len(set(grouped)):
            issues.append(
                _issue(
                    "skills-sh-drift",
                    skills_sh_path,
                    "each discovered skill must appear exactly once",
                    repository.root,
                )
            )
    except (OSError, KeyError, TypeError, ValueError) as exc:
        issues.append(_issue("skills-sh", skills_sh_path, str(exc), repository.root))

    return ValidationReport(
        ok=not issues,
        issues=issues,
        skills=[directory.name for directory in directories],
    )
