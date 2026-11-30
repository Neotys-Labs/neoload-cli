# Exit codes

The exit codes of the commands, so that CI scripts never have to parse text.

| Command | 0 | 1 | 2 |
|---|---|---|---|
| [`run`](../commands/run.md), [`wait`](../commands/wait.md), [`test-results summary`](../commands/test-results.md) | test completed, no SLA failed (`run`/`wait`: also with `--return-0`; `run`: also `--detached` once started) | at least one SLA failed | the test did not complete: failed to start, cancelled, stopped manually, load generators unavailable, license, reservation ended, unknown |
| [`test-results junitsla`](../commands/test-results.md) | file written, **even with failed SLAs** | — | — |
| [`fastfail`](../commands/fastfail.md) | quality status `PASSED` at the end of the monitoring | any other quality status | invalid input (command, `--max-failure`, result not found) |
| [`checkvu`](../commands/checkvu.md) | every user path passed | anything else (failed request or assertion, project refused, Java or engine problem) | — |
| [`validate`](../commands/validate.md) | file valid | file invalid or unreadable | — |
| [`project create`](../commands/project.md) | project created | missing name, path given, folder exists | — |

## In a CI pipeline

- Fail the build on SLAs with the exit code of `run` (or `wait` after `run --detached`), **or** with the JUnit file of `junitsla` published by the CI, not with the exit code of `junitsla`.
- Use `--return-0` on `run` when the JUnit publication step is the one that fails the build, as in the GitHub Actions example of [`examples/pipelines`](https://github.com/Neotys-Labs/neoload-cli/tree/master/examples/pipelines/github).
- Do not chain `run` and `test-results junitsla` in one `neoload` command: a chain returns the code of its last command.

Guide in the NeoLoad Web documentation: [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm).
