# neoload wait

Wait for a running test to end, then exit with its verdict.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: wait
    :prog_name: neoload wait
    :style: table
    :depth: 2

## Exit codes

Same as [`run`](run.md): `0` completed without failed SLA (or `--return-0`), `1` failed SLAs, `2` test did not complete.

## Example

```bash
neoload run --detached
neoload wait cur
```

## Details

- `NAME_OR_ID` is required; `cur` is the last result started or selected.

Guide in the NeoLoad Web documentation: [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm).
