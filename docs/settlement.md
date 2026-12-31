# One settlement exception, end to end

An invoice was billed at 120, but the agreement says 100. This page takes that one exception through the whole family: an agent explains it, a second person approves the correction, a fixed-rule service posts it once, and the same code runs on ten provider profiles.

Everything runs on your machine, with no key and no cloud account.

## The story

<div class="e2a-cards" markdown>
<div class="e2a-card" markdown>
**1. Explain the difference** — the agent, with a model

Your check compares the answer with the facts.
</div>
<div class="e2a-card" markdown>
**2. Ask for approval** — the workflow

The process pauses; the requester cannot approve.
</div>
<div class="e2a-card" markdown>
**3. Approve** — a second person

The decision is recorded, and the approved facts are kept.
</div>
<div class="e2a-card" markdown>
**4. Post the correction** — the invoice service, with no model

The write is refused if the invoice has changed since.
</div>
<div class="e2a-card" markdown>
**5. Repeat the request** — anyone, by mistake

The first result is returned; nothing is posted again.
</div>
</div>

The model works only in step 1. It explains; it does not decide the amount and it cannot post.

## Install

```bash
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.29.0"
pip install "e2a-managed-providers[all] @ git+https://github.com/subhamviky/e2a-managed-providers.git@v0.8.1"
```

Copy the parts below into one file, in this order.

<!-- part -->
```python
from pydantic import BaseModel
from e2a import (
    ApprovalStage,
    BaseAgent,
    BaseGovernanceFramework,
    BaseToolService,
    BaseWorkflow,
    Step,
    Steps,
    create_governed_agent,
)
from e2a_cqrs_base import BaseCommandService, BaseOrchestrator, BaseQueryService
from e2a_inmemory_adapters import (
    InMemoryCheckpointStore,
    InMemoryIdempotencyStore,
    InMemoryTransactionalStore,
)
from e2a_managed.swap import managed_replay
from e2a_simulated_llm import SimulatedLLMService
```

## 1. The invoice service

This is a normal service with fixed rules, built with [E2A CQRS](cqrs/index.md). Other programs can call it too, with no AI. It changes the invoice and records the event `InvoiceAdjusted`.

<!-- part -->
```python
class Adjust(BaseModel):
    invoice: str
    new_total: int


class Invoice(BaseModel):
    invoice: str
    total: int
    outcome: str = 'COMMITTED'


class AdjustInvoice(BaseCommandService):
    input_dto_model, output_dto_model = Adjust, Invoice

    def _execute_business_logic(self, request, config, **kwargs):
        return Invoice(invoice=request.invoice, total=request.new_total)

    def _entity_key(self, invoice, **kwargs):
        return f"{kwargs['tenant_id']}/{invoice.invoice}"

    def _execute_outbox_commit(self, invoice, config, **kwargs):
        config['events'].append(f'InvoiceAdjusted {invoice.invoice} {invoice.total}')

    def _synchronize_cache(self, invoice, config, **kwargs):
        pass


class InvoiceService(BaseOrchestrator):
    def _is_read_scenario(self, state, config):
        return False

    def _get_query_service(self, resource, config):
        raise NotImplementedError

    def _get_command_service(self, action, config):
        return AdjustInvoice()

    def _generate_idempotency_key(self, state, config, **kwargs):
        return f"adjust-{state['invoice']}"

    def _handle_error(self, error, state, config, **kwargs):
        state['error'] = str(error)
```

In a real service the event goes into the outbox in the same transaction as the invoice, as the [CQRS guide](cqrs/guides.md) shows. A list keeps this example short.

## 2. Two tools

The agent layer reaches the service only through tools. `ReadInvoice` reads. `PostAdjustment` is marked `material`, so only a hook that is allowed to change data can call it.

<!-- part -->
```python
class Tool(BaseToolService):
    def __init__(self, service_config):
        self.config = service_config

    def _get_endpoint(self, config=None, tenant_id=None, **kwargs):
        return tenant_id

    def _validate_input(self, payload, config=None, **kwargs):
        return True

    def _build_payload(self, payload, config=None, **kwargs):
        return payload


class ReadInvoice(Tool):
    async def _send_request(self, tenant, body, **kwargs):
        value, version = self.config['transactional_store'].get_versioned(
            f"{tenant}/{body['invoice']}"
        )
        return {
            'physical_success': True,
            'body': {
                'billed': value['total'],
                'agreed': 100,
                'version': version,
                'difference': value['total'] - 100,
            },
        }


class PostAdjustment(Tool):
    material = True

    async def _send_request(self, tenant, body, **kwargs):
        done = InvoiceService().execute(
            {'tenant_id': tenant, **body},
            self.config,
            idempotency_key=kwargs['idempotency_key'],
        )
        saved = done.get('outcome') == 'COMMITTED'
        return {
            'physical_success': saved,
            'outcome': 'COMMITTED' if saved else 'NOT_COMMITTED',
        }
```

The tool reports what the service really did. It does not report success because a call returned.

## 3. The agent that explains

<!-- part -->
```python
explain = create_governed_agent(
    name='explain',
    instructions='Explain the difference between billed and agreed. Never post.',
    reads=['read_invoice'],
    prepare=lambda state, read: read.call(
        'read_invoice', {'invoice': state['invoice']}
    )['body'],
    evaluate=lambda answer, facts: str(facts['difference']) in answer,
)
```

`prepare` reads the facts, the model writes one sentence, and `evaluate` checks that the sentence contains the real difference.

## 4. The workflow and its approval rule

