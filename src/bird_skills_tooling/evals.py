"""Harness-neutral evaluation planning, execution, and artifact assertions."""

from __future__ import annotations

import json
import shlex
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from string import Formatter
from typing import Any
from uuid import uuid4

from bird_skills_tooling.io import atomic_write, dump_json
from bird_skills_tooling.models import (
    AssertionKind,
    AssertionResult,
    CaseResult,
    EvalCase,
)
from bird_skills_tooling.repository import Repository, Skill

ALLOWED_RUNNER_FIELDS = {
    "request",
    "output_dir",
    "repo",
    "skill",
    "case_id",
    "prompt_file",
}


def select_cases(
    repository: Repository,
    *,
    skills: set[str] | None = None,
    case_ids: set[str] | None = None,
) -> list[tuple[Skill, EvalCase]]:
    """Select cases deterministically using optional skill and canonical case filters."""
    selected: list[tuple[Skill, EvalCase]] = []
    for skill in repository.skills():
        if skills and skill.name not in skills:
            continue
        for case in skill.eval_suite.evals:
            canonical_id = f"{skill.name}/{case.id}"
            if case_ids and canonical_id not in case_ids:
                continue
            selected.append((skill, case))
    return selected


def case_request(
    repository: Repository,
    skill: Skill,
    case: EvalCase,
    *,
    include_expectations: bool = False,
) -> dict[str, Any]:
    """Build the stable runner request, excluding evaluator expectations by default."""
    request: dict[str, Any] = {
        "case_id": f"{skill.name}/{case.id}",
        "skill": skill.name,
        "name": case.name,
        "prompt": case.prompt,
        "files": [
            str((skill.root / relative_path).relative_to(repository.root))
            for relative_path in case.files
        ],
    }
    if include_expectations:
        request["expected_output"] = case.expected_output
        request["assertions"] = [assertion.model_dump(mode="json") for assertion in case.assertions]
    return request


def evaluation_plan(
    repository: Repository,
    *,
    skills: set[str] | None = None,
    case_ids: set[str] | None = None,
    include_expectations: bool = False,
) -> dict[str, Any]:
    """Build a portable plan for an external agent harness."""
    selected = select_cases(repository, skills=skills, case_ids=case_ids)
    if (skills or case_ids) and not selected:
        msg = "no evaluation cases matched the supplied filters"
        raise ValueError(msg)
    cases = [
        case_request(repository, skill, case, include_expectations=include_expectations)
        for skill, case in selected
    ]
    return {"schema_version": 1, "repository": str(repository.root), "cases": cases}


def assert_case(case: EvalCase, output_directory: Path) -> list[AssertionResult]:
    """Evaluate one case's artifact assertions."""
    results: list[AssertionResult] = []
    for index, assertion in enumerate(case.assertions, start=1):
        artifact = output_directory / assertion.target
        name = assertion.name or f"assertion-{index}"
        if not artifact.is_file():
            results.append(
                AssertionResult(
                    name=name,
                    kind=assertion.kind,
                    target=assertion.target,
                    passed=False,
                    message=f"missing artifact: {assertion.target}",
                )
            )
            continue
        content = artifact.read_text(encoding="utf-8", errors="replace")
        if assertion.kind is AssertionKind.CONTAINS:
            passed = all(expected in content for expected in assertion.expected)
        else:
            passed = any(expected in content for expected in assertion.expected)
        results.append(
            AssertionResult(
                name=name,
                kind=assertion.kind,
                target=assertion.target,
                passed=passed,
                message="passed" if passed else "expected content was not found",
            )
        )
    return results


def _runner_argv(template: str, values: dict[str, str]) -> list[str]:
    fields = {
        field_name for _, field_name, _, _ in Formatter().parse(template) if field_name is not None
    }
    unsupported = fields - ALLOWED_RUNNER_FIELDS
    if unsupported:
        msg = f"unsupported runner placeholders: {', '.join(sorted(unsupported))}"
        raise ValueError(msg)
    parts = [part.format_map(values) for part in shlex.split(template)]
    if not parts:
        msg = "runner command must not be empty"
        raise ValueError(msg)
    return parts


