"""Metadata and marketplace synchronization tests."""

from __future__ import annotations

from datetime import date

import pytest
import tomlkit

from bird_skills_tooling.io import dump_json, load_json
from bird_skills_tooling.metadata import apply_changes, plan_metadata_sync
from bird_skills_tooling.repository import Repository
from bird_skills_tooling.validation import validate_repository


def test_clean_repository_validates(repository_copy: Repository) -> None:
    report = validate_repository(repository_copy)

    assert report.ok, report.issues


def test_sync_updates_all_versions_and_dates(repository_copy: Repository) -> None:
    changes = plan_metadata_sync(
        repository_copy,
        version="2.1.0",
        release_date=date(2026, 8, 1),
    )
    apply_changes(changes)

    assert all(
        skill.metadata.version == "2.1.0"
        and skill.metadata.date == "2026-08-01"
        and skill.plugin.version == "2.1.0"
        for skill in repository_copy.skills()
    )
    lock = tomlkit.parse((repository_copy.root / "uv.lock").read_text(encoding="utf-8"))
    editable = next(
        package for package in lock["package"] if package["name"] == "bird-skills-tooling"
    )
    assert editable["version"] == "2.1.0"
    assert load_json(repository_copy.root / "package.json")["description"] == (
        "Agent skills for BIRD projects, editor tooling, CI/CD, source research, "
        "and incident diagnosis."
    )
    assert validate_repository(repository_copy).ok


def test_marketplace_sync_removes_stale_and_refreshes_entries(
    repository_copy: Repository,
) -> None:
    path = repository_copy.root / ".cursor-plugin/marketplace.json"
    data = load_json(path)
    data["plugins"].append(
        {
            "name": "removed-skill",
            "description": "stale",
            "version": "0.0.1",
            "source": "./removed-skill",
        }
    )
    data["plugins"][0]["description"] = "stale"
    data["metadata"]["version"] = "9.8.7"
    path.write_text(dump_json(data), encoding="utf-8")

    changes = plan_metadata_sync(repository_copy)
    apply_changes(changes)
    synced = load_json(path)

    assert [plugin["name"] for plugin in synced["plugins"]] == [
        skill.name for skill in repository_copy.skills()
    ]
    assert synced["plugins"][0]["description"] == repository_copy.skills()[0].plugin.description
    assert synced["metadata"]["version"] == "1.1.0"


def test_sync_rejects_invalid_semver(repository_copy: Repository) -> None:
    with pytest.raises(ValueError, match="valid SemVer"):
        plan_metadata_sync(repository_copy, version="release-two")


def test_validation_reports_generated_drift(repository_copy: Repository) -> None:
    path = repository_copy.root / "package.json"
    data = load_json(path)
    data["version"] = "0.0.1"
    path.write_text(dump_json(data), encoding="utf-8")
    skill = repository_copy.skills()[0]
    case_with_fixture = next(case for case in skill.eval_suite.evals if case.files)
    fixture = skill.root / case_with_fixture.files[0]
    fixture.unlink()
    openai_path = skill.root / "agents/openai.yaml"
    openai_path.write_text(
        openai_path.read_text(encoding="utf-8").replace(f"${skill.name}", "$wrong-skill"),
        encoding="utf-8",
    )

    report = validate_repository(repository_copy)

    assert not report.ok
    assert any(issue.code == "generated-drift" for issue in report.issues)
    assert any(issue.code == "missing-fixture" for issue in report.issues)
    assert any(issue.code == "default-prompt" for issue in report.issues)
