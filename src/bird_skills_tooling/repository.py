"""Repository discovery and typed skill access."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from bird_skills_tooling.constants import SKILL_TEMPLATE_DIRECTORY
from bird_skills_tooling.io import load_json
from bird_skills_tooling.models import EvalSuite, SkillMetadata, SkillPlugin


@dataclass(frozen=True, slots=True)
class Skill:
    """Paths and typed manifests for one skill."""

    root: Path
    metadata: SkillMetadata
    plugin: SkillPlugin
    eval_suite: EvalSuite

    @property
    def name(self) -> str:
        """Return the canonical skill name."""
        return self.metadata.name


class Repository:
    """Read and validate one BIRD.skills checkout."""

    def __init__(self, root: Path) -> None:
        """Create access to an explicit repository root."""
        self.root = root.resolve()

    @classmethod
    def discover(cls, start: Path | None = None) -> Repository:
        """Find the repository root by walking upward from *start*."""
        candidate = (start or Path.cwd()).resolve()
        for directory in (candidate, *candidate.parents):
            if (directory / "plugin.json").is_file() and any(
                (entry / "SKILL.md").is_file()
                for entry in directory.iterdir()
                if entry.is_dir() and not entry.name.startswith(".")
            ):
                return cls(directory)
        msg = f"could not find BIRD.skills repository from {candidate}"
        raise FileNotFoundError(msg)

    def skill_directories(self) -> list[Path]:
        """Return deterministic skill directories, excluding templates and symlinks."""
        return [
            entry
            for entry in sorted(self.root.iterdir(), key=lambda item: item.name)
            if entry.is_dir()
            and not entry.is_symlink()
            and not entry.name.startswith(".")
            and entry.name != SKILL_TEMPLATE_DIRECTORY
            and (entry / "SKILL.md").is_file()
            and (entry / "metadata.json").is_file()
        ]

    def load_skill(self, directory: Path) -> Skill:
        """Load all typed manifests for one skill directory."""
        try:
            metadata = SkillMetadata.model_validate(load_json(directory / "metadata.json"))
            plugin = SkillPlugin.model_validate(load_json(directory / "plugin.json"))
            eval_suite = EvalSuite.model_validate(load_json(directory / "evals/evals.json"))
        except (OSError, ValueError, ValidationError) as exc:
            msg = f"invalid skill data in {directory}: {exc}"
            raise ValueError(msg) from exc
        return Skill(
            root=directory,
            metadata=metadata,
            plugin=plugin,
            eval_suite=eval_suite,
        )

    def skills(self) -> list[Skill]:
        """Load all skills in deterministic order."""
        return [self.load_skill(directory) for directory in self.skill_directories()]
