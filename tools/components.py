"""Writes the API pages of CQRS, the adaptive agents and AI-DLC from the installed packages and tools/component_names.txt,
and the page of requests and commands from A2C's own request schema.

    python tools/components.py            write them
    python tools/components.py --check    fail when a name is not classified or a page is out of date
"""
import dataclasses
import enum
import importlib
import inspect
import json
import logging
import re
import sys
from pathlib import Path

logging.disable(logging.CRITICAL)
sys.path.insert(0, str(Path(__file__).parent))
from reference import ROLES, signature  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PINS = json.loads((ROOT / 'pins.json').read_text())
FOLDER = {'core': 'reference/', 'orchestration': '', 'a2c': ''}
MARKS = ['| Mark | Meaning |', '|---|---|', '| **Call this** | An object or function you use as it is |',
         '| **Implement this** | A class you subclass; write the hooks, and leave the public methods alone |',
         '| **Data** | Something you receive or pass on |', '']
# phase -> (meaning, what to do). Compared with the list in the code.
PHASES = {
    'E2A_VERIFIED': ('All phases passed', 'Use the project'),
    'AWAITING_APPROVAL': ('Your governance engine waits for a person', 'Decide, then send the request again'),
    'SKIPPED_IDEMPOTENT': ('The same request was built before', 'Use the existing project'),
    'SKIPPED_IN_PROGRESS': ('Another build of this project is running', 'Ask again later'),
    'REJECTED_INVALID': ('The request cannot be built', 'Correct what `errors` names'),
    'REJECTED_CONFLICT': ('The project exists, built from another request', 'Take another name, or upgrade the project'),
    'REJECTED_OVERLOAD': ('Too many builds at once', 'Try again later'),
    'FAILED_G2C_P0': ('The project or its classes could not be created', 'Read `errors` and `retryable`'),
    'FAILED_A2C': ('The specification, infrastructure or CI could not be created', 'Read `errors` and `retryable`'),
    'FAILED_FINAL': ('An earlier build of this request failed for good', 'Correct the request'),
    'RECOVERY_REQUIRED': ('An earlier build stopped half-way', 'Check its files before you build again'),
    'G2C_P0_DONE': ('Phase A passed and a later phase failed, when `success` is false', 'Read `errors`'),
    'A2C_DONE': ('Phase B passed and the verification failed, when `success` is false', 'Read `errors` and `pipeline_report`'),
    'QUEUED': ('The build stopped before phase A', 'Read `errors`'),
}


# ------------------------------------------------------------------ Python names
def pages():
    out, module, seen = [], None, {}
    for line in (ROOT / 'tools/component_names.txt').read_text().splitlines():
        if line.startswith('@page '):
            path, title, pin, intro = (p.strip() for p in line[6:].split('|', 3))
            out.append((path, title, pin, intro, []))
        elif line.startswith('@module '):
            module = importlib.import_module(line[8:].strip())
            seen[module] = {}
        elif line and not line.startswith('#'):
            name, role, text = (p.strip() for p in line.split('|', 2))
            owner, _, member = name.partition('.')
            assert role in ('shown', 'hook') if member else role in ROLES or role == 'internal', line
            if member:
                assert owner in seen[module] and (hasattr(getattr(module, owner), member)), f'{line}: not in the code'
                seen[module][owner][3].append((member, role, text))
            else:
                assert name not in seen[module], line
                seen[module][name] = (name, role, text, [])
                out[-1][4].append((module, seen[module][name]))
    for module, names in seen.items():
        public = {n for n, o in vars(module).items() if not n.startswith('_') and (inspect.isclass(o) or inspect.isfunction(o))
                  and o.__module__ == module.__name__}
        if public != set(names):
            sys.exit(f'{module.__name__}: not classified {sorted(public - set(names))}, gone {sorted(set(names) - public)}')
        for name, role, _, members in names.values():
            needed = getattr(getattr(module, name), '__abstractmethods__', ())
            missing = set(needed) - {m for m, _, _ in members}
            if role == 'implement' and missing:
                sys.exit(f'{module.__name__}.{name}: required hooks without a text: {sorted(missing)}')
    return out


