# neoload test-results

List, read, update and delete test results; export the SLA results as JUnit.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: test_results
    :prog_name: neoload test-results
    :style: table
    :depth: 2

## Subcommands

| Subcommand | What it does |
|---|---|
| `ls [NAME]` | Lists the results, or shows one. `--filter` narrows the list, e.g. `--filter "project=MyProject;scenario=fullTest"` (separator `;` or `|`, not both). |
| `summary [NAME]` | Prints SLAs and statistics, and exits with the verdict of the result (same codes as [`run`](run.md)). |
| `junitsla [NAME]` | Writes the SLA results as JUnit XML to `--junit-file` (default `junit-sla.xml`). |
| `put` / `patch [NAME]` | Updates the name (`--rename`), description, quality status, external link or lock of the result. |
| `use NAME` | Makes this result the current one. |
| `delete [NAME]` | Deletes the result. |

## Exit codes

- `summary`: `0` test completed without failed SLA, `1` failed SLAs, `2` test did not complete.
- `junitsla`: **always `0`** when the file is written, even with failed SLAs. The build fails at the step that publishes the JUnit file (`fail_on_test_failures`, `failTaskOnFailedTests`…), not at this command.

## Examples

```bash
neoload test-results ls
neoload test-results summary cur
neoload test-results --junit-file reports/neoload-slas.xml junitsla
neoload test-results --rename "release-1.5" --quality-status PASSED patch cur
neoload test-results --lock patch cur
```

See also [report](report.md), [run](run.md), [exit codes](../reference/exit-codes.md).

Guide in the NeoLoad Web documentation: [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm).
