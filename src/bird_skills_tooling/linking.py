"""Skill listing and safe local linking."""

from __future__ import annotations

from pathlib import Path

from bird_skills_tooling.constants import DEFAULT_LINK_TARGETS
from bird_skills_tooling.repository import Repository


def link_skills(
    repository: Repository,
    *,
    targets: list[Path] | None = None,
    dry_run: bool = False,
) -> list[tuple[Path, Path]]:
    """Link every discovered skill into explicit user skill directories."""
    resolved_targets = targets or [path.expanduser() for path in DEFAULT_LINK_TARGETS]
    planned: list[tuple[Path, Path]] = []
    for configured_target in resolved_targets:
        target = configured_target.expanduser().resolve()
        for skill in repository.skills():
            destination = target / skill.name
            if destination.exists() or destination.is_symlink():
                if destination.is_symlink() and destination.resolve() == skill.root.resolve():
                    continue
                msg = f"refusing to overwrite existing path: {destination}"
                raise FileExistsError(msg)
            planned.append((skill.root, destination))
    if not dry_run:
        for source, destination in planned:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.symlink_to(source, target_is_directory=True)
    return planned
