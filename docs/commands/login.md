# neoload login

Store the NeoLoad Web API URL and token used by the other commands.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: login
    :prog_name: neoload login
    :style: table
    :depth: 2

## Examples

```bash
# SaaS, token from a CI secret, workspace selected at the same time
neoload login --workspace "CI" "$NEOLOAD_TOKEN"

# On-premise NeoLoad Web
neoload login --url https://nlweb.example.com/api/ "$NEOLOAD_TOKEN"

# Token on stdin (nothing on the command line)
echo "$NEOLOAD_TOKEN" | neoload login
```

## Details

- Without `TOKEN`, the CLI asks for it on a terminal, or reads one line from stdin otherwise. Prefer stdin or a CI secret: a token given as an argument is visible in the process list and in shell history.
- Default URL: `https://neoload-api.saas.neotys.com/`. A missing trailing `/` is added.
- The login is saved in the user configuration (`config.yaml` in the CLI's data folder). `--local-conf` saves it in `.neoload_cli.yaml` in the current folder instead, which then takes precedence; `--no-write` keeps it for this command only.
- `--workspace` accepts a name or an ID and needs NeoLoad Web 2.5.0 or later; it does the same as `neoload workspaces use`.
- `--ssl-cert` points to a CA certificate file, or `False` to disable certificate checking (on-premise with a private CA).

See also [status](status.md), [logout](logout.md), [workspaces](workspaces.md).

Guide in the NeoLoad Web documentation: [Install the NeoLoad CLI](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/install_neoload_cli.htm).
