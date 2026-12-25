"""Writes the table of docs/versions.md from pins.json, after comparing pins.json with the installed packages.

    python tools/versions.py            write it
    python tools/versions.py --check    fail when a package or docs/evidence.md names another version than pins.json, or the table is old
"""
import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PINS = {k: v for k, v in json.loads((ROOT / 'pins.json').read_text()).items() if isinstance(v, dict)}
PAGE = ROOT / 'docs/versions.md'
BEGIN, END = '<!-- table:begin (tools/versions.py writes this part) -->\n', '<!-- table:end -->'


EVIDENCE = ROOT / 'docs/evidence.md'


def problems():
    for name, pin in PINS.items():                       # new versions need new runs on the evidence page
        if pin['version'] not in EVIDENCE.read_text():
            yield f"docs/evidence.md does not name {name} {pin['version']}"
    refs = {pin['repo']: pin['ref'] for name, pin in PINS.items() if name != 'java'}
    for name, pin in PINS.items():
        if 'package' not in pin:
            continue
        package = pin['package']
        if metadata.version(package) != pin['version'].lstrip('v'):
            yield f"{package}: installed {metadata.version(package)}, pins.json has {pin['version']}"
        if metadata.metadata(package)['Requires-Python'] != f">={pin['python']}":
            yield f"{package}: needs Python {metadata.metadata(package)['Requires-Python']}, pins.json has {pin['python']}"
        needs = set()
        for line in metadata.requires(package) or []:                  # the extras too
            found = re.search(r'github\.com/([\w-]+/[\w-]+)\.git@([\w.]+)', line)
            if not found:
                continue
            repo, ref = found.groups()
            if refs.get(repo) != ref:
                yield f'{package} installs {repo} {ref}, pins.json has {refs.get(repo)}'
            if 'extra ==' not in line:
                needs.add('adapters' if 'subdirectory=adapters' in line else next(k for k, p in PINS.items() if p['repo'] == repo))
        if needs != set(pin['needs']):
            yield f"{package} needs {sorted(needs)}, pins.json has {pin['needs']}"


def table():
    out = ['| Package | Version | Python | Needs exactly | Reference |', '|---|---|---|---|---|']
    for pin in PINS.values():
        if 'package' not in pin:
            continue
        needs = ', '.join(f"{PINS[n]['package']} {PINS[n]['version'].lstrip('v')}" for n in pin['needs']) or ''
        titles = [f"[{re.search(r'^# (.+)$', (ROOT / 'docs' / r).read_text(), re.M)[1]}]({r})" for r in pin['reference']]
        tag = f" (tag `{pin['ref']}` of Core)" if pin['ref'].lstrip('v') != pin['version'].lstrip('v') else ''
        out.append(f"| `{pin['package']}` | {pin['version'].lstrip('v')}{tag} | {pin['python']}+ | {needs} | {', '.join(titles)} |")
    java = PINS['java']
    out.append(f"| `e2a-java` | {java['version']} | Java 21 |  | [E2A for Java](java.md) |")
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    found = list(problems())
    if found:
        sys.exit('\n'.join(found))
    text = PAGE.read_text()
    new = text[:text.index(BEGIN)] + BEGIN + table() + text[text.index(END):]
    if '--check' in sys.argv:
        if new != text:
            sys.exit('docs/versions.md is out of date: run python tools/versions.py')
        print('versions: every package names the versions of pins.json')
    else:
        PAGE.write_text(new)
        print('wrote', PAGE.relative_to(ROOT))
