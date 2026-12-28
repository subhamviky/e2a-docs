# E2A Core

E2A Core runs one AI-assisted request under the rules an enterprise already applies to any other transaction. It works with [any of six provider profiles](../providers/index.md), and the rules stay the same on each.

## The problem it solves

A model call is easy. The work around it is not:

- A customer clicks twice. Was the adjustment posted twice?
- The model says "done". Did the ledger change?
- An agent proposes a write-off. Who approved it, and was it the same amount?
- One tenant's question reaches another tenant's data. What stopped it?

Teams usually solve these again in every agent. Core solves them once, in the framework, so an agent contains only its own business logic.

## Which way to create an agent

Start at the top and take the first row that fits.

| Your situation | Use | You write | Can it change data? |
|---|---|---|---|
| Your code reads the facts, and the model explains them | [`create_governed_agent`](quickstart.md) | The instructions, a function that reads, and a check | No |
| It needs its own policy, or it must act | [A `BaseAgent` subclass](guides.md#write-your-own-agent) | The hooks you need | Yes, in `_act`, as a step of a workflow |
| The input is audio, an image or a document, and there is no tool | [A `LLMOnlyAgent` subclass](reference.md#agents) | One function for each kind of input | No |
| The model should choose which records to read | An [adaptive agent](../orchestration.md), built on LangChain | The allowed reads, a check and a price limit | No; a separate workflow does |
| The provider's own agent runtime should investigate | [One setting in the profile](../why.md#3-a-managed-agent-or-a-langchain-agent-inside-e2a) | Nothing new; your agent stays | No; it gets read-only tools |

Around the agents:

| Your situation | Use |
|---|---|
| Something in the business changes, or a person must approve | [A `BaseWorkflow`](guides.md#change-data-with-an-approval) that runs the agents as steps |
| No model decides anything | [E2A CQRS](../cqrs/index.md) |

`bindings_from_profile()` does not create an agent. It connects one to a provider: the model, the stores and the telemetry. `verify()` then checks that every feature you need is there. [Why there is no general builder](agent-decision.md)

## When not to use it

- For a prototype with one prompt, the provider's own package is enough.
- For a long conversation in which the model plans freely, an agent framework such as LangChain fits better. For a chat around a fixed process, [Core keeps the conversation](guides.md#keep-a-conversation). Core can still govern the action at the end.
- Core does not host anything. You run it inside your own service.

## In this manual

1. [Quickstart](quickstart.md): a first agent, offline.
2. [Concepts](concepts.md): the five ideas, and one request step by step.
3. [How-to guides](guides.md): tools, approval, your own agent, provider, tests.
4. [API contracts](../contracts.md): what the main calls need, return and store, and what a repeat does.
5. [API reference](reference.md): every public name.
6. [Evidence and limits](limits.md): what is tested, what comes next and what to watch for.
