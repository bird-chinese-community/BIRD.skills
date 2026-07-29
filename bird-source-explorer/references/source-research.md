# BIRD Source Research

## Establish revision

In a local checkout:

```bash
git status --short --branch
git rev-parse HEAD
git describe --tags --always
```

Do not cite uncommitted content as upstream behavior without saying the tree is dirty.

Official sources:

- GitLab: `https://gitlab.nic.cz/labs/bird`
- GitHub mirror: `https://github.com/CZ-NIC/bird`

Prefer immutable tag or commit links.

## Source map

| Area | Start here |
| --- | --- |
| Global config loading | `conf/conf.c`, `conf/cf-lex.l`, `conf/confbase.Y` |
| Filter language grammar/runtime | `filter/config.Y`, `filter/f-inst.c`, `filter/filter.h` |
| Route tables and attributes | `nest/rt-table.c`, `nest/route.h` |
| BGP config/runtime/attributes | `proto/bgp/config.Y`, `proto/bgp/bgp.c`, `proto/bgp/attrs.c`, `proto/bgp/packets.c` |
| OSPF | `proto/ospf/config.Y`, `proto/ospf/ospf.c`, `proto/ospf/rt.c` |
| CLI | `client/`, protocol-specific command hooks |
| OS integration | `sysdep/unix/`, `sysdep/linux/` |
| Tests | `test/` and protocol-local test fixtures |

Use `attrs.c`, not the obsolete/singular guess `attr.c`.

## Trace patterns

### Keyword or syntax

1. Search the lexer keyword table or `CF_KEYWORDS`.
2. Find grammar productions in `conf/*.Y`, `filter/config.Y`, or `proto/*/config.Y`.
3. Follow the semantic action into a config structure.
4. Find the commit/runtime hook that consumes it.
5. Find parser or integration tests.

### Filter method

1. Search the method name in `filter/config.Y`.
2. Identify the instruction/function in `filter/f-inst.c`.
3. Follow helpers and value types in `filter/filter.h` or `nest/route.h`.
4. Check error handling and mutation/copy semantics.

### Protocol behavior

1. Locate the protocol config and registration structure.
2. Trace state-machine callbacks and timers.
3. Follow packet encode/decode or route import/export hooks.
4. Check compile-time flags and version guards.

### Crash

1. Match the binary build and debug symbols.
2. Resolve the stack frame to an exact source revision.
3. Trace ownership, bounds, state, and error cleanup around the frame.
4. Search tests and later fixes without assuming correlation proves the cause.

## Answer format

State:

1. revision examined;
2. definition/registration path;
3. runtime path;
4. BIRD 2/3 differences;
5. tests or coverage gap;
6. confidence and remaining unknowns.
