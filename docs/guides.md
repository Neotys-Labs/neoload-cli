# Guides

The guides live in the NeoLoad Web documentation, section **Work with as-code**. This site is the reference you go back to while following them.

In a hurry? The [Quick start](quick-start.md) chains the main steps on one page, with a complete first test to copy.

| Guide (NeoLoad Web 2026.3) | What you learn |
|---|---|
| [Work with as-code](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/work_with_as_code.htm) | What as-code is, when to use it, how the CLI, CheckVU and NeoLoad Web fit together |
| [Install the NeoLoad CLI](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/install_neoload_cli.htm) | Python, the `neoload` package, Java for CheckVU, login to NeoLoad Web |
| [As-code YAML format](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/write_as_code_yaml.htm) | The project root, the schema version, editor autocompletion, projects split across files, validation |
| [Check your first user path](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm) | Write a user path and replay it on your machine with `neoload checkvu` |
| [NeoLoad CheckVU](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/neoload_checkvu_reference.htm) | What CheckVU checks, its options and its output |
| [The NeoLoad CheckVU result file](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/checkvu_result_json.htm) | The JSON report written with `--output` |
| [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm) | Create the test, upload the project, run it under load |
| [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm) | Run the check and the test from CI, fail the build on SLAs |

## Design with an AI agent

Download the [design workspace](https://support-hub.tricentis.com/downloads.do?number=DOW0010285), open it in Claude Code or Cursor, and describe your application. The agent reads your sources, or explores and records the running application itself. It writes the YAML, then checks and fixes it with `neoload checkvu` until it passes.

## Pipeline examples

Ready-to-adapt pipelines for Jenkins, GitHub Actions, Azure DevOps, GitLab, AWS CodeBuild and Bamboo are in [`examples/pipelines`](https://github.com/Neotys-Labs/neoload-cli/tree/master/examples/pipelines).
