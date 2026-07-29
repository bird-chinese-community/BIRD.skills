# Troubleshooting Layers

## Baseline

```bash
uv run scripts/collect_diagnostics.py --root .
```

The collector reports platform, `birdcc`, `bird`, and `birdc` versions, project config names, and
bounded candidate config discovery. It does not contact the daemon or modify files.

## Layer map

| Layer | Evidence | Typical cause |
| --- | --- | --- |
| Project discovery | `birdcc init --dry-run --json` | wrong entry, fragment selected, ambiguous workspace |
| Static analysis | `birdcc lint --json` | parser, symbol, rule, or include-graph issue |
| Native parse | matching `bird -p -c` | version mismatch, include environment, permissions, generated inputs |
| Control socket | read-only `birdc show status/protocols/route` | daemon state, session, filter, or socket mismatch |
| Logs/core | narrow timestamped excerpt/stack | runtime or environment failure |
| Source | exact revision and call path | upstream bug or version-specific semantics |

Passing one layer does not prove the next.

## Symptom routes

- Cannot open config: verify the configured entry, working directory, containment, permissions,
  and service-unit arguments.
- Lint passes, parse fails: compare the `bird` major/minor version and the complete include
  environment.
- Parse passes, reload fails: preserve the reload error and compare live-state constraints; do not
  restart as the first diagnostic step.
- Routes missing: inspect protocol/channel state, import/export filters, table selection, and
  relevant routes with read-only `birdc`.
- Crash/assertion: identify binary build and symbols, capture a narrow backtrace, then use
  `bird-source-explorer`.

## Reporting

For each hypothesis provide:

1. supporting evidence;
2. contradicting or missing evidence;
3. one read-only falsifying check;
4. risk and rollback needs for a future fix.