def link(obj, pin):
    line = inspect.getsourcelines(obj)[1]
    path = FOLDER[pin] + obj.__module__.replace('.', '/')
    return f"https://github.com/{PINS[pin]['repo']}/blob/{PINS[pin]['ref']}/{path}.py#L{line or 1}"


def fields(obj):
    if isinstance(obj, type) and issubclass(obj, enum.Enum):
        return []
    if dataclasses.is_dataclass(obj):
        return ['```python', signature('', obj.__name__, obj), '```', '']
    if hasattr(obj, 'model_fields'):
        return ['Fields: ' + ', '.join(f'`{n}`' for n in obj.model_fields) + '.', '']
    if hasattr(obj, '__total__'):
        return ['Fields: ' + ', '.join(f'`{n}`' for n in obj.__annotations__) + '.', '']
    return []


def api(path, title, pin, intro, rows):
    shown = [(m, r) for m, r in rows if r[1] != 'internal']
    out = [f'# {title}', '', intro, '', f"Version: {PINS[pin]['version']}.", '',
           '<!-- Generated by tools/components.py. Change that file or tools/component_names.txt, not this page. -->', '']
    out += MARKS + ['| Name | Mark | What it is for |', '|---|---|---|']
    out += [f'| [`{name}`](#{name.lower()}) | {ROLES[role]} | {text} |' for _, (name, role, text, _) in shown] + ['']
    for module, (name, role, _, members) in shown:
        obj = getattr(module, name)
        out += [f'## {name}', '', f'`from {module.__name__} import {name}` · [Source]({link(obj, pin)})', '']
        if inspect.isfunction(obj):
            out += ['```python', signature('', name, obj), '```', '']
        if role == 'type':
            out += fields(obj)
        for member, kind, text in members:
            if kind == 'shown':
                call = signature('', name, obj) if member == '__init__' else signature(name, member, getattr(obj, member))
                out += ['```python', call, '```', '', text, '']
        hooks = [(m, t) for m, k, t in members if k == 'hook']
        if hooks:
            needed = getattr(obj, '__abstractmethods__', ())
            out += ['| Hook | Required | What you write |', '|---|---|---|']
            out += [f"| `{m}` | {'Yes' if m in needed else 'No'} | {t} |" for m, t in sorted(hooks, key=lambda h: h[0] not in needed)] + ['']
        if name == 'AIDLCPipelineResult':
            note = inspect.getsource(obj).split('phase_reached', 1)[1].split('generator_result', 1)[0]
            assert set(re.findall(r'[A-Z][A-Z0-9_]{5,}', note)) == set(PHASES), 'PHASES differs from the code'
            out += ['| `phase_reached` | Meaning | What to do |', '|---|---|---|']
            out += [f'| `{p}` | {a} | {b} |' for p, (a, b) in PHASES.items()] + ['']
    hidden = [r[0] for _, r in rows if r[1] == 'internal']
    if hidden:
        out += ['## Left out on purpose', '', 'These can be imported but are not meant for you: ' + ', '.join(f'`{n}`' for n in hidden) + '.', '']
    return '\n'.join(out)


# ------------------------------------------------------------------ requests and commands
BLOCKS = [('aidlc_request', 'The request', 'The whole file for `aidlc-build`.'),
          ('scaffold', 'context: the project (P0)', 'Also the request of `ProjectBootstrapperFactory`, when you [create only the project](guides.md#create-only-the-project).'),
          ('harness', 'harness: the classes (G2C)', 'The normal choice is `e2a_inherited` with a list of `agents`.'),
          ('agent', 'An agent', 'One entry of `harness.agents`.'),
          ('step', 'A workflow step', 'One entry of `harness.workflow.steps`.'),
          ('a2c_sdlc', 'a2c_sdlc: the delivery (A2C)', 'Without it, a build ends after the project and the classes.'),
          ('setting', 'An app setting', 'One entry of `a2c_sdlc.settings`.'),
          ('evaluation', 'An evaluation set', 'The field `a2c_sdlc.evaluation`.')]
