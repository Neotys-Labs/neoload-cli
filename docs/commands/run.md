# neoload run

Start a test on NeoLoad Web, follow it until it ends, and exit with the SLA verdict.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: run
    :prog_name: neoload run
    :style: table
    :depth: 2

`NAME_OR_ID` is the test (test settings) to run. Omitted or `cur`: the test selected with `neoload test-settings use` or created by the last `createorpatch`.

## What the options do

| Option | Description |
|---|---|
| `--scenario` | Scenario to run. **Saved on the test**: later runs without `--scenario` keep it. |
| `--as-code` | Comma-separated as-code files of the uploaded project to use, e.g. `default.yaml,slas/uat.yaml`. |
| `--name` | Name of the test result. `${runID}` is replaced by the run number. Default: the naming pattern of the test, else `#${runID}`. |
| `-d, --detached` | Start the test and return immediately. Prints the start response (JSON with `resultId`); follow with `neoload wait cur`. |
| `--return-0` | Exit with `0` when the test completes, even if SLAs failed. A test that does not complete still exits with `2`. |
| `--lock` | Protect the test result from automatic or accidental deletion. Not detached: not applied if the run fails to start. |

## Exit codes

| Code | When | Message |
|---|---|---|
| 0 | The test completed and no SLA failed (termination `POLICY` or `VARIABLE`). Also: `--detached` once started; `--return-0` with failed SLAs. | `Test completed.` |
| 1 | The test completed with at least one failed SLA (global, per test or per interval). | `Test completed with N SLAs failures.` |
| 2 | The test did not complete: failed to start, cancelled, stopped manually, load generators unavailable, license, reservation ended, unknown reason. | e.g. `Test failed due to load generator availability.` |

Same codes for [`wait`](wait.md) and `test-results summary`.

## Examples

```bash
# Run the current test, wait for the end, exit with the SLA verdict
neoload run

# CI: name the result after the build and link it to the job
neoload run --name "build-${BUILD_NUMBER}" --external-url "$BUILD_URL" \
            --as-code default.yaml,slas/uat.yaml --scenario smoke

# Start, stop early if SLAs fail, then wait
neoload run --detached
neoload fastfail --max-failure 25 slas cur
neoload wait cur
```

## Details

- The CLI prints the URL of the live results. In [interactive mode](../reference/configuration.md#interactive-mode) (`NL_INTERACTIVE=true`, off by default), it also opens them in your browser.
- `Ctrl+C` while waiting asks NeoLoad Web to stop the test gracefully; a second `Ctrl+C` terminates it. On a terminal, the CLI asks for confirmation first.
- The as-code files given to `--as-code` must already be in the uploaded project (`neoload project upload`).
- Without a scenario in the project or the as-code files, NeoLoad Web uses its "Custom" scenario (10 VUs for 5 minutes).
- Do not chain `run` and `test-results junitsla` in one command: the chain returns the code of the last command.

See also [test-settings](test-settings.md), [project](project.md), [exit codes](../reference/exit-codes.md).

Guides in the NeoLoad Web documentation: [Run an as-code test in NeoLoad Web](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/run_as_code_tests_in_neoload_web.htm), [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm).
