# Versions

Install the packages from one row. pip refuses a mix, because each package names the exact E2A version it was tested with.

| Set | E2A Core | Adapters | Orchestration | Managed providers | A2C |
|---|---|---|---|---|---|
| **This documentation** | v1.20.0 | 1.13.0, same tag as Core | v0.4.2 | v0.3.1 | v1.14.2 |

> **Preview.** These versions are open pull requests and are not released yet. Until the tags exist, the install commands on this site fail. Core v1.19.0 can be installed today, but it has no `create_governed_agent`.

| You want | Install |
|---|---|
| Core and CQRS | `e2a-framework` |
| Cloud stores and brokers | `e2a-adapters` with `aws`, `gcp` or `azure` |
| A model provider | `e2a-managed-providers` with the provider's extra |
| A LangChain agent under E2A's rules | `e2a-orchestration[adaptive]` |
| AI-DLC, P0, G2C and A2C | `a2c-framework` |

Core needs Python 3.11 or newer. Orchestration and the managed providers need 3.12. Java 21 versions of Core and CQRS are in the [`java` folder](https://github.com/subhamviky/e2a-framework/tree/main/java) of the Core repository, with their own version numbers. The Java version has [open issues](https://github.com/subhamviky/e2a-framework/issues) about repeated postings; read them before you use it for a posting.
