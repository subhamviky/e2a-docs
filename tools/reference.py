"""Writes docs/core/reference.md from the installed e2a package and tools/core_names.txt.

    python tools/reference.py            write it
    python tools/reference.py --check    fail when a public name is not classified or the page is out of date
"""
import inspect
import json
import sys
from pathlib import Path

import e2a

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / 'docs/core/reference.md'
PIN = json.loads((ROOT / 'pins.json').read_text())['core']
ROLES = {'call': 'Call this', 'implement': 'Implement this', 'type': 'Data', 'error': 'Error'}
# The methods that carry the framework: shown in full, with the hooks you write.
DETAILS = {
    'create_governed_agent': [], 'BaseAgent': ['run'], 'BaseWorkflow': ['execute', 'resume'],
    'BaseToolService': ['execute'], 'ReadAccess': ['call', 'acall', 'resource'], 'ModifyAccess': ['call', 'acall'],
    'bindings_from_profile': [], 'Bindings': ['config', 'verify', 'get'], 'resolve_config': [],
}
HOOKS = {
    'BaseAgent': [
        ('_build_messages', 'Required. The messages for the model, or `None` for an agent without a model.'),
        ('_evaluate_output', 'Required with a model. A score from 0 to 1.'),
        ('_fallback', 'Required with a model. The answer used when the check fails.'),
        ('_prepare', 'Optional. Read the facts.'),
        ('_apply_policy', 'Optional. Your own rule; raise a refusal to stop.'),
        ('_act', 'Optional. Change something through `io_modify`.'),
        ('_confirm', 'Optional. Read back the physical result.'),
        ('_handle_error', 'Optional. React to an error; by default it is recorded.')],
    'BaseWorkflow': [
        ('_build_workflow', 'Required. Return `Steps`.'),
        ('_generate_idempotency_key', 'Required. The business key of the request.'),
        ('_handle_error', 'Required. React to an error.'),
        ('_authorize_decision', 'Optional. Who may approve. By default anyone except the requester.'),
        ('_requires_idempotency_claim', 'Optional. Return `False` for a request that changes nothing.')],
    'BaseToolService': [
        ('_validate_input', 'Required. Refuse a bad payload.'),
        ('_build_payload', 'Required. The request body.'),
        ('_get_endpoint', 'Required. Where to send the call.'),
        ('_send_request', 'Required for your own transport. Send it and return `physical_success`.')],
}
RESULT = {
    'BaseAgent.run': 'Returns the state. Look at `response`, `evaluation`, `outcome`, `refusal`, `errors` and `trajectory`. '
                     'It does not raise for an error in a hook; it raises when the run pauses for approval.',
    'BaseWorkflow.execute': 'Returns the state. `status` is `AWAITING_WEBHOOK` when it paused, or `REPLAYED` for a repeated request.',
    'BaseWorkflow.resume': 'Continues at the paused step. Raises `ResumeRefused` when the decision is not valid.',
    'BaseToolService.execute': 'Returns a dict that always holds `physical_success`.',
    'create_governed_agent': 'Returns a `BaseAgent`. Raises `TypeError` or `ValueError` when the definition is incomplete.',
    'bindings_from_profile': 'Returns `Bindings`. Only registered packages can be named in a profile.',
    'resolve_config': 'Returns the first value found: call, config, environment variable, profile, default.',
    'ReadAccess.call': 'Returns the tool result. Refuses a tool that changes data.',
    'ModifyAccess.call': 'Returns the tool result with a typed `outcome`. Needs an idempotency key.',
    'ReadAccess.resource': 'Returns an object the application registered under `config["resources"]`.',
    'Bindings.config': 'Returns the config for `run()` or `execute()`.',
    'Bindings.verify': 'Returns what each seam provides. Raises `CapabilityError` when a feature is missing.',
    'Bindings.get': 'Returns the object of one seam, built on first use.',
}


def source(obj):
    lines, line = inspect.getsourcelines(obj)
    path = 'reference/' + obj.__module__.replace('.', '/') + '.py'
    return f"https://github.com/{PIN['repo']}/blob/{PIN['ref']}/{path}#L{line or 1}"


