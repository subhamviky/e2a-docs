# How the parts fit

E2A is a set of Python packages and a Java library. **They run inside your own service; E2A hosts nothing.** You can start with one package and add others later. E2A has three doors:

![Run, build and connect, with the parts behind each](assets/family.svg)

## The parts

![Your service uses the orchestration extension, the managed providers and the E2A packages. All of them build on e2a-framework. The build tools of a2c-framework write the service.](assets/parts.svg)

A solid arrow means "uses". The dashed arrow means "writes": the build tools create the service, and are not needed when it runs.

| Part | Its job | Without it |
|---|---|---|
| [E2A Core](core/index.md) | Agents, workflows, approval, tools and evidence | Everything else builds on it |
| [E2A CQRS](cqrs/index.md) | Commands and reads in which no model decides | Your own code decides how a repeat and a conflict are handled |
| [Orchestration](orchestration.md) | A model chooses what to read | Your code chooses the reads |
| [Managed providers](providers/index.md) | Six profiles for models and platforms | [You write the class](providers/own.md) for your provider |
| Adapters | Stores, messages, secrets and identity on three clouds | Only the in-memory stores, for tests |
| [A2C, G2C, P0](build/index.md) | Create a service and check its changes | You write the structure yourself |
| AI-DLC | Runs G2C, P0 and A2C as one build | You call them one by one |

CQRS and AI-DLC come in the same package as Core, but have their own modules: `e2a_cqrs_base` and `ai_dlc_pipeline`. AI-DLC calls the generators of `a2c-framework`, so it needs that package too.

## One request through the parts

A user asks for an adjustment that needs an approval.

| Step | Part | What is stored | If it stops here |
|---|---|---|---|
| 1. Check the user; set the tenant and `requested_by` | Your service, with E2A's identity functions | Nothing | The user gets an error |
| 2. Take the key of the request | Core: the workflow | The claim, in the idempotency store | After the lease ends, a repeat gets `RECOVERY_REQUIRED` |
| 3. Screen the question | Core: the governance stages | Nothing | A `refusal`; no data was read |
| 4. Read the facts | Core: `io_read`, with your tools | Nothing | An error; a retry is safe |
| 5. Ask the model | Managed providers | Nothing | A retry, then the fallback answer |
| 6. Check the answer | Your check, called by Core | The score, in the run's record | The fallback answer; nothing is posted |
| 7. Wait for a second person | Core: the approval stage | The checkpoint | It waits, for days if needed |
| 8. Post the adjustment | Core: `io_modify`, with your tool | The change, in your ledger | `UNKNOWN`: reconcile; it is not sent again |
| 9. Settle the key | Core: the workflow | The result, for the next repeat | The same as in step 2; the posting is not repeated |
| 10. Tell other systems | Adapters: the outbox | The event, until it is published | The next sweep publishes it |

The approval pauses before the model or the posting, depending on the steps of your workflow. [Step through a run](core/concepts.md#one-request-step-by-step), or [try the whole path on your machine](settlement.md). [How a build works](build/lifecycle.md) shows the same for the build tools.

## Where the data lives

| Data | Place | Who owns it |
|---|---|---|
| Business records and postings | Your ledger or database | You; it is always the truth |
| Claims, checkpoints, events, conversations | The stores that you connect, in your cloud account | You |
| Prompts and answers | The model provider that you choose | Your contract with the provider |
| Logs, metrics and traces | The telemetry service that you connect | You |

## See it at work

| You want to see | Open |
|---|---|
| The frameworks, in the browser | [Showcase app](https://enterprise-agentic-showcase-cvbpnzmp8t3d5r8s8eoz7j.streamlit.app/) |
| Four finance services built on E2A | [Settlement](https://github.com/subhamviky/financial-settlement-platform) · [Reconciliation](https://github.com/subhamviky/payment-reconciliation-engine) · [Order to cash](https://github.com/subhamviky/order-to-cash-agentic-ai) · [Finance assistant](https://github.com/subhamviky/enterprise-finance-genai-assistant) |
| These four and an audit service, together in the cloud | [Report from Google Cloud](live-google-cloud.md) |
| The design behind each framework | [All design documents](https://github.com/subhamviky/subhamviky/blob/main/DESIGN_DOCUMENTS.md) |
| Decisions and the author's background | [Engineering portfolio](https://subhamviky.github.io/subhamviky/) |

## Who does what

[What E2A does and what you do](core/limits.md#what-e2a-does-and-what-you-do) lists the split for security, recovery and operation.

The design behind this page is in the [family system design](https://github.com/subhamviky/e2a-framework/blob/main/docs/design/system/E2A_FAMILY_SYSTEM_DESIGN.md).
