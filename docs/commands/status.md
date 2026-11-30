# neoload status

Show the saved login and the current test, result and workspace.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: status
    :prog_name: neoload status
    :style: table
    :depth: 2

## Example

```bash
neoload status
```

## Details

- Without a login, prints `No settings is stored. Please use "neoload login" to start.`
- The output includes the API URL and the IDs remembered by `use`, `createorpatch`, `run` (`settings id`, `result id`, `workspace id`): this is where `cur` comes from.
- With `--debug`, it also logs whether the CLI considers the session interactive (see [interactive mode](../reference/configuration.md#interactive-mode)).
