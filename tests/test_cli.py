"""CLI smoke tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from typer.testing import CliRunner

from bird_skills_tooling.cli import app
from bird_skills_tooling.io import dump_json, load_json
from bird_skills_tooling.repository import Repository

runner = CliRunner()


def test_skills_list_json(repository_copy: Repository) -> None:
    result = runner.invoke(app, ["skills", "list", "--root", str(repository_copy.root)])

    assert result.exit_code == 0, result.output
    assert len(json.loads(result.output)["skills"]) == 5


def test_check_reports_success(repository_copy: Repository) -> None:
    result = runner.invoke(app, ["check", "--root", str(repository_copy.root)])

    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["ok"] is True


def test_metadata_and_marketplace_commands(repository_copy: Repository) -> None:
    root = str(repository_copy.root)

    metadata = runner.invoke(
        app,
        ["metadata", "sync", "--root", root, "--version", "2.0.0", "--dry-run"],
    )
    marketplace = runner.invoke(app, ["marketplace", "check", "--root", root])
    marketplace_sync = runner.invoke(
        app,
        ["marketplace", "sync", "--root", root, "--dry-run"],
    )

    assert metadata.exit_code == 0, metadata.output
    assert marketplace.exit_code == 0, marketplace.output
    assert marketplace_sync.exit_code == 0, marketplace_sync.output
    assert json.loads(marketplace.output)["ok"] is True


def test_eval_commands(repository_copy: Repository, tmp_path: Path) -> None:
    root = str(repository_copy.root)
    output = tmp_path / "plan.json"

    listed = runner.invoke(app, ["eval", "list", "--root", root, "--skill", "bird-agent"])
    validated = runner.invoke(app, ["eval", "validate", "--root", root])
    planned = runner.invoke(
        app,
        ["eval", "plan", "--root", root, "--output", str(output), "--skill", "bird-agent"],
    )

    assert listed.exit_code == 0, listed.output
    assert validated.exit_code == 0, validated.output
    assert planned.exit_code == 0, planned.output
    assert json.loads(validated.output)["ok"] is True
    assert json.loads(output.read_text(encoding="utf-8"))["cases"]


def test_eval_filters_reject_empty_selection(repository_copy: Repository) -> None:
    root = str(repository_copy.root)

    listed = runner.invoke(app, ["eval", "list", "--root", root, "--skill", "missing"])
    planned = runner.invoke(app, ["eval", "plan", "--root", root, "--case", "missing/999"])

    assert listed.exit_code == 1
    assert planned.exit_code == 1
    assert "no evaluation cases matched" in listed.output
    assert "no evaluation cases matched" in planned.output


def test_link_dry_run_command(repository_copy: Repository, tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "skills",
            "link",
            "--root",
            str(repository_copy.root),
            "--target",
            str(tmp_path / "links"),
            "--dry-run",
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["dry_run"] is True


def test_metadata_rejects_invalid_date(repository_copy: Repository) -> None:
    result = runner.invoke(
        app,
        [
            "metadata",
            "sync",
            "--root",
            str(repository_copy.root),
            "--date",
            "29-07-2026",
        ],
    )

    assert result.exit_code == 1
    assert "--date must use YYYY-MM-DD" in result.output


def test_metadata_rejects_invalid_version(repository_copy: Repository) -> None:
    result = runner.invoke(
        app,
        [
            "metadata",
            "sync",
            "--root",
            str(repository_copy.root),
            "--version",
            "release-two",
        ],
    )

    assert result.exit_code == 1
    assert "version must be valid SemVer" in result.output


def test_eval_run_command(repository_copy: Repository, tmp_path: Path) -> None:
    skill = repository_copy.skills()[0]
    eval_path = skill.root / "evals/evals.json"
    data = load_json(eval_path)
    data["evals"] = [
        {
            "id": "cli",
            "name": "CLI runner",
            "prompt": "Run from CLI",
            "expected_output": "marker",
            "assertions": [{"type": "contains", "value": "RUNNER_OK"}],
        }
    ]
    eval_path.write_text(dump_json(data), encoding="utf-8")
    helper = Path(__file__).with_name("fake_runner.py")

    result = runner.invoke(
        app,
        [
            "eval",
            "run",
            "--root",
            str(repository_copy.root),
            "--runner",
            f"{sys.executable} {helper}",
            "--skill",
            skill.name,
            "--output",
            str(tmp_path / "eval-run"),
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["passed"] is True


def test_eval_run_rejects_empty_selection(repository_copy: Repository) -> None:
    result = runner.invoke(
        app,
        [
            "eval",
            "run",
            "--root",
            str(repository_copy.root),
            "--runner",
            "unused",
            "--case",
            "missing/999",
        ],
    )

    assert result.exit_code == 1
    assert "no evaluation cases matched" in result.output
