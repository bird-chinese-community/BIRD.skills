"""Evaluation planning and execution tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from bird_skills_tooling.evals import evaluation_plan, run_evaluations
from bird_skills_tooling.io import dump_json, load_json
from bird_skills_tooling.repository import Repository


def test_plan_hides_expectations_from_runner(repository_copy: Repository) -> None:
    plan = evaluation_plan(repository_copy)
    reviewer_plan = evaluation_plan(repository_copy, include_expectations=True)

    assert plan["cases"]
    assert all("expected_output" not in case for case in plan["cases"])
    assert all("assertions" not in case for case in plan["cases"])
    assert all("expected_output" in case for case in reviewer_plan["cases"])


def test_external_runner_and_artifact_assertion(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    skill = repository_copy.skills()[0]
    eval_path = skill.root / "evals/evals.json"
    data = load_json(eval_path)
    data["evals"] = [
        {
            "id": "runner",
            "name": "runner integration",
            "prompt": "Do the work",
            "expected_output": "A successful marker.",
            "assertions": [
                {
                    "type": "contains",
                    "value": "RUNNER_OK",
                    "target": "transcript.md",
                }
            ],
        }
    ]
    eval_path.write_text(dump_json(data), encoding="utf-8")
    repository = Repository(repository_copy.root)
    helper = Path(__file__).with_name("fake_runner.py")

    output, results = run_evaluations(
        repository,
        runner=f"{sys.executable} {helper}",
        output_directory=tmp_path / "run",
        skills={skill.name},
    )

    assert results[0].passed
    assert json.loads((output / "results.json").read_text(encoding="utf-8"))["passed"]
    request = json.loads(
        (output / skill.name / "runner" / "request.json").read_text(encoding="utf-8")
    )
    assert "expected_output" not in request
    assert "assertions" not in request


def test_timeout_retains_partial_runner_output(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    skill = repository_copy.skills()[0]
    eval_path = skill.root / "evals/evals.json"
    data = load_json(eval_path)
    data["evals"] = [
        {
            "id": "timeout",
            "name": "timeout",
            "prompt": "wait",
            "expected_output": "timeout",
            "assertions": [{"type": "contains", "value": "never"}],
        }
    ]
    eval_path.write_text(dump_json(data), encoding="utf-8")
    repository = Repository(repository_copy.root)
    command = (
        f"{sys.executable} -c 'import time; print(\"before-timeout\", flush=True); time.sleep(2)'"
    )

    output, results = run_evaluations(
        repository,
        runner=command,
        output_directory=tmp_path / "timeout-run",
        skills={skill.name},
        timeout=0.1,
    )

    assert results[0].timed_out
    assert "before-timeout" in (output / skill.name / "timeout" / "stdout.txt").read_text(
        encoding="utf-8"
    )
    assert (output / skill.name / "timeout" / "stderr.txt").is_file()


def test_invalid_runner_is_rejected_before_creating_output(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    output = tmp_path / "invalid-runner"

    with pytest.raises(ValueError, match="unsupported runner placeholders"):
        run_evaluations(
            repository_copy,
            runner="runner {expected_output}",
            output_directory=output,
        )

    assert not output.exists()


def test_empty_selection_is_rejected_before_creating_output(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    output = tmp_path / "empty-selection"

    with pytest.raises(ValueError, match="no evaluation cases matched"):
        run_evaluations(
            repository_copy,
            runner="runner",
            output_directory=output,
            case_ids={"missing/999"},
        )

    assert not output.exists()


def test_missing_runner_writes_diagnostic_artifacts(
    repository_copy: Repository,
    tmp_path: Path,
) -> None:
    skill = repository_copy.skills()[0]
    case = skill.eval_suite.evals[0]

    output, results = run_evaluations(
        repository_copy,
        runner="definitely-not-a-real-bird-skills-runner",
        output_directory=tmp_path / "missing-runner",
        case_ids={f"{skill.name}/{case.id}"},
    )
    case_directory = output / skill.name / str(case.id)

    assert not results[0].passed
    assert (case_directory / "stdout.txt").read_text(encoding="utf-8") == ""
    assert (case_directory / "stderr.txt").read_text(encoding="utf-8")
