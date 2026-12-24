# E2A documentation

**E2A is the enterprise layer for AI applications.** Your model provider supplies the model and the managed services. E2A supplies what the business needs around them: tenant, policy, approval, safe repeats and evidence. It stays the same when the provider changes.

![E2A sits between your application and the provider you choose](assets/family.svg)

## Where to start

Pick the door that matches your job.

| Door | Start with | Not for you if |
|---|---|---|
| **Run** governed applications | [E2A Core](core/index.md) | You only need one prompt and an answer. Call the provider directly. |
| **Build** software with AI | [AI-DLC, P0, G2C and A2C](#the-rest-of-the-family) | You want a coding assistant in your editor. |
| **Connect** managed services | [Providers](providers/index.md) | You use one provider and will never need to change or compare. |

<div id="e2a-chooser" data-widget="chooser"></div>

## What it looks like

This agent runs offline, with no account and no key. The [quickstart](core/quickstart.md) explains each line.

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

## The rest of the family

These manuals come after this pilot. Until then, the links go to the documents in each repository.

| Component | What it is for | Read now |
|---|---|---|
| E2A CQRS | Change and read business data with no model deciding | [Playbook](https://github.com/subhamviky/e2a-framework/blob/main/docs/CQRS_IMPLEMENTATION_PLAYBOOK.md) |
| Orchestration extension | A LangChain agent gathers evidence; a governed workflow acts | [Repository](https://github.com/subhamviky/e2a-orchestration) |
| E2A AI-DLC | Run and resume a governed software delivery pipeline | [Playbook](https://github.com/subhamviky/e2a-framework/blob/main/docs/AIDLC_IMPLEMENTATION_PLAYBOOK.md) |
| P0 | Create a project skeleton | [Reference](https://github.com/subhamviky/a2c-framework/blob/main/docs/P0_FRAMEWORK_REFERENCE.md) |
| G2C | Generate classes from a contract | [Reference](https://github.com/subhamviky/a2c-framework/blob/main/docs/G2C_FRAMEWORK_REFERENCE.md) |
| A2C | Turn a design into checked code, infrastructure and CI | [Reference](https://github.com/subhamviky/a2c-framework/blob/main/docs/A2C_FRAMEWORK_REFERENCE.md) |

## What this is, honestly

E2A is an independent reference framework by [Subham Gupta](https://github.com/subhamviky), developed in the open and tested with synthetic data. It is not a product with a support contract. Each manual ends with a page on what was tested and what was not. To try things in the browser, open the [showcase app](https://enterprise-agentic-showcase-cvbpnzmp8t3d5r8s8eoz7j.streamlit.app/).
