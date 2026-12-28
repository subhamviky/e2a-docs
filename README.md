# Enterprise-to-Agentic (E2A) Framework Documentation

**E2A is the enterprise layer for agentic AI.** It complements the model provider, managed agent platform and agent framework you choose, and looks after the business transaction: one posting per request, approval by a second person, and evidence. [Where E2A fits](docs/why.md)

- **Website:** https://subhamviky.github.io/e2a-docs/
- **Read it here:** [Home](docs/index.md) · [Where E2A fits](docs/why.md) · [Adopt it step by step](docs/adoption.md) · [How the parts fit](docs/architecture.md) · [One exception, end to end](docs/settlement.md) · [E2A Core](docs/core/index.md) · [E2A CQRS](docs/cqrs/index.md) · [Adaptive agents](docs/orchestration.md) · [Java](docs/java.md) · [Build](docs/build/index.md) · [Providers](docs/providers/index.md) · [API contracts](docs/contracts.md) · [Python and Java](docs/python-java.md) · [Evidence](docs/evidence.md) · [Versions](docs/versions.md)
- **PDF:** [Family guide](pdf/E2A_Family_Guide.pdf) · [E2A Core manual](pdf/E2A_Core_Manual.pdf) · [CQRS and adaptive agents](pdf/E2A_CQRS_and_Adaptive_Agents_Manual.pdf) · [Build](pdf/E2A_Build_Manual.pdf)
- **More:** [all design documents](https://github.com/subhamviky/subhamviky/blob/main/DESIGN_DOCUMENTS.md) · [engineering portfolio](https://subhamviky.github.io/subhamviky/)
- **Try it in the browser:** [showcase app](https://subhamviky.github.io/enterprise-agentic-showcase/)

E2A is evolving, and so is this documentation. [Feedback is very welcome](https://github.com/subhamviky/e2a-framework/issues).

## How it stays correct

| Rule | Check |
|---|---|
| Every offline sample runs and prints what the page says | `tools/check.py` |
| Every public name of E2A Core is classified | `tools/reference.py --check` |
| Every public name of CQRS, the adaptive agents, AI-DLC, P0 and G2C is classified, and the request page matches A2C's schema | `tools/components.py --check` |
| The provider pages and tabs match the profile files | `tools/providers.py --check` |
| Every provider tab runs with the provider's real SDK and a prepared answer | `tools/check.py` |
| Every provider connects with only the settings its page names | `tools/check.py` |
| The request of the build quickstart passes its schema and builds a service whose tests pass | `tools/check.py` |
| The Java example compiles, runs and prints what the page says, and every public Java type is classified | `tools/java.py` (needs a JDK 21) |
| The packages name the versions of `pins.json`, their extras too, and so does the evidence page | `tools/versions.py --check` |
| Links and headings exist | `tools/check.py` (add `--online` for outside links) |

`pins.json` names the exact versions. The Markdown in `docs/` is the only source: the website and the PDFs are built from it. The built website is not stored here, and the PDFs change only with a documentation release.

## Work on it

```bash
python -m venv .venv && source .venv/bin/activate
bash tools/install.sh                 # the pinned packages and the site tools
python tools/check.py
python tools/java.py                  # needs a JDK 21
zensical serve -f mkdocs.yml          # preview
python tools/pdf.py                   # before a release
```

The design documents of the other repositories have their own PDFs. `tools/design_pdf.mjs` builds one from its Markdown and draws its diagrams; the first lines of the file show how. `tools/records_pdf.py` does the same for the engineering records, which are many small files.

After changing a pin, run `python tools/reference.py`, `python tools/components.py`, `python tools/providers.py` and `python tools/versions.py`, and review the difference.

Licence: Apache 2.0. Independent work by Subham Gupta. No affiliation with or endorsement by any named provider is implied.
