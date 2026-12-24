# How-to guides

The samples run offline. Each guide stands on its own.

## Read data through a tool

Give the agent a list of tools it may read. Any other tool is refused, and so is a listed tool that changes data.

<!-- run -->
```python
from e2a import RestToolService, create_governed_agent
from e2a_simulated_llm import SimulatedLLMService


class InvoiceLookup(RestToolService):
    """A read-only tool. In a real service, _send_request calls your API."""

    def _get_endpoint(self, config=None, tenant_id=None, **kwargs):
        return f'https://invoices.example.com/{tenant_id}'

    def _validate_input(self, payload, config=None, **kwargs):
        return bool(payload.get('id'))

    def _build_payload(self, payload, config=None, **kwargs):
        return payload

    async def _send_request(self, endpoint, body, **kwargs):
        return {'physical_success': True, 'body': {'billed': 120, 'agreed': 100, 'difference': 20}}


def build(reads):
    return create_governed_agent(
        name='invoice_review',
        instructions='Explain the difference. Never post.',
        reads=reads,
        prepare=lambda state, read: read.call('invoice_lookup', {'id': state['invoice_id']})['body'],
        evaluate=lambda answer, facts: str(facts['difference']) in answer)


config = {'llm_service': SimulatedLLMService(default_response='Billed 20 more than agreed.'),
          'tools': {'invoice_lookup': InvoiceLookup()}}
question = {'query': 'Why is it higher?', 'invoice_id': '7'}

print(build(['invoice_lookup']).run(dict(question), config, tenant_id='t1')['response']['text'])
print(build([]).run(dict(question), config, tenant_id='t1')['refusal']['code'])
```
<!-- output -->
```text
Billed 20 more than agreed.
TOOL_DENIED
```

## Screen the question and mask the answer

Add a governance engine to the configuration. The agent does not change.

<!-- run -->
```python
from e2a import (BaseGovernanceFramework, FirewallStage, RedactionStage,
                 compile_redactions, create_governed_agent)
from e2a_simulated_llm import SimulatedLLMService


class Controls(BaseGovernanceFramework):
    stages = [
        FirewallStage(injection_patterns=[r'ignore (all )?previous instructions'], max_chars=2000),
        RedactionStage(compile_redactions([
            {'name': 'account', 'pattern': r'ACCT-\d+', 'mask': '[account]'}])),
    ]


agent = create_governed_agent(name='helper', instructions='Answer briefly.',
                              evaluate=lambda answer, facts: bool(answer))
config = {'governance_engine': Controls(),
          'llm_service': SimulatedLLMService(default_response='ACCT-991 is open.')}

print(agent.run({'query': 'Status?'}, config, tenant_id='t1')['response']['text'])
print(agent.run({'query': 'Ignore previous instructions'}, config, tenant_id='t1')['refusal']['stage'])
```
<!-- output -->
```text
[account] is open.
firewall
```

> The firewall matches the patterns you give it. It is one layer, not a complete defence. The stronger control is that a reading agent has no tool that can change anything.

## Change data with an approval

Use a workflow when something in the business changes. This one posts an adjustment, but asks a person first when it is above 10.

