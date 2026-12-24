# E2A Core

E2A Core runs one AI-assisted request under the rules an enterprise already applies to any other transaction. It works with [any of six provider profiles](../providers/index.md), and the rules stay the same on each.

## The problem it solves

A model call is easy. The work around it is not:

- A customer clicks twice. Was the adjustment posted twice?
- The model says "done". Did the ledger change?
- An agent proposes a write-off. Who approved it, and was it the same amount?
- One tenant's question reaches another tenant's data. What stopped it?

Teams usually solve these again in every agent. Core solves them once, in the framework, so an agent contains only its own business logic.

## When to use it

| Your situation | Use |
|---|---|
| The model explains facts that your code reads | [`create_governed_agent`](quickstart.md) |
| The agent has its own policy, tools or evaluation | [A `BaseAgent` subclass](guides.md#write-your-own-agent) |
| Something in the business changes | [A `BaseWorkflow`](guides.md#change-data-with-an-approval) with an approval |
| The model should choose which records to read | The [orchestration extension](https://github.com/subhamviky/e2a-orchestration), built on LangChain |
| No model decides anything | [E2A CQRS](https://github.com/subhamviky/e2a-framework/blob/main/docs/CQRS_IMPLEMENTATION_PLAYBOOK.md) |

## When not to use it

- For a prototype with one prompt, the provider's own package is enough.
- For a long conversation in which the model plans freely, an agent framework such as LangChain fits better. Core can still govern the action at the end.
- Core does not host anything. You run it inside your own service.

## In this manual

1. [Quickstart](quickstart.md): a first agent, offline.
2. [Concepts](concepts.md): the five ideas, and one request step by step.
3. [How-to guides](guides.md): tools, approval, your own agent, provider, tests.
4. [API reference](reference.md): every public name.
5. [Evidence and limits](limits.md): what is tested, what comes next and what to watch for.
