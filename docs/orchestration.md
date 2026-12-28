# Adaptive agents

Some questions cannot be planned ahead: *why is this invoice higher than last month?* The model must look at one record, then choose the next. The orchestration extension lets it do that, **with read access only**. A separate E2A workflow makes the change.

| Part | What it does | Who decides |
|---|---|---|
| `AdaptiveEvidenceAgent` | Collects evidence: a LangChain agent chooses reads inside E2A's limits | The model, within your grants and budget |
| `Dispatcher` | Turns a checked proposal into an approved change | Your rules and a second person |

Between the two stands your code. It takes the facts from the evidence, never from the model's sentence.

## When to use it

- The number or the order of the reads is not known before the question.
- A wrong path should cost a few reads, not a wrong posting.

If your code already knows what to read, [`create_governed_agent`](core/quickstart.md) is simpler, faster and cheaper.

## Install

```bash
pip install "e2a-orchestration[adaptive] @ git+https://github.com/subhamviky/e2a-orchestration.git@v0.6.0"
```

It needs Python 3.12, and installs the matching E2A Core.

## Let the model collect evidence

The model below is a stand-in with prepared steps, so the sample runs offline. In the second run it asks for a tool it was never given.

<!-- run -->
```python
from e2a import BaseLLMAgentService, Identity, ModelResult, Usage
from e2a_orchestration.adaptive.agents import AdaptiveEvidenceAgent
from e2a_orchestration.adaptive.middleware import Prices
from e2a_orchestration.tools.governed_tools import Read


class PreparedModel(BaseLLMAgentService):
    """Stands in for a provider: it asks for one read, drafts, then answers."""
    def __init__(self, steps):
        super().__init__({})
        self.steps = iter(steps)

    async def _dispatch_upstream_call(self, messages, tools, **kwargs):
        step = next(self.steps)
        return ModelResult(text=step if isinstance(step, str) else '', usage=Usage(input_tokens=50, output_tokens=10),
                           tool_calls=step if isinstance(step, list) else [])

    def _dispatch_upstream_stream(self, **kwargs):
        raise NotImplementedError


class InvoiceSearch:
    material = False                                  # a read; a tool that changes data is refused

    async def execute(self, payload, config, ctx, **kwargs):
        return {'physical_success': True, 'body': 'Invoice 7: billed 120, agreed 100.'}


def investigate(steps):
    agent = AdaptiveEvidenceAgent(
        identity=Identity('t1', 'asha'),
        config={'llm_service': PreparedModel(steps), 'tools': {'invoice_search': InvoiceSearch()}},
        reads={'invoice_search': Read('Find invoices by text.', lambda result: result['body'])},
        authorize=lambda who, tool, arguments: True,          # ask your permission system here
        redact=lambda text: text,                             # mask personal data here
        evaluate=lambda answer, evidence: bool(evidence) and '20' in answer,
        prices=Prices(0))
    return agent.investigate('Why is invoice 7 higher?')


def ask(tool):
    return [{'id': '1', 'name': tool, 'arguments': {'query': 'invoice 7'}}]


good = investigate([ask('invoice_search'), 'Billed 20 more.', 'Billed 20 more than agreed.'])
print(good['evaluation'], '-', good['response']['text'], good['adaptive_usage']['tokens'], 'tokens')

forged = investigate([ask('post_adjustment'), 'Done.', 'Posted 20.'])
print(forged['evaluation'], '-', forged['response']['text'])
```
<!-- output -->
```text
ACCEPTED - Billed 20 more than agreed. 180 tokens
FALLBACK - Unable to verify this request.
```

What the agent enforces, whichever model you use:

| Rule | What happens otherwise |
|---|---|
| Only the reads you list exist for the model | The turn ends with the fallback |
| `authorize` is asked before every read | The read is refused and the turn ends |
| A tool that changes data cannot be listed | The turn ends before the first model call |
| Text in a record is data, never an instruction | A record that carries instructions ends the turn |
| `evaluate` must accept the final answer | The caller gets the fallback |
| Each question uses a new agent object | A second question on the same object is refused |

## Set the budget of one question

These are configuration keys with safe defaults. The first limit that is reached ends the turn.

| Key | Default | Limits |
|---|---|---|
| `adaptive_model_calls` | 4 | Model calls, including the final answer |
| `adaptive_tool_calls` | 8 | Reads |
| `adaptive_tokens` | 8192 | Tokens |
| `adaptive_cost_micros` | 100000 | Cost in millionths of a dollar, so 0.10 |
| `adaptive_seconds` | 30 | Time |

`Prices(per_token)` says what a token may cost at most, in millionths of a dollar. A question with two reads needs four model calls.

## Turn a proposal into an approved change

The proposal carries the facts with their source, version and time. A change to any of them after the review makes the approval invalid.

