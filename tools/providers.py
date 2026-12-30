"""Writes the provider pages, the provider tabs and docs/assets/providers.js from the profiles of e2a-managed-providers.

    python tools/providers.py [--check]
"""
import json
import os
import re
import sys
from pathlib import Path

for name in list(os.environ):                     # the page shows defaults, not this machine's settings
    if name.startswith(('LLM_', 'EMBEDDING_', 'AWS_', 'AZURE_', 'GOOGLE_', 'E2A_', 'GROK_', 'XAI_')):
        del os.environ[name]
from e2a.bindings import SEAMS, Profile           # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGE, SCRIPT = ROOT / 'docs/providers/profiles.md', ROOT / 'docs/assets/providers.js'
PINS = json.loads((ROOT / 'pins.json').read_text())
PIN, CORE = PINS['providers'], PINS['core']
DESIGN = f"https://github.com/{PIN['repo']}/blob/{PIN['ref']}/docs/design/"
# name, label on tabs and buttons, who makes the model, where it runs, pip extra, tested live, design document,
# the settings the model needs, and how it signs in
PROFILES = [
    ('gemini_api', 'Gemini API', 'Google', 'the Gemini Developer API', 'gemini-api', True, 'gemini/GEMINI_API_DESIGN.md',
     ['GEMINI_API_KEY'], 'An API key from Google AI Studio.'),
    ('google_vertex', 'Gemini on Google Cloud', 'Google', 'Gemini Enterprise Agent Platform (formerly Vertex AI)', 'google-vertex', False,
     'gemini/GEMINI_ON_GOOGLE_CLOUD_DESIGN.md', ['GOOGLE_CLOUD_PROJECT'], 'Application Default Credentials or Workload Identity.'),
    ('openai_azure', 'OpenAI on Azure', 'OpenAI', 'Microsoft Foundry (formerly Azure AI Foundry)', 'openai-azure', False,
     'openai/OPENAI_IN_MICROSOFT_FOUNDRY_DESIGN.md', ['AZURE_OPENAI_ENDPOINT', 'LLM_MODEL_ID'],
     'Microsoft Entra ID by default. `AZURE_OPENAI_API_KEY` is used only when it is set. `LLM_MODEL_ID` is your deployment name.'),
    ('anthropic_bedrock', 'Claude on Bedrock', 'Anthropic', 'Amazon Bedrock', 'anthropic-aws', False,
     'anthropic/CLAUDE_ON_AMAZON_BEDROCK_DESIGN.md', ['AWS_REGION'], 'The normal AWS credentials, for example an IAM role.'),
    ('anthropic_claude_platform_aws', 'Claude Platform on AWS', 'Anthropic', 'Claude Platform on AWS', 'anthropic-aws', False,
     'anthropic/ANTHROPIC_OPERATED_CLAUDE_DESIGN.md', ['AWS_REGION', 'ANTHROPIC_AWS_WORKSPACE_ID'], 'The normal AWS credentials and your workspace.'),
    ('ogx_aws', 'Llama on OGX', 'Meta', 'your own OGX server (formerly Llama Stack) on AWS', 'ogx', False,
     'meta/OGX_SELF_HOSTED_LLAMA_DESIGN.md', ['OGX_URL'], 'The address of your server, and `OGX_API_KEY` if it asks for a key.'),
    ('grok_api', 'Grok API', 'SpaceXSI', 'the Grok API', 'grok-api', False, 'grok/GROK_API_DESIGN.md',
     ['XAI_API_KEY'], 'An API key from the provider\'s console.'),
    ('grok_azure', 'Grok on Azure', 'SpaceXSI', 'Microsoft Foundry (formerly Azure AI Foundry)', 'grok-azure', False,
     'grok/GROK_IN_MICROSOFT_FOUNDRY_DESIGN.md', ['AZURE_OPENAI_ENDPOINT', 'LLM_MODEL_ID'],
     'Microsoft Entra ID by default. `AZURE_OPENAI_API_KEY` is used only when it is set. `LLM_MODEL_ID` is your deployment name; if it is not the model\'s name, set `GROK_FOUNDRY_MODEL` too.'),
    ('grok_bedrock', 'Grok on Bedrock', 'SpaceXSI', 'Amazon Bedrock', 'grok-bedrock', False,
     'grok/GROK_ON_AMAZON_BEDROCK_DESIGN.md', ['AWS_REGION'], 'The normal AWS credentials, for example an IAM role.'),
    ('grok_vertex', 'Grok on Google Cloud', 'SpaceXSI', 'Gemini Enterprise Agent Platform (formerly Vertex AI)', 'grok-vertex', False,
     'grok/GROK_ON_GOOGLE_CLOUD_DESIGN.md', ['GOOGLE_CLOUD_PROJECT'], 'Application Default Credentials or Workload Identity.'),
]
VALUE = {'GEMINI_API_KEY': '"your key"', 'GOOGLE_CLOUD_PROJECT': 'my-project', 'AZURE_OPENAI_ENDPOINT': 'https://my-resource.openai.azure.com',
         'LLM_MODEL_ID': 'my-deployment', 'AWS_REGION': 'us-east-1', 'ANTHROPIC_AWS_WORKSPACE_ID': 'my-workspace', 'OGX_URL': 'http://localhost:8321',
         'XAI_API_KEY': '"your key"'}
