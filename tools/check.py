"""The checks that keep this site true. Run after installing the pinned packages:

    python tools/check.py            samples, links, generated pages, size
    python tools/check.py --online   also request every external link
"""
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs'
SAMPLE = re.compile(r'<!-- run(?P<kind>[^>]*) -->\s*```python\n(?P<code>.*?)```\s*(?:(?!<!-- run).)*?<!-- output -->\s*```text\n(?P<out>.*?)```', re.S)
PART = re.compile(r'<!-- part -->\s*```python\n(?P<code>.*?)```', re.S)
TAB = re.compile(r'<!-- tab (?P<name>\w+) -->\s*```python\n(?P<code>.*?)```', re.S)
# A tab's code runs as written; only the profile's model is replaced by the provider's real SDK with a prepared answer.
REPLAY = '''import e2a
from e2a.bindings import Profile
from e2a_managed.swap import managed_replay
from e2a_simulated_llm import SimulatedLLMService
class _Replay:
    def __init__(self, name):
        Profile.load(name)
        self.llm_service = managed_replay(SimulatedLLMService(default_response='Billed 20 more than agreed.'), name)
e2a.bindings_from_profile = _Replay
'''
problems = []


def connections():
    """With only the settings a provider page names, the model, the platform's config and verify() must build."""
    import os
    sys.path.insert(0, str(ROOT / 'tools'))
    from providers import PROFILES, value
    code = ("import sys\nfrom e2a import bindings_from_profile\np = bindings_from_profile(sys.argv[1])\np.llm_service\n"
            "for step in ('config', 'verify'):\n    try: getattr(p, step)()\n    except Exception as e: print(step, type(e).__name__, e)")
    for row in PROFILES:
        env = {k: v for k, v in os.environ.items() if not k.startswith(('AWS_', 'AZURE_', 'GOOGLE_', 'LLM_', 'E2A_', 'GROK_', 'XAI_'))}
        env.update({v: value(row[0], v).strip('"') for v in row[7]})
        done = subprocess.run([sys.executable, '-I', '-c', code, row[0]], capture_output=True, text=True, env=env, timeout=120)
        if done.returncode or done.stdout.strip():
            problems.append(f'{row[0]}: {done.stdout.strip()}{done.stderr[-500:]}')


def build_service():
    """The request on the build page must pass its schema and build a service whose own tests pass."""
    import json
    import tempfile
    body = re.search(r'<!-- request -->\s*```json\n(.*?)```', (DOCS / 'build/index.md').read_text(), re.S)[1]
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / 'request.json').write_text(body)
        checked = subprocess.run([sys.executable, '-m', 'a2c_request_schema', 'check', 'aidlc-build', 'request.json'],
                                 cwd=folder, capture_output=True, text=True, timeout=60)
        if checked.returncode or checked.stdout.strip():
            problems.append(f'build request: {checked.stdout}{checked.stderr[-500:]}')
        build = subprocess.run([sys.executable, '-m', 'a2c_cli', '--request', 'request.json', '--output', '.', '--run-tests'],
                               cwd=folder, capture_output=True, text=True, timeout=300)
        report = json.loads(build.stdout or '{}')
        if report.get('phase_reached') != 'E2A_VERIFIED' or report.get('findings'):
            problems.append(f'build quickstart: {build.stdout[-1500:]}{build.stderr[-500:]}')


def slug(title):
    text = re.sub(r'[`*]', '', re.sub(r'\[([^]]*)]\([^)]*\)', r'\1', title)).strip().lower()
    return re.sub(r'[-\s]+', '-', re.sub(r'[^\w\s-]', '', text)).strip('-')


def anchors(text):
    return {slug(t) for t in re.findall(r'^#{1,6} (.+)$', re.sub(r'```.*?```', '', text, flags=re.S), re.M)}


def samples():
    count, tabs = 0, {}
    for page in sorted(DOCS.rglob('*.md')):
        text = page.read_text()
        found = list(SAMPLE.finditer(text))
        # a page may build one program in parts: a sample runs after all parts above it
        parts = [(m.start(), m['code']) for m in PART.finditer(text)]
        if len(found) != len(re.findall(r'<!-- run', text)):
            problems.append(f'{page.relative_to(ROOT)}: a sample marked "run" has no expected output')
        for i, m in enumerate(found, 1):
            code = '\n'.join([c for at, c in parts if at < m.start()] + [m['code']])
            done = subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, timeout=120)
            count += 1
            if done.returncode or done.stdout.strip() != m['out'].strip():
                problems.append(f'{page.relative_to(ROOT)} sample {i}: expected\n{m["out"]}got\n{done.stdout}{done.stderr[-800:]}')
        for m in TAB.finditer(text):
            assert f"bindings_from_profile('{m['name']}')" in m['code'], (page, m['name'])
            tabs.setdefault(m['name'], {}).setdefault(m['code'], page)
    for name, codes in tabs.items():
        for code, page in codes.items():
            done = subprocess.run([sys.executable, '-I', '-c', REPLAY + code], capture_output=True, text=True, timeout=120)
            count += 1
            if done.stdout.strip() != 'ACCEPTED - Billed 20 more than agreed.':
                problems.append(f'{page.relative_to(ROOT)} tab {name}: {done.stdout}{done.stderr[-800:]}')
    return count


def links(online):
    outside = set()
    for page in list(DOCS.rglob('*.md')) + [ROOT / 'README.md']:
        text = re.sub(r'```.*?```', '', page.read_text(), flags=re.S)
        for target in re.findall(r'\]\(([^)\s]+)\)', text):
            if target.startswith('http'):
                outside.add(target)
                continue
            path, _, anchor = target.partition('#')
            file = (page.parent / path).resolve() if path else page
            if not file.exists():
                problems.append(f'{page.relative_to(ROOT)}: broken link {target}')
            elif anchor and file.suffix == '.md' and anchor not in anchors(file.read_text()):
                problems.append(f'{page.relative_to(ROOT)}: no heading for {target}')
    script = (DOCS / 'assets/e2a.js').read_text()          # the chooser's targets are pages of this site
    for target in re.findall(r"u: '([a-z][^':]*)'", script):
        path, _, anchor = target.partition('#')
        file = DOCS / (path.rstrip('/') + '.md')
        file = file if file.exists() else DOCS / path / 'index.md'
        if not file.exists() or (anchor and anchor not in anchors(file.read_text())):
            problems.append(f'e2a.js: broken target {target}')
    if online:
        for url in sorted({u.split('#')[0] for u in outside}):
            try:
                urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'e2a-docs'}), timeout=20)
            except (urllib.error.URLError, TimeoutError) as error:
                problems.append(f'{url}: {error}')
    return len(outside)


if __name__ == '__main__':
    ran, seen = samples(), links('--online' in sys.argv)
    connections()
    build_service()
    for tool in ('reference.py', 'components.py', 'providers.py', 'versions.py'):
        done = subprocess.run([sys.executable, str(ROOT / 'tools' / tool), '--check'], capture_output=True, text=True)
        if done.returncode:
            problems.append(done.stderr.strip()[-600:])
    size = sum(f.stat().st_size for f in ROOT.rglob('*') if f.is_file() and not {'.git', '.cache', 'site', 'pdf', '__pycache__'} & set(f.relative_to(ROOT).parts))
    if size > 5_000_000:
        problems.append(f'the sources are {size / 1e6:.1f} MB; the limit is 5 MB')
    print(f'{ran} samples run, {seen} outside links, sources {size / 1000:.0f} kB')
    if problems:
        sys.exit('\n'.join(['PROBLEMS'] + problems))
    print('all checks passed')
