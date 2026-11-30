# Commands

Every command of the NeoLoad CLI, grouped by use. Each page gives the options of the command, generated from the code, then its exit codes, examples and behaviours.

## Connect

| Command | What it does |
|---|---|
| [`neoload login`](login.md) | Store the NeoLoad Web API URL and token used by the other commands. |
| [`neoload logout`](logout.md) | Remove the saved NeoLoad Web login. |
| [`neoload status`](status.md) | Show the saved login and the current test, result and workspace. |
| [`neoload workspaces`](workspaces.md) | List the NeoLoad Web workspaces and select the one the next commands use. |
| [`neoload zones`](zones.md) | List the NeoLoad Web zones, with their controllers and load generators. |

## Design and check

| Command | What it does |
|---|---|
| [`neoload project`](project.md) | Create a local as-code project from a template, upload a project to a test, show what is uploaded. |
| [`neoload validate`](validate.md) | Check an as-code YAML file against the as-code schema, without running it. |
| [`neoload checkvu`](checkvu.md) | Replay an as-code project with a single virtual user, locally, to check that it runs. |

## Run

| Command | What it does |
|---|---|
| [`neoload test-settings`](test-settings.md) | Create, update, select and delete the tests of NeoLoad Web: scenario, zones, load generators and result naming. |
| [`neoload run`](run.md) | Start a test on NeoLoad Web, follow it until it ends, and exit with the SLA verdict. |
| [`neoload wait`](wait.md) | Wait for a running test to end, then exit with its verdict. |
| [`neoload fastfail`](fastfail.md) | Watch the SLAs of a running test and stop it as soon as they fail too much. |
| [`neoload stop`](stop.md) | Stop a running test. |
| [`neoload logs`](logs.md) | Print the logs of a test result. |
| [`neoload logs-url`](logs-url.md) | Print the NeoLoad Web URL of a test result. |

## Results

| Command | What it does |
|---|---|
| [`neoload test-results`](test-results.md) | List, read, update and delete test results; export the SLA results as JUnit. |
| [`neoload report`](report.md) | Build CSV, JSON or custom reports from test results with Jinja templates. See also [Report and result filters](report-filters.md). |

## Settings

| Command | What it does |
|---|---|
| [`neoload config`](config.md) | Read and set user properties of the CLI, kept after logout. |
| [`neoload docker`](docker.md) | Start a controller and load generators on the local Docker to run a test. |

## Common to all commands

- [Global options and chaining](global-options.md): `--debug`, `--batch`, several commands in one call, the current test, result and workspace (`cur`).
- [Exit codes](../reference/exit-codes.md) of every command.
- [Files and logs](../reference/files-and-logs.md) that the commands read and write.
