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
problems = []


def slug(title):
    text = re.sub(r'[`*]', '', re.sub(r'\[([^]]*)]\([^)]*\)', r'\1', title)).strip().lower()
    return re.sub(r'[-\s]+', '-', re.sub(r'[^\w\s-]', '', text)).strip('-')


def anchors(text):
    return {slug(t) for t in re.findall(r'^#{1,6} (.+)$', re.sub(r'```.*?```', '', text, flags=re.S), re.M)}


def samples():
    count = 0
    for page in sorted(DOCS.rglob('*.md')):
        text = page.read_text()
        found = list(SAMPLE.finditer(text))
        if len(found) != len(re.findall(r'<!-- run', text)):
            problems.append(f'{page.relative_to(ROOT)}: a sample marked "run" has no expected output')
        for i, m in enumerate(found, 1):
            done = subprocess.run([sys.executable, '-I', '-c', m['code']], capture_output=True, text=True, timeout=120)
            count += 1
            if done.returncode or done.stdout.strip() != m['out'].strip():
                problems.append(f'{page.relative_to(ROOT)} sample {i}: expected\n{m["out"]}got\n{done.stdout}{done.stderr[-800:]}')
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
    for tool in ('reference.py', 'providers.py'):
        done = subprocess.run([sys.executable, str(ROOT / 'tools' / tool), '--check'], capture_output=True, text=True)
        if done.returncode:
            problems.append(done.stderr.strip()[-600:])
    size = sum(f.stat().st_size for f in ROOT.rglob('*') if f.is_file() and not {'.git', 'site', 'pdf', '__pycache__'} & set(f.relative_to(ROOT).parts))
    if size > 5_000_000:
        problems.append(f'the sources are {size / 1e6:.1f} MB; the limit is 5 MB')
    print(f'{ran} samples run, {seen} outside links, sources {size / 1000:.0f} kB')
    if problems:
        sys.exit('\n'.join(['PROBLEMS'] + problems))
    print('all checks passed')
