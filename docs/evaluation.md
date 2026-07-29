# Evaluation architecture

The repository keeps evaluation cases in each skill's `evals/evals.json`. The Python tooling
normalizes the two historical assertion formats into one internal model, validates fixture paths,
and exposes a harness-neutral plan and runner protocol.

## Why Vieval is not a core dependency

[Vieval](https://github.com/vieval-dev/vieval/tree/a827c504827c45bbe4694443f77d3cf7879e719a)
was evaluated at commit `a827c504827c45bbe4694443f77d3cf7879e719a`. It provides a capable
TypeScript/Vitest-style task API,
provider registration, scheduling, retries, reports, and result comparison. Those capabilities are
useful once a project has a TypeScript task callback or a concrete model/executor adapter.

BIRD.skills currently publishes cross-harness prompts, fixtures, and artifact assertions. It does
not own a Codex, Claude, Copilot, Cursor, or Kimi execution adapter. Adding Vieval now would introduce
a second runtime without solving that missing boundary, and would couple portable eval fixtures to
one orchestration API.

The local Python layer therefore owns deterministic discovery, schema normalization, filtering,
concurrency, timeouts, artifact layout, and assertions. An external harness owns Agent execution.
A future Vieval adapter can consume `bird-skills eval plan` or invoke the same runner protocol
without changing `evals/evals.json`. Reconsider direct integration when a maintained TypeScript
executor is used in CI and Vieval's reports or model matrices replace enough local behavior to
justify the runtime.

## Commands

```bash
# Validate repository and eval invariants
uv run bird-skills check

# List canonical IDs such as bird-agent/1
uv run bird-skills eval list

# Export runner-safe requests; expected answers are excluded
uv run bird-skills eval plan --output .bird-skills/eval-plan.json

# Review expectations locally; do not pass this output to an Agent runner
uv run bird-skills eval plan \
  --include-expectations \
  --output .bird-skills/eval-review.json
```

Filters are repeatable:

```bash
uv run bird-skills eval plan \
  --skill bird-agent \
  --case bird-agent/1
```

## Runner protocol

`eval run` accepts an explicit command template. It parses the command with `shlex` and invokes it
without a shell. Supported placeholders are:

- `{request}`: JSON request path
- `{output_dir}`: case artifact directory
- `{repo}`: repository root
- `{skill}`: skill name
- `{case_id}`: canonical `skill/id`
- `{prompt_file}`: UTF-8 prompt file

The prompt is also sent on standard input. The request contains the case ID, skill, name, prompt,
and fixture paths, but never `expected_output` or assertions.

```bash
uv run bird-skills eval run \
  --runner 'my-agent-runner --request {request} --output {output_dir}' \
  --jobs 4 \
  --timeout 300
```

The runner should write the requested `transcript.md` or `workflow.md` into `{output_dir}`. For a
single-target case, stdout is used as that artifact only when the runner did not create it. stdout,
stderr, request, prompt, and structured results are retained under
`.bird-skills/evals/<run-id>/`.

Runner requests and expectations are deliberately separated to prevent answer leakage. Artifact
assertions run only after the external process exits.
