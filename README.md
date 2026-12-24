# E2A documentation

**E2A is an agentic AI framework for enterprise business processes.** It governs what an AI agent does to your business, and it works with the model provider, managed agent platform or agent framework you choose. [Where E2A fits](docs/why.md)

- **Website:** https://subhamviky.github.io/e2a-docs/ (after the first release)
- **Read it here:** [Home](docs/index.md) · [Where E2A fits](docs/why.md) · [E2A Core](docs/core/index.md) · [Providers](docs/providers/index.md) · [Versions](docs/versions.md)
- **PDF:** [Family guide](pdf/E2A_Family_Guide.pdf) · [E2A Core manual](pdf/E2A_Core_Manual.pdf)
- **Try it in the browser:** [showcase app](https://enterprise-agentic-showcase-cvbpnzmp8t3d5r8s8eoz7j.streamlit.app/)

This is the pilot. The manuals for CQRS, AI-DLC, P0, G2C and A2C follow.

## How it stays correct

| Rule | Check |
|---|---|
| Every offline sample runs and prints what the page says | `tools/check.py` |
| Every public name of E2A Core is classified | `tools/reference.py --check` |
| The provider pages and tabs match the profile files | `tools/providers.py --check` |
| Every provider tab runs with the provider's real SDK and a prepared answer | `tools/check.py` |
| Every provider connects with only the settings its page names | `tools/check.py` |
| Links and headings exist | `tools/check.py` (add `--online` for outside links) |

`pins.json` names the exact versions. The Markdown in `docs/` is the only source: the website and the PDFs are built from it. The built website is not stored here, and the PDFs change only with a documentation release.

## Work on it

```bash
python -m venv .venv && source .venv/bin/activate
bash tools/install.sh                 # the pinned packages and the site tools
python tools/check.py
zensical serve -f mkdocs.yml          # preview
python tools/pdf.py                   # before a release
```

After changing a pin, run `python tools/reference.py` and `python tools/providers.py`, and review the difference.

Licence: Apache 2.0. Independent reference engineering with synthetic data. No affiliation with or endorsement by any named provider is implied.