TITLES = {key: title for key, title, _ in BLOCKS}
# a clearer text than the schema's title; the values and the defaults always come from the schema
TEXT = {
    'aidlc_request.tenant_id': 'The organisation the build belongs to. Name it only here',
    'aidlc_request.prompt': 'What a person would tell a developer',
    'aidlc_request.prompt.user_prompt': 'What the service should do, in your words',
    'aidlc_request.prompt.system_prompt_additions': 'More instructions for the generators',
    'aidlc_request.model_id': 'The model, when you bind one. `aidlc-build` works from templates and uses none',
    'aidlc_request.critic_model_id': 'The model for an additional review',
    'aidlc_request.deadline': 'The longest time for the build, in seconds',
    'scaffold.source': 'Where the fields come from: this request, a file, or a text that a model reads',
    'scaffold.config_path': 'The file, when `source` is `json`',
    'scaffold.prompt': 'The text, when `source` is `prompt`',
    'scaffold.project_name': 'The name of the project and its folder',
    'scaffold.runtime': 'The language of the service',
    'scaffold.platform': 'The cloud that the project is prepared for',
    'scaffold.package_name': 'The Python package. Required for Python',
    'scaffold.group_id': 'The Maven group. Required for Java',
    'scaffold.artifact_id': 'The Maven artifact. Required for Java',
    'scaffold.adaptive': 'Add a starter for [adaptive agents](../orchestration.md)',
    'scaffold.python_requires': 'The Python versions that the project accepts',
    'scaffold.dependencies': 'More packages for the project',
    'scaffold.dev_dependencies': 'More packages for its development',
    'scaffold.git_init': 'Write `.gitignore` and `.gitattributes`',
    'scaffold.include_docker': 'Write a Dockerfile',
    'scaffold.include_makefile': 'Write a Makefile',
    'scaffold.port': 'The port of the service',
    'scaffold.output_path': 'The target folder when you use P0 alone. For `aidlc-build`, use `--output`',
    'scaffold.tenant_id': 'Leave it out in a build: the tenant of the request counts',
    'harness.generator_type': 'An agent on E2A, or a generator agent on A2C',
    'harness.source': 'Where the fields come from: this request or a file',
    'harness.config_path': 'The file, when `source` is `json`',
    'harness.e2a_contract': 'Set `1.2` for an E2A agent',
    'harness.mandatory_nfrs': 'Quality requirements that the classes must meet',
    'harness.optional_nfrs': 'Quality requirements that are welcome',
    'harness.agent_name': 'The class, when you create one agent without the list `agents`',
    'harness.critic_model_id': 'The model for an additional review',
    'harness.fingerprint_exclude': 'Fields that may change without making this another request',
    'harness.agents': 'The agents of the service',
    'harness.workflow': 'The process that runs the agents',
    'harness.workflow.steps': 'Its steps, in order. Required when you give a workflow',
    'harness.governance': 'The checks before and after the agents',
    'harness.governance.stages': 'The checks, in order',
    'harness.provider_profile': 'The [provider profile](../providers/index.md) for the model',
    'agent.name': 'The class name, such as `InvoiceAgent`',
    'agent.kind': 'Whether a model answers or your code decides',
    'agent.output_schema': 'The JSON Schema that the answer of the model must follow',
    'agent.reads': 'The read-only tools it may call',
    'agent.writes': 'The tools that change data',
    'step.step': 'The name of the step, such as `explain`',
    'step.agent': 'The agent that runs in this step',
    'step.route_by': 'The field of the previous answer that chooses the agent',
    'step.agents': 'The agent for each value of `route_by`',
    'step.material': 'This step changes data, so the approval rule applies to it',
    'a2c_sdlc.enabled': 'Create the specification, the infrastructure and the CI',
    'a2c_sdlc.mandatory_nfrs': 'More quality requirements. These are always included: Idempotency, Observability, CircuitBreaker, RetryWithBackoff, HealthCheck, GracefulShutdown',
    'a2c_sdlc.provider_profile': 'The [provider profile](../providers/index.md) for the model',
    'a2c_sdlc.provider_requirement': 'The package with that profile. [Example](guides.md#bind-a-real-model-provider)',
    'a2c_sdlc.settings': 'The settings of your service',
    'a2c_sdlc.contracts': 'Paths of JSON Schemas for your events or messages',
    'setting.name': 'The name of the environment variable, such as `LEDGER_URL`',
    'setting.default': 'Its value when nothing else is set',
    'setting.secret': 'Keep the value in the secret store of the cloud',
    'setting.terraform': 'The Terraform expression that gives the value',
    'setting.description': 'What it is for',
    'evaluation.set': 'The file with the test questions and the expected answers',
    'evaluation.redteam': 'The file with attacks that must fail',
    'evaluation.threshold': 'The score that the service must reach, up to 1',
}
# help texts that the command itself does not give
HELP = {('aidlc-build', '--verbose'): 'show the log', ('aidlc-change', '--max-attempts'): 'how often it may try until the tests pass',
        ('aidlc-session', 'repository'): 'the folder of the Git repository', ('aidlc-provenance mark', 'paths'): 'the changed files, as the manifest names them', ('aidlc-provenance report', '--project'): 'the project folder',
        ('aidlc-provenance report', '--json'): 'print JSON', ('aidlc-provenance mark', '--as'): '`completed` or `corrected`',
        ('aidlc-provenance mark', '--reason'): 'the reason, in a sentence', ('aidlc-provenance mark', '--project'): 'the project folder'}


