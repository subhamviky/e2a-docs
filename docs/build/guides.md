# Build guides

The commands come with `a2c-framework`. Run them in a Git repository.

## Check every pull request

`aidlc-verify` checks a service against its base branch, whoever or whatever made the change.

```bash
aidlc-verify --project invoice-review --base origin/main
```

It ends with 0 when the change passes and with 1 when it does not. For a pull request that changed a dependency by hand and imported a provider's package in an agent, it says:

```text
paths: pyproject.toml changed: dependencies and versions come from the request; change the request and regenerate
critic: src/invoice_review/agents/invoice_agent.py: direct provider SDK import: the model is called only through _infer()
```

| Check | What it looks for |
|---|---|
| Paths | Changes to records, versions, infrastructure and `.env` files |
| Compile and conformance | Python that does not compile, or that overrides a method E2A owns |
| Secrets | Keys and tokens in changed files |
| Critic | Model calls that go around E2A's limits |

`--allow-infra` and `--allow-regeneration` are a maintainer's permission for a planned change. On GitHub it is a label, and it counts only when a maintainer who did not open the pull request set it after the last push. Ready workflows exist for [GitHub](https://github.com/subhamviky/a2c-framework/blob/main/.github/workflows/aidlc-verify.yml) and [GitLab](https://github.com/subhamviky/a2c-framework/blob/main/ci-templates/aidlc-verify.gitlab-ci.yml). A change that passes can still be wrong, so keep the review and your own tests.

## Let a coding assistant work on the service

The build writes `AGENTS.md`, `CLAUDE.md` and Copilot instructions. They tell the assistant the same rules that `aidlc-verify` enforces. You do not have to do anything else, except to make the check required in your repository.

## Change existing code from a prompt

`aidlc-change` uses a model. It shows a plan, waits for your yes, edits, and tests. Nothing is committed unless the checks pass.

```bash
aidlc-change --project invoice-review \
  --prompt "Refuse adjustments above the approved limit" \
  --llm profile:anthropic_bedrock --pr
```

- The profile is one of the [provider profiles](../providers/index.md). A real call costs money.
- You are the author of the commit. The tool is named in the `Assisted-by` line.
- After a failed last attempt, the change is kept in `aidlc-change.patch` for you to look at.

## Bring a service to a newer version

```bash
aidlc-build --upgrade invoice-review
cd invoice-review && poetry lock
```

Files you did not touch are replaced. For a file that you changed, your version stays and the difference is written to `a2c-upgrade.patch`.

> **Services built before A2C v1.14.3** install E2A v1.9.1. Upgrade them: later versions fix how approvals and repeated postings are handled. Read the [E2A changelog](https://github.com/subhamviky/e2a-framework/blob/main/CHANGELOG.md) first, because some fixes change behaviour.

A normal second build never overwrites your work. It stops with `REFUSED_CHANGED_FILES`, names the files, and points to `--upgrade`.

## See what was generated and what you wrote

```bash
aidlc-provenance report --project invoice-review
```

```text
generated files: 44; unchanged 43; modified 1 (completed 0, corrected 0, unclassified 1); deleted 0
```

With `aidlc-provenance mark` you record why a file was changed: *completed* means that you filled a template, *corrected* means that the generator was wrong.

## Create only the project

<!-- run -->
```python
import tempfile
from pathlib import Path
from base_project_bootstrapper import ProjectBootstrapperFactory

request = {'project_name': 'invoice-review', 'package_name': 'invoice_review', 'runtime': 'python',
           'build_tool': 'poetry', 'platform': 'aws', 'output_path': tempfile.mkdtemp()}

result = ProjectBootstrapperFactory.create(request).bootstrap(request)
root = Path(result['project_root'])
print(result['status'])
print(sorted(p.name for p in root.iterdir() if not p.name.startswith('.')))
```
<!-- output -->
```text
scaffolded
['Dockerfile', 'LICENSE', 'Makefile', 'README.md', 'coding_convention.toml', 'docker-compose.yml', 'docs', 'pyproject.toml', 'specs', 'src', 'tests', 'tools']
```

`coding_convention.toml`, `specs` and `tools` come from [the coding convention](index.md#the-coding-convention). `'coding_convention': {'profile': 'none'}` in the request leaves them out.

## Create only the classes

<!-- run -->
```python
import tempfile
from developer_platform_workflow import DeveloperPlatformWorkflow

request = {'generator_type': 'e2a_inherited', 'e2a_contract': '1.2', 'runtime': 'python',
           'agents': [{'name': 'InvoiceAgent', 'kind': 'model', 'reads': ['get_invoice']}],
           'user_prompt': 'Explain why an invoice is higher than agreed.', 'output_path': tempfile.mkdtemp()}

result = DeveloperPlatformWorkflow().generate(request, {})
print(result['status'], [path.rsplit('/', 1)[-1] for path in result['generated_files']])
print('Critic score:', result['critic_report']['score'])
```
<!-- output -->
```text
generated ['invoice_agent.py']
Critic score: 1.0
```

The file is an agent with its hooks, ready to fill. Your project must install `e2a-framework` itself.

## Bind a real model provider

Add two fields to `a2c_sdlc` in the request:

```json
{"provider_profile": "anthropic_bedrock",
  "provider_requirement": "e2a-managed-providers[anthropic-aws] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"}
```

The generated tests keep using the offline model, so they need no account.

## Known limits

| Limit | What to do |
|---|---|
| `aidlc-build` writes templates, not business logic. | Fill the `TODO` marks yourself, with a coding assistant, or with `aidlc-change`. |
| A build into an existing monorepo can replace workflows that your team wrote ([issue 112](https://github.com/subhamviky/a2c-framework/issues/112)). | Build on a branch and read the difference before you merge. |
| A wrong route in a declared workflow is not noticed ([issue 90](https://github.com/subhamviky/a2c-framework/issues/90)). | Compare `route_by` and the agent names with the values your router returns, and test each route. |
| After failed attempts, `aidlc-change` can leave parts of an earlier attempt in the commit ([issue 115](https://github.com/subhamviky/a2c-framework/issues/115)). | Read the whole difference in the pull request. |
| `make test` and `make lint` fail in a new Python project ([issue 68](https://github.com/subhamviky/a2c-framework/issues/68)). | Run `poetry run pytest tests`. |

The [open issues](https://github.com/subhamviky/a2c-framework/issues) list more. Every field is on the page [Requests and commands](requests.md). Java and other clouds are in the [A2C reference](https://github.com/subhamviky/a2c-framework/blob/main/docs/A2C_FRAMEWORK_REFERENCE.md), and the pipeline's design is in the [AI-DLC playbook](https://github.com/subhamviky/e2a-framework/blob/main/docs/AIDLC_IMPLEMENTATION_PLAYBOOK.md).
