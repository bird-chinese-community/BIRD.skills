"""Validated repository and evaluation models."""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    """Base model that rejects unknown fields."""

    model_config = ConfigDict(extra="forbid")


class RequirementSet(StrictModel):
    """Executable requirements declared by a skill."""

    bins: list[str] = Field(default_factory=list)


class SkillMetadata(StrictModel):
    """Schema for ``metadata.json``."""

    name: str
    version: str
    organization: str
    date: str
    abstract: str
    license: str
    references: list[str]
    requires: RequirementSet


class SkillPlugin(StrictModel):
    """Fields consumed from a skill-level ``plugin.json``."""

    model_config = ConfigDict(extra="allow")

    name: str
    description: str
    version: str
    license: str


class AssertionKind(StrEnum):
    """Normalized artifact assertion kinds."""

    CONTAINS = "contains"
    CONTAINS_ANY = "contains_any"


class EvalAssertion(BaseModel):
    """One normalized assertion against an evaluation artifact."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    description: str | None = None
    kind: AssertionKind
    target: str = "transcript.md"
    expected: list[str]

    @model_validator(mode="before")
    @classmethod
    def normalize_legacy_shape(cls, value: Any) -> Any:  # noqa: ANN401
        """Normalize both historical assertion schemas."""
        if not isinstance(value, dict):
            return value

        data = dict(value)
        check = data.pop("check", None)
        assertion_type = data.pop("type", None)

        if check == "file_contains" or assertion_type == "contains":
            data["kind"] = AssertionKind.CONTAINS
        elif check == "file_contains_any":
            data["kind"] = AssertionKind.CONTAINS_ANY
        elif "kind" not in data:
            msg = f"unsupported assertion shape: {value}"
            raise ValueError(msg)

        expected = data.get("expected", data.pop("value", None))
        if isinstance(expected, str):
            data["expected"] = [expected]
        elif isinstance(expected, list):
            data["expected"] = expected
        else:
            msg = "assertion expected/value must be a string or list of strings"
            raise ValueError(msg)

        return data

    @field_validator("target")
    @classmethod
    def validate_target(cls, value: str) -> str:
        """Reject paths that can escape a case artifact directory."""
        candidate = Path(value)
        if candidate.is_absolute() or ".." in candidate.parts:
            msg = "assertion target must be a safe relative path"
            raise ValueError(msg)
        return value


class EvalCase(StrictModel):
    """One evaluation case."""

    id: int | str
    name: str
    prompt: str
    expected_output: str
    files: list[str] = Field(default_factory=list)
    assertions: list[EvalAssertion]

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: int | str) -> int | str:
        """Require an ID that is safe as one artifact-directory component."""
        text = str(value)
        if (
            not text
            or text in {".", ".."}
            or any(
                character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
                for character in text
            )
        ):
            msg = f"eval ID must be path-safe: {value}"
            raise ValueError(msg)
        return value

    @field_validator("files")
    @classmethod
    def validate_files(cls, values: list[str]) -> list[str]:
        """Reject fixture paths that escape a skill directory."""
        for value in values:
            candidate = Path(value)
            if candidate.is_absolute() or ".." in candidate.parts:
                msg = f"eval fixture must be a safe relative path: {value}"
                raise ValueError(msg)
        return values


class EvalSuite(StrictModel):
    """One skill's evaluation suite."""

    skill_name: str
    evals: list[EvalCase]

    @model_validator(mode="after")
    def unique_cases(self) -> EvalSuite:
        """Require stable unique case IDs and names."""
        ids = [str(case.id) for case in self.evals]
        names = [case.name for case in self.evals]
        if len(ids) != len(set(ids)):
            msg = f"duplicate eval IDs in {self.skill_name}"
            raise ValueError(msg)
        if len(names) != len(set(names)):
            msg = f"duplicate eval names in {self.skill_name}"
            raise ValueError(msg)
        return self


class ValidationIssue(StrictModel):
    """One actionable repository validation issue."""

    code: str
    path: str
    message: str


class ValidationReport(StrictModel):
    """Structured validation result."""

    ok: bool
    issues: list[ValidationIssue] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)


class Change(StrictModel):
    """One planned file replacement."""

    path: Path
    before: str
    after: str

    @property
    def changed(self) -> bool:
        """Return whether the replacement changes content."""
        return self.before != self.after


class AssertionResult(StrictModel):
    """Result of evaluating one artifact assertion."""

    name: str
    kind: AssertionKind
    target: str
    passed: bool
    message: str


class CaseResult(StrictModel):
    """Execution and assertion result for one eval case."""

    case_id: str
    returncode: int | None
    timed_out: bool = False
    passed: bool
    output_directory: str
    assertions: list[AssertionResult]
    error: str | None = None
