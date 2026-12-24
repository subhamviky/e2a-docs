# Versions

Install the packages from one row. pip refuses a mix, because each package names the exact E2A version it was tested with.

| Set | E2A Core | Adapters | Orchestration | Managed providers | A2C |
|---|---|---|---|---|---|
| **This documentation** | v1.20.2 | 1.13.1, same tag as Core | v0.5.1 | v0.4.0 | v1.14.5 |
| Before | v1.20.2 | 1.13.1, same tag as Core | v0.5.0 | v0.3.3 | v1.14.5 |

Take the first row. With it, a model gets its own reasoning back between tool calls, which Gemini 3 and newer require, and an MCP tool that still waits for input is no longer reported as done.

Managed providers v0.4.0 asks two things of you:

- **Amazon S3 Vectors:** fill a new index. The keys now contain the tenant, so two tenants can store the same document id.
- **Tool calls:** when you keep the conversation yourself, send the `tool_calls` of an answer back unchanged. They carry the model's reasoning as `provider_data`.

Core v1.21.0 changes only the Java library, so the Python packages stay on v1.20.2. The changelogs of the [managed providers](https://github.com/subhamviky/e2a-managed-providers/blob/main/CHANGELOG.md), [orchestration](https://github.com/subhamviky/e2a-orchestration/blob/main/CHANGELOG.md) and [A2C](https://github.com/subhamviky/a2c-framework/blob/main/CHANGELOG.md) name the changes in behaviour.

| You want | Install |
|---|---|
| Core and CQRS | `e2a-framework` |
| Cloud stores and brokers | `e2a-adapters` with `aws`, `gcp` or `azure` |
| A model provider | `e2a-managed-providers` with the provider's extra |
| A LangChain agent under E2A's rules | `e2a-orchestration[adaptive]` |
| AI-DLC, P0, G2C and A2C | `a2c-framework` |

Core needs Python 3.11 or newer. Orchestration and the managed providers need 3.12. **For Java 21**, use e2a-java 1.21.0: see [E2A for Java](java.md).
