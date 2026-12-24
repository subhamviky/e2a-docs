# Connect your own service

Your company has its own model gateway, database or search. **Write one class for the connection point, test it with E2A's contract, and name it in the bindings.** Your agents and workflows do not change.

## The connection points

E2A calls them seams. Each one has a class that says which methods you write.

<!-- seams:begin (tools/components.py writes this part) -->
| Seam | What it connects | Class, and what you write | Contract test |
|---|---|---|---|
| `llm_service` | The model | `BaseLLMAgentService`: `_dispatch_upstream_call`, `_dispatch_upstream_stream` | Yes |
| `delegated_runtime` | A managed agent runtime | `DelegatedRuntime`: `_run_session` |  |
| `embedding_model` | Vectors for documents and questions | `BaseEmbeddingModel`: `embed_documents`, `embed_query` |  |
| `vector_index` | The search index | `BaseVectorIndex`: `delete`, `search`, `upsert` |  |
| `reranker` | A better order of the hits | `BaseReranker`: `rerank` |  |
| `rag_pipeline` | A complete search service | `BaseRAGPipeline`: `_evaluate_answer` |  |
| `guardrail_stage` | The provider's safety check | `ManagedGuardrailStage`: `_screen` |  |
| `mcp_gateway_tool` | Tools behind an MCP gateway | `MCPToolService`: only what differs |  |
| `prompt_registry` | Stored prompts | `BasePromptRegistry`: `get_prompt` |  |
| `idempotency_store` | The keys of requests | `BaseIdempotencyStore`: `claim`, `complete`, `fail` | Yes |
| `checkpoint_store` | Paused workflows | `BaseCheckpointStore`: `decide`, `load`, `save` | Yes |
| `transactional_store` | Business records with a version | `BaseTransactionalStore`: `delete`, `get`, `get_versioned`, `put`, `put_if_version` | Yes |
| `outbox_store` | Events that wait to be sent | `BaseOutboxStore`: `add`, `mark_published`, `pending` | Yes |
| `message_broker` | Messages | `BaseMessageBroker`: `ack`, `ack_dead_letter`, `dead_letter`, `nack`, `publish`, `receive`, `receive_dead_letters` | Yes |
| `lease` | One worker at a time | `BaseDistributedLock`: `acquire`, `release`, `renew` | Yes |
| `credential_provider` | Tokens for calls to other services | `BaseCredentialProvider`: `headers` |  |
| `identity_resolver` | The caller, from verified claims | `BaseIdentityResolver`: only what differs |  |
| `observability_engine` | Logs, metrics and traces | `BaseObservability`: `_emit_metrics`, `_export_traces`, `_ship_logs` |  |
| `infra_provisioner` | Infrastructure, in CI only | `BaseInfraProvisioner`: `_apply_infrastructure_graph`, `_define_compute_tiers`, `_define_data_perimeter_substrate`, `_define_edge_security`, `_define_iam_governance_framework`, `_define_network_topologies` |  |
| `release_pipeline` | The release checks, in CI only | `BasePipeline`: `_compile_artifact`, `_execute_deployment_rollout`, `_execute_test_suite`, `_run_dynamic_security_checks`, `_run_rag_eval`, `_run_static_security_scans` |  |
<!-- seams:end -->

A contract test is a function in `e2a.port_contract`, named after the seam, such as `check_idempotency_store`. The stores for AWS, Google Cloud and Azure pass the same tests, so a class that passes behaves like them.

## Your own model

Two methods are enough: one for a complete answer, one for a stream. The limits, retries, masking and token count around them come from E2A.

<!-- run -->
```python
from e2a import BaseLLMAgentService, ModelResult, Usage, bindings_from_profile, create_governed_agent


class CompanyModel(BaseLLMAgentService):
    """Calls the model gateway of your company."""

    async def _dispatch_upstream_call(self, messages, tools, **kwargs):
        # await your HTTP client here; this answer is fixed
        return ModelResult(text='Billed 20 more than agreed.', usage=Usage(input_tokens=40, output_tokens=8))

    async def _dispatch_upstream_stream(self, messages, tools, **kwargs):
        yield 'Billed 20 more than agreed.'


provider = bindings_from_profile('simulated', factories={'llm_service': CompanyModel})
agent = create_governed_agent(
    name='invoice_review', instructions='Explain the difference. Never post.',
    prepare=lambda state, read: {'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)
state = agent.run({'query': 'Why is it higher?'}, config=provider.config(), tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
```
<!-- output -->
```text
ACCEPTED - Billed 20 more than agreed.
```

`factories` replaces one seam of a profile; all others stay. For a real service, take the values from the settings, set a timeout, and let errors pass: E2A decides which ones are tried again. Then run `check_llm_service`. It needs a test transport for your gateway, because it also sends errors and cut answers.

## Your own store for request keys

This store decides who may post. If two callers get the same key at the same time, exactly one may win. SQLite is enough to show it.

