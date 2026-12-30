# E2A for Java

The same rules for services in Java 21: one posting per request, a second person's approval, and evidence instead of the model's word. The Java version covers the agent, the workflow, CQRS, identity and the store for request keys.

## Install

There is no package registry. Build the library from its Git tag, on your machine and in your CI:

```bash
git clone --depth 1 --branch v1.28.0 https://github.com/subhamviky/e2a-framework.git
mvn -f e2a-framework/java/pom.xml install -DskipTests
```

```xml
<dependency>
    <groupId>com.subhamviky.e2a</groupId>
    <artifactId>e2a-core</artifactId>
    <version>1.28.0</version>
</dependency>
```

| Module | Use it for |
|---|---|
| `e2a-core` | Agents, workflows, tools, governance and approvals |
| `e2a-cqrs` | Commands and queries with fixed rules, no model |
| `e2a-spring-jpa` | Request keys in your database, configured by Spring Boot |
| `e2a-identity` | The caller's verified identity, tenant and roles |
| `e2a-test` | `AgentContract`: ready-made tests for each agent |

Every type is in the [Java API](java-reference.md). [A2C](build/index.md) can also generate a Java service on these modules.

## Post once, with an approval

Asha asks for an adjustment of 20. More than 10 needs a second person. This program shows the approval, a request that is sent twice, and a ledger that does not answer.

<!-- java -->
```java
import com.subhamviky.e2a.E2AConfig;
import com.subhamviky.e2a.agent.BaseAgent;
import com.subhamviky.e2a.core.Approval;
import com.subhamviky.e2a.core.InMemoryIdempotencyStore;
import com.subhamviky.e2a.core.RequestContext;
import com.subhamviky.e2a.governance.ApprovalStage;
import com.subhamviky.e2a.governance.Governance;
import com.subhamviky.e2a.tool.ModifyAccess;
import com.subhamviky.e2a.tool.ToolResult;
import com.subhamviky.e2a.tool.ToolService;
import com.subhamviky.e2a.workflow.BaseWorkflow;
import com.subhamviky.e2a.workflow.Step;
import com.subhamviky.e2a.workflow.Steps;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** The ledger. material() = true: only act() can reach it. */
class Ledger implements ToolService {
    final List<Object> postings = new ArrayList<>();
    boolean slow;

    @Override
    public boolean material() {
        return true;
    }

    @Override
    public Map<String, Object> execute(Map<String, Object> payload, RequestContext ctx, String key) throws Exception {
        postings.add(payload.get("amount"));
        if (slow) {
            throw new java.net.SocketTimeoutException("no answer");
        }
        return Map.of("outcome", "COMMITTED");
    }
}

/** Posts the adjustment. No model in this step. */
class Post extends BaseAgent {
    @Override
    protected List<Map<String, String>> buildMessages(Map<String, Object> state, RequestContext ctx) {
        return null;
    }

    @Override
    protected List<ToolResult> act(Map<String, Object> state, RequestContext ctx, ModifyAccess io) {
        return List.of(io.call("ledger", Map.of("amount", state.get("amount"))));
    }
}

class AdjustInvoice extends BaseWorkflow {
    @Override
    protected Steps buildWorkflow(RequestContext ctx) {
        return Steps.of(Step.of("post", new Post()).materialStep());
    }
}

public class Main {
    public static void main(String[] args) {
        Ledger ledger = new Ledger();
        // more than 10 needs a second person
        ApprovalStage approval = new ApprovalStage((state, ctx) -> (int) state.get("amount") > 10);
        E2AConfig config = E2AConfig.empty()
                .withTool("ledger", ledger)
                .withGovernance(new Governance(List.of(approval), Map.of()))
                .withIdempotencyStore(new InMemoryIdempotencyStore());

        RequestContext asha = RequestContext.begin("t1").withIdempotencyKey("adjust-7");
        RequestContext approved = asha.withApproval(new Approval("post", "ravi", "asha"));
        show("Asha asks", run(20, asha, config), ledger);
        show("Ravi approves", run(20, approved, config), ledger);
        show("Sent again", run(20, approved, config), ledger);

        ledger.slow = true;
        RequestContext next = RequestContext.begin("t1").withIdempotencyKey("adjust-8");
        show("No answer", run(5, next, config), ledger);
        show("Sent again", run(5, next, config), ledger);
    }

    static Map<String, Object> run(int amount, RequestContext ctx, E2AConfig config) {
        return new AdjustInvoice().execute(new HashMap<>(Map.of("amount", amount)), ctx, config);
    }

    static void show(String what, Map<String, Object> state, Ledger ledger) {
        System.out.println(what + ": " + state.get("status") + ", postings " + ledger.postings);
    }
}
```

<!-- output -->
```text
Asha asks: AWAITING_APPROVAL, postings []
Ravi approves: COMPLETED, postings [20]
Sent again: REPLAYED, postings [20]
No answer: RECOVERY_REQUIRED, postings [20, 5]
Sent again: RECOVERY_REQUIRED, postings [20, 5]
```

- **The approval comes from your service.** Build the `Approval` from the decision that you have stored, never from the request. It is valid for one step, and Asha cannot approve her own request.
- **The second request posts nothing.** It gets the first result.
- **No answer is not a failure.** The posting may have been made, so E2A does not send it again.

## When the outcome is not known

A key in `RECOVERY_REQUIRED` stays closed until someone has looked in the ledger. Then settle it:

| The ledger shows | Call |
|---|---|
| The posting is there | `store.complete(tenant, key, 201, body)`: a repeat gets this result |
| The posting is not there | `store.fail(tenant, key)`: a repeat runs |

The same happens when a process dies: after five minutes, its key needs recovery. In Spring, `e2a.idempotency.lease` changes that time. Keep it longer than your slowest command.

## What is different from Python

| Topic | In Java |
|---|---|
| Continue after an approval | Run the request again with the same key and the `Approval`. There is no `resume()` yet, so put the approval before the first posting. |
| Posting steps | Mark them with `materialStep()`. A posting in another step is refused. |
| Adaptive agents, search and cloud adapters | Python only |
| Connect a model | Implement `LlmService`, or use the [adapters for seven profiles](python-java.md#models-in-java) |
| Entry points | `final`, so the compiler protects the order of the checks |

[Python and Java](python-java.md) compares the two in full.

**Coming from an older version?** Versions before 1.21.0 could post twice after a failure. Since 1.23.0, a CQRS command without a tenant or a key is refused. Since 1.28.0, `FirewallStage` searches every text of the request, and an agent with a model step needs `evaluateOutput` and `fallback` before the model is called. The [changelog](https://github.com/subhamviky/e2a-framework/blob/main/CHANGELOG.md) lists what to check when you upgrade.
