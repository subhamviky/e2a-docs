# API contracts

<p class="e2a-jump"><a href="#rules-for-every-call">Rules</a> <a href="#baseworkflowexecute">Workflow</a> <a href="#baseagentrun">Agent</a> <a href="#basetoolserviceexecute">Tools</a> <a href="#baseragpipelineretrieve">RAG</a> <a href="#baseidempotencystore">Idempotency</a> <a href="#baseorchestratorexecute">Orchestrator</a></p>

What you can rely on when you call E2A: what a call needs, what it returns, what it stores, and what happens when it is sent twice. This page covers the 25 most important calls. Every public name is in the [references](core/reference.md).

These contracts are for the versions [on this site](versions.md). E2A is before 2.0, so a new version can change one; the changelog then marks it "Behaviour change".

| Part | Calls |
|---|---|
| [Workflow](#baseworkflowexecute) | `BaseWorkflow.execute`, `BaseWorkflow.resume` |
| [Agent and tools](#baseagentrun) | `BaseAgent.run`, `create_governed_agent`, `io_read.call`, `io_modify.call`, `BaseToolService.execute`, `BaseMCPServer.serve` |
| [Search](#baseragpipelineretrieve) | `BaseRAGPipeline.retrieve`, `BaseIndexingPipeline.ingest` |
| [Connections](#bindings_from_profile) | `bindings_from_profile`, `Bindings.verify` |
| [Stores](#baseidempotencystore) | `BaseIdempotencyStore`, `BaseCheckpointStore` |
| [Messages and repair](#idempotentconsumerconsume) | `IdempotentConsumer.consume`, `BaseOutboxSweeper.sweep`, `BaseReconciliationService.reconcile` |
| [CQRS](#baseorchestratorexecute) | `BaseOrchestrator.execute`, `BaseOrchestrator.resume` |
| [Adaptive agents](#adaptiveevidenceagentinvestigate) | `AdaptiveEvidenceAgent.investigate`, `Dispatcher.submit`, `Dispatcher.decide`, `converse` |
| [Build and release](#aidlcpipelineorchestratorexecute_pipeline) | `AIDLCPipelineOrchestrator.execute_pipeline`, `run_release_gate` |

## Rules for every call

- **Pass the tenant to every call.** Without it, a workflow, a command, a search, a decision or an agent's run ends with an error.
- **Settings have one order:** the call, then the config, then the environment, then the default.
- **An outcome is one of three.** `COMMITTED`: the change was made. `NOT_COMMITTED`: it was not. `UNKNOWN`: it may have been made, so look in the system of record.
- **Calls are synchronous**, unless the contract says otherwise. In an async web service, run them in a worker thread.
- **One instance can serve many requests** when your hooks keep nothing on `self`. Everything about a request belongs in its `state`.
- **Safe across several processes** means: with a store that all of them share. The in-memory stores are for tests and one process.

## BaseWorkflow.execute

`execute(state, config, **kwargs)` runs one business request.

### Before the call

| You need | Why |
|---|---|
| `state['tenant_id']`, or a `ctx` that has it | `ValueError` without it |
| `state['requested_by']` (or `user_id`), from the signed-in user | Without it, nobody can approve |
| `config['idempotency_store']` | Without it, nothing stops a repeat |
| `config['checkpoint_store']` | Without it, a paused request cannot continue |

`execute` writes into the `state` you pass, and returns it. Pass a copy when you still need the original.

### The request key

1. A key that you pass as `idempotency_key` (in the call, in `ctx` or in the state) is used first.
2. Otherwise your `_generate_idempotency_key` makes one from the business data, for example the invoice number.
3. The key is stored for the tenant, with a fingerprint of the request. `approval_granted`, `approved_by` and `checkpoint_id` in the request are removed first.

A key is kept for 24 hours (`idempotency_ttl_seconds`). After that, the same request is a new one.

### Building and running the steps

- `_build_workflow(ctx)` runs once for each request and returns the `Steps`. It must have no side effects, because `resume()` runs it again.
- The key is claimed before the first step with `material=True`, or before the first step when none is marked. Steps before it only read, and a repeat runs them again.
- **Mark every step that changes data with `material=True`.** One approval covers one such step.
- A step that is not `DONE` ends the request. So does `stop_if`.

### What you get back

Look at `status` first. **When the steps ran, there is no `status`:** then look at `outcome` and at the last entry of `steps`.

| You see | It means | Send it again? |
|---|---|---|
| No `status`, `outcome: COMMITTED` | The change was made, even if a later step failed | Not needed; a repeat gets `REPLAYED` |
| No `status`, `outcome: NOT_COMMITTED` | The system of record said no | A repeat gets the same answer. For a new attempt, use a new key |
| No `status`, `outcome: UNKNOWN` | It may have been made | No. Compare with the system of record, then settle the key |
| No `status`, a step `REFUSED` | A rule refused it. See `refusal`: `code`, `stage`, `reason`, `retryable` | Only when `retryable` is true |
| No `status`, a step `FAILED` | An error. See `failure`: `error`, `retryable` | Only when `retryable` is true |
| No `status`, a step `FALLBACK` | The answer failed your check, and the caller gets the safe text | A repeat gets the same text |
| No `status`, empty `steps`, and the key in `failed_keys` | It ended before the first step, for example because the store did not answer. Your `_handle_error` got the error | Yes |
| `AWAITING_WEBHOOK` and `checkpoint_id` | A second person must decide | It keeps the same approval task |
| `REPLAYED`, with `replayed: True` | The key was used before; this is the first result | Not needed |
| `IN_PROGRESS` | Another call is working on it now | Later |
| `CONFLICT` | The key was used with other content | With a new key |
| `RECOVERY_REQUIRED` | An earlier attempt may have made the change | No. Settle the key first |
| `FAILED_FINAL` | It failed in a way that a repeat cannot repair | With a corrected request and a new key |

The state also holds `idempotency_key`, `correlation_id`, `steps`, `trajectory`, `message_log` and `failed_keys`. A replay returns only `response`, `outcome` and the token count of the first run. Override `_replayable_result` to store more.

### The same call, seven times

<!-- run -->
```python
from e2a import BaseAgent, BaseToolService, BaseWorkflow, Step, Steps
from e2a_inmemory_adapters import InMemoryIdempotencyStore


class Ledger(BaseToolService):
    material = True
    answer = {'physical_success': True}

    def _get_endpoint(self, config=None, tenant_id=None, **kwargs):
        return 'https://ledger.example.com/adjustments'

    def _validate_input(self, payload, config=None, **kwargs):
        return True

    def _build_payload(self, payload, config=None, **kwargs):
        return payload

    async def _send_request(self, endpoint, body, **kwargs):
        if self.answer is None:
            raise TimeoutError                         # the ledger did not answer
        return dict(self.answer)


class Post(BaseAgent):
    def _build_messages(self, state, ctx):
        return None

    def _act(self, state, ctx, io_modify):
        return [io_modify.call('ledger', {'amount': state['amount']})]


class Adjust(BaseWorkflow):
    def _build_workflow(self, ctx):
        return Steps(Step('post', Post(), material=True))

    def _generate_idempotency_key(self, state, ctx):
        return f"adjust-{state['invoice']}"

    def _handle_error(self, error, state, ctx):
        state['error'] = str(error)


ledger = Ledger()
config = {'tools': {'ledger': ledger}, 'idempotency_store': InMemoryIdempotencyStore()}


def show(what, invoice, amount):
    state = Adjust().execute({'tenant_id': 't1', 'invoice': invoice, 'amount': amount}, config)
    print(f"{what}: {state.get('status', '-')}, {state.get('outcome', '-')}")


show('1. First request', '7', 20)
show('2. Sent again', '7', 20)
show('3. Same key, other amount', '7', 25)

ledger.answer = None
show('4. The ledger does not answer', '8', 20)
show('5. Sent again', '8', 20)

ledger.answer = {'physical_success': False}
show('6. The ledger says no', '9', 20)
show('7. Sent again', '9', 20)
```

<!-- output -->
```text
1. First request: -, COMMITTED
2. Sent again: REPLAYED, COMMITTED
3. Same key, other amount: CONFLICT, -
4. The ledger does not answer: -, UNKNOWN
5. Sent again: RECOVERY_REQUIRED, -
6. The ledger says no: -, NOT_COMMITTED
7. Sent again: REPLAYED, NOT_COMMITTED
```

### Approval pauses

A stage that needs a person stops the step before it changes anything. The state after the step's own reads is saved, and `execute` returns `AWAITING_WEBHOOK`. The process can end now. The approval can come days later, on another instance.

- **The pause comes before the first change:** the key is free again. The same request, sent again, pauses again and gets the same `checkpoint_id`.
- **The pause comes after a change:** the key stays closed. A repeat gets `RECOVERY_REQUIRED`, and only `resume()` goes on.
- An agent that changes data and then asks for an approval in the same step is stopped with an error. Put the approval before the change, or in a later step.

### Errors and lost processes

- An error in a step does not reach your code. It is recorded in `failure`, your `_handle_error` hook runs, and the key goes to `failed_keys` and to your `_send_to_dlq` hook. You get an exception for a missing tenant, and when the result cannot be stored after the steps ran. In the second case, do not send the request under a new key: the old one answers `RECOVERY_REQUIRED` after its lease.
- **When the process dies, is cancelled or exits**, nobody knows whether the change was made. The key stays `IN_PROGRESS` until its lease ends (300 seconds, `idempotency_lease_seconds`). Then a repeat gets `RECOVERY_REQUIRED`. Keep the lease longer than your slowest request.

### Who repairs an unknown outcome

E2A stops the repeat. Finding the truth is your part, because only you can read your ledger.

| The ledger shows | Do this |
|---|---|
| The posting is there | `store.claim(key, recover=True, …)`, then `store.complete(key, result, …)` |
| It is not there | `store.claim(key, recover=True, …)`, then `store.fail(key, retryable=True, …)`; a repeat runs |

[`BaseReconciliationService.reconcile`](#basereconciliationservicereconcile) does this on a schedule for messages that failed.

### Parallel calls and extension points

Two calls with the same key at the same moment: one runs, the other gets `IN_PROGRESS`. Two different keys do not wait for each other.

You implement `_build_workflow`, `_generate_idempotency_key` and `_handle_error`. You can override `_request_fingerprint`, `_requires_idempotency_claim`, `_replayable_result`, `_physical_outcome` and, for approvals, `_authorize_decision` and `_rehydrate_state`. `execute` and `resume` stay as they are.

## BaseWorkflow.resume

`resume(checkpoint_id, decision, config, tenant_id=…)` continues a paused request. `decision` is `{'approved': True, 'decided_by': 'ravi'}`, with a `reason` if you want to keep one.

| | |
|---|---|
| **Needs** | `tenant_id` and `config['checkpoint_store']`; `ValueError` without them. Take `decided_by` from the signed-in user. |
| **Returns, approved** | The same results as `execute`. It goes on at the paused step, which runs again from its start, under the original key. |
| **Returns, rejected** | `status: REJECTED`, and `decision_reason` when a reason was given. Nothing runs. |
| **Raises** | `ResumeRefused` with `code`: `UNKNOWN_CHECKPOINT` (not there, or of another tenant), `ALREADY_DECIDED`, `APPROVAL_EXPIRED` (it waited longer than `approval_ttl_seconds`), or `DECIDER_REFUSED` (the requester, or a request without a requester) |
| **Sent twice** | The first decision wins; the second gets `ALREADY_DECIDED`. The same holds for two people at the same moment. |
| **Watch for** | The decision is stored before the step runs. If the process dies between the two, send the original request again: it asks for a new approval, or answers `RECOVERY_REQUIRED` when the change may have been made. |
| **You extend** | `_authorize_decision` for roles, limits or a delegate; `_rehydrate_state` for what the step sees |

## run_turn

`run_turn(store, identity, conversation_id, turn_id, question, work, config=…)` runs one chat turn at most once. `work(history, key)` gets the earlier turns and a request key, runs your workflow, and returns a `TurnAnswer`. [Example](core/guides.md#keep-a-conversation)

| | |
|---|---|
| **Needs** | A conversation that the store has created, and a `turn_id` from the client: new for each question, the same for a retry |
| **`DONE`** | The work ran now. `answer` has its answer, and `entry` what was stored. |
| **`REPEATED`** | The turn has ended before. Nothing ran. The status of `entry` says how: `DONE`, `FAILED` or `ABANDONED`. |
| **`UNRESOLVED`** | The turn has no result: it still runs, or its process stopped. Nothing ran. |
| **Raises** | `ConversationConflict` when another turn is open. An error of `work` closes the turn as `FAILED` and is raised again. |
| **Stored** | Question, tool calls with results, and answer, after your masking rule. A refused or failed run is stored without text. |
| **You extend** | `memory=` for another choice of history, `visible=` to check again who may see an earlier turn |

## BaseAgent.run

`run(state, config, tenant_id=…)` runs one agent. A workflow calls it for each step; you can call it yourself for a read-only agent.

| | |
|---|---|
| **Needs** | A model in `config['llm_service']`, unless `_build_messages` returns `None` |
| **Order** | Screening stages, `_prepare`, deciding stages, `_apply_policy`, `_build_messages`, the model, `_evaluate_output`, `_act`, `_confirm`, masking. You cannot change it. |
| **Returns** | The state, with `response` and `evaluation`: `ACCEPTED` or `FALLBACK`. A score below `min_confidence` (0.85) gives your `_fallback` text, and `_act` does not run. |
| **Errors** | Not raised: see `refusal` and `failure` in the state. Only a pause for an approval leaves `run`, for the workflow to catch. `ValueError` when the tenant is given twice and differs. |
| **Deadline** | After it, `_act` is skipped and the outcome is `NOT_COMMITTED` |
| **Too slow** | `slo_breached` is recorded after `max_latency`; the result still counts |
| **Sent twice** | **It runs twice.** `run` takes no key. Put an agent that changes data in a workflow. |
| **You extend** | The hooks whose names start with `_`. `_evaluate_output` and `_fallback` are needed for a model step. |

## create_governed_agent

Builds a read-only agent from a function that reads and a check. It is marked experimental.

| | |
|---|---|
| **Needs** | `name`, `instructions` and `evaluate`. `TypeError` or `ValueError` when one is missing or wrong; nothing is called yet. |
| **Returns** | A `BaseAgent`. Run it with `run({'query': …}, config, tenant_id=…)`. |
| **`prepare(state, read)`** | Returns the facts. `read` reaches only the tools named in `reads`, and never one that changes data. |
| **`evaluate(answer, facts)`** | Returns true or false, a score from 0 to 1, or an `EvalOutcome` |
| **Not accepted** | The caller gets `fallback`, and `response['degraded']` is true |
| **Parallel calls** | Safe: the agent holds only its definition |

## io_read.call and io_modify.call

How a hook reaches a tool. E2A creates both objects; you never do.

| | `io_read.call(name, payload)` | `io_modify.call(name, payload, idempotency_key=None)` |
|---|---|---|
| **You get it in** | `_prepare`, `_apply_policy`, `_confirm` | `_act` |
| **Tools** | Only those with `material = False` | Only those with `material = True` |
| **Key** | Not needed | The request's key, or a narrower one that you pass; `ValueError` without one |
| **Repeats** | Up to 3 retries (`retries`) | Sent once, unless the tool sets `honours_idempotency_key = True` |
| **Connection breaks** | `physical_success: False` | `outcome: UNKNOWN` |
| **After the deadline** | The time that is left limits the call | Not sent: `NOT_COMMITTED` |

Both raise `KeyError` for a tool that is not configured, and `ToolDenied` for one that this agent may not use. Every call is recorded in `state['trajectory']`. In async code on E2A's own loop, use `acall`.

**More than one posting in a step** needs one key for each, for example `f"{ctx.idempotency_key}:fee"`. When their outcomes differ, the request is `UNKNOWN`.

## BaseToolService.execute

`await execute(payload, config, …)` is what `io_read` and `io_modify` call. You write the hooks of the tool.

| | |
|---|---|
| **You write** | `_get_endpoint`, `_validate_input`, `_build_payload` and `_send_request` |
| **`_send_request` returns** | A dictionary with `physical_success`: true only when the other system confirmed it |
| **Raises** | `TransportMissing` without `_send_request`; `ValueError` when `_validate_input` says no or the tenant differs |
| **Timeout** | 5 seconds (`timeout`), never past the deadline. The result is `status: UNKNOWN`, not an exception. |
| **Retries** | A read: up to 3. A tool that changes data: none, unless `honours_idempotency_key = True`. Set it only when the other system recognises a repeated key. |
| **Async** | Yes: this one is a coroutine |
| **Parallel calls** | Safe. One instance shares a retry budget, a circuit breaker and a limit on parallel calls, so keep one instance for each target. |

## BaseMCPServer.serve

`serve(request, config, tenant_id=…, idempotency_key=…)` answers one JSON-RPC message. `serve_async` is the same for an async host.

| | |
|---|---|
| **Your part** | The web server and the sign-in. Pass the tenant from the verified token. |
| **Answers** | `initialize`, `ping`, `tools/list`, `tools/call` and notifications. Another method gets error `-32601`. |
| **A notification** | Returns `{}`: send 202 without a body |
| **Wrong arguments or an unknown tool** | `isError: true` in the result, and the tool is not called |
| **A tool that changes data** | Refused, unless your `_authorize_material` returns `True` and the call has a tenant and an `idempotency_key` |

## BaseRAGPipeline.retrieve

`retrieve(query, config, tenant_id=…)` finds passages.

| | |
|---|---|
| **Needs** | A tenant, or a `ctx`; `ValueError` without it. An `embedding_model`, or an index with `keyword_search = True`. |
| **Returns** | A list of passages, best first: at most `rag_top_k` (5), or `rerank_top_n` when it is set. An empty list means that nothing was found. |
| **Tenants** | It searches only the space of this tenant |
| **Errors** | Raised to you: an index that does not answer is not an empty list |
| **Sent twice** | Safe: it only reads |
| **You extend** | `_evaluate_answer`, which is required, and `_search_index`, `_rerank`, `_embed_query` |

## BaseIndexingPipeline.ingest

`ingest(documents, config, tenant_id=…)` writes documents to the index.

| | |
|---|---|
| **Needs** | A tenant. Each document has an `id`, and `op: 'delete'` when it must go. |
| **Returns** | `indexed`, `deleted` and `failed_keys` |
| **Errors** | One bad document does not stop the others. **Look at `failed_keys`:** the call does not raise for them. |
| **Sent twice** | Each document is cut, embedded and written again. Give its pieces stable ids, so that they replace the old ones. |
| **You extend** | `_chunk_documents` and `_handle_error`, which are required, and the embedding and index hooks |

## bindings_from_profile

`bindings_from_profile(name=None, overrides=…, factories=…, verify=False)` connects a provider.

| | |
|---|---|
| **Needs** | A profile name, or `E2A_PROVIDER_PROFILE`; `ValueError` without both, `FileNotFoundError` for a name that does not exist |
| **Returns** | A `Bindings` object. Each connection is built when you first use it, and then kept. |
| **`overrides`** | Settings or ready objects that win over the profile |
| **Code from a profile** | Only classes of a registered provider package; otherwise `PermissionError` |
| **A misspelled setting** | A warning in the log, with its name |
| **Parallel calls** | Build it once, when the service starts, and call `verify()`. After that, share it. |

## Bindings.verify

`verify(required=None)` builds every connection and compares the features. Call it when the service starts, before the first request.

| | |
|---|---|
| **Returns** | The features that each connection offers |
| **Raises** | `CapabilityError` when a feature you need is missing. The error of the provider's package when a setting is missing. |
| **Checks** | The features you name, or those of the profile; and that the embedding model and the index use the same vector size |
| **Does not check** | That your account may call the model. No request is sent to it. |

## BaseIdempotencyStore

The port behind every key. Implement it to connect your own database. [Example](providers/own.md)

| Method | What it must guarantee |
|---|---|
| `claim(key, tenant_id=, owner=, fingerprint=, lease_seconds=, ttl_seconds=, recover=)` | **One atomic write decides who runs.** Returns `CLAIMED`, `IN_PROGRESS`, `REPLAY` with the result, `CONFLICT`, `RECOVERY_REQUIRED` or `FAILED_FINAL`. |
| `complete(key, result, tenant_id=, owner=)` | Stores the result. `False` for an owner that lost its lease. |
| `fail(key, retryable=, outcome=, tenant_id=, owner=)` | `retryable=True` frees the key. `outcome=UNKNOWN` closes it until someone recovers it. |

An expired lease is `RECOVERY_REQUIRED`, never free. Only `recover=True` takes it over. Run `check_idempotency_store` in your tests: it holds the full list of behaviours, with races between threads.

## BaseCheckpointStore

Where a paused request waits. It must survive a restart.

| Method | What it must guarantee |
|---|---|
| `save(checkpoint)` | Creates it, and never replaces one. Returns whether it was stored. Declare `save_if_absent = True` when it does this in one atomic write. |
| `load(checkpoint_id, tenant_id=)` | `None` for the checkpoint of another tenant |
| `decide(checkpoint_id, status, decided_by, tenant_id=)` | One atomic change from `PENDING`. `False` for the second person. |

`check_checkpoint_store` tests all of it. A checkpoint holds the business data of the request, so protect the store like your other business data.

## IdempotentConsumer.consume

`consume(source, config)` receives one batch of messages and settles each.

| | |
|---|---|
| **Needs** | A broker, an idempotency store, and `tenant_id` and `idempotency_key` in each message. A message without them becomes a dead letter. |
| **Returns** | Counts of `processed`, `duplicates`, `deferred`, `retried` and `dead_lettered`, and `messages` with one decision each |
| **Your `_handle` returns** | A result with an outcome. `COMMITTED`: acknowledged. `NOT_COMMITTED`: delivered again. `UNKNOWN`: a dead letter, never repeated blindly. |
| **Your `_handle` raises** | A wrong message (`ValueError` and similar): a dead letter. Anything else: delivered again. |
| **Delivered twice** | Your `_handle` runs once; the second is a duplicate |
| **Limit** | After 5 deliveries (`consumer_max_deliveries`), a dead letter |
| **Errors** | One message never stops the batch |

## BaseOutboxSweeper.sweep

`sweep(config)` publishes events that were saved with a change. Run it on a schedule.

| | |
|---|---|
| **Returns** | `status`: `SWEPT`, `FAILED`, `LEASE_LOST` or `SKIPPED_LOCKED`; also `published`, `failed_keys`, `errors` and `parked` |
| **Delivery** | At least once. An event can arrive twice, so its receiver must recognise its id. |
| **One bad record** | Does not stop the others. A store can park it after several attempts; set an alert on `parked`. |
| **Several sweepers** | With a lock, one works and the others get `SKIPPED_LOCKED` |

## BaseReconciliationService.reconcile

`reconcile(config)` works on dead letters. It asks the system of record before it repeats anything.

| | |
|---|---|
| **You write** | `_confirm_physical_outcome`: look in your ledger by the key. Without it, every answer is `UNKNOWN` and nothing is repeated. |
| **Returns** | `status`, `replayed`, `failed_keys` and `unresolved` |
| **The change was made** | The key is completed; nothing is repeated |
| **It was not made** | The entry is run again |
| **Not known** | It stays, in `unresolved`. A person must look. The same holds for an entry without a key or a tenant. |

## BaseOrchestrator.execute

`execute(state, config)` runs one CQRS command or query, with no model.

| | |
|---|---|
| **Needs** | `state['tenant_id']`; `ValueError` without it. An engine or a store of the wrong class gives `TypeError`. |
| **A query** | Takes no key. It may answer from the cache. |
| **A command** | Takes its key first, then checks governance, then calls `mutate` |
| **Returns** | The result of your service, with `message_log` and `failed_keys`. Or a `status` as in [the workflow](#what-you-get-back): `REPLAYED`, `IN_PROGRESS`, `RECOVERY_REQUIRED`, `FAILED_FINAL`, `AWAITING_WEBHOOK`. |
| **`CONFLICT`** | Has two causes. With a text in `conflict`, somebody changed the record first: load it again and decide again; the key is free. Without it, the key was used for other content. |
| **Order of a command** | Check the input, run your logic, save with the expected version, save the event, update the cache |
| **Saved, but the event failed** | `outcome: UNKNOWN`: the key waits for a person. [Save both together](cqrs/guides.md#save-a-change-and-its-event-together) to avoid it. |
| **Saved, but the cache failed** | The command counts; the cache entry lives until it expires |
| **Too slow** | A command is only logged. A query fails with an error. |

## BaseOrchestrator.resume

As [`BaseWorkflow.resume`](#baseworkflowresume), with the same codes and the same rule for the requester. One difference: an approved command runs from its start with the stored request, not from the middle.

## AdaptiveEvidenceAgent.investigate

`investigate(question, history=…)` lets a model choose what to read, within a budget. It needs Python 3.12.

| | |
|---|---|
| **Use it once** | Create one agent for each question; a second call raises `RuntimeError` |
| **Needs** | A verified `identity`, the allowed `reads`, `authorize`, `evaluate`, `redact` and the `prices` |
| **Input** | A question of up to 4,000 characters, and up to 4 earlier texts of 512 characters each; `ValueError` otherwise |
| **Returns** | The state with `response`, `evaluation` and `adaptive_usage` (calls, tokens, highest cost) |
| **Budget, deadline or a read fails** | `evaluation: FALLBACK` with a fixed text. No partial answer. |
| **Changes data** | Never: it has only read tools. Pass its proposal to a `Dispatcher`. |

## Dispatcher.submit

`submit(requester, proposal)` turns a proposal into a governed change.

| | |
|---|---|
| **Needs** | A workflow, a schema and an `authorize` function for the operation; an approval stage; both stores. The `Dispatcher` refuses to start without them. |
| **Checks before it runs** | The user's rights, the types, where each value came from, how old it is, and whether it is still current |
| **Raises** | `PermissionError` or `ValueError` when a check fails; nothing was sent |
| **Returns** | An `Outcome` with `status`: `PENDING` (with a `checkpoint_id`), `CONFIRMED`, `REFUSED` or `UNKNOWN` |
| **`CONFIRMED`** | Only when your `readback` found the change in the system of record |
| **`UNKNOWN`** | Look there before you start a new request |

## Dispatcher.decide

`decide(actor, checkpoint_id, approve=…, reviewed_digest=…)` stores the decision of the second person.

| | |
|---|---|
| **`reviewed_digest`** | The fingerprint of what this person saw. When the proposal differs, the decision is refused. |
| **An approval** | Checks all values again. One that changed since then stops it. |
| **Raises** | `PermissionError`; the message does not say which rule, on purpose |
| **Returns** | The same `Outcome` as `submit` |

## converse

`converse(store, conversation_id, expected_version, turn_id, question, agent, visible=…)` adds one read-only turn to a conversation.

| | |
|---|---|
| **Returns** | An `Answer` with `text`, `version` and `verified` |
| **Not verified** | A fixed text, and nothing is saved |
| **Two turns at once, an old version or a used `turn_id`** | `ConversationConflict`: load the conversation again |
| **The process stopped** | The turn stays open. Close it with `abandon_turn`. |
| **The version** | One turn raises it by two: one for the reservation, one for the answer |

## AIDLCPipelineOrchestrator.execute_pipeline

`execute_pipeline(request, config)` builds one service. Most people use the command `aidlc-build`, which calls it.

| | |
|---|---|
| **Needs** | `config['static_pipeline']` with its security, test and structure checks. Without them: `REJECTED_INVALID`, before anything is written. |
| **Returns** | `success`, `phase_reached`, `errors` and `retryable`. Errors of a build are in the result, not raised. |
| **Done** | `phase_reached: E2A_VERIFIED` means that all three checks passed |
| **Sent twice** | `SKIPPED_IDEMPOTENT` when it was built, `SKIPPED_IN_PROGRESS` while it runs, `REJECTED_CONFLICT` for other content |
| **It fails half way** | Finished work of earlier phases stays. The clean-up reports what it did, and what it did not. |
| **Too many builds** | `REJECTED_OVERLOAD`: nothing ran; try later |

`BaseProjectBootstrapper.bootstrap` and `BaseGeneratorAgent.generate`, which it calls, are in the [P0 and G2C API](build/extend-reference.md).

## run_release_gate

`python -m e2a.release` checks a project before it is delivered. In code, it is `e2a.release.run_release_gate()`.

| | |
|---|---|
| **Returns** | Exit code 0 only for `SUCCESS`. The report is in `release-gate-report.json`. |
| **`FAILED`** | A check failed; `error` names it |
| **`INCOMPLETE`** | Nothing failed, but there are no evaluation or red-team cases. It is not a pass. A new project can allow it with `--allow-missing-evals`. |
| **Stops at** | The first failed check, the cheapest first |