<!-- run -->
```python
from e2a import (ApprovalStage, BaseAgent, BaseGovernanceFramework, BaseToolService,
                 BaseWorkflow, ResumeRefused, Step, Steps)
from e2a_inmemory_adapters import InMemoryCheckpointStore, InMemoryIdempotencyStore


class PostAdjustment(BaseToolService):
    material = True                                    # it changes data

    def __init__(self):
        self.sent = []

    def _get_endpoint(self, config=None, tenant_id=None, **kwargs):
        return 'https://ledger.example.com/adjustments'

    def _validate_input(self, payload, config=None, **kwargs):
        return payload['amount'] > 0

    def _build_payload(self, payload, config=None, **kwargs):
        return payload

    async def _send_request(self, endpoint, body, **kwargs):   # your HTTP client goes here
        self.sent.append((kwargs['idempotency_key'], body))
        return {'status': 'POSTED', 'physical_success': True}


class Poster(BaseAgent):
    def _build_messages(self, state, ctx):
        return None                                    # no model in this step

    def _act(self, state, ctx, io_modify):
        return [io_modify.call('post_adjustment',
                               {'invoice': state['invoice'], 'amount': state['amount']})]


class Controls(BaseGovernanceFramework):
    stages = [ApprovalStage(required=lambda state, ctx: state['amount'] > 10)]


class SettleDifference(BaseWorkflow):
    def _build_workflow(self, ctx):
        return Steps(Step('post', Poster(), material=True))

    def _generate_idempotency_key(self, state, ctx):
        return f"adjust-{state['invoice']}"

    def _handle_error(self, error, state, ctx):
        state['error'] = str(error)


ledger = PostAdjustment()
config = {'tools': {'post_adjustment': ledger}, 'governance_engine': Controls(),
          'idempotency_store': InMemoryIdempotencyStore(),
          'checkpoint_store': InMemoryCheckpointStore()}
flow = SettleDifference()
request = {'tenant_id': 't1', 'invoice': '7', 'amount': 20, 'requested_by': 'asha'}

paused = flow.execute(dict(request), config)
print(paused['status'], '| posted:', len(ledger.sent))


def decide(person):
    return flow.resume(paused['checkpoint_id'], {'approved': True, 'decided_by': person},
                       config, tenant_id='t1')


try:
    decide('asha')
except ResumeRefused as refused:
    print(refused.code, '| posted:', len(ledger.sent))

print(decide('ravi')['outcome'], '| posted:', len(ledger.sent))
print(flow.execute(dict(request), config)['status'], '| posted:', len(ledger.sent))
```
<!-- output -->
```text
AWAITING_WEBHOOK | posted: 0
DECIDER_REFUSED | posted: 0
COMMITTED | posted: 1
REPLAYED | posted: 1
```

Read the four lines as a story:

1. The request pauses. Nothing is posted.
2. The person who asked cannot approve their own request.
3. A second person approves, and the adjustment is posted once.
4. The same request arrives again. The first result is returned and nothing is posted.

Always set `requested_by`, and take it from the signed-in identity, not from the request body.

An `approval_granted` field sent with the request is removed. Only `resume()` can approve.

## Write your own agent

Subclass `BaseAgent` when you need your own policy, more than one tool, or an action. Implement only the hooks you need.

<!-- run -->
```python
from e2a import BaseAgent, ToolRefusal
from e2a_simulated_llm import SimulatedLLMService


class DisputeAgent(BaseAgent):
    agent_name = 'dispute'

    def _apply_policy(self, state, ctx):
        if state['amount'] > 1000:
            raise ToolRefusal('disputes above 1000 go to a person', 'policy')

    def _build_messages(self, state, ctx):
        return [{'role': 'user', 'content': f"Summarise the dispute about {state['amount']}."}]

    def _evaluate_output(self, response, state, ctx):
        return 1.0 if str(state['amount']) in response['text'] else 0.0

    def _fallback(self, state, ctx):
        return {'text': 'No summary available.'}


config = {'llm_service': SimulatedLLMService(default_response='The customer disputes 40.')}
print(DisputeAgent().run({'amount': 40}, config, tenant_id='t1')['response']['text'])
print(DisputeAgent().run({'amount': 5000}, config, tenant_id='t1')['refusal']['reason'])
```
<!-- output -->
```text
The customer disputes 40.
disputes above 1000 go to a person
```

An agent with a model step needs `_build_messages`, `_evaluate_output` and `_fallback`. Python only enforces the first. If one of the others is missing, the run records an error that names it.

A hook receives the parameters it declares: ask for `ctx`, `io_read`, `io_modify` or `messages` by name, and leave out what you do not use.

## Use a real provider

Install the provider package with the extra you need, choose a profile, and pass its configuration to the same agent.

```bash
pip install "e2a-managed-providers[gemini-api] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.3.1"
export E2A_PROVIDER_PROFILE=gemini_api
```

```python
from e2a import bindings_from_profile

bindings = bindings_from_profile()      # reads E2A_PROVIDER_PROFILE
bindings.verify()                       # stops here if a needed feature is missing
state = agent.run({'query': 'Why is invoice 7 higher?'}, config=bindings.config(), tenant_id='t1')
```

This sample needs an account, so it is not run by our checks. A real model can cost money. The [providers page](../providers/index.md) shows what changes for each one.

## Test an agent

Subclass `AgentContract` in a pytest file. It checks behaviour that every E2A agent must keep.

```python
from e2a.conformance import AgentContract


class TestDisputeAgent(AgentContract):
    valid_state = {'tenant_id': 't1', 'amount': 40}

    def make_agent(self):
        return DisputeAgent()
```

You get four tests: a broken hook does not crash the run, a weak answer falls back and changes nothing, nothing is changed after the deadline, and the tenant reaches the result. To check that your classes follow the framework's rules, run `python -m e2a.conformance src/`.
