# neoload validate

Check an as-code YAML file against the as-code schema, without running it.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: validate
    :prog_name: neoload validate
    :style: table
    :depth: 2

## Exit codes

| Code | When |
|---|---|
| 0 | `Yaml file is valid.` |
| 1 | The file does not match the schema, or cannot be read. |

## Examples

```bash
neoload validate default.yaml
neoload validate -s ./as-code.schema.json default.yaml
```

## Details

- Without `-s`, the schema matching the `schemaVersion` of the file is downloaded from neoload-models (`v3.0` when `schemaVersion` is absent).
- A valid file can still fail at run time: [`checkvu`](checkvu.md) replays it. Names, for example, accept only letters, digits and `_`.

Guides in the NeoLoad Web documentation: [As-code YAML format](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/write_as_code_yaml.htm), [Check your first user path](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm).
