"""Safe skill linking tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from bird_skills_tooling.linking import link_skills
from bird_skills_tooling.repository import Repository


def test_link_dry_run_has_no_side_effects(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    target = tmp_path / "links"

    planned = link_skills(repository_copy, targets=[target], dry_run=True)

    assert len(planned) == len(repository_copy.skills())
    assert not target.exists()


def test_link_refuses_to_overwrite(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    target = tmp_path / "links"
    target.mkdir()
    (target / repository_copy.skills()[0].name).mkdir()

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        link_skills(repository_copy, targets=[target])
