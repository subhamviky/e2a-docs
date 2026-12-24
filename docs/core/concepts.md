# Concepts

Core has five ideas. The rest is detail.

## 1. An agent is a fixed path with open places

`BaseAgent.run()` always takes the same steps in the same order. You cannot reorder or skip them. You fill in the open places, called hooks: read the facts, build the prompt, judge the answer, perform the action.

If you know the template method pattern, this is it.

## 2. Reading and changing are different doors

A hook that reads gets `io_read`. Only the hook that acts gets `io_modify`. A tool declares which kind it is with `material`, and a tool that changes data is refused at the reading door. The prompt cannot change that.

## 3. The model proposes; evidence decides

The model's text never counts as proof. A tool that changes data must return one of three outcomes:

| Outcome | Meaning | What happens on a repeat |
|---|---|---|
| `COMMITTED` | The change is in the system of record | The first result is returned again |
| `NOT_COMMITTED` | Nothing changed | A workflow returns the same result; to try again, use a new key |
| `UNKNOWN` | The connection broke after sending | It is not sent again; it must be reconciled |

For special cases, see [known limits](limits.md#known-limits).

The system of record is always your ledger or database, never the model or the agent.

## 4. A workflow owns the business process

A workflow is a list of steps, and each step runs an agent. The workflow holds what must be true for the whole request: one owner per request key, one deadline, the pause for approval, and the resume days later.

## 5. The configuration connects the outside

Agents never import a provider. They receive a `config` with a model service, tools, stores and a governance engine. In tests these are in memory. In production they come from a [provider profile](../providers/index.md).

## One request, step by step

Step through a run. Blue steps belong to E2A and always happen. Green steps are yours.

<div data-widget="walk" markdown="1">

| Step | Owner | What happens | If it stops here |
|---|---|---|---|
| Screen | E2A | The governance stages check capacity, budget and the question itself. | The run ends with a `refusal`. No data was read and no model was called. |
| Read | You: `_prepare` | You read the facts through `io_read`. | The error is recorded and the run ends. A read changes nothing, so a retry is safe. |
| Decide | E2A | The approval stage looks at the facts you read. | The workflow saves its place and waits for a person. |
| Policy | You: `_apply_policy` (optional) | Your own business rule, for example a limit per role. | Raise a refusal and the run ends before the model. |
| Prompt | You: `_build_messages` | You turn the question and the facts into messages. Return `None` for an agent without a model. | The error is recorded. |
| Model | E2A | The bound provider answers, inside the deadline, quota and retry rules. | After the allowed retries the failure is recorded. A policy refusal by the model goes to the fallback. |
| Judge | You: `_evaluate_output` | You score the answer from 0 to 1. | Below `min_confidence` (0.85 by default) your `_fallback` text is used and no action follows. |
| Act | You: `_act` (optional) | You call a tool through `io_modify`, with the idempotency key. | The outcome is `NOT_COMMITTED` or `UNKNOWN`, never a guess. |
| Confirm | You: `_confirm` (optional) | You read back the physical result. By default the tools' outcomes decide. | `UNKNOWN` wins over everything else. |
| Redact | E2A | The answer is masked before the caller sees it. | The run always ends with a record of its path in `trajectory`. |

</div>

## Words used in this manual

| Word | Meaning |
|---|---|
| Stage | One governance check, before or after the model. |
| Seam | A place in E2A where a provider's class is connected. |
| Profile | A file that names the class for each seam. |
| Claim | The proof that one run owns a request key. |
