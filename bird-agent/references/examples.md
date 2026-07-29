# BIRD Task Patterns

## Unknown project shape

1. Run `detect_bird_context.py`.
2. If discovery is ambiguous, run `birdcc init . --dry-run --json`.
3. Explain the selected candidate, ignored fragments, and confidence.
4. Offer to create `bird.config.json`; do not write it without approval.

## Cross-file diagnostic

1. Identify the configured `main` entry and include roots.
2. Run `birdcc lint <main> --json`; cross-file analysis is enabled by default.
3. Attribute each diagnostic to its actual URI rather than the entry file that imported it.
4. If limits are reached, raise `--include-max-depth` or `--include-max-files` only enough for the
   observed graph.

## Formatting request

1. Run `birdcc fmt <file> --check`.
2. Show the proposed change.
3. After explicit approval, run `--write`.
4. Re-run lint and native validation.

## BIRD 2 and BIRD 3 repository

1. Model independent routers with `workspaces` or pass each entry explicitly.
2. Use the matching BIRD 2 or BIRD 3 binary for each native parse check.
3. Treat the shared `bird2` editor filetype as a compatibility identifier, not a version
   selection mechanism.

## Legacy BIRD 1

1. Explain that the modern toolchain targets BIRD 2/3.
2. Use lint and formatting only as best-effort assistance.
3. Configure `bird.binaryPath` or `bird.validateCommand` for the real BIRD 1 binary.
4. Do not invent a `--target` or `--bird-version` CLI option.

## Unexpected runtime behavior

1. Confirm static lint and `bird -p` results.
2. Route operational symptoms to `bird-troubleshooting`.
3. Route implementation questions to `bird-source-explorer`.
