# How a build works

One request goes through three phases, always in the same order. Each phase checks its own work before the next one starts.

![Phase A creates the classes and the project, phase B the specification, infrastructure and CI, phase C checks everything. A failed check stops the build. Later changes go through aidlc-verify.](../assets/build.svg)

## Phase A: the classes and the project

| Step | Part | What happens |
|---|---|---|
| 1. Check the request | G2C | Unknown fields, missing names and forbidden combinations are refused |
| 2. Take the key | G2C | A second build of the same project gets the first result, or the answer that one is running |
| 3. Create the project | P0 | Folders, dependencies, Git and environment files, README, Dockerfile, Makefile, first tests |
| 4. Write the classes | G2C | Agents, workflow, governance and tools, from templates or from a model |
| 5. Review | G2C's critic | A low score is tried again, at most twice; then nothing is written |
| 6. Save | G2C | A file that you changed is never overwritten |

## Phase B: the delivery

| Step | Agent of A2C | What it writes |
|---|---|---|
| 1 | Requirements | The specification |
| 2 | Infrastructure | Terraform |
| 3 | Code | The code for logs, metrics and traces |
| 4 | CI/CD | The workflow for GitHub |
| 5 | Code | The code for the other quality requirements |
| 6 | Critic | A score, with what is missing |

A text that fails its check is made again, with a note about what is missing. After a limited number of tries, the phase ends. A password in a text ends the phase at once, and nothing is written before all checks pass.

## Phase C: the verification

`aidlc-build` searches the project for secrets, checks the required files and E2A's rules, and runs the tests with `--run-tests`. Only then is the result `E2A_VERIFIED`. [All results](aidlc-reference.md#aidlcpipelineresult)

## Who approves what

| Moment | Who decides |
|---|---|
| Before a build | A person, if your platform sets a governance engine: the build then ends with `AWAITING_APPROVAL` |
| After a build | You. `aidlc-build` does not commit without `--commit`, and never deploys |
| A change from a prompt | You confirm the plan of `aidlc-change` before it edits |
| A pull request | `aidlc-verify` checks it, and a maintainer allows planned changes to versions or infrastructure |
| Release and deployment | Your own CI, with your rules |

## What is recorded

| Record | Where | What it answers |
|---|---|---|
| Build report | `docs/aidlc/build-report.json` | What was checked, and what is left to your CI |
| Manifest | `.a2c/manifest.json` | Which files were generated, and from which request |
| Change record | `.a2c/changes` | Who asked for a change, which tool made it, and how it was tested |

## When something goes wrong

| What happened | What you get | What to do |
|---|---|---|
| The request has a mistake | `REJECTED_INVALID` | Correct the field that the message names |
| The same request again | The first result | Nothing |
| A changed request for an existing project | `REJECTED_CONFLICT` | Use `aidlc-build --upgrade` |
| You changed a generated file | `REFUSED_CHANGED_FILES` | Use `--upgrade`; it keeps your version |
| A phase failed | `FAILED_G2C_P0` or `FAILED_A2C`, with `retryable` | Read `errors`. The finished work of earlier phases stays |
| The build stopped half-way | `RECOVERY_REQUIRED`, when a store for keys is connected | Check the files first |

## Extend the project (P0)

Give every new project your company's files. Extend the class for your language and register it.

<!-- run -->
```python
import tempfile
from pathlib import Path
from base_project_bootstrapper import ProjectBootstrapperFactory, PythonPoetryBootstrapper


class CompanyProject(PythonPoetryBootstrapper):
    bootstrapper_name = 'CompanyProject'

    def _generate_starter_files(self, request, config=None, **kwargs):
        files = super()._generate_starter_files(request, config, **kwargs)
        return {**files, 'SUPPORT.md': 'Questions? Ask the platform team.\n'}


ProjectBootstrapperFactory.register('python', 'poetry', CompanyProject)

request = {'project_name': 'invoice-review', 'package_name': 'invoice_review', 'runtime': 'python',
           'build_tool': 'poetry', 'platform': 'aws', 'output_path': tempfile.mkdtemp()}
result = ProjectBootstrapperFactory.create(request).bootstrap(request)
print(result['status'], (Path(result['project_root']) / 'SUPPORT.md').read_text().strip())
again = ProjectBootstrapperFactory.create(request).bootstrap(request)
print(again['status'])
```
<!-- output -->
```text
scaffolded Questions? Ask the platform team.
replay
```

The second call finds the finished project and changes nothing. The registration is valid in the Python process that made it, so use it in your own build service. The command `aidlc-build` does not load it.

To support another language or build tool, extend `BaseProjectBootstrapper` and register it for that pair. [All hooks](extend-reference.md#baseprojectbootstrapper)

## Extend the classes (G2C)

A new kind of generator extends `BaseGeneratorAgent`: you write the prompt, the template, the check and the files. The claim, the limits, the review and the protection of changed files stay the same. Register it with `GeneratorFactory.register()`, and add its type to `APPROVED_GENERATOR_TYPES` of your class. [All hooks](extend-reference.md#basegeneratoragent)

## With or without a model

`aidlc-build` works from templates, so the same request gives the same files, offline. From Python, a model can write the texts and classes: set `config['llm_service']` to a [provider profile's](../providers/index.md) model. The checks are the same in both cases.
