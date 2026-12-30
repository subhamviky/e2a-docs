# Enterprise-to-Agentic (E2A) Framework Documentation

<div class="e2a-hero" markdown>
<p class="e2a-hero-promise"><strong>The enterprise layer for agentic AI.</strong> One posting per request, evidence instead of the model's word, a second person's approval, and the same rules on every provider.</p>
<p class="e2a-hero-sub">Keep your model provider, managed agent platform and agent framework. E2A sits above them and looks after the business transaction.</p>
<p class="e2a-cta"><a class="e2a-btn go" href="core/quickstart/">Quickstart — run it without a key</a> <a class="e2a-btn" href="settlement/">One exception, end to end</a></p>
<p class="e2a-badges"><span class="e2a-badge">v1.28.0</span> <span class="e2a-badge">6 tested provider profiles</span> <span class="e2a-badge">Evidence &amp; limits published</span></p>
</div>

<div id="e2a-chooser" data-widget="chooser"></div>

## Create a governed agent

Your code reads the facts, the model explains them, and your check decides whether the answer is used. This runs on your machine, without a key:

```bash
pip install "e2a-framework @ git+https://github.com/subhamviky/e2a-framework.git@v1.28.0"
```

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

Change the prepared response to "Billed 25 more." and run it again: `evaluate` rejects it, and the caller gets a safe text instead.

**With a real model, the agent stays the same.** Choose [Gemini](providers/gemini_api.md), [OpenAI on Azure](providers/openai_azure.md), [Claude on AWS](providers/anthropic_bedrock.md), [Grok](providers/grok_api.md) or [another provider](providers/index.md), or follow the [quickstart](core/quickstart.md).

## What E2A adds

<div class="e2a-cards" markdown>
<div class="e2a-card" markdown>
**One effect per request**

A repeated request returns the first result. A lost connection is `UNKNOWN` and is reconciled, not sent again. [How it works](core/concepts.md#3-the-model-proposes-evidence-decides)
</div>
<div class="e2a-card" markdown>
**Approval that holds**

The process pauses, waits in a durable store, and only another person can release it. [Try it](core/guides.md#change-data-with-an-approval)
</div>
<div class="e2a-card" markdown>
**Checked answers**

No answer reaches the caller without your check. [Try it](core/quickstart.md)
</div>
<div class="e2a-card" markdown>
**Provider freedom**

Ten tested profiles connect models, search, guardrails and stores. [Compare them](providers/index.md)
</div>
</div>

These rules are not new ideas. They come from enterprise systems that move money and goods, where transactional consistency, reliability and ledger protection are part of the daily work. E2A brings them to AI agents. [See the foundation](why.md#built-on-proven-enterprise-patterns)

## Where to start

<div class="e2a-cards" markdown>
<div class="e2a-card" markdown>
**Run** governed applications — [E2A Core](core/index.md)

Not for you if you only need one prompt and an answer. Call the provider directly.
</div>
<div class="e2a-card" markdown>
**Build** software with AI — [Build with E2A](build/index.md): AI-DLC, P0, G2C and A2C

Not for you if you want a coding assistant in your editor.
</div>
<div class="e2a-card" markdown>
**Connect** managed services — [Providers](providers/index.md)

Not for you if you use one provider and will never need to change or compare.
</div>
</div>

New to E2A? [Adopt it step by step](adoption.md), from the first decision to a running service.

## An evolving framework: your feedback shapes it

E2A is not a finished product. It grows release by release. [Evidence](evidence.md) shows what is tested today, and [one process ran on Google Cloud](live-google-cloud.md).

I am actively looking for feedback from people who run real business processes: which rule is missing, which one is in the way, and what your ledger, approval or audit needs. [Share a scenario or a problem](https://github.com/subhamviky/e2a-framework/issues).

E2A is an independent framework by [Subham Gupta](https://github.com/subhamviky). See it at work in the [showcase app](https://subhamviky.github.io/enterprise-agentic-showcase/), or in [four finance services](architecture.md#see-it-at-work).
