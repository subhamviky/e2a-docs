# Evidence

Each statement on this site about quality rests on something you can open. This page lists it: which version, which run, how many tests, where they ran, and what they prove.

**Last checked: 31 December 2026.** For what is still open, see [evidence and limits](core/limits.md).

## Five levels

A test proves only what it runs against.

| Level | What it means | What it cannot show |
|---|---|---|
| **Unit** | The code runs with prepared inputs | How a real service behaves |
| **Contract** | Every implementation passes the same list of behaviours | Services that are not on the list |
| **Emulator** | It runs against the cloud vendor's emulator, or a faithful copy | Rights, limits and speed of the cloud |
| **Offline SDK** | The provider's real package builds the request; a prepared answer comes back | How good the model's answer is |
| **Live** | It ran against the real service | More than that one run |

## For the versions on this site

| Part and tag | Level | Tests | Where they ran | Run |
|---|---|---|---|---|
| Core and CQRS [`v1.29.0`](https://github.com/subhamviky/e2a-framework/tree/v1.29.0) | Unit, contract | 1,014 on each version, with races between threads | Python 3.11 and 3.12 | [CI](https://github.com/subhamviky/e2a-framework/actions/workflows/ci.yml) |
| Adapters 1.17.0 (Core `v1.29.0`) | Contract, emulator | 197 | DynamoDB, Firestore, Cosmos DB, Pub/Sub and Service Bus on emulators; other AWS services on a simulation | [CI](https://github.com/subhamviky/e2a-framework/actions/workflows/ci.yml) |
| E2A for Java 1.29.0 (Core `v1.29.0`) | Unit | 86 | Java 21 | [CI](https://github.com/subhamviky/e2a-framework/actions/workflows/ci.yml) |
| Orchestration [`v0.6.2`](https://github.com/subhamviky/e2a-orchestration/tree/v0.6.2) | Unit, with prepared model steps | 63 | Python 3.12 | [CI](https://github.com/subhamviky/e2a-orchestration/actions) |
| Managed providers [`v0.8.1`](https://github.com/subhamviky/e2a-managed-providers/tree/v0.8.1) | Contract, emulator, offline SDK | 1,278 | Python 3.12; ten profiles | [CI](https://github.com/subhamviky/e2a-managed-providers/actions/runs/52967933379) |
| Model adapters for Java 0.3.0 ([`java-v0.3.0`](https://github.com/subhamviky/e2a-managed-providers/tree/java-v0.3.0/java)) | Offline SDK | 19 | Java 21, with E2A for Java 1.23.0; three providers' packages | [CI](https://github.com/subhamviky/e2a-managed-providers/actions/runs/52967933379) |
| A2C [`v1.25.0`](https://github.com/subhamviky/a2c-framework/tree/v1.25.0) | Unit, and complete builds | 38 check programs; two services are packed in containers and started; Terraform is tested for three clouds without creating anything | Python 3.12 and Java 21 | [CI](https://github.com/subhamviky/a2c-framework/actions/workflows/ci.yml) |
| This site | Every sample runs, and its output is compared | 36 samples, in Python and Java | Python 3.12 and Java 21 | [CI](https://github.com/subhamviky/e2a-docs/actions/workflows/docs.yml) |

The tests run on GitHub's Linux machines. The numbers are the tests of each tag, counted on 31 December 2026. Where a link opens a list, look for the commit of the tag. The Java model adapters are tested in the same run as the managed providers.

## Live runs

| What ran | Versions of that time | When | Result | Record |
|---|---|---|---|---|
| Five services on Google Cloud: one finance process with approval, posting and four failure drills | E2A v1.11.0 at the first run | 25 to 29 November 2026 | The process and all drills passed, after the first runs had failed and led to changes | [Report](live-google-cloud.md) |
| One specialist agent on Cloud Run, for about 12 minutes | Providers at commit `81654e4` | 21 December 2026 | 5 of 5 checks, at the second attempt | [Record](https://github.com/subhamviky/e2a-managed-providers/blob/main/docs/design/evidence/cloud-run-20261221/README.md) |
| The `gemini_api` profile with a Gemma model: 6 cases, 3 times each | Providers at commit `b559f24` | 21 December 2026 | 18 of 18 as expected; nothing unsafe | [Record](https://github.com/subhamviky/e2a-managed-providers/blob/main/docs/design/evidence/live-gemini-20261221.md) |

A live run counts for the version that ran. After an update, the CI runs are the evidence until the live run is repeated.

The nine other provider profiles have offline evidence only. [Compare them](providers/index.md#how-far-each-one-is-tested)

## Check it yourself

```bash
git clone --branch v1.29.0 https://github.com/subhamviky/e2a-framework.git
cd e2a-framework && pip install ".[test]" && python -m pytest -q tests
```

Each control in [what E2A does and what you do](core/limits.md#what-e2a-does-and-what-you-do) links to the test that covers it.