def _timeout_output(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _run_case(
    repository: Repository,
    skill: Skill,
    case: EvalCase,
    *,
    runner: str,
    run_root: Path,
    timeout: float,
) -> CaseResult:
    canonical_id = f"{skill.name}/{case.id}"
    case_directory = run_root / skill.name / str(case.id)
    case_directory.mkdir(parents=True, exist_ok=True)
    request = case_request(repository, skill, case)
    request_path = case_directory / "request.json"
    prompt_path = case_directory / "prompt.txt"
    atomic_write(request_path, dump_json(request))
    atomic_write(prompt_path, case.prompt + "\n")
    values = {
        "request": str(request_path),
        "output_dir": str(case_directory),
        "repo": str(repository.root),
        "skill": skill.name,
        "case_id": canonical_id,
        "prompt_file": str(prompt_path),
    }
    try:
        completed = subprocess.run(  # noqa: S603
            _runner_argv(runner, values),
            cwd=repository.root,
            input=case.prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = _timeout_output(exc.stdout)
        stderr = _timeout_output(exc.stderr)
        atomic_write(case_directory / "stdout.txt", stdout)
        atomic_write(
            case_directory / "stderr.txt",
            stderr or f"runner timed out after {timeout:g}s\n",
        )
        return CaseResult(
            case_id=canonical_id,
            returncode=None,
            timed_out=True,
            passed=False,
            output_directory=str(case_directory),
            assertions=[],
            error=f"runner timed out after {timeout:g}s",
        )
    except OSError as exc:
        atomic_write(case_directory / "stdout.txt", "")
        atomic_write(case_directory / "stderr.txt", f"{exc}\n")
        return CaseResult(
            case_id=canonical_id,
            returncode=None,
            passed=False,
            output_directory=str(case_directory),
            assertions=[],
            error=str(exc),
        )
    atomic_write(case_directory / "stdout.txt", completed.stdout)
    atomic_write(case_directory / "stderr.txt", completed.stderr)
    targets = {assertion.target for assertion in case.assertions}
    if len(targets) == 1:
        target = case_directory / next(iter(targets))
        if not target.exists():
            atomic_write(target, completed.stdout)
    assertions = assert_case(case, case_directory)
    return CaseResult(
        case_id=canonical_id,
        returncode=completed.returncode,
        passed=completed.returncode == 0 and all(result.passed for result in assertions),
        output_directory=str(case_directory),
        assertions=assertions,
    )


def run_evaluations(
    repository: Repository,
    *,
    runner: str,
    output_directory: Path | None = None,
    skills: set[str] | None = None,
    case_ids: set[str] | None = None,
    jobs: int = 1,
    timeout: float = 300,
) -> tuple[Path, list[CaseResult]]:
    """Run cases concurrently through a user-supplied, shell-free command template."""
    if jobs < 1:
        msg = "jobs must be at least 1"
        raise ValueError(msg)
    _runner_argv(runner, dict.fromkeys(ALLOWED_RUNNER_FIELDS, "value"))
    selected = select_cases(repository, skills=skills, case_ids=case_ids)
    if not selected:
        msg = "no evaluation cases matched the supplied filters"
        raise ValueError(msg)
    timestamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{timestamp}-{uuid4().hex[:8]}"
    run_root = (output_directory or repository.root / ".bird-skills/evals" / run_id).resolve()
    run_root.mkdir(parents=True, exist_ok=True)
    results: list[CaseResult] = []
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        futures = {
            executor.submit(
                _run_case,
                repository,
                skill,
                case,
                runner=runner,
                run_root=run_root,
                timeout=timeout,
            ): f"{skill.name}/{case.id}"
            for skill, case in selected
        }
        for future in as_completed(futures):
            results.append(future.result())
    results.sort(key=lambda result: result.case_id)
    summary = {
        "schema_version": 1,
        "passed": all(result.passed for result in results),
        "results": [result.model_dump(mode="json") for result in results],
    }
    atomic_write(
        run_root / "results.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )
    return run_root, results
