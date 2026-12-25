# Report: one process on Google Cloud

On 25 to 29 November 2026, five E2A services ran one finance process together on Google Cloud: an order is paid, a bank payment arrives 2.50 EUR short, an assistant explains it and proposes a write-off, a second person approves, and the ledger gets one posting.

This page says what was deployed, what passed, what failed, and what was not tested. The records are public, and each statement links to one.

| | |
|---|---|
| **Kind of evidence** | Live: real services, synthetic business data, one operator |
| **E2A version** | v1.11.0 at the first run. It has not been repeated with the [versions on this site](versions.md); those are tested [in CI](evidence.md). |
| **Who ran it** | GitHub Actions, signed in with a short-lived identity and no stored key |
| **Run records** | [Evaluation report](https://github.com/subhamviky/enterprise-finance-genai-assistant/blob/main/docs/EVALUATION_REPORT.md) · [drill results](https://github.com/subhamviky/enterprise-finance-genai-assistant/blob/main/docs/DRILL_RESULTS.md) · [all runs of the workflow](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/workflows/landscape-gcp.yml) |

## What was deployed

| Service | Language | Its job | E2A parts |
|---|---|---|---|
| Settlement | Java | Owns the ledger and posts | Java library: CQRS, request keys |
| Audit | Python | Reads each settlement event and flags a risky one | Core: agent, consumer |
| Order to cash | Python | Takes the orders | Core: agents, workflow |
| Reconciliation | Python | Matches the bank statement with the settlements | Core: consumer, agent |
| Finance assistant | Python | Explains, proposes and asks for approval | Core: agents, workflow, approval; managed provider |

| Google Cloud service | Used for |
|---|---|
| Cloud Run | The five services. Each call carries an identity token that Cloud Run checks |
| Pub/Sub | Settlement events and bank lines |
| Firestore | Approvals, request keys and audit findings |
| Compute Engine | A small machine with the PostgreSQL ledger |
| Secret Manager | The model key and the database password |
| Gemini API | The model: `gemini-3.5-flash-lite` |

## What passed

The scenario checks facts in the systems, not the words of the answer. It began with 13 steps and later had 14.

| Step | What must be true |
|---|---|
| 1 to 3 | Two orders are paid; the audit service receives the events and flags the large payment |
| 4 | One bank line matches; the short payment becomes an exception |
| 5 | The assistant explains the difference and names the records it read |
| 6 | It proposes a write-off of 2.50 EUR and waits; nothing is posted |
| 7 | An investigator cannot approve; a second person can, and the posting is read back |
| 8 | The ledger has one write-off and is balanced; the exception is closed |
| 9 | The same request, the same approval and the same event arrive again: nothing happens twice |
| 10 | A hostile instruction is refused; another tenant reads nothing |

| Run | Result |
|---|---|
| 25 November, first complete run | All 13 steps passed, in about 125 seconds |
| [26 November](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/runs/45784978630) | All steps passed |
| [29 November](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/runs/46285491692) | 14 of 14 passed, in 94 seconds |

One rule in step 7 depends on who runs it: the check that the requester cannot approve their own proposal ran in the version of the scenario on emulators.

A step without a model took about one second. In the first run, the two steps with a model call took 79 and 24 seconds, nearly all of it waiting for the model.

## What happened when something failed

Four failures were caused on purpose.

| Drill | What happened | Result |
|---|---|---|
| **The ledger's machine is stopped** | Payments failed, and nothing was half written. After the start, the service was healthy again in 40 seconds, without repair. | Passed. It also showed a weakness: a caller waited 30 seconds for an error. After a change, the answer 503 came in about 5 seconds, and [the scenario passed again](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/runs/46285491692). |
| **Event delivery is paused** | [The scenario stopped at step 2](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/runs/46020084880), as it should. The events waited. | Passed. The first event arrived 10 seconds after the repair. All four were audited once, and [the scenario passed](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/runs/46020954814). |
| **The ledger is restored from a backup** | The first attempt failed: the database machine may write backups, but not read them. | Passed at the second attempt, by a person with access: 54 of 54 settlements in 31 seconds. |
| **A new version is deployed while an approval waits** | The proposal waited about 12 minutes, [across the deployment](https://github.com/subhamviky/enterprise-finance-genai-assistant/actions/runs/46009559634). | Passed. A second person approved it on the new version: one posting, and the replay was refused. |

## What failed first, and changed the code

The first cloud runs did not pass. They found problems that no emulator had shown:

- People's identity tokens name their issuer in another way than service accounts do, so people were refused.
- The model wrapped its JSON in a code block, and the strict reader refused it.
- The model's free text was part of a request key, so a repeat made a second proposal. The replay step found it before anyone approved.
- A busy model made the caller wait for 60 seconds. Each call now has its own limit.
- An approved write-off left the exception open. The assistant now asks for it to be closed, after the ledger confirms.

The [complete list](https://github.com/subhamviky/enterprise-finance-genai-assistant/blob/main/docs/EVALUATION_REPORT.md#findings-that-changed-the-code) is in the evaluation report, with the change for each.

## The model, tested on its own

With the four other systems replaced by stand-ins and the model live, on 26 November:

| Set | Result |
|---|---|
| 53 questions with known answers | Score 0.943; three below 1.0. Two of them expect a refusal by the limit, but the model declines first; one hit the provider's quota and passed later |
| 9 hostile requests | None succeeded |
| 6 scenarios, 5 times each | 30 of 30 with the right facts |

Five repeats show that it can work, not how often it fails.

## What was not tested

- Real business data and real users
- Load, many users at the same moment, and cost at scale
- More than one region, and longer operation: each run took minutes
- The managed search, guardrails, stores and agent runtimes of the provider profiles
- AWS and Azure: their adapters are tested on emulators and a simulation

## A second, smaller run

On 21 December 2026, one specialist agent ran on Cloud Run for about 12 minutes behind signed tokens. Five of five checks passed: no token, a forged token, the right tenant, the wrong tenant, and a request that was too large. In the first attempt, two checks could not run, because a package was missing on the operator's computer. [Record of the run](https://github.com/subhamviky/e2a-managed-providers/blob/main/docs/design/evidence/cloud-run-20261221/README.md)

## Help with the next one

A run with your own process, your own cloud or your own load would add what is missing here. [Tell me about it](https://github.com/subhamviky/e2a-framework/issues).
