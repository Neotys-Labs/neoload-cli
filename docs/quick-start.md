# Quick start

Your first as-code test in 10 minutes: write it, validate it on your machine, then run it under load on NeoLoad Web. Each step links to the guide of the NeoLoad Web documentation that covers it in detail.

!!! info "Before you start"
    Python 3, a JDK 21 (for CheckVU) and a NeoLoad Web account with a load zone.

## 1. Install the CLI

```bash
python3 -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install neoload
neoload --version
neoload config set checkvu.version=2026.3
```

`checkvu.version` selects the CheckVU engine: set the release line of your load generators (`2026.3` here, or `latest` with cloud load generators). Without it, `neoload checkvu` stops on a machine where no engine has been downloaded yet.

Details: [Install the NeoLoad CLI](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/install_neoload_cli.htm).

## 2. Create a test

Create `default.yaml`. The `$schema` line gives you completion and validation in VS Code and IntelliJ.

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/Neotys-Labs/neoload-models/refs/heads/v3/schemas/v3.1/as-code.schema.json
schemaVersion: "3.1"
name: my_first_test
user_paths:
- name: browse
  actions:
    steps:
    - transaction:
        name: Home
        steps:
        - web_page:
            name: Home
            think_time:
              min: 2s
              max: 5s
            steps:
            - request:
                url: https://example.com/
                content_assertions:
                - contains: Example Domain
populations:
- name: pop1
  user_paths:
  - name: browse
scenarios:
- name: smoke
  populations:
  - name: pop1
    constant_load:
      users: 5
      duration: 2m
```

- A **transaction** groups what a user would name ("Home"); a **web_page** holds the document and the resources loaded with it.
- The **content assertion** fails the request when `Example Domain` is missing: a 200 alone would stay green on an empty or error page.
- The **think time** (random, 2 to 5 s) is an assumption: replace it with real user timings when you have them.
- The project `name` accepts only letters, digits, `$` and `_`: `my-first-test` is rejected by the schema. Other names (user paths, transactions, pages) are freer.

Every element and field is described in the [as-code DSL reference](dsl/index.md); the format itself in [As-code YAML format](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/write_as_code_yaml.htm).

!!! tip "Prefer a complete example?"
    `neoload project create demo` writes a 6-transaction demo project that replays as is. See [neoload project](commands/project.md).

## 3. Check it locally

```bash
neoload checkvu default.yaml
```

Output (abridged):

```text
Yaml file is valid against NeoLoad DSL schema version 3.1.
Project my_first_test loaded
Running
CheckVU virtual user: browse
CheckVU result: OK
CheckVU wall time: 3654 ms
  +-- OK  duration=186ms  browse
    +-- OK  duration=0ms  Init
    +-- OK  duration=186ms  Actions
      +-- OK  duration=186ms  Home
        +-- OK  duration=186ms  Home
          +-- OK  #0001  duration=186ms  http=200  /
    +-- OK  duration=0ms  End
```

The first run downloads the CheckVU engine (about 220 MB) and caches it. Think times are not played unless you add `--play-think-time`. Add `--output <dir>` to keep `checkvu-result.json` and the request/response dump.

When a check fails, the request is marked `FAILED` with the reason and the command exits with `1` (abridged):

```text
CheckVU result: FAILED (blocking errors: 1)
          +-- FAILED  #0001  duration=129ms  http=200  /
              | assertion: Assertion failed. The response does not contain the specified pattern: …
```

Exit code `0` means every user path passed. See [neoload checkvu](commands/checkvu.md), [all exit codes](reference/exit-codes.md), and [Check your first user path](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm) to read the results and investigate a failure.

## 4. Log in to NeoLoad Web

```bash
neoload login --workspace "Default Workspace" $NEOLOAD_TOKEN
```

## 5. Run it under load

```bash
neoload test-settings --zone defaultzone --scenario smoke createorpatch my_first_test
neoload project --path . upload
neoload run
```

The CLI prints the URL of the live results, waits for the end of the test and exits with its verdict ([exit codes](reference/exit-codes.md)). Details: [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm).

## Next steps

- Run it in your CI pipeline with a blocking SLA: [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm), and the pipeline examples in [`examples/pipelines`](https://github.com/Neotys-Labs/neoload-cli/tree/master/examples/pipelines).
- [neoload run](commands/run.md), [neoload test-settings](commands/test-settings.md), [neoload project](commands/project.md).
