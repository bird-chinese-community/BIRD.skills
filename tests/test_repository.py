"""Repository discovery and schema tests."""

from __future__ import annotations

from bird_skills_tooling.repository import Repository


def test_discovers_and_loads_all_skills(repository_copy: Repository) -> None:
    skills = repository_copy.skills()

    assert [skill.name for skill in skills] == [
        "bird-agent",
        "bird-source-explorer",
        "bird-troubleshooting",
        "birdcc-cicd",
        "birdcc-installer",
    ]
    assert all(skill.eval_suite.evals for skill in skills)


def test_normalizes_both_assertion_schemas(repository_copy: Repository) -> None:
    assertions = [
        assertion
        for skill in repository_copy.skills()
        for case in skill.eval_suite.evals
        for assertion in case.assertions
    ]

    assert assertions
    assert all(assertion.expected for assertion in assertions)
    assert all(assertion.target for assertion in assertions)
