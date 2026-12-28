# Python and Java

E2A has one set of rules and two libraries. The Python library is the complete one. The Java library covers the path of a business transaction: the agent, the workflow, CQRS, identity and the request keys.

The same rule does not mean the same code. This page compares three things:

| Column | The question |
|---|---|
| **Rule** | Does the same guarantee hold in Java? |
| **API** | Are the names and the steps alike, so that you can read one and write the other? |
| **In Java** | What is there today? |

Versions: Python 1.27.0 and Java 1.24.0, which come from the same tag. Java has kept its number since v1.24.0, because its code did not change.

## Compare

| Capability | Rule | API | In Java |
|---|---|---|---|
| **Runtime** | | | Java 21. Python needs 3.11, or [3.12 with some packages](#which-python-version-you-need) |
| **Agent**: read, decide, ask, check, act, confirm | Same | Alike; `run` is `final` | Yes, in `e2a-core` |
| **Answer check** before an answer is used | Same | Alike | Yes. In both, a model step without a check ends with an error |
| **Workflow**: steps, one request key, typed outcomes | Same | Alike, but Java always sets `status`, for example `COMPLETED` | Yes |
| **Approval** by a second person | Same | Different: run the request again with an `Approval` | Yes, before the first posting. No `resume()`, no checkpoint store and no `approval_ttl_seconds` |
| **Stages** for capacity, hostile text and approval | Same | Alike | Yes. No stage for a token budget |
| **Tools** that read or change data | Same | Alike | Yes, through `ToolService`. You write the timeout and the retries |
| **MCP server** | | | Python only |
| **Masking** of personal data | | | Python only |
| **CQRS**: one effect for each command | Same | Different: a typed request and an HTTP status come back | Yes, in `e2a-cqrs`. No governance stages and no approval inside CQRS |
| **Identity**: user, tenant and roles from a verified token | Same, with the same settings | Alike | Yes, in `e2a-identity`, for Azure Container Apps and Google Cloud Run |
| **Store for request keys** | Same | Alike | Any database with JPA (`e2a-spring-jpa`), and one in memory for tests |
| **Outbox, broker and dead letters** | | | Python only. In Java, a hook lets you save the event in your own transaction |
| **Search** (RAG) | | | Python only |
| **Provider profiles** with 20 connections | | | Python only |
| **Model connection** | Same: the provider's official package behind one interface | Alike | [Text models for five profiles](#models-in-java), as a separate module |
| **Cloud adapters** for stores, brokers and secrets | | | Python only; Java uses JPA |
| **Adaptive agents** | | | Python only |
| **Conversations**: a turn that runs once, and a history window | | | Python only |
| **Release gate and evaluation** | | | Python only |
| **AI-DLC, P0, G2C and A2C** | Same | | The tools are in Python. They create services in both languages |

An empty cell means that there is nothing to compare.

## What this means for you

- **A Java service that posts, approves and checks** can use E2A today.
- **An agent that searches, chooses its reads or changes the provider by a setting** needs the Python library.
- **Both together** work well: a Python service investigates and proposes, and a Java service owns the ledger and posts under its own request key. The [settlement platform](https://github.com/subhamviky/financial-settlement-platform) is built this way.

Do not share one key store between the two languages. The tables and the fingerprints differ.

## Models in Java

`e2a-managed-llm` connects Java to a text model with the provider's official package. It is version 0.2.0, in the [providers repository](https://github.com/subhamviky/e2a-managed-providers/tree/java-v0.2.0/java). Its 18 tests run offline, with the providers' real packages. Four of them run it inside a workflow that posts.

| | |
|---|---|
| **Profiles** | `anthropic_bedrock`, `anthropic_claude_platform_aws`, `openai_azure`, `google_vertex` and `meta_llama_aws` (called `ogx_aws` in Python) |
| **Not there** | `gemini_api`, search, guardrails and managed agents |
| **Version** | Built and tested with `e2a-core` 1.23.0 |
| **Install** | Install [E2A for Java](java.md#install) first. Then clone the tag `java-v0.2.0` and run `mvn -f java/pom.xml install -DskipTests` there. |

You can also implement `LlmService` yourself: it is one method.

## Which Python version you need

| You install | Python |
|---|---|
| E2A Core, CQRS, the adapters, A2C | 3.11 or newer |
| The orchestration extension, the managed providers, or A2C's `interactive` extra | 3.12 or newer |
| **Core with orchestration and the managed providers** | **3.12 or newer** |

A service runs with one Python version, so the strictest package decides. **For a new project, take 3.12.** CI tests Core on 3.11 and 3.12, and the other two on 3.12.

The packages also name each other's exact versions. Take them from [one version set](versions.md).
