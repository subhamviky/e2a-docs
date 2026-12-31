"""Exports the PDFs from the same Markdown as the site.

    python tools/pdf.py        writes pdf/E2A_Family_Guide.pdf and pdf/E2A_Core_Manual.pdf
"""
import json
import re
from pathlib import Path

import markdown
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent.parent
DOCS, OUT = ROOT / 'docs', ROOT / 'pdf'
SITE = 'https://subhamviky.github.io/e2a-docs/'
VERSION = json.loads((ROOT / 'pins.json').read_text())['core']['version']
BOOKS = {
    'E2A_Family_Guide': ('E2A Family Guide', 'Agentic AI for enterprise business processes: what E2A adds, and how it works with your provider',
                         ['index.md', 'why.md', 'adoption.md', 'architecture.md', 'settlement.md', 'providers/index.md', 'providers/profiles.md', 'providers/gemini_api.md', 'providers/google_vertex.md', 'providers/openai_azure.md',
                          'providers/anthropic_bedrock.md', 'providers/anthropic_claude_platform_aws.md', 'providers/ogx_aws.md', 'providers/grok_api.md', 'providers/grok_azure.md', 'providers/grok_bedrock.md', 'providers/grok_vertex.md', 'providers/own.md', 'examples.md', 'evidence.md', 'live-google-cloud.md', 'python-java.md', 'versions.md']),
    'E2A_Core_Manual': ('E2A Core Manual', 'Run one AI-assisted request under enterprise rules',
                        ['core/index.md', 'core/quickstart.md', 'core/concepts.md', 'core/guides.md', 'core/limits.md', 'core/agent-decision.md', 'java.md', 'python-java.md', 'contracts.md', 'core/reference.md', 'java-reference.md']),
    'E2A_CQRS_and_Adaptive_Agents_Manual': ('E2A CQRS and Adaptive Agents', 'Change and read data with fixed rules, and let a model collect evidence safely',
                                            ['cqrs/index.md', 'cqrs/guides.md', 'orchestration.md', 'cqrs/reference.md', 'adaptive-reference.md']),
    'E2A_Build_Manual': ('E2A Build Manual', 'Create a service that follows the rules, and keep every change inside them', ['build/index.md', 'build/coding-standard.md', 'build/guides.md', 'build/lifecycle.md', 'build/requests.md', 'build/aidlc-reference.md', 'build/extend-reference.md']),
}
CSS = '''
@page{size:A4;margin:20mm 18mm 18mm;@bottom-left{content:string(book);font:8.5pt sans-serif;color:#5b6b7a}@bottom-right{content:counter(page);font:8.5pt sans-serif;color:#5b6b7a}}
@page cover{margin:0;@bottom-left{content:none}@bottom-right{content:none}}
body{font:11pt/1.45 "DejaVu Sans","Liberation Sans",sans-serif;font-family:"Liberation Sans","DejaVu Sans",sans-serif;color:#14283a}
.cover{page:cover;height:297mm;background:#e3f3f2;padding:85mm 25mm 0;box-sizing:border-box}
.cover h1{font-size:34pt;line-height:1.1;margin:0 0 6mm;string-set:book content()}.cover p{font-size:13pt;margin:0 0 4mm}.cover small{color:#44596a;font-size:10pt}
.toc{break-before:page}.toc ol{list-style:none;padding:0}.toc li{margin:2.2mm 0}.toc li.sub{margin:.8mm 0 .8mm 7mm;font-size:10pt}.toc a{color:#14283a;text-decoration:none}.toc a::after{content:leader(".") target-counter(attr(href),page)}
section{break-before:page}h1{font-size:22pt;margin:0 0 5mm;color:#005c5a}h2{font-size:14.5pt;margin:6mm 0 2.5mm}h3{font-size:12pt;margin:5mm 0 2mm}h1,h2,h3{break-after:avoid}
a{color:#00706e}pre{background:#f1f5f7;border-radius:2mm;padding:3mm 4mm;font:8.6pt/1.45 "Liberation Mono","DejaVu Sans Mono",monospace;white-space:pre-wrap;break-inside:auto}
code{font-family:"Liberation Mono","DejaVu Sans Mono",monospace;font-size:.88em;overflow-wrap:anywhere}pre code{font-size:1em}
table{border-collapse:collapse;width:100%;font-size:9.6pt;margin:3mm 0}th,td{border:.3mm solid #cfdce3;padding:1.6mm 2.2mm;text-align:left;vertical-align:top}th{background:#e3f3f2}tr{break-inside:avoid}td:first-child code{white-space:nowrap;font-size:.84em}td:nth-child(2){min-width:25mm}th code{font-size:.72em;white-space:nowrap}#core-reference~* pre{break-inside:avoid}ol,ul{margin:2mm 0}thead{display:table-header-group}
blockquote{margin:4mm 0;padding:1mm 5mm;border-left:1.2mm solid #007a78;background:#f4f8fa}img{width:100%}
'''


