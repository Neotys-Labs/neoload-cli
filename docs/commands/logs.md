# neoload logs

Print the logs of a test result.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: logs
    :prog_name: neoload logs
    :style: table
    :depth: 2

## Example

```bash
neoload logs cur
```

## Details

- Prints the log lines of the result (timestamp and message). For its URL, use [`logs-url`](logs-url.md).
- Needs a workspace: `neoload workspaces use` or `neoload login --workspace`.
