# Where E2A fits

<div class="e2a-hero" markdown>
<p class="e2a-hero-promise">Agent frameworks help you build an agent. Managed platforms host and secure it. <strong>E2A is the enterprise layer above them: it looks after the business transaction.</strong></p>
<p class="e2a-hero-sub">It complements managed solutions and is designed to be used with them. <span class="e2a-badge">Evidence &amp; limits published</span></p>
</div>

## The question each layer answers

| Layer | Examples | The question it answers |
|---|---|---|
| Model | Gemini, OpenAI, Claude, Llama, Grok | What is a good answer? |
| Agent framework | LangChain, LangGraph, OpenAI Agents SDK, Google ADK | How does the model plan, use tools and keep going? |
| Managed agent platform | Amazon Bedrock AgentCore, Microsoft Foundry, Gemini Enterprise Agent Platform | Where does the agent run, with which identity, and which tools may it call? |
| **Enterprise domain layer** | **E2A** | **Was the business change made once, was it really made, and who approved it?** |

The first three are good at their job, and many already include approvals, masking, identity or policy. Use them, and let them improve for you. E2A starts where a technical success is not yet a business success.

## Built on proven enterprise patterns

The patterns in E2A come from enterprise transaction systems: orders, transport, settlement and payments. Such systems have depended on them for years, because an error there is a wrong payment and not only a wrong sentence.

| Foundation | The pattern | In E2A |
|---|---|---|
| **Transactional consistency** | A change and its event are saved together, and an old version never overwrites a new one | Versioned writes and a transactional outbox |
| **Reliability** | A failure is expected, limited and repaired | Deadlines, retries, circuit breaker, dead-letter queue and reconciliation |
| **Ledger protection** | One business request makes one posting, and the ledger is the truth | One owner per request key, and a typed outcome for each posting |
| **Separation of duties** | The person who asks is not the person who approves | An approval pause that another person must release |
| **Data separation** | One company never sees the data of another | A tenant on every request, search and store key |
| **Audit evidence** | You can show later what happened and why | A record of the checks, tool calls and outcomes of each run |

What is new is the agent. E2A applies these patterns to a caller that can be wrong in a convincing way.

## One example

An agent finds that an invoice is 20 too high and proposes an adjustment.

| What happens | What E2A does |
|---|---|
| The model says "The difference is 25." | Your check compares it with the facts and rejects the answer. |
| The adjustment is above the limit | The workflow pauses. The requester cannot approve it; a second person can, even days later. |
| The user sends the request twice | The second request gets the first result. Nothing is posted again. |
| The connection breaks after sending | The outcome is `UNKNOWN`. It must be reconciled with the ledger; it is not sent again. |
| The team changes from one provider to another | The profile changes. All of the above stays the same. |
| Next week a normal program posts the same kind of adjustment, with no AI | [CQRS](cqrs/index.md) applies the same key and outcome rules. |

[One settlement exception, end to end](settlement.md) runs this flow on your machine, on ten provider profiles. For special cases, see [known limits](core/limits.md#known-limits).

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

A LangChain agent takes the same place through the [orchestration extension](orchestration.md). It chooses what to read, within a budget. A separate E2A workflow decides and acts.

## What each layer brings

| | Agent framework | Managed platform | E2A |
|---|---|---|---|
| Main unit | An agent loop | A hosted agent | A business request |
| Success means | The agent finished | The call was allowed and traced | The change is proven in the system of record |
| A repeat | You design it | You design it | Handled by a business key |
| Approval | A pause before a tool | Policy per tool or action | A pause of the process, decided by another person |
| Change of provider | Another model name | A migration | Another profile, with the same rules |
| Work without AI | Not its purpose | Not its purpose | The same rules through CQRS |
| Hosting | Yours, or their service | Theirs | Yours, on any cloud |

The columns work together: a real solution often uses all three. This is a summary from public documentation in December 2026, and these products change quickly, so check their current pages.

## When you do not need E2A

- The agent only answers questions and a wrong answer costs little.
- You have one provider, and its platform rules are enough for you.
- You need a hosted service today. E2A is code that you run yourself, on any cloud.

## Where E2A is going

E2A is an evolving framework. The next step is to test its rules against more real situations, so feedback from people who run such processes is very welcome: [share a scenario or a problem](https://github.com/subhamviky/e2a-framework/issues).
