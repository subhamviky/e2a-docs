# Versions

These versions belong together, and this site is tested with them. pip refuses most mixes, because some packages name one exact version of another. The adapters accept several versions of Core, so take both from the same tag.

<!-- table:begin (tools/versions.py writes this part) -->
| Package | Version | Python | Needs exactly | Reference |
|---|---|---|---|---|
| `e2a-framework` | 1.22.0 | 3.11+ |  | [E2A Core API](core/reference.md), [E2A CQRS API](cqrs/reference.md), [E2A AI-DLC API](build/aidlc-reference.md) |
| `e2a-adapters` | 1.14.0 (tag `v1.22.0` of Core) | 3.11+ |  | [Compare the profiles](providers/profiles.md) |
| `e2a-orchestration` | 0.5.2 | 3.12+ | e2a-framework 1.22.0 | [Adaptive agents API](adaptive-reference.md) |
| `e2a-managed-providers` | 0.4.1 | 3.12+ | e2a-framework 1.22.0, e2a-adapters 1.14.0 | [Compare the profiles](providers/profiles.md) |
| `a2c-framework` | 1.17.1 | 3.11+ | e2a-framework 1.22.0 | [Requests and commands](build/requests.md) |
| `e2a-java` | 1.21.0 | Java 21 |  | [E2A for Java](java.md) |
<!-- table:end -->

The packages are installed from Git tags, with the install line on each page. The set before this one was Core v1.20.2 with adapters 1.13.1, orchestration v0.5.1, managed providers v0.4.0 and A2C v1.14.5.

Upgrade to the current set. It closes gaps in approvals, credentials, tenant checks and message handling, so some behaviour is stricter.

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
| A service in Java | `e2a-java`: see [E2A for Java](java.md) |
