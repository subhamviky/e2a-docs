# Quickstart

You will build an agent that explains why an invoice is higher than agreed. It runs on your machine with a simulated model: no account, no key, no cost.

## Install

You need Python 3.11 or newer.

```bash
python -m venv .venv && source .venv/bin/activate
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.20.0"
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

## Next

- [Read real data through a tool](guides.md#read-data-through-a-tool)
- [Use a real model](guides.md#use-a-real-provider)
- [See every step of a run](concepts.md#one-request-step-by-step)

> `create_governed_agent` is experimental in v1.20.0. Its arguments may change in a minor release.
