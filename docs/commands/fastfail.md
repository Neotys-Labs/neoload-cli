# neoload fastfail

Watch the SLAs of a running test and stop it as soon as they fail too much.

!!! note "Generated section"
    The *Usage and options* section below is generated from the code of the CLI. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: fastfail
    :prog_name: neoload fastfail
    :style: table
    :depth: 2

## Exit codes

| Code | When |
|---|---|
| 0 | The quality status of the result is `PASSED` when the monitoring ends. |
| 1 | Any other quality status (SLAs failed, test stopped). |
| 2 | Invalid input: missing command, `--max-failure` outside 0–100, result not found. |

## Example

```bash
neoload run --detached
neoload fastfail --max-failure 25 slas cur
neoload wait cur
```

## Details

- Checks the SLAs every 15 seconds while the test runs. A per-interval SLA counts as a failure when its failed percentage reaches `--max-failure` (default `0`: the first failure counts).
- On failure, stops the test (`--stop`), immediately (`--force`), or runs `--stop-command` instead.
- `--stop` and `--force` are flags whose default is already true: they cannot be turned off. `fastfail` always terminates the test immediately; `--stop-command` is the only way to do something else.

Guide in the NeoLoad Web documentation: [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm).