<!-- part -->
```python
class Post(BaseAgent):
    def _prepare(self, state, ctx, io_read):
        # after an approval, keep the facts that were approved
        if not state.get('approval_granted'):
            state['to_approve'] = io_read.call(
                'read_invoice', {'invoice': state['invoice']}
            )['body']

    def _build_messages(self, state, ctx):
        return None  # no model in this step

    def _act(self, state, ctx, io_modify):
        facts = state['to_approve']
        return [
            io_modify.call(
                'post_adjustment',
                {
                    'invoice': state['invoice'],
                    'new_total': facts['agreed'],
                    'expected_version': facts['version'],
                },
            )
        ]


class SettleException(BaseWorkflow):
    def _build_workflow(self, ctx):
        # material=True on the first step takes the request key before anything runs:
        # a repeat gets the stored result, and the model is not called again
        return Steps(
            Step('explain', explain, material=True),
            Step('post', Post(), material=True),
        )

    def _generate_idempotency_key(self, state, ctx):
        return f"settle-{state['invoice']}"

    def _handle_error(self, error, state, ctx):
        state['error'] = str(error)


class Controls(BaseGovernanceFramework):
    tool_policy = {
        'explain': ['read_invoice'],
        'Post': ['read_invoice', 'post_adjustment'],
    }
    stages = [
        ApprovalStage(
            required=lambda state, ctx: state.get('to_approve', {}).get(
                'difference', 0
            )
            > 10
        )
    ]
```

Three details matter:

- **The amount comes from the agreement**, not from the model's text.
- **The approved facts are kept.** After the pause, the workflow uses the version the second person saw.
- **The approval rule is outside the agent.** Here, a difference above 10 needs a second person.

## 5. Connect the outside

<!-- part -->
```python
def landscape(profile='anthropic_bedrock', answer='Billed 20 more than agreed.'):
    invoices = {
        'transactional_store': InMemoryTransactionalStore(),
        'events': [],
        'idempotency_store': InMemoryIdempotencyStore(),
    }
    invoices['transactional_store'].put_if_version(
        't1/7', {'invoice': '7', 'total': 120}, None
    )
    return invoices, {
        'llm_service': managed_replay(
            SimulatedLLMService(default_response=answer), profile
        ),
        'tools': {
            'read_invoice': ReadInvoice(invoices),
            'post_adjustment': PostAdjustment(invoices),
        },
        'governance_engine': Controls(),
        'idempotency_store': InMemoryIdempotencyStore(),
        'checkpoint_store': InMemoryCheckpointStore(),
    }
```

`managed_replay` runs the provider's real SDK against a prepared answer. In your service, replace that line with `bindings_from_profile(profile).llm_service`, and the stores in memory with your own. See [Choose a provider](providers/index.md).

<!-- part -->
```python
flow = SettleException()
request = {
    'tenant_id': 't1',
    'invoice': '7',
    'requested_by': 'asha',
    'query': 'Why is invoice 7 too high?',
}


def approve(paused, config):
    return flow.resume(
        paused['checkpoint_id'],
        {'approved': True, 'decided_by': 'ravi'},
        config,
        tenant_id='t1',
    )
```

## Run it on ten providers

Asha asks, Ravi approves, and then Asha's request is sent a second time.

<!-- run -->
```python
for profile in (
    'gemini_api',
    'google_vertex',
    'openai_azure',
    'anthropic_bedrock',
    'anthropic_claude_platform_aws',
    'ogx_aws',
    'grok_api',
    'grok_azure',
    'grok_bedrock',
    'grok_vertex',
):
    invoices, config = landscape(profile)
    paused = flow.execute(dict(request), config)
    done = approve(paused, config)
    again = flow.execute(dict(request), config)
    print(
        profile,
        paused['status'],
        done['outcome'],
        again['status'],
        invoices['events'],
    )
```

<!-- output -->
```text
gemini_api AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
google_vertex AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
openai_azure AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
anthropic_bedrock AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
anthropic_claude_platform_aws AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
ogx_aws AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
grok_api AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
grok_azure AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
grok_bedrock AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
grok_vertex AWAITING_WEBHOOK COMMITTED REPLAYED ['InvoiceAdjusted 7 100']
```

Each line shows the pause, the posting, the repeated request and the events. There is **one event on every provider**, although the request was sent twice.

## When something goes wrong

**The model gives a wrong number.** The check refuses the answer. The user sees a safe text, and nothing is posted.

<!-- run -->
```python
invoices, config = landscape(answer='Billed 25 more than agreed.')
wrong = flow.execute(dict(request), config)
print(
    'Wrong answer:',
    wrong['steps'][-1]['status'],
    '|',
    wrong['response']['text'],
    invoices['events'],
)
```

<!-- output -->
```text
Wrong answer: FALLBACK | This answer could not be verified. Please refer it to a person. []
```

**Someone changes the invoice while the approval is waiting.** The approved version is no longer the current one, so the service refuses to post.

<!-- run -->
```python
invoices, config = landscape()
paused = flow.execute(dict(request), config)
# someone else edits the invoice
invoices['transactional_store'].put_if_version(
    't1/7', {'invoice': '7', 'total': 110}, 1
)
print('Changed meanwhile:', approve(paused, config)['outcome'], invoices['events'])
```

<!-- output -->
```text
Changed meanwhile: NOT_COMMITTED []
```

Nothing was changed, and the request is finished with that result. To try again, start a new request with a new key, so that a person approves the new facts. This example uses the invoice number as the key; in your service, include the exception or the invoice version.

## What to use next

- [Change data with an approval](core/guides.md#change-data-with-an-approval): the approval alone, in a shorter example
- [E2A CQRS guides](cqrs/guides.md): the outbox, versions and lost responses
- [Adaptive agents](orchestration.md): let the model choose which evidence to read, inside a budget
- [Build](build/index.md): generate a service like this one
- [Known limits](core/limits.md#known-limits)
