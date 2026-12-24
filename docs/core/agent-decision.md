# Decision: how agents are created

**E2A keeps two ways to create an agent, and adds no general builder.** `create_governed_agent()` covers the common case; a `BaseAgent` subclass covers the rest. Decided on 24 December 2026. It stays open for [your feedback](https://github.com/subhamviky/e2a-framework/issues).

## The question

A new user meets several names: `create_governed_agent`, `BaseAgent`, `BaseWorkflow` and `bindings_from_profile`. Would one more function, which assembles any agent from parts, make E2A easier?

First, three jobs must stay apart:

| Job | Who does it | When |
|---|---|---|
| Say what the agent does | `create_governed_agent()` or a `BaseAgent` subclass | You write it |
| Connect it to a model, stores and telemetry | `bindings_from_profile()`, and `verify()` as its check | When the service starts |
| Run the business process: key, approval, posting | `BaseWorkflow` | For each request |

## The options

| Option | For it | Against it | Result |
|---|---|---|---|
| 1. Only subclasses | One clear way; the rules cannot be skipped; every hook has a name | About thirty lines for a simple question | **Kept**, for agents with their own policy or an action |
| 2. A typed function | Ten lines; Python refuses it without a check | It must stay small, or it becomes a second framework | **Kept**, for agents that only read: `create_governed_agent()`, still marked experimental |
| 3. A registry of agents by name | Useful when a service has very many agents | A `Route` in a workflow already chooses between agents, in code that a reviewer can read | Not added |
| 4. A declarative file | People without Python could change it | The check and the policy are code; a file can only name them, and a mistake shows up late | Not added; [G2C](../build/index.md) turns a request file into real classes instead |
| 5. Assembly by the provider's profile | The provider can change without a change in code | It would mix what the agent does with where it runs | Not for agents; **kept** for connections |

## What every way must keep

Any later option must run through `BaseAgent.run()`. Then the tenant, the governance stages, the budget, the check of the answer and the record of the run apply to it too. An agent that changes data stays inside a workflow, because the key and the approval belong to the process.

## When to look at it again

- Users write the same thirty lines again and again for a case that `create_governed_agent()` cannot express.
- A service needs so many agents that a `Route` is hard to read.

[Which way to create an agent](index.md#which-way-to-create-an-agent) helps you choose today.
