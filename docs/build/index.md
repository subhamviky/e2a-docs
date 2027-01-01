# Build with E2A

The build tools create a service that already follows E2A's rules, and then keep later changes inside those rules. **You describe the service. The tools write the structure, the tests, the infrastructure and the CI. You write the business logic.**

They complement your coding assistant. An assistant such as Claude Code, Codex or Copilot writes code freely. These tools give it a safe frame, and a check that every pull request must pass, whoever wrote it.

## The problem they solve

| Without them | With them |
|---|---|
| Every team builds the frame of a service again, a little differently | One request gives the same frame every time |
| Approval, repeat protection and audit are added late, or forgotten | They are in the first commit, with tests |
| Nobody knows which code was generated and which was written by a person | A record shows it for each file |
| Generated code gets old | One command brings it to the next version and keeps your changes |

## The four parts

| Part | It creates | Use it alone when |
|---|---|---|
| **P0** | The project: folders, dependencies, Dockerfile, CI | You only need a clean start. [Example](guides.md#create-only-the-project) |
| **G2C** | The classes: agents, workflow, governance, tools, tests | You already have a project. [Example](guides.md#create-only-the-classes) |
| **A2C** | The rest of the delivery: specification, Terraform, CI, quality checks | It builds on P0 and G2C |
| **AI-DLC** | All of it, in a fixed order, as one request | This is the normal way: `aidlc-build` |

## Quickstart

```bash
pipx install "poetry>=2.0,<3"
pip install "a2c-framework @ git+https://github.com/subhamviky/a2c-framework.git@v1.24.0"
```

It needs Python 3.12 and `poetry`. No account is needed: `aidlc-build` works from templates, so it is offline and gives the same result each time.

Save this as `request.json`. It describes a service with two agents. One explains an invoice with a model. The other posts an adjustment and uses no model.

<!-- request -->
```json
{
  "tenant_id": "t1",
  "context": {
    "project_name": "invoice-review", "package_name": "invoice_review",
    "runtime": "python", "build_tool": "poetry", "platform": "aws"
  },
  "harness": {
    "generator_type": "e2a_inherited", "e2a_contract": "1.2",
    "agents": [
      {"name": "InvoiceAgent", "kind": "model", "reads": ["get_invoice"]},
      {"name": "AdjustmentAgent", "kind": "deterministic", "writes": ["post_adjustment"]}
    ],
    "workflow": {"name": "InvoiceWorkflow", "steps": [
      {"step": "explain", "agent": "InvoiceAgent"},
      {"step": "adjust", "agent": "AdjustmentAgent", "material": true}
    ]},
    "governance": {"stages": ["capacity", "token_budget", "firewall", "approval", "redaction"]}
  },
  "prompt": {"user_prompt": "Explain why an invoice is higher than agreed, and adjust it after approval."},
  "a2c_sdlc": {"enabled": true, "project_type": "FastAPI Microservice", "target_cloud": "aws", "mandatory_nfrs": ["Audit"]}
}
```

Check the request, then build:

```bash
python -m a2c_request_schema check aidlc-build request.json
aidlc-build --request request.json --output . --run-tests
```

The first command prints nothing when the request is fine. The second needs about 15 seconds and ends with:

```json
{"success": true, "phase_reached": "E2A_VERIFIED", "critic_score": 1.0, "findings": [], "errors": []}
```

## What you get

| Folder or file | Content |
|---|---|
| `src/invoice_review/agents`, `workflow`, `tools` | The agents, the workflow and the tools, ready to fill |
| `src/invoice_review/services` | Governance, input checks and the choice of the model provider |
| `tests` | Tests of the agents, the workflow and E2A's rules |
| `infra`, `.github/workflows`, `Dockerfile` | Terraform, CI and the container |
| `AGENTS.md`, `CLAUDE.md` | The rules for a coding assistant that works on this service |
| `docs/aidlc/build-report.json` | What was checked in this build, and what was left to your CI |

## The coding convention

A new Python or Java project is generated in a written convention: request data goes through parameters as a typed state and not through `self`, a method returns one result, and names show the role of a value. The [coding standard](https://github.com/subhamviky/e2a-framework/blob/main/docs/coding-standard.md) says the rules. The project states its choice in `coding_convention.toml`:

```toml
profile = "e2a-default"     # or "prefix-style", "custom" or "none"
max_parameters = 5
enforcement = "warn"        # or "block", from block_from on
```

With `warn`, `aidlc-verify` reports what a changed Python function misses and passes. With `block`, it fails the pull request. The gate checks Python only; Java names are checked in review. See [Coding standard and convention](coding-standard.md).

## What you write

Search the project for `TODO`. The generated code runs and its tests pass, but these decisions are yours:

1. **The key.** `_generate_idempotency_key` in the workflow: what makes two requests the same request?
2. **The approval rule.** `ApprovalStage` in `services/governance.py` starts with "never". Say when a second person must approve.
3. **The tools.** `_send_request` in `tools/catalog.py`: call your real system.
4. **The prompt and the check** of each agent that uses a model.
5. **The entry point.** `main.py` has only a health check. Add the route that passes the request to `handle()` in `services/bindings.py`. It checks the request and runs the workflow with your governance.

The generated classes are normal E2A classes, so the [Core guides](../core/guides.md) apply.

## The phases of a build

| Phase | What happens | If it fails |
|---|---|---|
| A: G2C and P0 | The project and the classes are created. A critic checks them before they are written | `FAILED_G2C_P0` |
| B: A2C | Specification, Terraform, CI and quality code are added | `FAILED_A2C`; the project of phase A stays |
| C: verification | Secrets, required files, E2A's rules, and with `--run-tests` the tests | The report lists the findings |

`E2A_VERIFIED` means that all three passed. `retryable` in a failed report says whether the same request can work later, or must be corrected first.

[How a build works](lifecycle.md) shows each step, what is recorded, and how to extend it.

Next: [how-to guides](guides.md) for changes, upgrades and pull requests, and [every field and option](requests.md).