ENDPOINT = {'grok_azure': {'AZURE_OPENAI_ENDPOINT': 'https://my-resource.services.ai.azure.com'}}     # where a profile's value differs
AGENT = """agent = create_governed_agent(
    name='invoice_review',
    instructions='Explain the difference between billed and agreed. Never post.',
    prepare=lambda state, read: {'billed': 120, 'agreed': 100, 'difference': 20},
    evaluate=lambda answer, facts: str(facts['difference']) in answer)
"""
TAIL = """state = agent.run({'query': 'Why is invoice 7 higher?'},
                  config=%s, tenant_id='t1')
print(state['evaluation'], '-', state['response']['text'])
"""
BEGIN, END = '<!-- tabs:begin (tools/providers.py writes this part) -->', '<!-- tabs:end -->'
TABS = {'docs/core/quickstart.md': '../providers/'}
SEAM = {   # the seams a reader compares, in this order
    'llm_service': 'Model', 'embedding_model': 'Embeddings', 'vector_index': 'Search index', 'reranker': 'Reranking',
    'guardrail_stage': 'Guardrails', 'prompt_registry': 'Prompt store', 'mcp_gateway_tool': 'MCP gateway',
    'delegated_runtime': 'Managed agent runtime', 'idempotency_store': 'Request claims',
    'checkpoint_store': 'Paused workflows', 'transactional_store': 'Business rows', 'message_broker': 'Messages',
    'credential_provider': 'Secrets', 'observability_engine': 'Telemetry'}
SERVICE = {
    'GeminiAPILLMService': 'Gemini Developer API', 'GeminiAPIEmbeddingModel': 'Gemini embeddings',
    'VertexGeminiLLMService': 'Gemini on Google Cloud', 'VertexGeminiEmbeddingModel': 'Gemini embeddings on Google Cloud',
    'VertexVectorSearchIndex': 'Vertex AI Vector Search', 'VertexRankingReranker': 'Vertex AI Ranking API',
    'ModelArmorStage': 'Model Armor', 'VertexAgentEngineRuntime': 'Vertex AI Agent Engine',
    'IAPGatewayTool': 'MCP servers on Cloud Run behind IAP', 'GCPObservability': 'Cloud Trace and Cloud Logging',
    'AzureOpenAIResponsesLLMService': 'Azure OpenAI Responses API', 'AzureOpenAIEmbeddingModel': 'Azure OpenAI embeddings',
    'ResponsesAgentRuntime': 'Agent on the Responses API', 'AzureAISearchIndex': 'Azure AI Search',
    'AzureSemanticRanker': 'Azure AI Search semantic ranker', 'AzureContentSafetyStage': 'Azure AI Content Safety',
    'APIMGatewayTool': 'Azure API Management', 'AzureObservability': 'Application Insights',
    'BedrockClaudeLLMService': 'Claude on Amazon Bedrock', 'ClaudePlatformAWSLLMService': 'Claude Platform on AWS',
    'TitanEmbeddingModel': 'Titan embeddings on Bedrock', 'S3VectorsIndex': 'Amazon S3 Vectors',
    'BedrockReranker': 'Bedrock Rerank', 'BedrockGuardrailStage': 'Bedrock Guardrails',
    'BedrockPromptRegistry': 'Bedrock Prompt Management', 'AgentCoreGatewayTool': 'AgentCore Gateway',
    'AgentCoreRuntime': 'AgentCore Runtime', 'ClaudeManagedAgentsRuntime': 'Claude Managed Agents',
    'AWSObservability': 'CloudWatch and X-Ray', 'OGXLLMService': 'Llama through OGX',
    'OGXEmbeddingModel': 'OGX embeddings', 'OGXVectorIndex': 'OGX vector stores', 'OGXPromptRegistry': 'OGX prompts',
    'OGXResponsesRuntime': 'OGX Responses agent',
    'GrokAPILLMService': 'Grok API', 'FoundryGrokLLMService': 'Grok in Microsoft Foundry',
    'BedrockGrokLLMService': 'Grok on Amazon Bedrock', 'VertexGrokLLMService': 'Grok on Google Cloud',
    'GrokAgentRuntime': 'Grok agent on the Responses API', 'FoundryGrokAgentRuntime': 'Grok agent on the Responses API',
    'DynamoDBIdempotencyStore': 'DynamoDB', 'DynamoDBCheckpointStore': 'DynamoDB', 'DynamoDBTransactionalStore': 'DynamoDB',
    'SQSBroker': 'SQS and SNS', 'SecretsManagerCredentialProvider': 'AWS Secrets Manager',
    'FirestoreIdempotencyStore': 'Firestore', 'FirestoreCheckpointStore': 'Firestore',
    'FirestoreTransactionalStore': 'Firestore', 'PubSubBroker': 'Pub/Sub',
    'SecretManagerCredentialProvider': 'Google Secret Manager', 'CosmosIdempotencyStore': 'Cosmos DB',
    'CosmosCheckpointStore': 'Cosmos DB', 'CosmosTransactionalStore': 'Cosmos DB', 'ServiceBusBroker': 'Service Bus',
    'KeyVaultCredentialProvider': 'Azure Key Vault',
}
FEATURE = {'tool_use': 'tool calls', 'structured_output': 'structured output', 'streaming': 'streaming',
           'prompt_caching': 'prompt caching', 'reasoning_effort': 'reasoning effort', 'mcp_connector': 'MCP connector',
           'hybrid_search': 'hybrid search', 'rerank': 'reranking', 'guardrails': 'managed guardrails',
           'prompt_registry': 'prompt store', 'mcp_gateway': 'MCP gateway', 'vector_search': 'managed vector search',
           'managed_agent_runtime': 'managed agent runtime'}


