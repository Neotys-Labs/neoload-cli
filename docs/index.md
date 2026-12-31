---
hide:
  - toc
---

# NeoLoad CLI

Load testing as code. Built by an AI agent or by hand, checked on your machine, run at any scale. For developers, DevOps and performance engineers.

This site is the **reference** of the NeoLoad command-line interface (CLI) and of the as-code format. To learn how to install the CLI and write, check and run a first test, see the [Quick start](quick-start.md) and the [Guides](guides.md).

```bash
pip install neoload
# check the test on your machine with one virtual user
neoload checkvu default.yaml
# run the same file at scale on NeoLoad Web
neoload login --workspace "Default Workspace" <token>
neoload test-settings --zone defaultzone --scenario smoke createorpatch MyTest
neoload project --path . upload
neoload run
```

<div class="grid cards" markdown>

- **[What's new in NeoLoad 2026.3](whats-new.md)**

    The design release: a fast local check loop, an AI agent that builds the test, the same YAML at any scale.

- **[Quick start](quick-start.md)**

    Your first as-code test in 10 minutes: write it, validate it on your machine, run it under load.

- **[Guides](guides.md)**

    Install the CLI, write a first as-code test, check it, run it, add it to a pipeline: the guides of the NeoLoad Web documentation.

- **[Commands](commands/index.md)**

    Every command of the CLI: options generated from the code, exit codes, examples and behaviours.

- **[As-code DSL](dsl/index.md)**

    Every element of the as-code YAML format, generated from the schema: fields, types, defaults, examples.

- **[Exit codes](reference/exit-codes.md)**

    What each command returns, and how to fail a pipeline on SLAs.

- **[Configuration and environment](reference/configuration.md)**

    User properties, interactive mode, environment variables.

- **[Files and logs](reference/files-and-logs.md)**

    Where the CLI keeps its data, what each command writes, where to look when something fails.

- **[Troubleshooting](about/troubleshooting.md)**

    Debug logs, encoding on Windows, SSL errors.

- **[Contributing](about/contributing.md)**

    Change the CLI or this documentation.

- **[Releases on PyPI](https://pypi.org/project/neoload)**

    Install or upgrade with `pip install -U neoload`.

</div>

| Property | Value |
|---|---|
| Maturity | Stable |
| Author | Tricentis |
| License | [BSD 2-Clause "Simplified"](https://github.com/Neotys-Labs/neoload-cli/blob/master/LICENSE) |
| NeoLoad licensing | FREE, Professional, or Enterprise edition |
| Supported versions | Tested with NeoLoad Web from version 2.3.2 |
