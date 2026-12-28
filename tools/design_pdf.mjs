// Builds a design PDF from its Markdown, with the Mermaid diagrams drawn. For every repository of the family.
//
//     npm install --no-save marked@18.4.4 mermaid@13.0.0 playwright@1.63.0      (any folder that Node finds)
//     node tools/design_pdf.mjs DESIGN.md Design.pdf [DESIGN2.md Design2.pdf ...]
//
// Pictures are read next to the Markdown file. A relative link becomes a link to the file on GitHub, because a PDF
// has no neighbours. The run fails when a picture is missing or a diagram is wrong.
import { readFileSync, existsSync, statSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { dirname, relative, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const load = createRequire(resolve(process.cwd(), 'x.js'))
const { chromium } = load('playwright')
const { marked } = await import(pathToFileURL(load.resolve('marked')).href)
const mermaid = resolve(dirname(load.resolve('mermaid')), 'mermaid.min.js')
const CSS = `
body{font:10pt/1.45 "Liberation Sans","DejaVu Sans",sans-serif;color:#14283a;margin:0;overflow-wrap:break-word}
h1{font-size:22pt;color:#005c5a;margin:0 0 5mm}h2{font-size:15pt;color:#005c5a;margin:8mm 0 2.5mm;border-bottom:.3mm solid #cfdce3}
h3{font-size:12pt;margin:5mm 0 2mm}h4{font-size:10.5pt;margin:4mm 0 1.5mm}h1,h2,h3,h4{break-after:avoid}
a{color:#00706e;text-decoration:none}img,svg{max-width:100%!important;max-height:225mm;height:auto}
pre{background:#f1f5f7;border-radius:2mm;padding:3mm 4mm;white-space:pre-wrap;overflow-wrap:anywhere;font-size:8pt}
code{font-family:"Liberation Mono","DejaVu Sans Mono",monospace;font-size:.88em}pre code{font-size:1em}
pre.mermaid{background:none;padding:0;text-align:center;break-inside:avoid}
table{border-collapse:collapse;width:100%;font-size:8.4pt;margin:3mm 0}tr{break-inside:avoid}thead{display:table-header-group}
th,td{border:.3mm solid #cfdce3;padding:1.3mm 1.8mm;text-align:left;vertical-align:top;overflow-wrap:break-word}table.wide :is(th,td){overflow-wrap:anywhere}th{background:#e3f3f2}
blockquote{margin:4mm 0;padding:1mm 5mm;border-left:1.2mm solid #007a78;background:#f4f8fa}`
const escape = text => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const git = (cwd, ...args) => execFileSync('git', ['-C', cwd, ...args], { encoding: 'utf8' }).trim()

function page(file) {
  const folder = dirname(resolve(file)), root = git(folder, 'rev-parse', '--show-toplevel')
  const repository = git(folder, 'remote', 'get-url', 'origin').match(/([\w.-]+\/[\w.-]+?)(?:\.git)?$/)[1]
  const used = new Map()
  const renderer = {
    code: ({ text, lang }) => lang === 'mermaid' ? `<pre class="mermaid">${escape(text)}</pre>` : false,
    heading({ tokens, depth, raw }) {             // the same anchors as GitHub, so links inside the document work
      const name = raw.replace(/^#+\s*/, '').trim().toLowerCase().replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
        .replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-')
      const seen = used.get(name) ?? 0
      used.set(name, seen + 1)
      return `<h${depth} id="${name}${seen ? '-' + seen : ''}">${this.parser.parseInline(tokens)}</h${depth}>`
    },
    link({ href, tokens }) {
      if (!/^(https?:|mailto:|#)/.test(href)) {
        const [path, anchor] = href.split('#'), target = resolve(folder, decodeURI(path))
        const kind = existsSync(target) && statSync(target).isDirectory() ? 'tree' : 'blob'
        href = `https://github.com/${repository}/${kind}/main/${relative(root, target)}${anchor ? '#' + anchor : ''}`
      }
      return `<a href="${escape(href)}">${this.parser.parseInline(tokens)}</a>`
    },
  }
  const text = readFileSync(file, 'utf8')
  const title = text.match(/^# (.*)$/m)[1]
  const body = marked.use({ gfm: true, renderer }).parse(text)
  return { title, html: `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${escape(title)}</title>` +
    `<base href="${pathToFileURL(folder)}/"><style>${CSS}</style></head><body>${body}</body></html>` }
}

const files = process.argv.slice(2)
if (!files.length || files.length % 2) throw new Error('give pairs: DESIGN.md Design.pdf')
const browser = await chromium.launch()
for (let i = 0; i < files.length; i += 2) {
  const { title, html } = page(files[i]), tab = await browser.newPage({ viewport: { width: 672, height: 900 } })      // 178 mm, the text width
  await tab.goto(pathToFileURL(resolve(files[i])).href)        // a file page may read the pictures beside it
  await tab.setContent(html, { waitUntil: 'load' })
  const missing = await tab.evaluate(() => [...document.images].filter(p => !p.naturalWidth).map(p => p.src))
  if (missing.length) throw new Error(`${files[i]}: missing pictures: ${missing}`)
  await tab.addScriptTag({ path: mermaid })
  await tab.evaluate(async () => {
    for (const table of document.querySelectorAll('table')) if (table.offsetWidth > document.body.clientWidth) table.classList.add('wide')
    mermaid.initialize({ startOnLoad: false, theme: 'neutral' })
    await mermaid.run({ querySelector: 'pre.mermaid' })
  })
  const line = `<div style="font:7pt sans-serif;color:#5b6b7a;width:100%;padding:0 18mm;display:flex;justify-content:space-between"><span>${escape(title)}</span><span class="pageNumber"></span></div>`
  await tab.pdf({ path: files[i + 1], format: 'A4', printBackground: true, displayHeaderFooter: true, headerTemplate: '<span></span>',
    footerTemplate: line, margin: { top: '18mm', bottom: '18mm', left: '16mm', right: '16mm' }, outline: true, tagged: true })
  await tab.close()
  console.log(`${files[i + 1]}: ${(statSync(files[i + 1]).size / 1000).toFixed(0)} kB`)
}
await browser.close()
