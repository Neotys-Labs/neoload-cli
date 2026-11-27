# neoload workspaces

List the NeoLoad Web workspaces and select the one the next commands use.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: workspaces
    :prog_name: neoload workspaces
    :style: table
    :depth: 2

## Examples

```bash
neoload workspaces ls
neoload workspaces use "Default Workspace"
```

## Details

- Needs NeoLoad Web 2.5.0 or later.
- `use` accepts a name or an ID; tests, results and zones are then read in that workspace. `neoload login --workspace` does the same at login.
