"""Builds the engineering records PDF of a repository from the Markdown files in its docs/engineering folder.

    python tools/records_pdf.py ../e2a-framework [../a2c-framework ...]

It joins the files into one document with a table of contents, and gives it to design_pdf.mjs, so run it from the
folder that has that script's npm packages. The PDF keeps the name it already has. A link to a file of the records
becomes a link inside the PDF; every other relative link goes to GitHub.
"""
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

SECTIONS = [('.', 'Overview'), ('adr', 'Decisions'), ('postmortems', 'Incidents'),
            ('security', 'Security and data'), ('operations', 'Operations'), ('testing', 'Quality'),
            ('api', 'Interfaces'), ('product', 'Product')]
LINK = re.compile(r'(\]\()([^)\s]+)(\))')


def slug(name):
    return 'file-' + re.sub(r'\W+', '-', name.removesuffix('.md')).lower()


def prepared(name, text, names):
    """One file: its headings two levels lower, and its links seen from docs/engineering."""
    def link(m):
        target, _, anchor = m[2].partition('#')
        if re.match(r'(https?|mailto):', m[2]):
            return m[0]
        path = posixpath.normpath(posixpath.join(posixpath.dirname(name), target)) if target else name
        if path in names:
            return f'{m[1]}#{slug(path)}{m[3]}'
        if path == '.' or f'{path}/README.md' in names:
            return f"{m[1]}#{slug('README.md' if path == '.' else path + '/README.md')}{m[3]}"
        return f"{m[1]}{path}{'#' + anchor if anchor else ''}{m[3]}"
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith('```'):
            fence = not fence
        elif not fence:
            line = re.sub(r'^(#{1,4}) ', r'##\1 ', LINK.sub(link, line))
        out.append(line)
    return f'<a id="{slug(name)}"></a>\n\n' + '\n'.join(out) + '\n'


def book(repo):
    folder = Path(repo).resolve() / 'docs/engineering'
    names = sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*.md') if not p.name.lower().endswith('template.md'))
    names.sort(key=lambda n: (not n.endswith('README.md'), n))
    known = dict(SECTIONS)
    parts = {}
    for name in names:
        parts.setdefault(known.get(posixpath.dirname(name).split('/')[0] or '.', 'Other records'), []).append(name)
    order = list(dict.fromkeys([*known.values(), 'Other records']))
    git = lambda *a: subprocess.check_output(['git', '-C', str(folder), *a], text=True).strip()
    pdf, = folder.glob('*_Engineering_Records.pdf')
    contents, body = [], []
    for section in (s for s in order if s in parts):
        body.append(f'## {section}\n')
        contents.append(f'- **{section}**')
        for name in parts[section]:
            text = (folder / name).read_text(encoding='utf-8')
            title = re.search(r'^# (.+)$', text, re.M)[1]
            contents.append(f'  - [{title}](#{slug(name)})')
            body.append(prepared(name, text, names))
    head = (f"# {pdf.stem.replace('_', ' ')}\n\nDecisions, security, operations and quality: why the system is as it is. "
            f"Synthetic data, a reference implementation.\n\n**Author:** Subham Gupta, Principal Platform Architect  \n"
            f"**Source:** built from [`docs/engineering`](.) at commit `{git('rev-parse', '--short', 'HEAD')}` "
            f"of {git('log', '-1', '--format=%cs')}.\n\n## Contents\n\n")
    return folder, pdf, head + '\n'.join(contents) + '\n\n' + '\n'.join(body)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    made, pairs = [], []
    try:
        for repo in sys.argv[1:]:
            folder, pdf, text = book(repo)
            source = folder / f'.records-{os.getpid()}.md'       # beside the files, so that links and pictures are found
            source.write_text(text, encoding='utf-8')
            made.append(source)
            pairs += [str(source), str(pdf)]
        subprocess.run(['node', str(Path(__file__).with_name('design_pdf.mjs')), *pairs], check=True)
    finally:
        for source in made:
            source.unlink()
