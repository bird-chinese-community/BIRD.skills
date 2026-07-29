# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///

"""Check whether the birdcc CLI is installed without modifying the system."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def package_version(executable: str) -> str | None:
    """Read @birdcc/cli's package version near its resolved Node.js entry point."""
    try:
        resolved = Path(executable).resolve(strict=True)
    except OSError:
        return None

    for parent in (resolved.parent, *list(resolved.parents)[:6]):
        package_json = parent / "package.json"
        if not package_json.is_file():
            continue
        try:
            package = json.loads(package_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if package.get("name") == "@birdcc/cli" and isinstance(
            package.get("version"), str
        ):
            return package["version"]
    return None


def check_executable(name: str) -> dict[str, object]:
    """Check whether an executable is on PATH and whether its help command works."""
    path = shutil.which(name)
    if not path:
        return {
            "installed": False,
            "command_available": False,
            "version": None,
            "version_source": None,
            "path": None,
        }
    version = package_version(path)
    try:
        result = subprocess.run(
            [path, "--help"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        command_available = result.returncode == 0
    except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError):
        command_available = False
    return {
        "installed": True,
        "command_available": command_available,
        "version": version,
        "version_source": "package.json" if version else None,
        "path": path,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check whether the birdcc CLI is installed."
    )
    args = parser.parse_args(argv)

    result = {"birdcc": check_executable("birdcc")}

    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
