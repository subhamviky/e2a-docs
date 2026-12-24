# Evidence and limits

Core is evolving. This page shows what supports it today, what comes next, and what to watch for.

## What is tested

| Evidence | Scope |
|---|---|
| Automated tests in CI | 426 tests and six concurrency and behaviour scripts for v1.20.0 |
| The samples in this manual | Every sample marked as offline runs on each build of this site, and its output is compared |
| Store contracts | The AWS, Google Cloud and Azure stores run the same contract tests against emulators |
| Google Cloud | Parts of the family ran there in short trials in November and December 2026, with synthetic data |

## What comes next

The patterns are [well proven in enterprise systems](../why.md#built-on-proven-enterprise-patterns). E2A's own evidence comes from the tests above, and grows with each release. The next steps are:

- a pilot with a real business process;
- a load test of a deployed service, beyond today's concurrency tests in one process;
- live runs for [more providers](../providers/index.md#how-far-each-one-is-tested).

Would you like to try one of these with your own scenario? [Tell me about it](https://github.com/subhamviky/e2a-framework/issues).

## Known limits

| Limit | What to do |
|---|---|
| A posting can repeat when the same step raises an error after it posted ([issue 106](https://github.com/subhamviky/e2a-framework/issues/106)). The fix is prepared for v1.20.1. | Do nothing in `_act` after the posting that can fail. Let the target system also recognise the key. |
| A request that is repeated while a workflow waits for approval can post again, if a posting step comes before the approval ([issue 107](https://github.com/subhamviky/e2a-framework/issues/107)). The fix is prepared for v1.20.1. | Put the approval before the first step that changes data, as in the guide. |
| With DynamoDB or Firestore, a saved write can be reported as a conflict when its answer is lost ([issue 115](https://github.com/subhamviky/e2a-framework/issues/115)). | Read the record and check for your own change before you decide again. |
| `run()` and `execute()` are synchronous. | Use a worker thread in an async web service. |
| Model requests per minute are counted in each process. | Set `llm_replica_count`, so E2A gives each instance its share. |
| `_evaluate_output` and `_fallback` are needed for a model step, but Python does not enforce them when the class is created. | Add the `AgentContract` tests, or use `create_governed_agent`. |
| CQRS has its own versions of `BaseObservability`, `BaseGovernanceFramework`, `BaseValidationService` and `ValidationResult`. | Import them from the profile you use, and do not mix the two. |
| AI-DLC is shipped with Core but needs A2C. | Install `a2c-framework` too. |
| The packages are installed from Git tags, not from PyPI. | Use one version set from [versions](../versions.md). |

Found something else? [Open an issue](https://github.com/subhamviky/e2a-framework/issues).
