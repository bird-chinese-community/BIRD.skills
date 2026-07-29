"""Safe file and serialization helpers."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

JSON_LINE_LENGTH = 100


def load_json(path: Path) -> Any:  # noqa: ANN401
    """Load UTF-8 JSON from *path*."""
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(value: Any) -> str:  # noqa: ANN401
    """Serialize a value using the repository's stable JSON format."""
    return "\n".join(_render_json(value, indent=0, prefix_length=0)) + "\n"


def _render_json(value: Any, *, indent: int, prefix_length: int) -> list[str]:  # noqa: ANN401
    padding = " " * indent
    if isinstance(value, dict):
        lines = [f"{padding}{{"]
        items = list(value.items())
        for index, (key, child_value) in enumerate(items):
            key_prefix = f"{' ' * (indent + 2)}{json.dumps(key, ensure_ascii=False)}: "
            child_lines = _render_json(
                child_value,
                indent=indent + 2,
                prefix_length=len(key_prefix),
            )
            child_lines[0] = key_prefix + child_lines[0][indent + 2 :]
            if index < len(items) - 1:
                child_lines[-1] += ","
            lines.extend(child_lines)
        lines.append(f"{padding}}}")
        return lines
    if isinstance(value, list):
        if not value:
            return [f"{padding}[]"]
        if all(not isinstance(item, (dict, list)) for item in value):
            compact = json.dumps(value, ensure_ascii=False)
            if prefix_length + len(compact) <= JSON_LINE_LENGTH:
                return [f"{padding}{compact}"]
        lines = [f"{padding}["]
        for index, child_value in enumerate(value):
            child_lines = _render_json(
                child_value,
                indent=indent + 2,
                prefix_length=indent + 2,
            )
            if index < len(value) - 1:
                child_lines[-1] += ","
            lines.extend(child_lines)
        lines.append(f"{padding}]")
        return lines
    return [f"{padding}{json.dumps(value, ensure_ascii=False)}"]


def atomic_write(path: Path, content: str) -> None:
    """Atomically replace *path* with UTF-8 *content*."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        temporary_path.replace(path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def ensure_relative_path(value: str, *, field: str) -> Path:
    """Return a safe repository-relative path or raise ``ValueError``."""
    candidate = Path(value)
    if candidate.is_absolute() or ".." in candidate.parts:
        msg = f"{field} must be a repository-relative path without '..': {value}"
        raise ValueError(msg)
    return candidate


def is_within(path: Path, root: Path) -> bool:
    """Return whether *path* resolves inside *root*."""
    try:
        path.resolve().relative_to(root.resolve())
    except OSError, ValueError:
        return False
    return True
