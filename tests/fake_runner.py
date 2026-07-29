"""Minimal external eval runner used by integration tests."""

from __future__ import annotations

import sys


def main() -> None:
    """Echo the prompt plus a deterministic marker."""
    prompt = sys.stdin.read()
    sys.stdout.write(f"{prompt}\nRUNNER_OK\n")


if __name__ == "__main__":
    main()
