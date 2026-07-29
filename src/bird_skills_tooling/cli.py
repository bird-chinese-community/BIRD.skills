"""Typer command-line interface for BIRD Agent Skills maintenance."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Annotated

import typer

from bird_skills_tooling.evals import evaluation_plan, run_evaluations, select_cases
from bird_skills_tooling.io import atomic_write
from bird_skills_tooling.linking import link_skills
from bird_skills_tooling.marketplaces import plan_marketplace_sync
from bird_skills_tooling.metadata import apply_changes, plan_metadata_sync, project_version
from bird_skills_tooling.repository import Repository
from bird_skills_tooling.validation import validate_repository

app = typer.Typer(no_args_is_help=True, help="Maintain BIRD Agent Skills repositories.")
skills_app = typer.Typer(no_args_is_help=True, help="Discover and link skills.")
metadata_app = typer.Typer(no_args_is_help=True, help="Synchronize release metadata.")
marketplace_app = typer.Typer(no_args_is_help=True, help="Synchronize marketplace catalogs.")
eval_app = typer.Typer(no_args_is_help=True, help="Plan and run harness-neutral evaluations.")
app.add_typer(skills_app, name="skills")
app.add_typer(metadata_app, name="metadata")
app.add_typer(marketplace_app, name="marketplace")
app.add_typer(eval_app, name="eval")

RootOption = Annotated[
    Path | None,
    typer.Option(
        "--root", help="Repository root; discovered from the current directory by default."
    ),
]


def _repository(root: Path | None) -> Repository:
    return Repository(root) if root is not None else Repository.discover()


def _emit(value: object) -> None:
    typer.echo(json.dumps(value, ensure_ascii=False, indent=2))


def _fail(message: str, *, code: int = 1) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(code)


@skills_app.command("list")
def list_skills(root: RootOption = None) -> None:
    """List discovered skill names and paths."""
    repository = _repository(root)
    _emit(
        {
            "skills": [
                {"name": skill.name, "path": str(skill.root.relative_to(repository.root))}
                for skill in repository.skills()
            ]
        }
    )


@skills_app.command("link")
def link(
    root: RootOption = None,
    target: Annotated[list[Path] | None, typer.Option("--target")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Safely symlink skills into one or more local skill directories."""
    repository = _repository(root)
    try:
        links = link_skills(repository, targets=target, dry_run=dry_run)
    except FileExistsError as exc:
        _fail(str(exc))
    _emit(
        {
            "dry_run": dry_run,
            "links": [
                {"source": str(source), "destination": str(destination)}
                for source, destination in links
            ],
        }
    )


