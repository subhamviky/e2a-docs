# Enterprise-to-Agentic (E2A) Framework Documentation

**E2A is the enterprise layer for agentic AI.** It adds what a business process needs around an AI agent: one posting per request, evidence instead of the model's word, a second person's approval, and the same rules on every provider.

**It complements the managed solutions you already use.** Keep your model provider, your managed agent platform and your agent framework. E2A sits above them and looks after the business transaction.

![Your application uses E2A, and E2A uses the model provider, the managed platform or the agent framework you choose](assets/fits.svg)

[See where E2A fits, and what each layer does](why.md) · [Follow one settlement exception from question to posting](settlement.md)

## Create a governed agent

One agent, any provider. Choose a tab: only the install line, the settings and the profile name change.

<!-- tabs:begin (tools/providers.py writes this part) -->
<div data-widget="tabs" markdown="1">

<details open markdown="1"><summary>Offline, no key</summary>

```bash
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.22.0"
```

<!-- run -->
```python
from e2a import create_governed_agent
from e2a_simulated_llm import SimulatedLLMService

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

model = SimulatedLLMService(default_response='Billed 20 more than agreed.')
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': model}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

<!-- output -->
```text
ACCEPTED - Billed 20 more than agreed.
```

</details>

<details markdown="1"><summary>Gemini API</summary>

```bash
pip install "e2a-managed-providers[gemini-api] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.4.1"
export GEMINI_API_KEY="your key"
```

<!-- tab gemini_api -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('gemini_api')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Gemini API](providers/gemini_api.md)

</details>

<details markdown="1"><summary>Gemini on Google Cloud</summary>

```bash
pip install "e2a-managed-providers[google-vertex] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.4.1"
export GOOGLE_CLOUD_PROJECT=my-project
```

<!-- tab google_vertex -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('google_vertex')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Gemini on Google Cloud](providers/google_vertex.md)

</details>

<details markdown="1"><summary>OpenAI on Azure</summary>

```bash
pip install "e2a-managed-providers[openai-azure] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.4.1"
export AZURE_OPENAI_ENDPOINT=https://my-resource.openai.azure.com
export LLM_MODEL_ID=my-deployment
```

<!-- tab openai_azure -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('openai_azure')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about OpenAI on Azure](providers/openai_azure.md)

</details>

<details markdown="1"><summary>Claude on Bedrock</summary>

```bash
pip install "e2a-managed-providers[anthropic-aws] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.4.1"
export AWS_REGION=us-east-1
```

<!-- tab anthropic_bedrock -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('anthropic_bedrock')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Claude on Bedrock](providers/anthropic_bedrock.md)

</details>

<details markdown="1"><summary>Claude Platform on AWS</summary>

```bash
pip install "e2a-managed-providers[anthropic-aws] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.4.1"
export AWS_REGION=us-east-1
export ANTHROPIC_AWS_WORKSPACE_ID=my-workspace
```

<!-- tab anthropic_claude_platform_aws -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('anthropic_claude_platform_aws')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Claude Platform on AWS](providers/anthropic_claude_platform_aws.md)

</details>

<details markdown="1"><summary>Llama on OGX</summary>

```bash
pip install "e2a-managed-providers[ogx] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.4.1"
export OGX_URL=http://localhost:8321
```

<!-- tab ogx_aws -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('ogx_aws')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Llama on OGX](providers/ogx_aws.md)

</details>

</div>
<!-- tabs:end -->

A real model uses its own words. If the answer does not name the real difference, `evaluate` fails and the caller gets a safe fallback text instead. The provider tabs were tested with each provider's real SDK and a prepared answer. The [quickstart](core/quickstart.md) explains each line.

## What E2A adds

| Rule | What it means |
|---|---|
| **One effect per request** | A repeated request returns the first result. A lost connection is `UNKNOWN` and is reconciled, not sent again. [How it works](core/concepts.md#3-the-model-proposes-evidence-decides) |
| **Approval that holds** | The process pauses, waits in a durable store, and only another person can release it. [Try it](core/guides.md#change-data-with-an-approval) |
| **Checked answers** | No answer reaches the caller without your check. [Try it](core/quickstart.md) |
| **Provider freedom** | Six tested profiles connect models, search, guardrails and stores. [Compare them](providers/index.md) |

These rules are not new ideas. They come from enterprise systems that move money and goods, where transactional consistency, reliability and ledger protection are part of the daily work. E2A brings them to AI agents. [See the foundation](why.md#built-on-proven-enterprise-patterns)

## Where to start

<div id="e2a-chooser" data-widget="chooser"></div>

| Door | Start with | Not for you if |
|---|---|---|
| **Run** governed applications | [E2A Core](core/index.md) | You only need one prompt and an answer. Call the provider directly. |
| **Build** software with AI | [Build with E2A](build/index.md): AI-DLC, P0, G2C and A2C | You want a coding assistant in your editor. |
| **Connect** managed services | [Providers](providers/index.md) | You use one provider and will never need to change or compare. |

## The family

![E2A has three doors: run, build and connect](assets/family.svg)

[How the parts fit](architecture.md) shows which package uses which, and follows one request through them.

| Component | What it is for | Read |
|---|---|---|
| E2A CQRS | Change and read business data with no model deciding | [Manual](cqrs/index.md) |
| Orchestration extension | A LangChain agent gathers evidence; a governed workflow acts | [Manual](orchestration.md) |
| E2A AI-DLC | Create a whole service from one request | [Manual](build/index.md) |
| P0 | Create a project skeleton | [Guide](build/guides.md#create-only-the-project) |
| G2C | Generate agents, workflows and their tests | [Guide](build/guides.md#create-only-the-classes) |
| A2C | Turn a design into checked code, infrastructure and CI | [Manual](build/index.md#the-four-parts) |

## An evolving framework: your feedback shapes it

E2A is not a finished product. It grows release by release, and [Evidence and limits](core/limits.md) shows how far it is today.

I am actively looking for feedback from people who run real business processes: which rule is missing, which one is in the way, and what your ledger, approval or audit needs. [Share a scenario or a problem](https://github.com/subhamviky/e2a-framework/issues).

## More about the family

| You want to see | Open |
|---|---|
| The frameworks at work, in the browser | [Showcase app](https://enterprise-agentic-showcase-cvbpnzmp8t3d5r8s8eoz7j.streamlit.app/) |
| Four finance services built on E2A | [Settlement](https://github.com/subhamviky/financial-settlement-platform) · [Reconciliation](https://github.com/subhamviky/payment-reconciliation-engine) · [Order to cash](https://github.com/subhamviky/order-to-cash-agentic-ai) · [Finance assistant](https://github.com/subhamviky/enterprise-finance-genai-assistant) |
| The design behind each framework | [All design documents](https://github.com/subhamviky/subhamviky/blob/main/DESIGN_DOCUMENTS.md) |
| Decisions, evidence and the author's background | [Engineering portfolio](https://subhamviky.github.io/subhamviky/) |

E2A is an independent framework by [Subham Gupta](https://github.com/subhamviky).