def slug(title):
    return re.sub(r'\s', '-', re.sub(r'[^\w\s-]', '', title.lower())).strip('-')


def cell(text):
    return str(text).replace('|', '\\|')


def kind(spec):
    if '$ref' in spec:
        name = spec['$ref'].rsplit('/', 1)[1]
        return f'[object](#{slug(TITLES[name])})'
    if spec.get('type') == 'array':
        item = spec['items']
        return 'list of ' + (kind(item).replace('[object]', '[objects]') if '$ref' in item else 'text' if item['type'] == 'string' else item['type'])
    return {'string': 'text', 'boolean': 'true or false', 'integer': 'whole number', 'object': 'object'}.get(spec['type'], spec['type'])


def start(text):
    """A capital for an ordinary word; names such as aidlc-build keep their spelling."""
    return text[:1].upper() + text[1:] if re.match(r'[a-z]+(\s|$)', text) else text


def meaning(key, spec):
    parts = [TEXT.get(key) or spec.get('title', '')]
    if spec.get('description') and key not in TEXT:
        parts.append(spec['description'])
    values = spec.get('enum') or spec.get('items', {}).get('enum')
    if values:
        parts.append('One of ' + ', '.join(f'`{v}`' for v in values))
    if spec.get('x-suggestions') and key != 'scaffold.runtime_version' and 'mandatory' not in key and 'optional' not in key or key == 'harness.mandatory_nfrs':
        parts.append('For example ' + ', '.join(f'`{v}`' for v in spec['x-suggestions'][:4]))
    if spec.get('x-derived'):
        parts.append(f"Leave it out: it is taken {spec['x-derived']}")
    return cell('. '.join(start(p) for p in (q.strip().rstrip('.') for q in parts) if p) + '.')


def options(text):
    return re.sub(r'(?<!`)(--[a-z][a-z-]+)', r'`\1`', text)


def rows(spec, prefix=''):
    for name, field in spec['properties'].items():
        yield f'{prefix}{name}', field, name in spec.get('required', ())
        if field.get('type') == 'object' and field.get('properties'):
            yield from rows(field, f'{prefix}{name}.')


