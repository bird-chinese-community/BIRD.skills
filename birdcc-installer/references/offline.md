# Offline and Enterprise Installation

Use this only when the normal registry route is unavailable.

## VS Code-like editors

Obtain approved VSIX artifacts from Marketplace, OpenVSX, a BIRD-LSP release, or the organization's
artifact store. Keep the two capabilities distinct:

- `bird2-lsp*.vsix` — language features;
- `vscode-bird2-conf*.vsix` — TextMate highlighting;
- `bird2-extension-pack*.vsix` — convenience pack.

Install explicitly:

```bash
code --install-extension ./bird2-lsp.vsix
code --install-extension ./vscode-bird2-conf.vsix
```

Use the equivalent CLI for VSCodium or another verified fork. Confirm installed IDs with
`code --list-extensions`.

## Neovim and Vim

Use a verified release archive for `BIRD.nvim` or `BIRD.vim`, check its published checksum, and
extract it into a native `pack/*/start/` directory. The runtime does not need the grammar
repository's development submodules.

Mirror `@birdcc/cli` and its npm dependencies into the approved internal registry when LSP or CLI
features are required.

## JetBrains

Unpack an approved `vscode-bird2-conf` VSIX and import the directory containing `package.json` from
**Editor → TextMate Bundles**. There is no verified native BIRD JetBrains plugin archive.

## Verify

- Open `.bird`, `.bird2`, `.bird3`, `bird.conf`, or `bird3.conf`.
- Confirm the editor reports `bird2` as the compatibility language/filetype.
- For LSP, inspect the BIRD2 LSP output or `:LspInfo`.
- Run `birdcc --help` and `birdcc lint <test-file> --json` when the CLI is installed.