@metadata_app.command("sync")
def metadata_sync(
    root: RootOption = None,
    version: Annotated[str | None, typer.Option("--version")] = None,
    release_date: Annotated[
        str | None,
        typer.Option("--date", help="Release date as YYYY-MM-DD."),
    ] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Synchronize all release metadata and marketplace entries."""
    repository = _repository(root)
    try:
        parsed_date = date.fromisoformat(release_date) if release_date else None
    except ValueError:
        _fail("--date must use YYYY-MM-DD")
    try:
        changes = plan_metadata_sync(repository, version=version, release_date=parsed_date)
    except ValueError as exc:
        _fail(str(exc))
    changed = [change.path for change in changes if change.changed]
    if not dry_run:
        apply_changes(changes)
    _emit(
        {
            "dry_run": dry_run,
            "changed": [str(path.relative_to(repository.root)) for path in changed],
        }
    )


@metadata_app.command("check")
@app.command("check")
def check(root: RootOption = None) -> None:
    """Validate schemas, generated manifests, references, versions, and eval fixtures."""
    report = validate_repository(_repository(root))
    _emit(report.model_dump(mode="json"))
    if not report.ok:
        raise typer.Exit(1)


@marketplace_app.command("sync")
def marketplace_sync(
    root: RootOption = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """Add, remove, and refresh every platform marketplace entry."""
    repository = _repository(root)
    changes = plan_marketplace_sync(repository, version=project_version(repository))
    changed = [change.path for change in changes if change.changed]
    if not dry_run:
        apply_changes(changes)
    _emit(
        {
            "dry_run": dry_run,
            "changed": [str(path.relative_to(repository.root)) for path in changed],
        }
    )


@marketplace_app.command("check")
def marketplace_check(root: RootOption = None) -> None:
    """Exit non-zero when a marketplace differs from generated content."""
    repository = _repository(root)
    changes = plan_marketplace_sync(repository, version=project_version(repository))
    changed = [
        str(change.path.relative_to(repository.root)) for change in changes if change.changed
    ]
    _emit({"ok": not changed, "changed": changed})
    if changed:
        raise typer.Exit(1)


@eval_app.command("list")
def eval_list(
    root: RootOption = None,
    skill: Annotated[list[str] | None, typer.Option("--skill")] = None,
) -> None:
    """List canonical evaluation case IDs."""
    repository = _repository(root)
    cases = select_cases(repository, skills=set(skill) if skill else None)
    if skill and not cases:
        _fail("no evaluation cases matched the supplied filters")
    _emit({"cases": [{"id": f"{item.name}/{case.id}", "name": case.name} for item, case in cases]})


@eval_app.command("validate")
def eval_validate(root: RootOption = None) -> None:
    """Validate evaluation schemas, unique IDs, fixture paths, and assertions."""
    repository = _repository(root)
    report = validate_repository(repository)
    eval_issues = [
        issue
        for issue in report.issues
        if issue.code in {"schema", "eval-name", "missing-fixture"} or "/evals/" in issue.path
    ]
    skills = repository.skills()
    _emit(
        {
            "ok": not eval_issues,
            "skills": len(skills),
            "cases": sum(len(skill.eval_suite.evals) for skill in skills),
            "issues": [issue.model_dump(mode="json") for issue in eval_issues],
        }
    )
    if eval_issues:
        raise typer.Exit(1)


@eval_app.command("plan")
def eval_plan(
    root: RootOption = None,
    skill: Annotated[list[str] | None, typer.Option("--skill")] = None,
    case: Annotated[list[str] | None, typer.Option("--case")] = None,
    output: Annotated[Path | None, typer.Option("--output")] = None,
    include_expectations: Annotated[
        bool,
        typer.Option(
            "--include-expectations", help="For reviewers only; never send to the runner."
        ),
    ] = False,
) -> None:
    """Create a stable plan for an external Agent evaluation harness."""
    try:
        plan = evaluation_plan(
            _repository(root),
            skills=set(skill) if skill else None,
            case_ids=set(case) if case else None,
            include_expectations=include_expectations,
        )
    except ValueError as exc:
        _fail(str(exc))
    rendered = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    if output is None:
        typer.echo(rendered, nl=False)
    else:
        atomic_write(output.resolve(), rendered)
        _emit({"output": str(output.resolve()), "cases": len(plan["cases"])})


@eval_app.command("run")
def eval_run(
    runner: Annotated[
        str,
        typer.Option(
            "--runner",
            help="Command template; supports {request}, {output_dir}, {repo}, {skill}, "
            "{case_id}, and {prompt_file}.",
        ),
    ],
    root: RootOption = None,
    skill: Annotated[list[str] | None, typer.Option("--skill")] = None,
    case: Annotated[list[str] | None, typer.Option("--case")] = None,
    output: Annotated[Path | None, typer.Option("--output")] = None,
    jobs: Annotated[int, typer.Option("--jobs", min=1)] = 1,
    timeout: Annotated[float, typer.Option("--timeout", min=0.1)] = 300,
) -> None:
    """Execute evals with an explicit external Agent runner and assert artifacts."""
    repository = _repository(root)
    try:
        run_root, results = run_evaluations(
            repository,
            runner=runner,
            output_directory=output,
            skills=set(skill) if skill else None,
            case_ids=set(case) if case else None,
            jobs=jobs,
            timeout=timeout,
        )
    except ValueError as exc:
        _fail(str(exc))
    passed = all(result.passed for result in results)
    _emit(
        {
            "passed": passed,
            "output": str(run_root),
            "results": [result.model_dump(mode="json") for result in results],
        }
    )
    if not passed:
        raise typer.Exit(1)


def main() -> None:
    """Run the command-line application."""
    app()


if __name__ == "__main__":
    main()