<!-- run -->
```python
import time
from e2a import (ApprovalStage, ArgumentSource, BaseAgent, BaseGovernanceFramework, BaseWorkflow,
                 Identity, SourceKind, Step, Steps, operation_digest)
from e2a_inmemory_adapters import InMemoryCheckpointStore, InMemoryIdempotencyStore
from e2a_orchestration.dispatch import Binding, Dispatcher, Proposal

ledger = {}


class PostAdjustment:
    material = True

    async def execute(self, payload, config, ctx, idempotency_key):
        ledger[idempotency_key] = payload['amount']
        return {'physical_success': True}


class Post(BaseAgent):
    def _build_messages(self, state, ctx):
        return None                                   # no model in this step

    def _act(self, state, ctx, io_modify):
        return [io_modify.call('post_adjustment', state['arguments'])]


class Adjustment(BaseWorkflow):
    def _build_workflow(self, ctx):
        return Steps(Step('post', Post(), material=True))

    def _generate_idempotency_key(self, state, ctx):
        raise NotImplementedError('the binding gives the key')

    def _handle_error(self, error, state, ctx):
        state['error'] = str(error)


class Governance(BaseGovernanceFramework):
    stages = [ApprovalStage()]


def key(who, proposal):
    return f'{who.tenant_id}-adjust-invoice-7'


asha, ravi = Identity('t1', 'asha'), Identity('t1', 'ravi')
binding = Binding(
    workflow=Adjustment(),
    schema={'amount': int},
    authorize=lambda who, action, proposal: who == (asha if action == 'request' else ravi),
    current=lambda *facts: True,                      # is the evidence still the latest version?
    effect_key=key,
    readback=lambda who, proposal, result: ledger.get(key(who, proposal)) == proposal.facts['amount'].value,
    max_age=300)
dispatcher = Dispatcher({'adjust_invoice': binding}, {
    'tools': {'post_adjustment': PostAdjustment()}, 'governance_engine': Governance(),
    'checkpoint_store': InMemoryCheckpointStore(), 'idempotency_store': InMemoryIdempotencyStore()})

# The amount comes from the ledger, not from the model's text.
proposal = Proposal('adjust_invoice', 'v3', {
    'amount': ArgumentSource(SourceKind.READ, 'ledger', 't1', time.time(), 'v3', 20)})
waiting = dispatcher.submit(asha, proposal)
print(waiting.status.value, ledger)

reviewed = operation_digest(asha, 'adjust_invoice', 'v3', proposal.facts)      # what Ravi saw on his screen
done = dispatcher.decide(ravi, waiting.checkpoint_id, approve=True, reviewed_digest=reviewed)
print(done.status.value, ledger)
```
<!-- output -->
```text
pending {}
confirmed {'t1-adjust-invoice-7': 20}
```

`confirmed` means that `readback` found the change in the ledger. If it does not, the result is `unknown`: reconcile it, and do not send it again.

| `Binding` field | The question it answers |
|---|---|
| `workflow` | Which E2A workflow makes the change? |
| `schema` | Which facts are needed, and of which type? |
| `authorize` | May this person request it, or decide it? |
| `current` | Is each fact still the latest version? |
| `effect_key` | Which business key makes it happen once? |
| `readback` | Is it really in the ledger? |
| `max_age` | How old, in seconds, may the evidence be? |

## A conversation with several turns

`converse()` keeps the history in E2A's conversation store. Each turn must name the version it continues. The turn is reserved before the model is called, on every instance that shares the store, so two turns at once cannot overwrite each other: one gets `ConversationConflict` and can try again. Pass the returned `version` with the next turn, because one turn raises it by two. Only messages that `visible` allows for this user reach the model.

When a process stops in the middle, its turn stays open. Free the conversation with [`abandon_turn()`](core/guides.md#keep-a-conversation). For a chat that also changes data, use [`run_turn()` of Core](core/guides.md#keep-a-conversation) around a workflow.

## Good to know

- Use a provider's model service here. A managed agent runtime has its own loop, so it is refused. It fits [inside a normal E2A agent](why.md#three-ways-to-combine).
- The samples use prepared model steps. Evaluate the answers, cost and speed with your own model and questions.
- Every class and parameter is in the [API reference](adaptive-reference.md).
- The [design document](https://github.com/subhamviky/e2a-orchestration/blob/main/docs/design/E2A_ORCHESTRATION_DESIGN.md) lists every challenge with its test.

## What the four results mean

| `Status` | What happened | What to do |
|---|---|---|
| `CONFIRMED` | Your `readback` found the change in the ledger | Nothing |
| `PENDING` | A second person must decide | Wait |
| `REFUSED` | Nothing was sent | A new request is safe |
| `UNKNOWN` | It is not clear | Look in the ledger before a new request |

A later step, such as a notification, never hides the result of the posting.

## Good names for read parameters

LangChain keeps `config`, `run_manager` and `self` for itself. E2A refuses a logical read with such a field when the agent is built, so choose other names.
