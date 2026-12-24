# Evidence and limits

E2A is evolving. This page shows what supports it today, what comes next, and what to watch for.

## What is tested

A test proves only what it runs against. So each part names its level of evidence.

| Level | What it means |
|---|---|
| **Unit** | The code runs with prepared inputs |
| **Contract** | Every implementation passes the same list of behaviours |
| **Emulator** | It runs against the cloud vendor's emulator, or a faithful copy of the service |
| **Offline SDK** | The provider's real package builds the request; a prepared answer comes back |
| **Live** | It ran against the real service |

| Part | Evidence for the versions on this site |
|---|---|
| Core and CQRS | Unit and contract: 502 tests on Python 3.11 and 3.12, with races between threads |
| Adapters | Contract, on emulators: DynamoDB, Firestore, Cosmos DB, Pub/Sub and Service Bus; the other AWS services on a simulation |
| Managed providers | Contract, with the offline SDK, for all six profiles. Live: `gemini_api`, [once](../providers/index.md#how-far-each-one-is-tested) |
| Orchestration | Unit, with prepared model steps |
| Build tools | Unit, and complete builds in CI: two services are packed in containers and started, and Terraform is tested for three clouds without creating anything |
| E2A for Java | Unit: 68 tests |
| Samples on this site | They run on each build, and their output is compared |
| The family on Google Cloud | Live, in short trials in November and December 2026, with synthetic data |

## What E2A does and what you do

E2A runs inside your service, so the work is shared.

| Topic | What E2A does | What you do |
|---|---|---|
| Identity | Reads the user, tenant and roles from a verified token ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_v170.py)) | Set up the sign-in, and refuse requests without a token |
| Tenants | Puts the tenant on each request, search and store key ([test](https://github.com/subhamviky/e2a-framework/blob/main/reference/e2a/port_contract.py)) | Filter by tenant in your own tools and tables |
| Approval | Pauses, and refuses the requester as approver ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_approval_entrance.py)) | Say what needs an approval, and show it to the right people |
| Repeats | One owner for each key; the first result is returned again ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_step_failure.py)) | Choose the key, and pass it to your ledger |
| Unclear outcome | Marks it `UNKNOWN` and does not send it again ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_contract.py)) | Compare it with the ledger, then settle the key |
| Hostile text | Screens the question with your patterns, and gives a reading agent no tool that changes data ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_governance_stages.py)) | Keep the patterns and the tool lists current |
| Personal data | Masks what your patterns match, and card numbers in answers ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_v175.py)) | Define the patterns, how long data is kept, and who may read the logs |
| Secrets | Reads them from the cloud's secret store, and finds secrets in the code at release ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_release_gate.py)) | Create, limit and renew them |
| Answer quality | Uses no answer that fails your check ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_governed_agent.py)) | Write the check and an evaluation set, and run it again after a change of model |
| Load and cost | Limits time, retries, parallel calls and the budget of a turn ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_adaptive_contracts.py)) | Set the limits, test under load, and scale the service |
| Events | Saves the event with the change, and parks what cannot be published ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_v1220.py)) | Run the sweep on a schedule, and set an alert on `parked` |
| Evidence | Records the checks, tool calls and outcomes of each run ([test](https://github.com/subhamviky/e2a-framework/blob/main/tests/test_v190.py)) | Store the record as long as your auditors need it |
| Recovery | Continues from the stored claims and checkpoints | Back up the stores and the ledger, and practise a restore |
| Compliance | Offers controls that support it | Assess your process; E2A has no certificate |

## What comes next

The patterns are [well proven in enterprise systems](../why.md#built-on-proven-enterprise-patterns). E2A's own evidence comes from the tests above, and grows with each release. The next steps are:

- a pilot with a real business process;
- a load test of a deployed service, beyond today's concurrency tests in one process;
- live runs for [more providers](../providers/index.md#how-far-each-one-is-tested).

Would you like to try one of these with your own scenario? [Tell me about it](https://github.com/subhamviky/e2a-framework/issues).

## Known limits

| Limit | What to do |
|---|---|
| `run()` and `execute()` are synchronous. | Use a worker thread in an async web service. |
| Model requests per minute are counted in each process. | Set `llm_replica_count`, so E2A gives each instance its share. |
| `_evaluate_output` and `_fallback` are needed for a model step, but Python does not enforce them when the class is created. | Add the `AgentContract` tests, or use `create_governed_agent`. |
| CQRS has its own versions of `BaseObservability`, `BaseGovernanceFramework`, `BaseValidationService` and `ValidationResult`. | Import them from the profile you use, and do not mix the two. |
| AI-DLC is shipped with Core but needs A2C. | Install `a2c-framework` too. |
| The packages are installed from Git tags, not from PyPI. | Use one version set from [versions](../versions.md). |

Found something else? [Open an issue](https://github.com/subhamviky/e2a-framework/issues).