def one_after_another(match):
    """A PDF has no tabs: the offline sample in full, then one table with what each provider changes."""
    parts = re.findall(r'<summary>(.*?)</summary>(.*?)</details>', match[0], re.S)
    rows = ['| Provider | Install extra | Settings | Profile |', '|---|---|---|---|']
    for name, body in parts[1:]:
        rows.append(f"| {name} | `{re.search(r'providers.([a-z-]+)', body.split('managed-', 1)[1])[1]}` | "
                    + ', '.join(f'`{v}`' for v in re.findall(r'^export (\w+)', body, re.M))
                    + f" | `{re.search(r'<!-- tab (.*?) -->', body)[1]}` |")
    return ('**Offline, no key**\n' + parts[0][1] + '\n**With a provider**\n\nInstall `e2a-managed-providers` with the extra, set the values, and take the model '
            "from the profile: `bindings_from_profile('gemini_api').llm_service`. Nothing else changes.\n\n" + '\n'.join(rows) + '\n')


def chapter(path, inside):
    text = (DOCS / path).read_text()
    text = re.sub(r'<!-- tabs:begin.*?<!-- tabs:end -->', one_after_another, text, flags=re.S)
    text = text.replace('Choose a tab: only the install line, the settings and the profile name change.', 'Only the install line, the settings and the profile name change.')
    text = text.replace('The provider tabs were', 'The provider versions were')
    text = text.replace('Keep the agent and choose a tab. The first tab is the offline version again; the others need an account, and a real call can cost money.', 'The agent stays the same. The provider versions need an account, and a real call can cost money.')
    text = re.sub(r'<div [^>]*data-widget="(?:chooser|providers)"></div>',
                  f'> The website has an interactive version of this part: <{SITE}{path.replace("index.md", "").replace(".md", "/")}>', text)
    text = text.replace('Step through a run. Blue steps belong to E2A and always happen. Green steps are yours.',
                        'The steps marked E2A always happen. The others are yours.')
    text = text.replace('The agent on the left never changes. ', '')
    prefix = path.replace('/', '-').replace('.md', '')

    def link(m):
        target = m[1]
        if target.startswith(('http', 'data:')) or 'assets/' in target:
            return m[0]
        file, _, anchor = target.partition('#')
        full = str(((DOCS / path).parent / file).resolve().relative_to(DOCS)) if file else path
        if full in inside:
            return f'](#{full.replace("/", "-").replace(".md", "")}{"-" + anchor if anchor else ""})'
        return f']({SITE}{full.replace("index.md", "").replace(".md", "/")}{"#" + anchor if anchor else ""})'
    parts = re.split(r'(```.*?```)', text, flags=re.S)
    text = ''.join(p if p.startswith('```') else re.sub(r'\]\(([^)\s]+)\)', link, p) for p in parts)
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'md_in_html', 'toc', 'sane_lists'])
    html = md.convert(text)
    html = re.sub(r'<(h[1-6]) id="([^"]+)"', lambda m: f'<{m[1]} id="{prefix if m[1] == "h1" else prefix + "-" + m[2]}"', html)
    html = html.replace('src="../assets/', 'src="assets/')
    title = re.search(r'<h1[^>]*>(.*?)</h1>', html)[1]
    subs = [] if re.fullmatch(r'providers/(?!index|profiles).*', path) else re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', html)
    toc = f'<li><a href="#{prefix}">{title}</a></li>' + ''.join(f'<li class="sub"><a href="#{i}">{t}</a></li>' for i, t in subs)
    return toc, f'<section>{html}</section>'


def main():
    OUT.mkdir(exist_ok=True)
    for name, (title, subtitle, pages) in BOOKS.items():
        toc, body = zip(*(chapter(p, pages) for p in pages))
        html = (f'<html lang="en"><head><title>{title}</title><meta name="author" content="Subham Gupta"><style>{CSS}</style></head><body>'
                f'<div class="cover"><h1>{title}</h1><p>{subtitle}</p><p>E2A Core {VERSION}</p>'
                f'<small>By Subham Gupta. Independent and evolving. Feedback is welcome. No affiliation with or endorsement by any named provider is implied.<br><br>Website: {SITE}</small></div>'
                f'<div class="toc"><h1>Contents</h1><ol>{"".join(toc)}</ol></div>{"".join(body)}</body></html>')
        doc = HTML(string=html, base_url=str(DOCS) + '/').render()
        doc.write_pdf(OUT / f'{name}.pdf')
        print(f'{name}.pdf: {len(doc.pages)} pages, {(OUT / (name + ".pdf")).stat().st_size / 1000:.0f} kB')


if __name__ == '__main__':
    main()
