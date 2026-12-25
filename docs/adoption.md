# Adopt E2A step by step

Start small, and add a part only when you need its rule. Each stage gives you something that works, and you can stop after any of them.

<div id="e2a-chooser" data-widget="chooser"></div>

| Stage | You get | Go on when |
|---|---|---|
| [1. Assess](#1-assess) | A decision: E2A or not | One process has a clear need |
| [2. Start](#2-start) | An agent whose answers are checked, offline | The check refuses a wrong answer |
| [3. Connect](#3-connect) | The same agent on your model provider | `verify()` passes in your account |
| [4. Integrate](#4-integrate) | Real data, read through tools | Another tenant's data cannot be read |
| [5. Govern](#5-govern) | A change that needs a second person | The requester cannot approve |
| [6. Protect](#6-protect) | One posting for each request | The same request, sent twice, posts once |
| [7. Verify](#7-verify) | Tests and evaluation in your CI | A wrong answer stops the release |
| [8. Deploy](#8-deploy) | A service that you can operate and repair | You have practised a failure |

Reading only? Stages 1 to 4 and 7 are enough. **Does something in the business change? Then finish 5 and 6 before the first real posting.**

## 1. Assess

Choose one process, not a platform. Write down four answers:

1. What does a wrong answer cost?
2. What changes in the business, and where is the record of truth?
3. Who may approve, and who may not?
4. What must an auditor see later?

If the answers are "little", "nothing", "nobody" and "nothing", you probably do not need E2A.

### When not to use E2A

- One prompt and one answer are enough, and a mistake costs little.
- Your provider's platform already covers your rules, and you will stay with it.
- You need a hosted service. E2A is a library that runs in your own service.
- You want a free conversation in which the model plans everything. An agent framework fits better.
- Nobody in the team can own the service, its stores and its repairs.
- You need a finished product with a support contract. E2A is evolving, and I am looking for partners who shape it with me.

**Read:** [where E2A fits](why.md) · [evidence and limits](core/limits.md)

## 2. Start

Install only E2A Core. Build one agent that reads and explains, with prepared facts and the offline model.

- Write `prepare`, which returns the facts, and `evaluate`, which checks the answer.
- Give `evaluate` a wrong answer on purpose. The caller must get the safe text.

**Read:** [quickstart](core/quickstart.md) · [the five ideas](core/concepts.md)

## 3. Connect

Choose the provider that your company already uses.

- Install `e2a-managed-providers` with one extra, and choose a profile. It needs [Python 3.12](python-java.md#which-python-version-you-need).
- Call `verify()` when the service starts.
- Set limits for time, tokens and requests before you share the service.

A real call can cost money.

**Read:** [choose a provider](providers/index.md) · [connect your own service](providers/own.md)

## 4. Integrate

Replace the prepared facts with your systems.

- Write one tool for each read, and name the allowed tools for each agent.
- Take the user, the tenant and the roles from the verified token, never from the request.
- Filter by tenant in your tools too. Then try to read the data of another tenant.

**Read:** [read data through a tool](core/guides.md#read-data-through-a-tool) · [search your documents](core/guides.md#answer-from-your-documents)

## 5. Govern

Now something may change. Put the change in a workflow, in a step of its own.

- Mark the tool and the step as `material`.
- Say when a second person must approve, and store the pause in a checkpoint store that survives a restart.
- Set `requested_by` from the signed-in user.
- Test it: the requester is refused, and one approval gives one posting.

**Read:** [change data with an approval](core/guides.md#change-data-with-an-approval) · [the contract of `resume`](contracts.md#baseworkflowresume)

## 6. Protect

Make a repeat harmless, and an unclear outcome visible.

- Choose the request key from the business, for example the invoice number and the correction.
- Use a durable idempotency store. The one in memory protects one process only.
- Pass the key to your ledger, too.
- Decide who looks at `RECOVERY_REQUIRED`, and how. Cut the connection in a test, and practise it.
- If other systems must know, save the event with the change.

**Read:** [the contract of `execute`](contracts.md#baseworkflowexecute) · [one exception, end to end](settlement.md)

## 7. Verify

- Collect real questions with the right answers, and some hostile ones.
- Run the ready-made contract tests for your agents and your stores.
- Let the release gate stop a release that fails them. Without cases, it says `INCOMPLETE`.
- Run the evaluation again after every change of the model or the prompt.

**Read:** [test your agent](core/guides.md) · [`run_release_gate`](contracts.md#run_release_gate) · [how to check every pull request](build/guides.md#check-every-pull-request)

## 8. Deploy

E2A runs where your service runs. Before real users arrive:

- Back up the stores and the ledger, and restore one backup.
- Run the outbox sweep and the reconciliation on a schedule.
- Set alerts on `RECOVERY_REQUIRED`, `parked` and dead letters.
- Stop a database, and redeploy while an approval waits. [Our own drills](live-google-cloud.md#what-happened-when-something-failed) show what to look at.
- Start with one team, a low limit, and approval for everything. Raise the limit when the record gives you a reason.

**Read:** [what E2A does and what you do](core/limits.md#what-e2a-does-and-what-you-do)

## Would you like company?

I am looking for people who try this with a real process. [Tell me which stage you are in](https://github.com/subhamviky/e2a-framework/issues) and what is missing.
