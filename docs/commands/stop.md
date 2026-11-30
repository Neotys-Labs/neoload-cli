# neoload stop

Stop a running test.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: stop
    :prog_name: neoload stop
    :style: table
    :depth: 2

## Examples

```bash
neoload stop            # the current result, graceful stop
neoload --batch stop    # no confirmation question
neoload stop --force cur
```

## Details

- Default: graceful stop (the stop policy of the scenario applies). `--force` terminates the test immediately.
- On a terminal, the CLI asks for confirmation; `--batch` or a non-interactive session (CI) skips the question.
- The result then ends with the termination reason `MANUAL`: [`wait`](wait.md) and [`run`](run.md) exit with `2`.

Guide in the NeoLoad Web documentation: [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm).
