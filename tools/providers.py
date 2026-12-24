"""Writes docs/providers/profiles.md and docs/assets/providers.js from the profiles of e2a-managed-providers.

    python tools/providers.py [--check]
"""
import json
import os
import re
import sys
from pathlib import Path

for name in list(os.environ):                     # the page shows defaults, not this machine's settings
    if name.startswith(('LLM_', 'EMBEDDING_', 'AWS_', 'AZURE_', 'GOOGLE_', 'E2A_')):
        del os.environ[name]
from e2a.bindings import SEAMS, Profile           # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGE, SCRIPT = ROOT / 'docs/providers/profiles.md', ROOT / 'docs/assets/providers.js'
PIN = json.loads((ROOT / 'pins.json').read_text())['providers']
PROFILES = [   # name, who makes the model, where it runs, pip extra, tested live, button
    ('gemini_api', 'Gemini', 'the Gemini Developer API', 'gemini-api', True, 'Gemini API'),
    ('google_vertex', 'Gemini', 'Vertex AI on Google Cloud', 'google-vertex', False, 'Gemini on Vertex AI'),
    ('openai_azure', 'OpenAI', 'Azure AI Foundry', 'openai-azure', False, 'OpenAI on Azure'),
    ('anthropic_bedrock', 'Claude', 'Amazon Bedrock', 'anthropic-aws', False, 'Claude on Bedrock'),
    ('anthropic_claude_platform_aws', 'Claude', 'Claude Platform on AWS', 'anthropic-aws', False, 'Claude Platform on AWS'),
    ('ogx_aws', 'Llama', 'an OGX server on AWS', 'ogx', False, 'Llama on OGX'),
]
SEAM = {   # the seams a reader compares, in this order
    'llm_service': 'Model', 'embedding_model': 'Embeddings', 'vector_index': 'Search index', 'reranker': 'Reranking',
    'guardrail_stage': 'Guardrails', 'prompt_registry': 'Prompt store', 'mcp_gateway_tool': 'MCP gateway',
    'delegated_runtime': 'Managed agent runtime', 'idempotency_store': 'Request claims',
    'checkpoint_store': 'Paused workflows', 'transactional_store': 'Business rows', 'message_broker': 'Messages',
    'credential_provider': 'Secrets', 'observability_engine': 'Telemetry'}
SERVICE = {
    'GeminiAPILLMService': 'Gemini Developer API', 'GeminiAPIEmbeddingModel': 'Gemini embeddings',
    'VertexGeminiLLMService': 'Gemini on Vertex AI', 'VertexGeminiEmbeddingModel': 'Gemini embeddings on Vertex AI',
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


def build():
    data = []
    for name, model, place, extra, live, button in PROFILES:
        profile = Profile.load(name)
        assert set(profile.bindings) <= set(SEAMS)
        classes = {seam: target.split(':')[1] for seam, target in profile.bindings.items()}
        services = [[SEAM[s], SERVICE[classes[s]] if s in classes else ''] for s in SEAM]
        text = Path(profile.source).read_text()
        needs = [v for v in re.findall(r'\$\{([A-Z0-9_]+)\}', text) if v not in ('LLM_FALLBACK_MODEL_ID',)]
        data.append({'name': name, 'model': model, 'place': place, 'extra': extra, 'live': live, 'button': button,
                     'modelId': profile.config['model_id'], 'services': services, 'needs': needs,
                     'binding': profile.bindings['llm_service'],
                     'missing': [label for key, label in FEATURE.items() if key not in profile.features]})
    return data


def page(data):
    out = ['# Provider profiles', '',
           f"The six profiles of `e2a-managed-providers` {PIN['version']}, read from the profile files. "
           'An empty cell means that the profile connects nothing there, so you bring your own or use the E2A default.', '',
           '<!-- Generated by tools/providers.py. Do not change this page by hand. -->', '']
    for cut in (data[:3], data[3:]):
        out += ['| Connection | ' + ' | '.join(f'`{p["name"]}`' for p in cut) + ' |', '|---' * (len(cut) + 1) + '|']
        for i, label in enumerate(SEAM.values()):
            out.append(f'| {label} | ' + ' | '.join(p['services'][i][1] for p in cut) + ' |')
        out.append('')
    for p in data:
        out += [f"## {p['name']}", '', f"{p['model']} on {p['place']}." + (' Also run live once.' if p['live'] else ' Tested offline only.'), '',
                '| Detail | Value |', '|---|---|', f"| Install extra | `e2a-managed-providers[{p['extra']}]` |",
                f"| Default model | `{p['modelId']}` |",
                f"| Settings without a default | {', '.join(f'`{v}`' for v in p['needs']) or 'none in this profile'} |",
                f"| Not in this profile | {', '.join(p['missing']) or 'nothing from the list we compare'} |", '']
    out += ['The default model is what the profile file names today. Providers retire models, so check the id before you deploy.', '',
            'Credentials follow each provider\'s own method, for example an IAM role or workload identity. '
            'A setting that names a feature you do not use can stay empty.', '']
    return '\n'.join(out)


if __name__ == '__main__':
    data = build()
    files = {PAGE: page(data), SCRIPT: '// Generated by tools/providers.py\nwindow.E2A_PROVIDERS = '
             + json.dumps(data, indent=1) + ';\n'}
    if '--check' in sys.argv:
        stale = [str(p.relative_to(ROOT)) for p, text in files.items() if p.read_text() != text]
        sys.exit(f'out of date: {stale}: run python tools/providers.py' if stale else 0)
    for path, text in files.items():
        path.write_text(text)
    print('wrote', ', '.join(str(p.relative_to(ROOT)) for p in files))
