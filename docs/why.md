# Where E2A fits

Agent frameworks help you build an agent. Managed platforms host and secure it. **E2A governs what the agent does to the business.**

## The question each layer answers

| Layer | Examples | The question it answers |
|---|---|---|
| Model | Gemini, OpenAI, Claude, Llama | What is a good answer? |
| Agent framework, runtime or harness | LangChain, LangGraph, Deep Agents, OpenAI Agents SDK, Google ADK | How does the model plan, use tools and keep going? |
| Managed agent platform | Amazon Bedrock AgentCore, Microsoft Foundry, Gemini Enterprise Agent Platform | Where does the agent run, with which identity, and which tools may it call? |
| **Enterprise layer** | **E2A** | **Was the business change made once, was it really made, and who approved it?** |

The first three are good at their job, and many already include approvals, masking, identity or policy. Use them. E2A starts where a technical success is not yet a business success.

## One example

An agent finds that an invoice is 20 too high and proposes an adjustment.

| What happens | What E2A does |
|---|---|
| The model says "The difference is 25." | Your check compares it with the facts and rejects the answer. |
| The adjustment is above the limit | The workflow pauses. The requester cannot approve it; a second person can, even days later. |
| The user sends the request twice | The second request gets the first result. Nothing is posted again. |
| The connection breaks after sending | The outcome is `UNKNOWN`. It must be reconciled with the ledger; it is not sent again. |
| The team changes from one provider to another | The profile changes. All of the above stays the same. |
| Next week a normal program posts the same kind of adjustment, with no AI | CQRS applies the same key and outcome rules. |

The [approval guide](core/guides.md#change-data-with-an-approval) runs this flow on your machine. Two open issues limit the repeat rule in special cases; see [known limits](core/limits.md#known-limits).

## Three ways to combine

You choose how much the provider does. The agent, its check and the approval do not change.

### 1. E2A with a provider's model

```python
provider = bindings_from_profile('anthropic_bedrock')
state = agent.run(request, config={'llm_service': provider.llm_service}, tenant_id='t1')
```

Use this to start, or when you already have your own stores and search.

### 2. E2A on a provider's platform

```python
provider = bindings_from_profile('anthropic_bedrock')
provider.verify()
state = agent.run(request, config=provider.config(), tenant_id='t1')
```

The profile also connects the provider's stores, messages, secrets and telemetry. Its search, guardrails and tool gateway are ready to add. [Compare the profiles](providers/profiles.md).

### 3. A managed agent or a LangChain agent inside E2A

```python
provider = bindings_from_profile(
    'anthropic_bedrock',
    overrides={'scopes': {'agent:invoice_review': {'llm_service': '@delegated_runtime'}}})
```

Now the provider's managed agent runtime investigates in place of the plain model. E2A gives it read-only tools, checks its answer and keeps the action.

A LangChain agent takes the same place through the [orchestration extension](https://github.com/subhamviky/e2a-orchestration). It chooses what to read, within a budget. A separate E2A workflow decides and acts.

## How E2A differs, in short

| | Agent framework | Managed platform | E2A |
|---|---|---|---|
| Main unit | An agent loop | A hosted agent | A business request |
| Success means | The agent finished | The call was allowed and traced | The change is proven in the system of record |
| A repeat | You design it | You design it | Handled by a business key |
| Approval | A pause before a tool | Policy per tool or action | A pause of the process, decided by another person |
| Change of provider | Another model name | A migration | Another profile, with the same rules |
| Work without AI | Not its purpose | Not its purpose | The same rules through CQRS |
| Hosting | Yours, or their service | Theirs | Yours, on any cloud |

This is a summary from public documentation in December 2026, and these products change quickly. Check their current pages: [LangChain's comparison of runtimes, frameworks and harnesses](https://docs.langchain.com/oss/python/concepts/products), [LangChain guardrails](https://docs.langchain.com/oss/python/langchain/guardrails), [Amazon Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/faqs/).

## When you do not need E2A

- The agent only answers questions and a wrong answer costs little.
- You have one provider, and its platform rules are enough for you.
- You need a hosted product with a support contract. E2A is a reference framework that you run yourself.
