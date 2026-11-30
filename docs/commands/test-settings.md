# neoload test-settings

Create, update, select and delete the tests of NeoLoad Web: scenario, zones, load generators and result naming.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: test_settings
    :prog_name: neoload test-settings
    :style: table
    :depth: 2

`NAME` is a test name or ID. `cur` means the current test: the last one created, updated, selected with `use` or run.

## Subcommands

| Subcommand | What it does |
|---|---|
| `ls [NAME]` | Lists the tests of the workspace, or shows one. |
| `create NAME` | Creates a test. Without `--zone`: zone `defaultzone`; without `--lgs`: 1 load generator in that zone. |
| `createorpatch NAME` | Creates the test if it does not exist, otherwise updates only the options given. The command to use in CI. |
| `patch [NAME]` | Updates only the options given. |
| `put [NAME]` | Replaces all the fields; the zone and load generator defaults apply again. |
| `use NAME` | Makes this test the current one for the next commands. |
| `delete [NAME]` | Deletes the test **and all its test results**. |

## What the options do

| Option | Description |
|---|---|
| `--zone` | Zone ID of the controller. Also the zone of the load generators when `--lgs` is a number. List the zones with `neoload zones`. |
| `--lgs` | Load generators: a number (`--lgs 2`, in the controller zone) or `zone:count` pairs (`--lgs zoneA:2,zoneB:1`). |
| `--naming-pattern` | Name of the test results, e.g. `build-${runID}`. `neoload run --name` overrides it. |
| `--rename` | New name, with `patch`, `put` or `createorpatch` on an existing test. |
| `--file` | JSON body sent as is to the NeoLoad Web API instead of the other options. |

## Examples

```bash
# CI: create the test the first time, update it afterwards
neoload test-settings --zone defaultzone --lgs 1 --scenario smoke createorpatch my_first_test

# Two zones of load generators
neoload test-settings --zone ctrlzone --lgs ctrlzone:2,otherzone:1 patch my_first_test

# Select a test for the next commands, then check it
neoload test-settings use my_first_test
neoload test-settings ls cur
```

## Details

- The commands print the JSON returned by NeoLoad Web; the test ID is in `id`.
- On a terminal, `create`, `put` and `patch` without any option ask for each field interactively.
- `createorpatch` on an existing test only sends the options you give: the zone and the load generators keep their values unless you pass `--zone` and `--lgs`.
- `neoload run --scenario` also changes the scenario saved on the test.

See also [project](project.md), [run](run.md).

Guide in the NeoLoad Web documentation: [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm).
