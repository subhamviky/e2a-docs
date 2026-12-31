# Coding standard and convention

Every service in the E2A family follows one written standard: spec-first changes, request data passed as typed state rather than stored on `self`, complete type annotations, and a naming convention that shows the role of each value.

**Where the full standard lives.** The authoritative copy is [`docs/coding-standard.md`](https://github.com/subhamviky/e2a-framework/blob/main/docs/coding-standard.md) in `e2a-framework`. This page explains how the build tools generate and check it; it does not repeat the full standard.

## The convention file

A project declares its naming rules and enforcement mode in `coding_convention.toml` at the service root:

```toml
profile = "e2a-default"      # "e2a-default", "custom", or "none" (A2C v1.24.0 also accepts "prefix-style")
max_parameters = 5
enforcement = "warn"         # "warn" or "block"
# block_from = 2027-02-01    # optional: warn before this date, block from it on
```

| Key | Purpose |
|---|---|
| `profile` | Selects a built-in pattern set (`e2a-default`, or `prefix-style` in A2C v1.24.0), `custom`, or `none` to opt out |
| `max_parameters` | Maximum parameters besides `self` and `ctx` (default `5`) |
| `enforcement` | `warn` reports findings without failing; `block` fails `aidlc-verify` |
| `block_from` | Optional date before which `block` behaves as `warn` |
| `[names]`, `[names.python]`, `[names.java]` | Pattern overrides using `{name}`, `{key}`, and `{NAME}` |

See the [coding standard](https://github.com/subhamviky/e2a-framework/blob/main/docs/coding-standard.md#the-convention-file) for the full list of pattern roles and non-overridable rules (no request data on `self`, E2A hook parameters unchanged, and stored/public names unchanged).

## What the generators produce

- **P0** writes `coding_convention.toml`, `AGENTS.md` (with the project's convention summary), `CLAUDE.md` (importing `AGENTS.md`), and `specs/`.
- **G2C** and **AI-DLC** generate agents, workflows, and request types that follow the chosen convention, and record the convention in `.a2c/scaffold.json` (exposed as `AIDLCPipelineResult.coding_convention`).
- **Existing projects** without a convention stay unchanged when regenerated with the same request. A new project with no `coding_convention` section defaults to `e2a-default` unless `profile = "none"` is set. See [Requests and commands](requests.md).

## What `aidlc-verify` checks

The convention checker runs inside `aidlc-verify` (from `a2c-framework` v1.24.0). It reads Python files changed on the branch, skips projects without `coding_convention.toml`, and reports:

- request data stored on `self` outside `__init__`;
- functions exceeding `max_parameters`;
- changed functions missing complete type annotations;
- single-letter or generic parameter names (`data`, `raw`, `value`, `item`, `items`, `row`, `rows`, `result`, `obj`, `tmp`) on non-exempt methods;
- parameter names whose prefix or suffix conflicts with another role in the project's convention.

Java files are not checked by the tool and are verified in code review.

To exempt a specific signature when an external SDK or contract requires it, add a `# convention: allow <reason>` comment on the `def` line or the line above it.
