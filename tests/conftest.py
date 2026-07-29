"""Shared test fixtures."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from bird_skills_tooling.constants import MARKETPLACE_PATHS, ROOT_VERSION_PATHS
from bird_skills_tooling.repository import Repository


@pytest.fixture
def repository_copy(tmp_path: Path) -> Repository:
    """Copy only managed repository data into an isolated directory."""
    source = Path(__file__).parents[1]
    root = tmp_path / "repository"
    root.mkdir()
    for relative_path in (
        Path("pyproject.toml"),
        Path("uv.lock"),
        Path("plugin.json"),
        Path("skills.sh.json"),
        *ROOT_VERSION_PATHS,
        *MARKETPLACE_PATHS,
    ):
        destination = root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative_path, destination)
    for directory in Repository(source).skill_directories():
        shutil.copytree(directory, root / directory.name)
    return Repository(root)
