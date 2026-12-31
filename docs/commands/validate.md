# neoload validate

Check an as-code YAML file against the as-code schema, without running it.

!!! note "Generated section"
    The *Usage and options* section below is generated from the code of the CLI. The rest of the page is hand-written.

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
| 0 | `Yaml file is valid against NeoLoad DSL schema version <version>.` |
| 1 | The file does not match the schema, or cannot be read. |

## Examples

```bash
neoload validate default.yaml
neoload validate -s ./as-code.schema.json default.yaml
```

## Details

- Without `-s`, the schema matching the `schemaVersion` of the file is downloaded from neoload-models (`v3.0` when `schemaVersion` is absent).
- The result names the schema version the file was checked against (for example `Yaml file is valid against NeoLoad DSL schema version 3.1.`). A file checked against 3.0 (`schemaVersion: 3.0`, or no `schemaVersion`) also gets a hint that 3.1 is available. When the files of a project declare different versions, each file that disagrees with an earlier one gets a warning.
- If the schema cannot be downloaded from neoload-models, the CLI warns that it may be out of date: update it with `pip install -U neoload`.
- A valid file can still fail at run time, for example when the application answers differently from what the assertions expect: [`checkvu`](checkvu.md) replays it.
- `NLCLI_FORCE_SCHEMA` overrides the schema, `-s` included (see [Configuration and environment](../reference/configuration.md#environment-variables)).

Guides in the NeoLoad Web documentation: [As-code YAML format](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/write_as_code_yaml.htm), [Check your first user path](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm).
