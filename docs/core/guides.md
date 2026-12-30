# How-to guides

<p class="e2a-jump"><a href="#read-data-through-a-tool">Read tool</a> <a href="#change-data-with-an-approval">Approval</a> <a href="#keep-a-conversation">Conversation</a> <a href="#write-your-own-agent">Own agent</a> <a href="#answer-from-your-documents">Documents</a> <a href="#use-a-real-provider">Provider</a> <a href="#test-an-agent">Test</a></p>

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

The firewall searches every text of the request, nested ones too: an e-mail, a line of an order, a document that an earlier step read. If a field may contain such a sentence on purpose, for example a policy of your own, name it in `trusted_fields`. Masking and `max_chars` apply only to `fields`, which is `query` by default.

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

Always set `requested_by`, and take it from the signed-in identity, not from the request body. Without it, nobody can be shown to be a second person, so every decision is refused.

An `approval_granted` field sent with the request is removed. Only `resume()` can approve. One approval covers one posting: a later step with `material=True` that needs an approval pauses again.

The step that posts has no model. An agent that calls a model and then posts in the same step is refused with `MODEL_AFTER_APPROVAL`, because the model would run again after the approval and could write something that nobody saw. Let one step propose and the next one post.

### Let an approval end, and keep the reason

Two more lines are useful in practice:

| You want | Do this |
|---|---|
| A request that nobody decides ends | Set `approval_ttl_seconds` in the configuration, for example `86400` for one day. A later decision gets `APPROVAL_EXPIRED`, and nothing is posted. Without the setting, a request waits without limit. |
| To know why a person decided | Add `reason` to the decision: `{'approved': False, 'decided_by': 'ravi', 'reason': 'wrong invoice'}`. It is stored with the decision, and a rejected request returns it as `decision_reason`. |

The person decides yes or no. To change the amount, reject the request and send a new one.

## Keep a conversation

A chat needs two things: the model must know what was said before, and a question that is sent twice must not run twice. `run_turn()` does both around your own workflow.

<!-- run -->
```python
import json
from e2a import (BaseAgent, BaseGovernanceFramework, BaseWorkflow, Identity, InMemoryConversationStore,
                 Step, Steps, TurnAnswer, run_turn)
from e2a_inmemory_adapters import InMemoryIdempotencyStore
from e2a_simulated_llm import SimulatedLLMService


class InvoiceModel(SimulatedLLMService):                # stands in for a real model; it sees only the messages
    async def _dispatch_upstream_call(self, messages, *args, **kwargs):
        invoice = 'INV-7' if 'INV-7' in json.dumps(messages) else None
        return {'text': f'{invoice} has a late fee of 15.' if invoice else 'Which invoice?'}


class Answer(BaseAgent):
    def _build_messages(self, state, ctx):
        return [{'role': 'system', 'content': 'You answer questions about invoices.'},
                *state['conversation_history'],         # the earlier turns
                {'role': 'user', 'content': state['query']}]

    def _evaluate_output(self, response, state, ctx):
        return 1.0 if response['text'] in ('INV-7 has a late fee of 15.', 'Which invoice?') else 0.0

    def _fallback(self, state, ctx):
        return {'text': 'I cannot answer this.'}


class Controls(BaseGovernanceFramework):
    stages = []                                         # add the firewall and the approval here


class Chat(BaseWorkflow):
    def _build_workflow(self, ctx):
        return Steps(Step('answer', Answer()))

    def _generate_idempotency_key(self, state, ctx):
        raise ValueError('the turn gives the key')

    def _handle_error(self, error, state, ctx):
        state['error'] = str(error)


store = InMemoryConversationStore(retention_seconds=1800, redact=lambda text: text.replace('ana@example.com', '[email]'))
config = {'llm_service': InvoiceModel({}), 'governance_engine': Controls(),
          'idempotency_store': InMemoryIdempotencyStore(), 'memory_window_turns': 5}
ana = Identity('t1', 'ana')
store.create(ana, 'chat-1', participants={'ana'})


def ask(turn_id, question):
    def work(history, key):
        state = Chat().execute({'tenant_id': 't1', 'query': question, 'conversation_history': history},
                               config, idempotency_key=key)
        return TurnAnswer.from_state(state)
    turn = run_turn(store, ana, 'chat-1', turn_id, question, work, config=config)
    print(turn.status, '|', turn.entry.turn[-1]['content'])


ask('q1', 'I am ana@example.com. What is open on INV-7?')
ask('q2', 'Why is it so high?')
ask('q2', 'Why is it so high?')
print(store.load(ana, 'chat-1').messages[1].turn[0]['content'])
```
<!-- output -->
```text
DONE | INV-7 has a late fee of 15.
DONE | INV-7 has a late fee of 15.
REPEATED | INV-7 has a late fee of 15.
I am [email]. What is open on INV-7?
```

- **Line 2:** the question says only "it". The model knows the invoice from the first turn.
- **Line 3:** the browser sent the same question again. Nothing ran; the stored answer came back.
- **Line 4:** the store keeps the text after your masking rule.

Good to know:

