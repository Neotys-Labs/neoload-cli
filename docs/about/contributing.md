# Contributing

## The CLI

See [CONTRIBUTING.md](https://github.com/Neotys-Labs/neoload-cli/blob/master/CONTRIBUTING.md) for local verification, tests, and the release process.

## This documentation

The site is built with [MkDocs](https://www.mkdocs.org/) and the [Material](https://squidfunk.github.io/mkdocs-material/) theme from the `docs/` folder and `mkdocs.yml` of the repository. Every page has an **Edit this page** link that opens its source on GitHub.

Build it locally:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-docs.txt
.venv/bin/mkdocs serve           # preview on http://127.0.0.1:8000
.venv/bin/mkdocs build --strict  # the check run on every pull request
```

`--strict` fails on broken links and anchors. A pull request that changes `docs/`, `mkdocs.yml` or `requirements-docs.txt` runs the same build in CI.