def signature(owner, name, obj):
    params = []
    star = False
    for p in inspect.signature(obj).parameters.values():
        if p.name in ('self', 'cls'):
            continue
        if p.kind is p.KEYWORD_ONLY and not star:
            params.append('*')
            star = True
        text = {p.VAR_POSITIONAL: '*', p.VAR_KEYWORD: '**'}.get(p.kind, '') + p.name
        if p.default is not p.empty:
            text += f'={p.default!r}'
        params.append(text)
    head = f'{owner}.{name}' if owner else name
    line = f"{head}({', '.join(params)})"
    return line if len(line) <= 88 else f"{head}(\n    " + ',\n    '.join(params) + ')'


def groups():
    out, seen = [], {}
    for line in (ROOT / 'tools/core_names.txt').read_text().splitlines():
        if line.startswith('## '):
            out.append((line[3:], []))
        elif line and not line.startswith('#'):
            name, role, text = (part.strip() for part in line.split('|', 2))
            assert name not in seen and (role in ROLES or role == 'internal'), line
            seen[name] = role
            out[-1][1].append((name, role, text))
    public = {n for n in dir(e2a) if not n.startswith('_') and not inspect.ismodule(getattr(e2a, n))}
    if public != set(seen):
        sys.exit(f'tools/core_names.txt: not classified {sorted(public - set(seen))}, no longer public {sorted(set(seen) - public)}')
    return out


def page():
    found = groups()
    shown = sum(role != 'internal' for _, rows in found for _, role, _ in rows)
    out = ['# E2A Core API', '',
           '<p class="e2a-jump"><a href="#entry-points">Entry points</a> <a href="#every-name-by-topic">By topic</a> <a href="#left-out-on-purpose">Left out</a></p>', '',
           f"All {shown} public names of E2A Core {PIN['version']}. Import each one from `e2a`: `from e2a import BaseAgent`.", '',
           '| Mark | Meaning |', '|---|---|', '| **Call this** | A function or object you use as it is |',
           '| **Implement this** | A class you subclass; write the hooks, and leave the public methods alone |',
           '| **Data** | Something you receive or pass on |', '| **Error** | Something you may catch |', '',
           'The first part shows the entry points in full. The second part lists every name by topic. [API contracts](../contracts.md) says what the main calls store, and what happens when one is sent twice.', '',
           '<!-- Generated by tools/reference.py. Change that file or tools/core_names.txt, not this page. -->', '',
           '## Entry points', '']
    texts = {n: t for _, rows in found for n, _, t in rows}
    for name, methods in DETAILS.items():
        obj = getattr(e2a, name)
        out += [f'### {name}', '', texts[name], '']
        for owner, method, target in ([(name, m, getattr(obj, m)) for m in methods] or [('', name, obj)]):
            out += ['```python', signature(owner, method, target), '```', '']
            key = f'{owner}.{method}' if owner else method
            if key in RESULT:
                out += [RESULT[key], '']
        if name in HOOKS:
            out += ['| Hook | What you write |', '|---|---|']
            for hook, text in HOOKS[name]:
                assert hook == '_send_request' or hasattr(obj, hook), hook
                out.append(f'| `{hook}` | {text} |')
            out.append('')
        out += [f'[Source]({source(obj)})', '']
    out += ['## Every name by topic', '']
    for title, rows in found:
        rows = [r for r in rows if r[1] != 'internal']
        if rows:
            out += [f'### {title}', '', '| Name | Mark | What it is for |', '|---|---|---|']
            for name, role, text in rows:
                obj = getattr(e2a, name)
                label = f'[`{name}`]({source(obj)})' if inspect.isclass(obj) or inspect.isfunction(obj) else f'`{name}`'
                out.append(f'| {label} | {ROLES[role]} | {text} |')
            out.append('')
    hidden = [n for _, rows in found for n, role, _ in rows if role == 'internal']
    out += ['## Left out on purpose', '',
            'These can be imported but are not meant for you: ' + ', '.join(f'`{n}`' for n in hidden) + '. '
            'So is every name that starts with `_`, apart from the hooks above.', '']
    return '\n'.join(out)


if __name__ == '__main__':
    assert f'v{e2a.__version__}' == PIN['version'], (e2a.__version__, PIN)
    text = page()
    if '--check' in sys.argv:
        if PAGE.read_text() != text:
            sys.exit('docs/core/reference.md is out of date: run python tools/reference.py')
        print('reference: current, every public name classified')
    else:
        PAGE.write_text(text)
        print('wrote', PAGE.relative_to(ROOT))