def default(value):
    return f'`{json.dumps(value)}`' if isinstance(value, bool) else f'`{value}`' if value not in (None, '') else ''


def requests():
    import a2c_request_schema
    schema = a2c_request_schema.document()
    from importlib.metadata import version
    assert f"v{version('a2c-framework')}" == PINS['a2c']['version'], (version('a2c-framework'), PINS['a2c'])
    defs = schema['$defs']
    left = set(defs) - {b[0] for b in BLOCKS} - {'generator'}
    assert not left, f'request blocks without a section: {left}'
    out = ['# Requests and commands', '',
           'Every field of a build request, and every option of the five commands. '
           f"Read from the request schema of `a2c-framework` {PINS['a2c']['version']}.", '',
           '<!-- Generated by tools/components.py. Change that file, not this page. -->', '',
           'New here? Start with the [quickstart](index.md#quickstart). To check a file without building:', '',
           '```bash', 'python -m a2c_request_schema check aidlc-build request.json', '```', '',
           'It prints nothing when the request is fine. An unknown field is an error, so a spelling mistake does not pass.', '',
           '| Command | What it does |', '|---|---|']
    commands = schema['x-commands']
    out += [f"| [`{name}`](#{slug(name)}) | {cell(options(c['summary']))} |" for name, c in commands.items()] + ['']
    rules = [r for r in schema['x-rules'] if r['kind'] == 'error']
    for key, title, text in BLOCKS:
        out += [f'## {title}', '', text, '', '| Field | Type | Required | Default | Meaning |', '|---|---|---|---|---|']
        for name, field, needed in rows(defs[key]):
            out.append(f"| `{name}` | {kind(field)} | {'Yes' if needed else 'No'} | {default(field.get('default'))} | {meaning(f'{key}.{name}', field) if '$ref' not in field else 'See its own table.'} |")
        out.append('')
        mine = [r['message'] for r in rules if key == r['scope'] or key in r['scope'] and isinstance(r['scope'], list)
                or key == 'harness' and r['scope'] == 'generator']
        if mine:
            out += ['A request is refused when one of these is not true:', '', *[f'- {start(m)}.' for m in dict.fromkeys(mine)], '']
    only = [n for n in defs['generator']['properties'] if n not in defs['harness']['properties']]
    known = {f'{key}.{name}' for key, _, _ in BLOCKS for name, _, _ in rows(defs[key])}
    assert set(TEXT) <= known, f'no longer in the schema: {set(TEXT) - known}'
    out += ['## G2C on its own', '',
            'When you [create only the classes](guides.md#create-only-the-classes), the request holds the fields of the harness directly, and also '
            + ', '.join(f'`{n}`' for n in only) + f". `runtime` and `output_path` are then required, and `generator_type` can also be "
            + ' or '.join(f'`{v}`' for v in defs['generator']['properties']['generator_type']['enum'] if v not in defs['harness']['properties']['generator_type']['enum']) + '.', '']
    limits = [r for r in schema['x-command-rules'] if r['kind'] == 'error']
    for name, command in commands.items():
        out += [f'## {name}', '', options(command['summary']), '', '| Option | Required | Default | Meaning |', '|---|---|---|---|']
        for option in command['options']:
            flag = option['flag'] or option['dest']
            text = option.get('help') or HELP.get((name, flag))
            assert text, f'{name} {flag}: no help text'
            text = re.sub(r'^v[\d.]+( \([A-Z]+-\d+\))?: ', '', text)
            text = options(text)
            out.append(f"| `{flag}` | {'Yes' if option['required'] else 'No'} | {default(option.get('default'))} | {cell(start(text)).replace('<', '&lt;')} |")
        out.append('')
        mine = list(dict.fromkeys(r['message'] for r in limits if r['scope'] == f'command:{name}'))
        if mine:
            out += ['Rules between the options:', '', *[f'- {options(start(m))}.' for m in mine], '']
    return '\n'.join(out)


