# Quickstart

You will build an agent that explains why an invoice is higher than agreed. It runs on your machine with a simulated model: no account, no key, no cost.

## Install

You need Python 3.11 or newer.

```bash
python -m venv .venv && source .venv/bin/activate
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.29.0"
```

The package is installed from its Git tag. It is not on PyPI.

## Build the agent

Save this as `first_agent.py`.

<!-- run -->
```python
from e2a import create_governed_agent
from e2a_simulated_llm import SimulatedLLMService


def read_facts(state, read):
    # Your code reads the facts. Here they are fixed.
    return {'billed': 120, 'agreed': 100, 'difference': 20}


def check_answer(answer, facts):
    # The answer must name the real difference.
    return str(facts['difference']) in answer


agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=read_facts,
    evaluate=check_answer,
    fallback='Please refer this invoice to a person.')


def ask(model_says):
    model = SimulatedLLMService(default_response=model_says)
    state = agent.run({'query': 'Why is invoice 7 higher?'},
                      config={'llm_service': model}, tenant_id='t1')
    print(state['evaluation'], '-', state['response']['text'])


ask('Billed 20 more than agreed.')
ask('The invoice looks fine.')
```

Run it with `python first_agent.py`.

<!-- output -->
```text
ACCEPTED - Billed 20 more than agreed.
FALLBACK - Please refer this invoice to a person.
```

## What happened

- **Your code read the facts**, not the model. The model could only explain them.
- **Your check decided** whether the answer was used. The second answer sounded fine and was wrong, so the caller never saw it.
- **The request belonged to a tenant.** `tenant_id='t1'` travels with every tool call and log entry.

`evaluate` is not optional. Leave it out and Python refuses to build the agent.

## Use a real provider

Keep the agent and choose a tab. The first tab is the offline version again; the others need an account, and a real call can cost money.

<!-- tabs:begin (tools/providers.py writes this part) -->
<div data-widget="tabs" markdown="1">

<details open markdown="1"><summary>Offline, no key</summary>

```bash
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.29.0"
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
pip install "e2a-managed-providers[gemini-api] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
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

[More about Gemini API](../providers/gemini_api.md)

</details>

<details markdown="1"><summary>Gemini on Google Cloud</summary>

```bash
pip install "e2a-managed-providers[google-vertex] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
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

[More about Gemini on Google Cloud](../providers/google_vertex.md)

</details>

<details markdown="1"><summary>OpenAI on Azure</summary>

```bash
pip install "e2a-managed-providers[openai-azure] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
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

[More about OpenAI on Azure](../providers/openai_azure.md)

</details>

<details markdown="1"><summary>Claude on Bedrock</summary>

```bash
pip install "e2a-managed-providers[anthropic-aws] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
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

[More about Claude on Bedrock](../providers/anthropic_bedrock.md)

</details>

<details markdown="1"><summary>Claude Platform on AWS</summary>

```bash
pip install "e2a-managed-providers[anthropic-aws] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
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

[More about Claude Platform on AWS](../providers/anthropic_claude_platform_aws.md)

</details>

<details markdown="1"><summary>Llama on OGX</summary>

```bash
pip install "e2a-managed-providers[ogx] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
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

[More about Llama on OGX](../providers/ogx_aws.md)

</details>

<details markdown="1"><summary>Grok API</summary>

```bash
pip install "e2a-managed-providers[grok-api] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
export XAI_API_KEY="your key"
```

<!-- tab grok_api -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('grok_api')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Grok API](../providers/grok_api.md)

</details>

<details markdown="1"><summary>Grok on Azure</summary>

```bash
pip install "e2a-managed-providers[grok-azure] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
export AZURE_OPENAI_ENDPOINT=https://my-resource.services.ai.azure.com
export LLM_MODEL_ID=my-deployment
```

<!-- tab grok_azure -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('grok_azure')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Grok on Azure](../providers/grok_azure.md)

</details>

<details markdown="1"><summary>Grok on Bedrock</summary>

```bash
pip install "e2a-managed-providers[grok-bedrock] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
export AWS_REGION=us-east-1
```

<!-- tab grok_bedrock -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('grok_bedrock')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Grok on Bedrock](../providers/grok_bedrock.md)

</details>

<details markdown="1"><summary>Grok on Google Cloud</summary>

```bash
pip install "e2a-managed-providers[grok-vertex] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
export GOOGLE_CLOUD_PROJECT=my-project
```

<!-- tab grok_vertex -->
```python
from e2a import bindings_from_profile, create_governed_agent

agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)

provider = bindings_from_profile('grok_vertex')          # the only line that changes
state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config={'llm_service': provider.llm_service}, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```

[More about Grok on Google Cloud](../providers/grok_vertex.md)

</details>

</div>
<!-- tabs:end -->

## Next

- [Read real data through a tool](guides.md#read-data-through-a-tool)
- [Connect a provider's whole platform](../providers/index.md)
- [See every step of a run](concepts.md#one-request-step-by-step)

> `create_governed_agent` is experimental. Its arguments may change in a minor release.
