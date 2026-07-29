# CI/CD Routing

Use `birdcc-cicd` for complete workflows.

`setup-birdcc` prepares the runner but does not implicitly install a global `birdcc` binary. In a
config-only repository, run the CLI ephemerally:

```yaml
- id: setup
  uses: bird-chinese-community/setup-birdcc@v1.0.0
  with:
    bird-version: "2"
    install-dependencies: "false"
    cache-turbo: "false"
- run: pnpm --package=@birdcc/cli@latest dlx birdcc fmt bird.conf --check
- run: pnpm --package=@birdcc/cli@latest dlx birdcc lint bird.conf --bird
  env:
    BIRD_BIN: ${{ steps.setup.outputs.bird-bin }}
```

When the repository declares `@birdcc/cli` as a dev dependency, use its locked package manager
command instead, such as `pnpm exec birdcc`.
