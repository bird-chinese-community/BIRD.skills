"""Low-level safety and validation tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from bird_skills_tooling.io import ensure_relative_path, is_within
from bird_skills_tooling.models import EvalAssertion, EvalCase
from bird_skills_tooling.repository import Repository


def test_relative_path_safety(tmp_path: Path) -> None:
    assert ensure_relative_path("fixtures/input.conf", field="fixture") == Path(
        "fixtures/input.conf"
    )
    assert is_within(tmp_path / "child", tmp_path)
    assert not is_within(tmp_path.parent, tmp_path)
    with pytest.raises(ValueError, match="repository-relative"):
        ensure_relative_path("../secret", field="fixture")


def test_assertion_and_fixture_paths_reject_escape() -> None:
    with pytest.raises(ValidationError, match="safe relative"):
        EvalAssertion.model_validate({"type": "contains", "value": "x", "target": "../out"})
    with pytest.raises(ValidationError, match="safe relative"):
        EvalCase.model_validate(
            {
                "id": 1,
                "name": "escape",
                "prompt": "x",
                "expected_output": "x",
                "files": ["../secret"],
                "assertions": [{"type": "contains", "value": "x"}],
            }
        )
    with pytest.raises(ValidationError, match="path-safe"):
        EvalCase.model_validate(
            {
                "id": "../escape",
                "name": "escape",
                "prompt": "x",
                "expected_output": "x",
                "assertions": [{"type": "contains", "value": "x"}],
            }
        )


def test_repository_discovery_failure(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="could not find"):
        Repository.discover(tmp_path)