def value(profile, name):
    return ENDPOINT.get(profile, {}).get(name, VALUE[name])


def build():
    data = []
    for name, label, maker, place, extra, live, design, settings, signin in PROFILES:
        profile = Profile.load(name)
        assert set(profile.bindings) <= set(SEAMS)
        classes = {seam: target.split(':')[1] for seam, target in profile.bindings.items()}
        services = [[SEAM[s], SERVICE[classes[s]] if s in classes else ''] for s in SEAM]
        needs = [v for v in re.findall(r'\$\{([A-Z0-9_]+)\}', Path(profile.source).read_text())
                 if v != 'LLM_FALLBACK_MODEL_ID' and v not in settings]
        data.append({'name': name, 'button': label, 'maker': maker, 'place': place, 'extra': extra, 'live': live,
                     'modelId': profile.config['model_id'], 'services': services, 'needs': needs,
                     'binding': profile.bindings['llm_service'], 'settings': settings, 'signin': signin, 'design': DESIGN + design,
                     'runtime': SERVICE[classes['delegated_runtime']] if 'delegated_runtime' in classes else '',
                     'guardrail': 'guardrail_stage' in classes,
                     'missing': [text for key, text in FEATURE.items() if key not in profile.features]})
    return data


def install(p):
    return ['```bash', f'pip install "e2a-managed-providers[{p["extra"]}] @ git+https://github.com/{PIN["repo"]}.git@{PIN["version"]}"',
            *[f'export {v}={value(p["name"], v)}' for v in p['settings']], '```']


def run(p):
    return [f'<!-- tab {p["name"]} -->', '```python', 'from e2a import bindings_from_profile, create_governed_agent', '', AGENT.rstrip(), '',
            f"provider = bindings_from_profile('{p['name']}')          # the only line that changes",
            (TAIL % "{'llm_service': provider.llm_service}").rstrip(), '```']


def tabs(data, folder):
    out = [BEGIN, '<div data-widget="tabs" markdown="1">', '',
           '<details open markdown="1"><summary>Offline, no key</summary>', '', '```bash',
           f'pip install "e2a-framework @ git+https://github.com/{CORE["repo"]}.git@{CORE["version"]}"', '```', '',
           '<!-- run -->', '```python', 'from e2a import create_governed_agent', 'from e2a_simulated_llm import SimulatedLLMService', '',
           AGENT.rstrip(), '', "model = SimulatedLLMService(default_response='Billed 20 more than agreed.')",
           (TAIL % "{'llm_service': model}").rstrip(), '```', '',
           '<!-- output -->', '```text', 'ACCEPTED - Billed 20 more than agreed.', '```', '', '</details>', '']
    for p in data:
        out += [f'<details markdown="1"><summary>{p["button"]}</summary>', '', *install(p), '', *run(p), '',
                f'[More about {p["button"]}]({folder}{p["name"]}.md)', '', '</details>', '']
    return '\n'.join(out + ['</div>', END])


