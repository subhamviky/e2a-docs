# Versions

These versions belong together, and this site is tested with them. pip refuses most mixes, because some packages name one exact version of another. The adapters accept several versions of Core, so take both from the same tag.

<!-- table:begin (tools/versions.py writes this part) -->
| Package | Version | Python | Needs exactly | Reference |
|---|---|---|---|---|
| `e2a-framework` | 1.30.0 | 3.11+ |  | [E2A Core API](core/reference.md), [E2A CQRS API](cqrs/reference.md), [E2A AI-DLC API](build/aidlc-reference.md) |
| `e2a-adapters` | 1.17.0 (tag `v1.30.0` of Core) | 3.11+ |  | [Compare the profiles](providers/profiles.md) |
| `e2a-orchestration` | 0.6.3 | 3.12+ | e2a-framework 1.30.0 | [Adaptive agents API](adaptive-reference.md) |
| `e2a-managed-providers` | 0.8.2 | 3.12+ | e2a-framework 1.30.0, e2a-adapters 1.17.0 | [Compare the profiles](providers/profiles.md) |
| `a2c-framework` | 1.25.1 | 3.11+ | e2a-framework 1.30.0 | [Requests and commands](build/requests.md) |
| `e2a-java` | 1.29.0 | Java 21 |  | [E2A for Java](java.md) |
<!-- table:end -->

The packages are installed from Git tags, with the install line on each page. Core v1.29.0 renames one hook parameter, and A2C v1.24.0 generates new projects in a written coding convention. The set before this one was Core v1.28.0 with adapters 1.17.0, orchestration v0.6.1, managed providers v0.8.0, A2C v1.21.0 and E2A for Java 1.28.0. Before that, it was Core v1.27.0 with adapters 1.17.0, orchestration v0.6.0, managed providers v0.6.1, A2C v1.20.1 and E2A for Java 1.24.0. Before that, it was Core v1.25.0 with adapters 1.16.0, orchestration v0.5.4, managed providers v0.6.0 and A2C v1.20.0.

