# `birdcc` CLI Installation

`@birdcc/cli` exposes the `birdcc` binary. Prefer a project-local or ephemeral install when the
user does not need a global command.

## Ephemeral

```bash
npx -y @birdcc/cli@latest --help
pnpm --package=@birdcc/cli@latest dlx birdcc --help
```

For pnpm, `--package` selects the package and `birdcc` names its executable. Do not insert a second
`birdcc` argument after `pnpm dlx @birdcc/cli@latest`.

## Project-local

Use the repository's existing package manager and lockfile:

```bash
pnpm add -D @birdcc/cli@latest
pnpm exec birdcc --help
```

Equivalent npm:

```bash
npm install -D @birdcc/cli@latest
npx birdcc --help
```

## Global

Use only when the user wants a machine-wide command:

```bash
npm install -g @birdcc/cli@latest
birdcc --help
```

pnpm and Bun global forms are also supported when their global binary directory is configured:

```bash
pnpm add -g @birdcc/cli@latest
bun add -g @birdcc/cli@latest
```

## Verify

```bash
birdcc --help
birdcc init . --dry-run --json
birdcc lint bird.conf --json
birdcc fmt bird.conf --check
birdcc lsp --stdio
```

`birdcc init --dry-run` is the read-only project detector. `birdcc init --write` creates
`bird.config.json` and requires approval.

The current CLI does not expose a reliable `birdcc --version` output. When the exact installed
version matters, inspect the package manager's installed metadata, such as
`npm list -g @birdcc/cli --depth=0`, rather than treating empty `--version` output as a broken
installation.

The toolchain targets BIRD 2 and BIRD 3. Treat BIRD 1 as best-effort and validate it with the
actual legacy binary.