def compare(data):
    out = ['# Compare the profiles', '',
           f"What each profile of `e2a-managed-providers` {PIN['version']} connects, read from the profile files. "
           'An empty cell means that the profile connects nothing there, so you bring your own or use the E2A default.', '',
           '<!-- Generated by tools/providers.py. Do not change this page by hand. -->', '']
    for cut in (data[:3], data[3:6], data[6:]):
        out += ['| Connection | ' + ' | '.join(f'[{p["button"]}]({p["name"]}.md)' for p in cut) + ' |', '|---' * (len(cut) + 1) + '|']
        for i, label in enumerate(SEAM.values()):
            out.append(f'| {label} | ' + ' | '.join(p['services'][i][1] for p in cut) + ' |')
        out.append('')
    return '\n'.join(out)


def provider(p):
    out = [f'# {p["button"]}', '', f'Models by {p["maker"]}, through {p["place"]}.', '',
           '<!-- Generated by tools/providers.py. Do not change this page by hand. -->', '',
           '| At a glance | Value |', '|---|---|', f'| Profile | `{p["name"]}` |', f'| Default model | `{p["modelId"]}` |', f'| Sign-in | {p["signin"]} |',
           '| Tested | With the provider\'s real SDK, offline' + (', and live with a Gemma model |' if p['live'] else ' ([details](index.md#how-far-each-one-is-tested)) |'), '',
           'Providers retire models, so check the model id before you deploy.', '',
           '## Install', '', *install(p), '', '## Use the model', '', *run(p), '',
           'This is the same agent as in the [quickstart](../core/quickstart.md). A real call can cost money.', '',
           '## Connect the whole platform', '',
           'The profile also connects the services around the model. `config()` holds the stores, the messages and the telemetry; '
           '`verify()` stops the start when a feature you rely on is missing.', '', '```python', f"provider = bindings_from_profile('{p['name']}')", 'provider.verify()',
           "state = agent.run({'query': 'Why is invoice 7 higher?'}, config=provider.config(), tenant_id='t1')", '```', '',
           '| Connection | Service |', '|---|---|', *[f'| {a} | {b} |' for a, b in p['services'] if b], '']
    if p['guardrail']:
        out += ['The guardrail is one more stage: add `provider.guardrail_stage` to the `stages` of your governance engine. It sends every text of the request to the service, and each text is a call. Name long texts of your own, such as a policy, in `guardrail_trusted_fields`.', '']
    if p['needs']:
        out += ['These settings have no default. Set the ones for the services you use: ' + ', '.join(f'`{v}`' for v in p['needs']) + '.', '']
    if p['runtime']:
        out += ['## Let its managed agent investigate', '',
                f'The managed runtime of this profile ({p["runtime"]}) can answer in place of the plain model. One setting moves one agent there; the check, the approval and the posting stay with E2A.', '',
                '```python', 'provider = bindings_from_profile(', f"    '{p['name']}',", "    overrides={'scopes': {'agent:invoice_review': {'llm_service': '@delegated_runtime'}}})", '```', '',
                'E2A refuses to give such a runtime a tool that changes data. Tools that you configure at the provider are outside this check, so keep them read-only there too.', '']
    out += ['## Good to know', '', '- **Not in this profile:** ' + (', '.join(p['missing']) or 'nothing from the list we compare') + '.',
            '- **Before you switch to it:** read [what does not carry over](index.md#what-does-not-carry-over).',
            f'- **Design and limits in depth:** [design document]({p["design"]}).', '']
    return '\n'.join(out)


if __name__ == '__main__':
    data = build()
    shown = ('name', 'button', 'modelId', 'services', 'binding', 'live')
    files = {PAGE: compare(data), SCRIPT: '// Generated by tools/providers.py\nwindow.E2A_PROVIDERS = '
             + json.dumps([{k: p[k] for k in shown} for p in data], indent=1) + ';\n'}
    files.update({PAGE.parent / f'{p["name"]}.md': provider(p) for p in data})
    for path, folder in TABS.items():
        text = (ROOT / path).read_text()
        files[ROOT / path] = text[:text.index(BEGIN)] + tabs(data, folder) + text[text.index(END) + len(END):]
    if '--check' in sys.argv:
        stale = [str(p.relative_to(ROOT)) for p, text in files.items() if not p.exists() or p.read_text() != text]
        sys.exit(f'out of date: {stale}: run python tools/providers.py' if stale else 0)
    for path, text in files.items():
        path.write_text(text)
    print('wrote', ', '.join(str(p.relative_to(ROOT)) for p in files))
