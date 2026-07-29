# Editor Routing

Use `birdcc-installer` for exact installation and migration instructions.

- VS Code and compatible forks: install `birdcc.bird2-lsp` for language features and
  `birdcc.vscode-bird2-conf` for TextMate highlighting, or use the extension pack when available.
- Neovim: install `bird-chinese-community/BIRD.nvim` with `lazy = false`; the plugin handles
  BIRD 2/3 filetype detection but does not bundle an LSP client.
- Vim: install `bird-chinese-community/BIRD.vim`; it provides syntax and filetype support only.
- JetBrains: import the `vscode-bird2-conf` TextMate bundle. Do not claim a native
  `dev.birdcc.idea` plugin exists.

The `bird2` language/filetype identifier remains for compatibility across BIRD 2 and BIRD 3.
