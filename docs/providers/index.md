# Providers

You choose a provider by choosing a profile. The application code stays the same.

<div class="e2a-cards" markdown>
<div class="e2a-card" markdown>
**[Gemini API](gemini_api.md)** — Google

Profile `gemini_api`
</div>
<div class="e2a-card" markdown>
**[Gemini on Google Cloud](google_vertex.md)** — Google

Profile `google_vertex`
</div>
<div class="e2a-card" markdown>
**[OpenAI on Azure](openai_azure.md)** — OpenAI

Profile `openai_azure`
</div>
<div class="e2a-card" markdown>
**[Claude on Bedrock](anthropic_bedrock.md)** — Anthropic

Profile `anthropic_bedrock`
</div>
<div class="e2a-card" markdown>
**[Claude Platform on AWS](anthropic_claude_platform_aws.md)** — Anthropic

Profile `anthropic_claude_platform_aws`
</div>
<div class="e2a-card" markdown>
**[Llama on OGX](ogx_aws.md)** — Meta

Profile `ogx_aws`
</div>
<div class="e2a-card" markdown>
**[Grok API](grok_api.md)** — SpaceXSI

Profile `grok_api`
</div>
<div class="e2a-card" markdown>
**[Grok on Azure](grok_azure.md)** — SpaceXSI

Profile `grok_azure`
</div>
<div class="e2a-card" markdown>
**[Grok on Bedrock](grok_bedrock.md)** — SpaceXSI

Profile `grok_bedrock`
</div>
<div class="e2a-card" markdown>
**[Grok on Google Cloud](grok_vertex.md)** — SpaceXSI

Profile `grok_vertex`
</div>
<div class="e2a-card" markdown>
**[Your own service](own.md)** — anyone

Your class or profile
</div>
</div>

Each page has the install line, the settings, the code and the services it connects. You can use only the model, the whole platform, or its managed agent: [three ways to combine](../why.md#three-ways-to-combine).

## Switch the provider

<div data-widget="providers"></div>

The agent on the left never changes. The profile names the class behind each connection point, which E2A calls a seam. There are 20 seams, and a profile fills the ones it needs. [Compare all ten side by side](profiles.md).

<!-- run providers -->
```python
from e2a import create_governed_agent
from e2a_simulated_llm import SimulatedLLMService
from e2a_managed.swap import managed_replay       # the provider's real SDK, with a prepared answer

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

for profile in ('anthropic_bedrock', 'google_vertex', 'openai_azure', 'ogx_aws', 'grok_api'):
    model = managed_replay(SimulatedLLMService(default_response='Billed 20 more than agreed.'), profile)
    state = agent.run({'query': 'Why is invoice 7 higher?'}, config={'llm_service': model}, tenant_id='t1')
    print(profile, state['evaluation'])
```
<!-- output -->
```text
anthropic_bedrock ACCEPTED
google_vertex ACCEPTED
openai_azure ACCEPTED
ogx_aws ACCEPTED
grok_api ACCEPTED
```

Each request was built by the provider's own SDK and stopped before the network. It shows that the connection works, not how good the model's answer is.

## Who does what

| The provider supplies | E2A keeps |
|---|---|
| The model and its safety policy | The check that decides whether an answer is used |
| Embeddings, search and reranking | The tenant filter on every search |
| Guardrails | The order of the checks, and refusal when a guardrail is down |
| A managed agent runtime | The rule that such a runtime gets read-only tools |
| An MCP gateway | Which agent may call which tool |
| Stores and queues | One owner per request, and what happens after a broken connection |

## What does not carry over

Changing the profile keeps your code working. It does not make two models the same. Before you switch:

- **Run your evaluation again.** Prompts are tuned to a model.
- **Build the search index again.** Vectors from one embedding model mean nothing to another. E2A refuses an index of the wrong size, but it cannot detect a different model of the same size.
- **Set up guardrails again.** Their policies live with the provider.
- **Check the features.** A profile lists the features it offers, and `bindings.verify()` stops the start when your application needs one that is missing.
- **Do not move sessions.** A conversation inside a provider's managed runtime stays there.

## How far each one is tested

| Profile | Offline, with the real SDK | Live |
|---|---|---|
| `gemini_api` | Yes | Once, on 21 December 2026: [six synthetic cases, three times each, with a Gemma model](https://github.com/subhamviky/e2a-managed-providers/blob/main/docs/design/evidence/live-gemini-20261221.md) |
| `anthropic_bedrock`, `anthropic_claude_platform_aws`, `google_vertex`, `openai_azure`, `ogx_aws`, `grok_api`, `grok_azure`, `grok_bedrock`, `grok_vertex` | Yes | Open: [share your result](https://github.com/subhamviky/e2a-managed-providers/issues) if you try one |

## Where LangChain fits

A LangChain agent lets a model choose tools in a loop, which is useful for an open question. The [orchestration extension](../orchestration.md) runs a LangChain agent inside an E2A agent: every read is authorised, the turn has a budget, and only a separate E2A workflow can act on what it proposes.