# ------------------------------------------------------------------ the connection points of a profile
OWN = ROOT / 'docs/providers/own.md'
BEGIN, END = '<!-- seams:begin (tools/components.py writes this part) -->\n', '<!-- seams:end -->'
# seam -> (class in e2a, what it is for, contract test in e2a.port_contract)
SEAM = {
    'llm_service': ('BaseLLMAgentService', 'The model', 'check_llm_service'),
    'delegated_runtime': ('DelegatedRuntime', 'A managed agent runtime', ''),
    'embedding_model': ('BaseEmbeddingModel', 'Vectors for documents and questions', ''),
    'vector_index': ('BaseVectorIndex', 'The search index', ''),
    'reranker': ('BaseReranker', 'A better order of the hits', ''),
    'rag_pipeline': ('BaseRAGPipeline', 'A complete search service', ''),
    'guardrail_stage': ('ManagedGuardrailStage', 'The provider\'s safety check', ''),
    'mcp_gateway_tool': ('MCPToolService', 'Tools behind an MCP gateway', ''),
    'prompt_registry': ('BasePromptRegistry', 'Stored prompts', ''),
    'idempotency_store': ('BaseIdempotencyStore', 'The keys of requests', 'check_idempotency_store'),
    'checkpoint_store': ('BaseCheckpointStore', 'Paused workflows', 'check_checkpoint_store'),
    'transactional_store': ('BaseTransactionalStore', 'Business records with a version', 'check_transactional_store'),
    'outbox_store': ('BaseOutboxStore', 'Events that wait to be sent', 'check_outbox_store'),
    'message_broker': ('BaseMessageBroker', 'Messages', 'check_message_broker'),
    'lease': ('BaseDistributedLock', 'One worker at a time', 'check_lease'),
    'credential_provider': ('BaseCredentialProvider', 'Tokens for calls to other services', ''),
    'identity_resolver': ('BaseIdentityResolver', 'The caller, from verified claims', ''),
    'observability_engine': ('BaseObservability', 'Logs, metrics and traces', ''),
    'infra_provisioner': ('BaseInfraProvisioner', 'Infrastructure, in CI only', ''),
    'release_pipeline': ('BasePipeline', 'The release checks, in CI only', ''),
}


def seams():
    import e2a
    from e2a import port_contract
    from e2a.bindings import SEAMS
    assert set(SEAM) == set(SEAMS), f'seams without a text: {set(SEAMS) ^ set(SEAM)}'
    out = ['| Seam | What it connects | Class, and what you write | Contract test |', '|---|---|---|---|']
    for seam, (name, text, test) in SEAM.items():
        methods = sorted(getattr(getattr(e2a, name), '__abstractmethods__', ()), key=lambda m: m.lstrip('_'))
        assert not test or test == f'check_{seam}' and callable(getattr(port_contract, test)), test
        out.append(f"| `{seam}` | {text} | `{name}`: {', '.join(f'`{m}`' for m in methods) or 'only what differs'} | {'Yes' if test else ''} |")
    text = OWN.read_text()
    return text[:text.index(BEGIN)] + BEGIN + '\n'.join(out) + '\n' + text[text.index(END):]


def files():
    for pin, name in (('core', 'e2a-framework'), ('orchestration', 'e2a-orchestration')):
        from importlib.metadata import version
        assert f'v{version(name)}' == PINS[pin]['version'], (name, version(name), PINS[pin])
    return {OWN: seams(), ROOT / 'docs' / 'build/requests.md': requests(), **{ROOT / 'docs' / p[0]: api(*p) for p in pages()}}


if __name__ == '__main__':
    made = files()
    if '--check' in sys.argv:
        stale = [str(p.relative_to(ROOT)) for p, text in made.items() if not p.exists() or p.read_text() != text]
        if stale:
            sys.exit(f'out of date: {stale}: run python tools/components.py')
        print('components: current, every public name classified')
    else:
        for path, text in made.items():
            path.write_text(text)
        print('wrote', ', '.join(str(p.relative_to(ROOT)) for p in made))
