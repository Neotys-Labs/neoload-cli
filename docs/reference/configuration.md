# Configuration and environment

Where the CLI keeps its data, and the environment variables it reads.

## Files

The data folder of the CLI is the user data folder of the `neoload-cli` application, version `1.0`:

| OS | Data folder |
|---|---|
| macOS | `~/Library/Application Support/neoload-cli/1.0/` |
| Linux | `~/.local/share/neoload-cli/1.0/` |
| Windows | `%LOCALAPPDATA%\neotys\neoload-cli\1.0\` |

| File | Content | Written by | Removed by |
|---|---|---|---|
| `config.yaml` (data folder) | API URL, token, current test, result and workspace | [`login`](../commands/login.md), commands that set the [current context](../commands/global-options.md#current-context) | [`logout`](../commands/logout.md) |
| `.neoload_cli.yaml` (current folder) | Same content, for this folder only. When the file exists in the current folder, it is used instead of `config.yaml`. | `login --local-conf` | `logout` |
| `config-global.yaml` (data folder) | User properties, kept after logout | [`config set`](../commands/config.md) | `config set key=` |
| `checkvu/` (data folder) | The cached CheckVU engine JAR | [`checkvu`](../commands/checkvu.md), on first use | by hand: delete the folder to download the current engine |

The token is stored in clear text in `config.yaml` or `.neoload_cli.yaml`: do not commit `.neoload_cli.yaml`, and prefer passing the token from a CI secret.

## User properties

Set with [`neoload config set key=value`](../commands/config.md), listed with `neoload config ls`.

| Key | Effect |
|---|---|
| `interactive` | `true` turns on the [interactive mode](#interactive-mode). |
| `docker.controller.image`, `docker.controller.default_count`, `docker.lg.image`, `docker.lg.default_count`, `docker.zone` | Local infrastructure of [`docker`](../commands/docker.md). |

## Interactive mode

Off by default. When on, the CLI:

- opens the live results in your browser when [`run`](../commands/run.md) starts a test;
- opens an HTML report in your browser when [`report`](../commands/report.md) writes one;
- shows progress bars during uploads and CheckVU engine downloads.

Turn it on with `NL_INTERACTIVE=true` or `neoload config set interactive=true`. Confirmations, by contrast, depend on the terminal: on a terminal the CLI asks, otherwise (CI, `--batch`) it does not.

## Environment variables

| Variable | Effect |
|---|---|
| `NL_INTERACTIVE` | `true` turns on the [interactive mode](#interactive-mode). |
| `JAVA_HOME` | Java used by [`checkvu`](../commands/checkvu.md) when `-j` is not given (`$JAVA_HOME/bin/java`, then `java` on the `PATH`). A JDK 21 is required. |
| `CHECKVU_CLI_APP_PROXY_PASSWORD` | Password of the application proxy of `checkvu` (`--app-proxy`). There is no option for it, so that it never shows in the process list or the CI logs. |
| `NLCLI_FORCE_SCHEMA` | URL or path of the as-code schema used by [`validate`](../commands/validate.md), instead of the schema matching `schemaVersion` and of `-s`. |
| `NL_MAX_WORKERS` | Maximum parallel NeoLoad Web API calls of [`report`](../commands/report.md). Default: 10. |
| `PYTHONUTF8` | Set to `1` on Windows before Python 3.15 (see [Troubleshooting](../about/troubleshooting.md#windows-and-non-utf-8-characters)). |

The CLI also detects that it runs in CI (Jenkins, Travis, Bamboo, AWS CodeBuild, Azure DevOps, GitLab, TeamCity, CircleCI, Google Cloud Build) from their own environment variables, and reports it to NeoLoad Web as an automated client.
