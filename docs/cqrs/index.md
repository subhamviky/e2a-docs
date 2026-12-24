# E2A CQRS

E2A CQRS runs business requests in which **no model decides anything**, under the same rules as an agent. A command changes data. A query reads it. The two never share a path.

## The problem it solves

Most work around an agent is ordinary software: read an invoice, save an adjustment, show the result. If only the agent follows the rules, the normal screen beside it can still post twice or overwrite a newer version. CQRS closes that gap.

| Question | CQRS answer |
|---|---|
| The user clicked twice | The second command gets the first result, `REPLAYED` |
| Two people changed the same invoice | The store accepts one. The other gets `CONFLICT` and must look again |
| Twenty screens ask for the same invoice at once | One database read per service instance, shared by all |
| Other systems must hear about the change | An event is saved with the change, in one write |

## When to use it

| Your situation | Use |
|---|---|
| Fixed rules decide, and no model is needed | E2A CQRS |
| A model explains or proposes | [E2A Core](../core/index.md) |
| A model proposes, then fixed rules post | A Core workflow, with the posting as its last step |
| One change needs a second person's approval | E2A CQRS. [Example](guides.md#ask-a-second-person) |
| Several steps, and one of them needs an approval | [A Core workflow](../core/guides.md#change-data-with-an-approval); no model is needed in its steps |

## Quickstart

CQRS is part of the Core package, so there is nothing more to install.

```bash
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.22.0"
```

This service adjusts an invoice, repeats the same command, and reads the result.

<!-- run -->
```python
from pydantic import BaseModel
from e2a_cqrs_base import BaseCommandService, BaseOrchestrator, BaseQueryService
from e2a_inmemory_adapters import InMemoryIdempotencyStore, InMemoryTransactionalStore


class Adjust(BaseModel):                     # what the caller may send
    invoice: str
    new_total: int


class Invoice(BaseModel):                    # what is stored and returned
    invoice: str
    total: int
    outcome: str = 'COMMITTED'               # returned only after the store accepted the change


class AdjustInvoice(BaseCommandService):
    input_dto_model, output_dto_model = Adjust, Invoice

    def _execute_business_logic(self, request, config, **kwargs):
        return Invoice(invoice=request.invoice, total=request.new_total)

    def _entity_key(self, invoice, **kwargs):            # turns on the version check
        return f"{kwargs['tenant_id']}/invoice/{invoice.invoice}"

    def _execute_outbox_commit(self, invoice, config, **kwargs):
        config['events'].append(f'InvoiceAdjusted {invoice.invoice}')

    def _synchronize_cache(self, invoice, config, **kwargs):
        pass


class ReadInvoice(BaseQueryService):
    output_dto_model = Invoice

    def _generate_cache_key(self, query, tenant_id):
        return f"{tenant_id}/invoice/{query['invoice']}"

    def _execute_db_read(self, query, config, **kwargs):
        return config['transactional_store'].get(self._generate_cache_key(query, kwargs['tenant_id']))

    def _read_from_cache(self, key, io_config):
        return None

    def _write_to_cache(self, key, data, io_config):
        pass


class InvoiceService(BaseOrchestrator):
    def _is_read_scenario(self, state, config):
        return state['action'] == 'read'

    def _get_query_service(self, resource, config):
        return ReadInvoice()

    def _get_command_service(self, action, config):
        return AdjustInvoice()

    def _generate_idempotency_key(self, state, config, **kwargs):
        return f"{state['action']}-{state['invoice']}-{state.get('new_total')}"

    def _handle_error(self, error, state, config, **kwargs):
        state['error'] = str(error)


config = {'transactional_store': InMemoryTransactionalStore(),
          'idempotency_store': InMemoryIdempotencyStore(), 'events': []}
service = InvoiceService()
command = {'tenant_id': 't1', 'action': 'adjust', 'invoice': '7', 'new_total': 100}

first = service.execute(dict(command), config)
again = service.execute(dict(command), config)
found = service.execute({'tenant_id': 't1', 'action': 'read', 'invoice': '7'}, config)
print(first['total'], first['outcome'])
print(again['status'], again['outcome'])
print(found['total'], config['events'])
```
<!-- output -->
```text
100 COMMITTED
REPLAYED COMMITTED
100 ['InvoiceAdjusted 7']
```

The command ran twice, but the invoice changed once and one event was written.

## The four parts

| Part | Its job | You write |
|---|---|---|
| `BaseOrchestrator` | Receives every request; owns the key, the deadline and the log | Which requests are reads, which service handles them, the business key, the error handling |
| `BaseCommandService` | Checks the input, applies your rule, saves the result | The rule, the event, the cache update |
| `BaseQueryService` | Reads through a cache | The cache key and the database read |
| `BaseGovernanceFramework` | Limits and screens a request before any service runs | The screening rules |

You call `execute()` on the orchestrator. It is the only entrance.

## One command, step by step

1. **Tenant and key.** A request without a tenant is refused. The caller's key is used, or yours is made from the business data.
2. **Claim.** The first request with a key owns the work. A repeat gets a typed answer and nothing runs again. The same key with other content is a `CONFLICT`.
3. **Governance.** If you configured an engine, it can refuse the request here, or [ask a second person](guides.md#ask-a-second-person).
4. **Input check.** The request must fit your Pydantic model.
5. **Your rule.** `_execute_business_logic` returns the new version of the data.
6. **Save, if the version still matches.** The store compares and writes in one step.
7. **Event, then cache.** Other systems hear about it, and the old cached copy is replaced.
8. **Settle.** The result is stored under the key, for the next repeat.

A query is shorter: tenant, governance, cache, and the database only when the cache is empty.

## What a request can return

| `status` | Meaning | What the caller does |
|---|---|---|
| Your own status, or none | The request ran | Use the result |
| `REPLAYED` | It ran before; this is the first result | Use the result |
| `AWAITING_WEBHOOK` | It waits for a second person | Show the `checkpoint_id` to an approver |
| `REJECTED` | The approver said no; nothing ran | Tell the requester |
| `IN_PROGRESS` | The first request is still running | Ask again later |
| `CONFLICT` | The data changed, or the key was used for something else | Load the data again and decide again |
| `RECOVERY_REQUIRED` | An earlier attempt may have worked | Reconcile it with the ledger first |
| `FAILED_FINAL` | It cannot succeed as it is | Correct the request |

Next: [how-to guides](guides.md) and the [API reference](reference.md). The design behind it is in the [CQRS playbook](https://github.com/subhamviky/e2a-framework/blob/main/docs/CQRS_IMPLEMENTATION_PLAYBOOK.md).