<!-- run -->
```python
import json, sqlite3, tempfile, time, uuid
from e2a import BaseIdempotencyStore, ClaimResult, ClaimStatus, PhysicalOutcome
from e2a.port_contract import check_idempotency_store


class SQLiteClaims(BaseIdempotencyStore):
    def __init__(self, path, clock=time.time):
        self.path, self.clock = path, clock
        with self._open() as db:
            db.execute('CREATE TABLE IF NOT EXISTS claim (id TEXT PRIMARY KEY, state TEXT, owner TEXT, '
                       'lease_until REAL, fingerprint TEXT, result TEXT, expires_at REAL)')

    def _open(self):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.execute('BEGIN IMMEDIATE')                  # one writer at a time: a claim has one winner
        return db

    def claim(self, idempotency_key, config=None, **kw):
        key, now = f"{kw.get('tenant_id') or '-'}:{idempotency_key}", self.clock()
        owner, fingerprint = kw.get('owner') or str(uuid.uuid4()), kw.get('fingerprint')
        lease_until = now + float(kw.get('lease_seconds') or 300)
        with self._open() as db:
            row = db.execute('SELECT state, lease_until, fingerprint, result, owner, expires_at FROM claim '
                             'WHERE id = ?', (key,)).fetchone()
            if row and row[5] and now >= row[5]:
                row = None                             # the record is too old to count
            if row is None or row[0] == 'FAILED_RETRYABLE':
                expires = now + kw['ttl_seconds'] if kw.get('ttl_seconds') else None
                db.execute('REPLACE INTO claim VALUES (?, ?, ?, ?, ?, NULL, ?)',
                           (key, 'IN_PROGRESS', owner, lease_until, fingerprint, expires))
                return ClaimResult(ClaimStatus.CLAIMED, owner=owner)
            if fingerprint and row[2] and fingerprint != row[2]:
                return ClaimResult(ClaimStatus.CONFLICT)
            if row[0] == 'SUCCEEDED':
                return ClaimResult(ClaimStatus.REPLAY, result=json.loads(row[3]))
            if row[0] == 'FAILED_FINAL':
                return ClaimResult(ClaimStatus.FAILED_FINAL)
            if row[0] == 'UNKNOWN' or now >= row[1]:   # nobody knows whether it posted
                if not kw.get('recover'):
                    return ClaimResult(ClaimStatus.RECOVERY_REQUIRED)
                db.execute('UPDATE claim SET state = ?, owner = ?, lease_until = ? WHERE id = ?',
                           ('IN_PROGRESS', owner, lease_until, key))
                return ClaimResult(ClaimStatus.CLAIMED, owner=owner)
            return ClaimResult(ClaimStatus.IN_PROGRESS, owner=row[4])

    def _settle(self, key, kw, state, result=None):
        with self._open() as db:
            done = db.execute("UPDATE claim SET state = ?, result = ? WHERE id = ? AND state = 'IN_PROGRESS' "
                              'AND owner = ?', (state, json.dumps(result), f"{kw.get('tenant_id') or '-'}:{key}",
                                                kw.get('owner')))
            return done.rowcount == 1                  # False: another run owns the key now

    def complete(self, idempotency_key, result, config=None, **kw):
        return self._settle(idempotency_key, kw, 'SUCCEEDED', result)

    def fail(self, idempotency_key, retryable=True, config=None, **kw):
        unclear = kw.get('outcome') == PhysicalOutcome.UNKNOWN
        return self._settle(idempotency_key, kw, 'UNKNOWN' if unclear else
                            'FAILED_RETRYABLE' if retryable else 'FAILED_FINAL')


folder = tempfile.mkdtemp()
passed = check_idempotency_store(lambda clock: SQLiteClaims(f'{folder}/{uuid.uuid4()}', clock))
print(len(passed), 'checks passed')
print('The last one:', passed[-1])
```
<!-- output -->
```text
24 checks passed
The last one: 8 concurrent claims of one key: exactly one CLAIMED
```

Three rules carry this class, whichever database you use:

1. **Claim in one step.** Read and write inside one transaction, or with a conditional write.
2. **Only the owner settles.** A run that lost its key must not complete it.
3. **When nobody knows, say so.** After a crash or an unclear posting, the answer is `RECOVERY_REQUIRED`, and never a new claim.

## Name it in a profile

For more than one service, put your classes in a package and your settings in a profile file. Register the package once, with an entry point:

```toml
[project.entry-points."e2a.providers"]
company = "company_e2a"
```

Then `bindings_from_profile('company')` finds `company_e2a/profiles/company.json`, and a class in it is written as `company_e2a.stores:SQLiteClaims`. Only registered packages can be named in a profile. A class from a profile is created with `config=...`. When yours needs other values, such as a path, give it a class method `from_config(config)`. The [profiles of the managed providers](https://github.com/subhamviky/e2a-managed-providers/tree/main/e2a_managed) are complete examples.

## What stays portable

| Part | When you change the service behind it |
|---|---|
| Agents, workflows, approval rules, tools | No change |
| Stores, messages, secrets, telemetry | Another class or profile; move the stored data yourself |
| Model | Another profile; run your evaluation again |
| Search | Another profile; build the index again |
| Guardrails, managed agents | Another profile; set up the policies and sessions again |

[What does not carry over](index.md#what-does-not-carry-over) has the details.