**One Python version for all: 3.12.** Core alone runs on 3.11, but orchestration and the managed providers need 3.12. [Which version you need](python-java.md#which-python-version-you-need)

## Moving to Core v1.29.0

| If you use | Do this |
|---|---|
| A hook of an agent with a parameter `messages` (`_prepare`, `_apply_policy`, `_evaluate_output`, `_fallback`, `_act`, `_confirm`, `_handle_error`), or `_handle_error` of a workflow | Rename it to `agent_log`. The old name still works until the next minor release, with a `DeprecationWarning`. The prompt that `_build_messages` returns keeps its name, and so do governance stages. |
| `aidlc-build`, `aidlc-g2c` or `aidlc-p0` for a **new** Python or Java project | It is generated in a coding convention now (`e2a-default`, `warn`). Set `profile = "none"` in `coding_convention` to get the files of before. Existing projects keep what they have. |
| `aidlc-verify.yml` | Set `uses` and `a2c_ref` to `v1.24.0`. |
| `enforcement = "warn"` with a model | A2C asks the model again about findings, within the retry limit it already had, so a run can use more calls. |

New: a [coding standard](https://github.com/subhamviky/e2a-framework/blob/main/docs/coding-standard.md) for the code of the family, and [the convention of a project](build/index.md#the-coding-convention).

## Moving to Core v1.28.0

Several checks are stricter, and some reports show lower numbers, because calls were counted twice before.

| If you use | Do this |
|---|---|
| A managed guardrail stage | It sends every text of the request to the service now, not only `query`. Expect more calls. Name long texts of your own in `guardrail_trusted_fields`. |
| `FirewallStage` in Java | It searches every text field now, as in Python. If a field may contain such a sentence on purpose, name it in the fourth argument, `trustedFields`. |
| An agent with a model step in Java | Write `evaluateOutput` and `fallback`. Without them the run ends before the model is called. |
| A tool that posts a value from the model's answer | Take the value from your own system. A masked value in the payload stops the call: `NOT_COMMITTED`, with the status `MASKED_PAYLOAD`. A 16-digit reference can look like a card number. |
| Parsed output (`structured_output`) | Personal data in it is masked too. If that breaks the schema, `structured_output_valid` is `False`. |
| `max_requests_per_window` in CQRS | It works now; it had no effect before. Check the value, and let your edge set `cumulative_requests_in_window`. |
| `model_routes` | A call that another model answered is counted once. Adjust alerts on tokens and cost. |
| A cached answer | `usage` and `cost_usd` can be missing. |
| `release_gate_allow_missing_evals` as text | `"false"` means false now, and an unknown word is an error. |
| The release pipeline of the managed providers | Add attack cases, or allow a release without them. Before, a release said that they had passed although none ran. |
| `aidlc-verify.yml` | Set `uses` and `a2c_ref` to the same tag, and add `pull-requests: read`. A label counts only when a maintainer who did not open the pull request set it after the last push. |
| A generated service on Azure | After `aidlc-build --upgrade`, the next deployment closes its public address. To keep it open, set `public_without_login = true`. |
| Tests with `InMemoryTransactionalStore` | Rows are kept per table. Read with the `table_or_collection_name` that wrote them. |

New: [`gateway_user`](core/reference.md) runs a workflow with the signed-in user's token, for a gateway tool that needs it.

## Moving from Core v1.23.0 to v1.27.0

Update all packages of the set together. The new abilities are off until you use them, but some checks are stricter.

| If you use | Do this | Since |
|---|---|---|
| Approvals | Put the model and the posting in two steps. An agent that calls a model after the approval and then posts is refused with `MODEL_AFTER_APPROVAL`. Reject the waiting requests of such an agent, and send them again. | v1.26.0 |
| An agent that calls a model | Write `_evaluate_output` and `_fallback`. Without them the run ends before the model is called. | v1.24.0 |
| `FirewallStage` | It searches every text field of the request now. Name the fields that may contain such sentences in `trusted_fields`. | v1.24.0 |
| `retrieve()` with extra arguments | Remove the unknown ones; they are an error now. A filter had no effect before, so check what those users could see. Then use an index that supports filters. | v1.25.0 |
| A reranker | It gets 20 passages now, not 5. Set `rag_candidates` to 5 to keep the old number. | v1.25.0 |
| A price table | Add `cache_read_per_mtok` and `cache_write_per_mtok`. Without them, cached tokens cost the input price. | v1.25.0 |
| Evaluation cases | `contains` finds whole words only. Use `amounts` for money, and mark a case that must never fail with `"critical": true`. | v1.24.0, v1.25.0 |
| A tenant or table name with `#` | It has a new key in the cloud stores. Stop the old version before you start the new one. | v1.24.0 |
| Long tool conversations | A tool call and its result now stay together, and the arguments count as input. Raise `context_budget` if it is tight. | v1.26.0 |
| Your own checkpoint store | Accept `decision_reason` in `decide()`, and store it. | v1.27.0 |
| Your own conversation store | Store `turn` and `status`, and run `check_conversation_turns`. | v1.27.0 |
| The Firestore conversation store | Update every instance before you use chat turns. A conversation holds 64 turns, not 128. | v1.27.0 |
| `converse()` | Pass the returned `version` with the next turn: it now goes up by two. | orchestration v0.6.0 |
| G2C | Declare two agents when a posting needs an approval: a model agent that proposes, and a `deterministic` one that writes. | A2C v1.20.1 |

New and optional: [a chat that keeps its history](core/guides.md#keep-a-conversation), and [approvals that end](core/guides.md#let-an-approval-end-and-keep-the-reason).

## Moving to Core v1.23.0

What was not done is no longer reported as done, so some behaviour is stricter.

| If you use | Do this |
|---|---|
| A tool that changes data | It is sent once. Set `honours_idempotency_key = True` only when the other system recognises a repeated key; then it is retried as before. |
| The release gate | Add evaluation and red-team cases. Without them the result is `INCOMPLETE`, which is not a pass. A new project can allow it for now. |
| AI-DLC in your own code | Pass `config['static_pipeline']` with its three checks. `aidlc-build` has them. |
| Search without an `embedding_model` | Set one, or declare `keyword_search = True` on an index that searches by keyword. |
| Your own checkpoint store | Make `save()` create and never replace, then declare `save_if_absent = True`. A repeated request then keeps its one approval task. |
| The MCP server | Read `result['tools']`; it was a plain list. |
| A DynamoDB `Table` of another account | Check its rights: its own credentials are used now. |
| Managed providers | Name the allowed tools of each MCP server, and bind an evaluation to the release pipeline. A cut-off answer is an error now. |
| `aidlc-verify` | A pull request with fewer tests fails, unless a maintainer allows it. |
| CQRS in Java | Send a tenant with each request and a key with each command. |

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
