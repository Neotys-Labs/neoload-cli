# neoload project

Create a local as-code project from a template, upload a project to a test, show what is uploaded.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: project
    :prog_name: neoload project
    :style: table
    :depth: 2

## Subcommands

| Subcommand | What it does |
|---|---|
| `create NAME` | Creates the folder `NAME/` with a `default.yaml` demo project. Local only: no NeoLoad Web login needed. |
| `upload [NAME_OR_ID]`, `up` | Sends the project to a test (default: the current test). The test becomes the current one. |
| `meta [NAME_OR_ID]` | Shows the metadata of the project uploaded to the test. |

## Start from the template

```bash
neoload project create demo
```

```text
Project 'demo' created successfully.
  demo/default.yaml

Next step: verify your project with CheckVU:
  neoload checkvu demo/default.yaml
```

The template is a guest checkout on the Tricentis Demo Web Shop (`demowebshop.tricentis.com`): 6 transactions from the home page to the checkout, with think times and checks, and a `DemoWebShop` scenario of 5 users for 5 minutes. It replays as is:

```text
CheckVU result: OK
  +-- OK  duration=4315ms  BuyAsGuest
    +-- OK  duration=4315ms  Actions
      +-- OK  duration=752ms  01_Home
      +-- OK  duration=621ms  02_Browse
      +-- OK  duration=213ms  03_AddToCart
      +-- OK  duration=456ms  04_ViewCart
      +-- OK  duration=840ms  05_CheckoutAsGuest
      +-- OK  duration=1433ms  06_ViewDetails
```

`create` stops with an error, and exit code `1`, when the name is missing, is a path (`a/b`) or the folder already exists.

## Upload

```bash
# The folder of the project, to the current test
neoload project --path neoload/ upload

# A single as-code file, to a named test, keeping a copy of what was sent
neoload project --path default.yaml --save sent.zip upload my_first_test
```

## Details

- Every YAML file of the folder is read as as-code by NeoLoad Web. Exclude the others (`.gitlab-ci.yml`, ...) with a `.nlignore` file, same syntax as `.gitignore`.
- Keep the project in its own folder (e.g. `neoload/`), not at the root of the repository: the upload sends the whole folder.
- When a GUI project (`.nlp`) is protected by a password, the CLI prints the link to the test where the password must be set.
- The upload does not validate the YAML: run `neoload validate` or `neoload checkvu` first.

See also [test-settings](test-settings.md), [checkvu](checkvu.md), [run](run.md).

Guide in the NeoLoad Web documentation: [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm).
