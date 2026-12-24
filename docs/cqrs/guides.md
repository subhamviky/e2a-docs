# CQRS how-to guides

The samples run offline. Each guide stands on its own.

## Save a change and its event together

A change without its event leaves other systems with old data. An event without its change is worse. The safest way is one atomic write for both. Use it for every command whose event matters.

<!-- run -->
```python
from pydantic import BaseModel
from e2a import ConcurrencyConflict
from e2a_cqrs_base import BaseCommandService
from e2a_inmemory_adapters import InMemoryTransactionalStore


class Outbox(list):                          # in a real service: the outbox of your cloud store
    add = list.append


class Invoice(BaseModel):
    invoice: str
    total: int


class AdjustInvoice(BaseCommandService):
    input_dto_model = output_dto_model = Invoice

    def _execute_business_logic(self, request, config, **kwargs):
        return request

    def _commit_versioned(self, invoice, config, **kwargs):
        """The invoice and its event are saved in one atomic write."""
        event = {'destination': 'invoices', 'body': invoice.model_dump(),
                 'tenant_id': kwargs['tenant_id'], 'idempotency_key': kwargs['idempotency_key']}
        result = config['transactional_store'].put_if_version(
            f"{kwargs['tenant_id']}/{invoice.invoice}", invoice.model_dump(),
            kwargs.get('expected_version'), config, outbox=[event])
        if not result.committed:
            raise ConcurrencyConflict(f'the invoice is now at version {result.current_version}')
        return result

    def _execute_outbox_commit(self, invoice, config, **kwargs):
        pass                                 # already saved above

    def _synchronize_cache(self, invoice, config, **kwargs):
        pass


outbox = Outbox()
config = {'transactional_store': InMemoryTransactionalStore(outbox=outbox)}
change = AdjustInvoice()

change.mutate({'invoice': '7', 'total': 120}, config, tenant_id='t1', idempotency_key='a')
change.mutate({'invoice': '7', 'total': 100}, config, tenant_id='t1', idempotency_key='b', expected_version=1)
try:                                         # someone else still works with version 1
    change.mutate({'invoice': '7', 'total': 90}, config, tenant_id='t1', idempotency_key='c', expected_version=1)
except ConcurrencyConflict as conflict:
    print('Refused:', conflict)
print([event['body']['total'] for event in outbox])
```
<!-- output -->
```text
Refused: the invoice is now at version 2
[120, 100]
```

The refused change wrote no event. The cloud stores in `e2a-adapters` offer the same `outbox` argument for DynamoDB, Firestore and Cosmos DB.

Without this, the command saves the change first and calls `_execute_outbox_commit` second. If the second step fails, the change stays and the event is missing.

## Protect against two editors

1. Read the data with its version: `store.get_versioned(key)` returns the value and the version.
2. Send that number back with the command, as `expected_version`.
3. Return the storage key from `_entity_key`, as in the [quickstart](index.md#quickstart), or commit yourself as above.

A new record has no version, so leave `expected_version` out. After a `CONFLICT`, load the data again and let the user or the rule decide again. Do not send the old decision a second time.

## Share one read between many callers

Give the configuration a `cache_store`. When many callers in one service instance miss the cache together, one of them reads the database and the others wait for it.

<!-- run -->
```python
import threading, time
from pydantic import BaseModel
from e2a_cqrs_base import BaseQueryService
from e2a_inmemory_adapters import InMemoryCacheStore


class Invoice(BaseModel):
    invoice: str
    total: int


class ReadInvoice(BaseQueryService):
    output_dto_model = Invoice
    reads = 0

    def _generate_cache_key(self, query, tenant_id):
        return f"{tenant_id}/invoice/{query['invoice']}"      # always start with the tenant

    def _execute_db_read(self, query, config, **kwargs):
        self.reads += 1
        time.sleep(0.05)
        return {'invoice': query['invoice'], 'total': 100}

    def _read_from_cache(self, key, io_config):               # used only without a cache_store
        return None

    def _write_to_cache(self, key, data, io_config):
        pass


query, config = ReadInvoice(), {'cache_store': InMemoryCacheStore()}
callers = [threading.Thread(target=query.fetch, args=({'invoice': '7'}, config), kwargs={'tenant_id': 't1'})
           for _ in range(20)]
[c.start() for c in callers]
[c.join() for c in callers]
print('20 callers,', query.reads, 'database read')
```
<!-- output -->
```text
20 callers, 1 database read
```

**Start every cache key with the tenant.** Otherwise one company could receive the cached data of another.

## Use real stores

The samples keep everything in memory. In a service, a [provider profile](../providers/index.md) supplies the stores:

```python
from e2a import bindings_from_profile

config = bindings_from_profile('anthropic_bedrock').config()
state = service.execute(command, config)
```

The idempotency store and the transactional store must be shared by all instances of the service. The provider's model is not called.

## Good to know

| Topic | What to do |
|---|---|
| An approval by a second person | Use a [Core workflow](../core/guides.md#change-data-with-an-approval). Its pause and `resume()` check who decides. |
| `BaseObservability`, `BaseGovernanceFramework`, `BaseValidationService` and `ValidationResult` exist in both profiles | For CQRS, import them from `e2a_cqrs_base`. |
| A slow command | It is reported in the log as `command_latency_slo_breached` and still returns its result. |
| A slow query | It raises `NFRViolationError`, because nothing was changed and it is safe to ask again. |

## Known limits

| Limit | What to do |
|---|---|
| If the cache update fails after a saved command, a repeat runs the command again ([issue 117](https://github.com/subhamviky/e2a-framework/issues/117)). | Catch cache errors inside `_synchronize_cache`, and use the version check. |
| A command that is cancelled before it saves is recorded as done ([issue 116](https://github.com/subhamviky/e2a-framework/issues/116)). | Catch the cancellation in your service, set the outcome to `UNKNOWN` and reconcile. |
| With DynamoDB or Firestore, a saved change can be reported as `CONFLICT` when its answer is lost ([issue 115](https://github.com/subhamviky/e2a-framework/issues/115)). | Load the data and check whether your change is already there before you decide again. |
