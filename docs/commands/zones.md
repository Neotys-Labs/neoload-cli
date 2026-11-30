# neoload zones

List the NeoLoad Web zones, with their controllers and load generators.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: zones
    :prog_name: neoload zones
    :style: table
    :depth: 2

## Examples

```bash
# JSON, all zones
neoload zones

# Readable view of the static zones
neoload zones --static -h

# One zone, by name or ID
neoload zones defaultzone -h
```

`-h` prints one block per zone:

```text
TYPE    ID      NAME
STATIC  defaultzone     Default zone
*       Controllers (1)
+               ctrl-1  2026.3.0        AVAILABLE
*       Load Generator (2)
+               lg-1    2026.3.0        AVAILABLE
```

*Example output; the values depend on your zones.*

## Details

- Use the zone ID with `neoload test-settings --zone` and `--lgs`.
- `-h` is "human", not "help": use `--help` for the help.
