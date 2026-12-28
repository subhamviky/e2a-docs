# All examples

Every example with "Yes" runs on your machine without an account. Each build of this site runs it and compares the output.

## Run

| You want to | Example | Runs offline |
|---|---|---|
| Create a first agent | [Quickstart](core/quickstart.md) | Yes |
| Read data through a tool | [Guide](core/guides.md#read-data-through-a-tool) | Yes |
| Screen the question and mask the answer | [Guide](core/guides.md#screen-the-question-and-mask-the-answer) | Yes |
| Write your own `BaseAgent` | [Guide](core/guides.md#write-your-own-agent) | Yes |
| Answer from documents | [Guide](core/guides.md#answer-from-your-documents) | Yes |
| Change data, with a second person's approval | [Guide](core/guides.md#change-data-with-an-approval) | Yes |
| Keep a conversation | [Guide](core/guides.md#keep-a-conversation) | Yes |
| Combine agent, workflow, approval and ledger | [One exception, end to end](settlement.md) | Yes |
| Run commands and queries without a model | [CQRS quickstart](cqrs/index.md#quickstart) | Yes |
| Ask a second person in CQRS | [Guide](cqrs/guides.md#ask-a-second-person) | Yes |
| Save a change and its event together | [Guide](cqrs/guides.md#save-a-change-and-its-event-together) | Yes |
| Let a LangChain agent collect evidence | [Adaptive agents](orchestration.md#let-the-model-collect-evidence) | Yes, with a prepared model |
| Turn its proposal into an approved change | [Adaptive agents](orchestration.md#turn-a-proposal-into-an-approved-change) | Yes |
| Post once, in Java | [E2A for Java](java.md#post-once-with-an-approval) | Yes, with a JDK 21 |

## Connect

| You want to | Example | Runs offline |
|---|---|---|
| Use one of six providers | [Quickstart tabs](core/quickstart.md#use-a-real-provider) | Checked with a prepared answer; a real call needs an account |
| Switch the provider | [Providers](providers/index.md#switch-the-provider) | Yes, with prepared answers |
| Let a managed agent runtime investigate | [Three ways to combine](why.md#3-a-managed-agent-or-a-langchain-agent-inside-e2a) | No; it needs an account |
| Connect your own model or store | [Your own service](providers/own.md) | Yes |

## Build

| You want to | Example | Runs offline |
|---|---|---|
| Build a whole service from one request | [Build quickstart](build/index.md#quickstart) | Yes |
| Create only the project (P0) | [Guide](build/guides.md#create-only-the-project) | Yes |
| Create only the classes (G2C) | [Guide](build/guides.md#create-only-the-classes) | Yes |
| Add your company's files to every project | [How a build works](build/lifecycle.md#extend-the-project-p0) | Yes |
| Check a pull request | [Guide](build/guides.md#check-every-pull-request) | It needs a Git repository |
| Change code from a prompt | [Guide](build/guides.md#change-existing-code-from-a-prompt) | No; it calls a model |

## Complete services

Four finance services use the packages together: [settlement](https://github.com/subhamviky/financial-settlement-platform), [reconciliation](https://github.com/subhamviky/payment-reconciliation-engine), [order to cash](https://github.com/subhamviky/order-to-cash-agentic-ai) and the [finance assistant](https://github.com/subhamviky/enterprise-finance-genai-assistant).
