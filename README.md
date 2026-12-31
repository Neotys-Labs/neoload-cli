# NeoLoad CLI [![Python package](https://github.com/Neotys-Labs/neoload-cli/actions/workflows/python-package.yml/badge.svg?branch=master)](https://github.com/Neotys-Labs/neoload-cli/actions/workflows/python-package.yml)

Load testing as code. Built by an AI agent or by hand, checked on your machine, run at any scale. \
For developers, DevOps and performance engineers.

| Property | Value |
| ----------------    | ----------------   |
| Maturity | Stable |
| Author | Tricentis |
| License           | [BSD 2-Clause "Simplified"](https://github.com/Neotys-Labs/neoload-cli/blob/master/LICENSE) |
| NeoLoad Licensing | FREE, Professional, or Enterprise edition |
| Supported versions | Tested with NeoLoad Web from version [2.3.2](https://neoload.saas.neotys.com) |
| Download Binaries | See the [latest release on PyPI](https://pypi.org/project/neoload) |

## Documentation

- **Learn**: install the CLI, write and check a first as-code test, run it in NeoLoad Web and in your pipeline — [Work with as-code](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/work_with_as_code.htm) in the NeoLoad Web documentation.
- **Reference**: every command and its options, exit codes, configuration, environment variables and the as-code DSL — [neotys-labs.github.io/neoload-cli](https://neotys-labs.github.io/neoload-cli/).

## What's new in NeoLoad 2026.3

Write the test as YAML, prove it on your machine with one virtual user (`neoload checkvu`), then run that same file at scale on NeoLoad Web. An AI agent can build the test for you with the [design workspace](https://support-hub.tricentis.com/downloads.do?number=DOW0010285), opened in your AI coding agent. See [What's new](https://neotys-labs.github.io/neoload-cli/latest/whats-new/).

## Installation

The CLI requires **Python 3**; `neoload checkvu` also requires a JDK 21.
```
pip3 install neoload
neoload --help
```

NOTE: if you receive SSL download errors when running the command above, install the trusted root certificates with `pip3 install certifi`.

## TL;DR ... How
- **Local design loop**
Download the [design workspace from the Tricentis Support Hub](https://support-hub.tricentis.com/downloads.do?number=DOW0010285), then set up Python, Java, and the editor or AI workspace.

- **CI/CD run**
```
neoload login $NLW_TOKEN \
        test-settings --zone $NLW_ZONE_DYNAMIC --lgs 5 --scenario sanityScenario createorpatch NewTest1 \
        project --path tests/neoload_projects/example_1 upload NewTest1 \
        run
```
NOTE: On the Windows command line, replace the `\` line-continuation characters above with `^`.

Pipeline examples for Jenkins, GitHub Actions, Azure DevOps, GitLab, AWS CodeBuild and Bamboo are in [`examples/pipelines`](examples/pipelines).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md) for local verification, tests, and the release process, and [docs/about/contributing.md](docs/about/contributing.md) for the documentation.