- **`turn_id`** comes from the client: new for each question, the same for a retry.
- **One turn at a time.** Another question in the same chat gets `ConversationConflict` until the first one has its answer.
- **The window** is `memory_window_turns`, 10 without a setting. A turn is kept or dropped whole, so a tool call never loses its result.
- **`UNRESOLVED`** means that a turn started and has no result. The process may have stopped. Look up what the workflow did under `turn_key(...)`, then call `abandon_turn()`.
- **An approval in a chat** works too: `TurnAnswer.from_state` keeps the number of the waiting request. Ask the checkpoint store for its state today; the chat holds the state of that moment. The [billing example](https://github.com/subhamviky/e2a-framework/blob/v1.28.0/reference/billing_chat.py) shows it from the question to the posting.
- **If you must not store chat text,** return `TurnAnswer(..., remember=False)`. Then the turn is closed without its text, and later turns do not see it.

For production, use the Firestore store of `e2a-adapters`, or [your own](../providers/own.md) and test it with `check_conversation_turns`. This is in Python only.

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

## Answer from your documents

A document answer needs two paths: one writes the index, the other reads it. Both use the same embedding model, and every call names the tenant. The check accepts an answer only if it contains the text that was found.

<!-- run -->
```python
from e2a import (BaseEmbeddingModel, BaseIndexingPipeline, BaseRAGPipeline, BaseVectorIndex,
                 create_governed_agent)
from e2a_simulated_llm import SimulatedLLMService


class WordCount(BaseEmbeddingModel):                    # stands in for a real embedding model
    def embed_query(self, text):
        return [float(text.lower().count(word)) for word in ('refund', 'freight', 'days')]

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


class SmallIndex(BaseVectorIndex):                      # stands in for a real vector index
    def __init__(self):
        self.rows = {}

    def upsert(self, namespace, chunks, vectors):
        for chunk, vector in zip(chunks, vectors):
            self.rows[namespace, chunk['id']] = (chunk, vector)

    def delete(self, namespace, doc_id):
        self.rows.pop((namespace, doc_id), None)

    def search(self, namespace, query_text, query_vector, top_k):
        hits = [(sum(a * b for a, b in zip(vector, query_vector)), chunk['id'], chunk)
                for (space, _), (chunk, vector) in self.rows.items() if space == namespace]
        return [chunk for score, _, chunk in sorted(hits, reverse=True, key=lambda h: h[0])[:top_k] if score]


class PolicyIndexing(BaseIndexingPipeline):
    def _chunk_documents(self, document, config=None, **kwargs):
        return [{'id': document['id'], 'text': document['text']}]       # one chunk for each short text

    def _handle_error(self, error, document, config=None, **kwargs):
        print('not indexed:', document['id'], error)


class Policies(BaseRAGPipeline):
    def _evaluate_answer(self, answer, config=None, retrieved=(), **kwargs):
        return float(any(hit['text'] in answer for hit in retrieved))


indexing, policies = PolicyIndexing(), Policies()
indexing.embedding_model = policies.embedding_model = WordCount()       # the same model on both sides
indexing.vector_index = policies.vector_index = SmallIndex()

indexing.ingest([{'id': 'P1', 'text': 'Refunds are paid within 30 days.'},
                 {'id': 'P2', 'text': 'Freight is charged above 50 kg.'}], tenant_id='t1')
indexing.ingest([{'id': 'P1', 'text': 'Refunds are not possible.'}], tenant_id='t2')


def find(state, read):
    return read.resource('policies').retrieve(state['query'], tenant_id='t1', top_k=1)


agent = create_governed_agent(
    name='policy_help', instructions='Answer from the policy only.', prepare=find,
    evaluate=lambda answer, facts: bool(facts) and policies.evaluate_answer(answer, facts))


def ask(question, model_says):
    config = {'llm_service': SimulatedLLMService(default_response=model_says), 'resources': {'policies': policies}}
    state = agent.run({'query': question}, config, tenant_id='t1')
    print(state['evaluation'], [hit['id'] for hit in state['facts']])


ask('When is a refund paid?', 'Refunds are paid within 30 days.')
ask('When is a refund paid?', 'Refunds are paid within a week.')
ask('Who is the CEO?', 'I think it is Ms Jones.')
```
<!-- output -->
```text
ACCEPTED ['P1']
FALLBACK ['P1']
FALLBACK []
```

- **Line 1:** the answer is in the policy of this company. The other company has a different `P1`, which is never searched.
- **Line 2:** the right document was found, but the answer says something else.
- **Line 3:** nothing was found, so the model's guess is not used.

With a provider, `provider.embedding_model` and `provider.vector_index` replace the two small classes. The check here is strict and simple. For free text, score the overlap or use a second model, and test it with your own questions.

## Use a real provider

The [quickstart](quickstart.md#use-a-real-provider) has a tab for each provider. To connect the stores, messages and telemetry too, pass the whole configuration of the profile:

```python
from e2a import bindings_from_profile

provider = bindings_from_profile()      # reads E2A_PROVIDER_PROFILE
provider.verify()                       # stops here if a needed feature is missing
state = agent.run({'query': 'Why is invoice 7 higher?'}, config=provider.config(), tenant_id='t1')
```

Each [provider page](../providers/index.md) lists its services and settings.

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
