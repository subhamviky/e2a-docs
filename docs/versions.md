# Versions

Install the packages from one row. pip refuses most mixes, because orchestration, the managed providers and A2C each name one exact E2A version. The adapters accept several, so take them from the same tag as Core.

| Set | E2A Core | Adapters | Orchestration | Managed providers | A2C |
|---|---|---|---|---|---|
| **This documentation** | v1.22.0 | 1.14.0, same tag as Core | v0.5.2 | v0.4.1 | v1.17.0 |
| Before | v1.20.2 | 1.13.1, same tag as Core | v0.5.1 | v0.4.0 | v1.14.5 |

Take the first row. It closes gaps in approvals, credentials, tenant checks and message handling, so some behaviour is stricter.

## Moving to Core v1.22.0

| If you use | Do this |
|---|---|
| Approvals | Put `requested_by`, from the signed-in user, in every request that can need one. Without it, every decision is refused. |
| More than one posting in a workflow | Mark each posting step with `material=True`. One approval covers one posting, so the next one asks again. |
| CQRS with an approval | Move the rule to `_requires_approval`, add a `checkpoint_store`, and call `resume()`. [Example](cqrs/guides.md#ask-a-second-person) |
| A `tool_policy` | List every agent that calls a tool, by its exact `agent_name`. An agent that is not listed gets none. |
| Your own tools | Write `_send_request`. A tool without it is refused. |
| Retrieval | Pass the tenant to `retrieve()`. |
| `secret_headers` or `workload_token_scopes` | Name each target by its full address. The start of a host name no longer matches. |
| The outbox | Set an alert on `parked` in the sweep report. Records that cannot be published step aside there. |
| `aidlc-build` | Remove `output_path` from the request, and use `--output`. |

The changelogs name every change: [Core](https://github.com/subhamviky/e2a-framework/blob/main/CHANGELOG.md), [managed providers](https://github.com/subhamviky/e2a-managed-providers/blob/main/CHANGELOG.md), [orchestration](https://github.com/subhamviky/e2a-orchestration/blob/main/CHANGELOG.md) and [A2C](https://github.com/subhamviky/a2c-framework/blob/main/CHANGELOG.md).

## Which package you need

| You want | Install |
|---|---|
| Core and CQRS | `e2a-framework` |
| Cloud stores and brokers | `e2a-adapters` with `aws`, `gcp` or `azure` |
| A model provider | `e2a-managed-providers` with the provider's extra |
| A LangChain agent under E2A's rules | `e2a-orchestration[adaptive]` |
| AI-DLC, P0, G2C and A2C | `a2c-framework` |

Core needs Python 3.11 or newer. Orchestration and the managed providers need 3.12. **For Java 21**, use e2a-java 1.21.0: see [E2A for Java](java.md).
