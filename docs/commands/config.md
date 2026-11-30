# neoload config

Read and set user properties of the CLI, kept after logout.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: config
    :prog_name: neoload config
    :style: table
    :depth: 2

## Examples

```bash
neoload config ls
neoload config set docker.lg.default_count=3 docker.zone=defaultzone
neoload config set docker.zone=      # empty value: removes the key
```

## Details

- Properties are stored in `config-global.yaml`; `config ls` prints its path.
- Values are parsed: `true`/`yes`/`y`, `false`/`no`/`n`, numbers and lists are converted, anything else is a string.
- Known keys: `docker.*` (see [docker](docker.md)), and `interactive` (see [interactive mode](../reference/configuration.md#interactive-mode)).
