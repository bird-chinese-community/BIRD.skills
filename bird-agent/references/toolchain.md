# BIRD-LSP Toolchain

Read this reference for current `@birdcc` commands and boundaries.

## Components

| Component | Public entry | Purpose |
| --- | --- | --- |
| CLI | `@birdcc/cli`, binary `birdcc` | Project discovery, lint, format, and LSP startup |
| Parser | `@birdcc/parser` | Tree-sitter parsing and declarations |
| Core | `@birdcc/core` | Symbols, types, include graphs, and project detection |
| Linter | `@birdcc/linter` | Parser-backed static diagnostics |
| Formatter | `@birdcc/formatter` | `dprint` and builtin formatter engines |
| LSP | `@birdcc/lsp` | stdio language server |
| VS Code | `birdcc.bird2-lsp` | Bundled LSP client and editor features |

The packages are currently alpha/beta-stage. Verify `birdcc --help` before relying on exact flags
or output schemas. The current CLI does not expose a reliable `birdcc --version`; inspect the
installed `@birdcc/cli` package metadata when the exact package version matters.

## Install or run without a global package

Route installation questions to `birdcc-installer`. Useful non-global forms are:

```bash
npx -y @birdcc/cli@latest --help
pnpm --package=@birdcc/cli@latest dlx birdcc --help
```

For a project dependency:

```bash
pnpm add -D @birdcc/cli@latest
pnpm exec birdcc --help
```

## Discover

```bash
birdcc init . --dry-run --json
birdcc init . --write
```

The first command is read-only. The second creates a project configuration and therefore requires
approval. See [`project-config.md`](project-config.md).

## Lint

```bash
birdcc lint bird.conf
birdcc lint bird.conf --json
birdcc lint bird.conf --bird
birdcc lint bird.conf --include-max-depth 24 --include-max-files 512
```

Cross-file analysis is on by default. `--json` is shorthand for `--format json`. Current JSON
output is an object with a `diagnostics` array plus counts and elapsed time.

`--bird` adds native parse validation. The matching binary and complete include environment still
matter; static lint success is not deployment proof.

## Format

```bash
birdcc fmt bird.conf --check
birdcc fmt bird.conf --write
birdcc fmt bird.conf --check --engine builtin
birdcc fmt bird.conf --check --json
```

With neither `--check` nor `--write`, the current CLI behaves as a check. Use explicit `--check` in
automation and docs. Never combine `--check` and `--write`.

## Language server

```bash
birdcc lsp --stdio
```

This is the editor-neutral server entry. The VS Code extension bundles a server and can fall back
to `bird2-lsp.serverPath`; Vim and Neovim syntax plugins do not bundle the LSP.

## Failure interpretation

- Parser/linter error: inspect the referenced source and include graph.
- `bird -p` error only: compare BIRD binary version, include paths, permissions, and generated
  inputs.
- Formatter refusal in safe mode: fix parse errors first.
- No file selected: pass a concrete file or configure `main`/`workspaces`.
- Generic `.conf` ignored by the editor: add a canonical filename or project config rather than
  forcing all `.conf` files into BIRD mode.
