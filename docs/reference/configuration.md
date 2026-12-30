# Configuration and environment

User properties, interactive mode and the environment variables the CLI reads. For its files, see [Files and logs](files-and-logs.md).

## Files

The data folder, the configuration files, the CheckVU engine cache and the files written by the commands are described in [Files and logs](files-and-logs.md).

## User properties

Set with [`neoload config set key=value`](../commands/config.md), listed with `neoload config ls`.

| Key | Effect |
|---|---|
| `interactive` | `true` turns on the [interactive mode](#interactive-mode). |
| `checkvu.version` | CheckVU engine version used by [`checkvu`](../commands/checkvu.md) when `--version` is not given: a release line (`2026.3`), an exact version (`2026.3.0`) or `latest`. |
| `checkvu.java.path` | Absolute path of the `java` executable used by [`checkvu`](../commands/checkvu.md) when `-j` is not given. |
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
| `JAVA_HOME` | Java used by [`checkvu`](../commands/checkvu.md) when neither `-j` nor `checkvu.java.path` is set (`$JAVA_HOME/bin/java`, then `java` on the `PATH`). A JDK of the version the engine requires (21 for the current engines) is needed. |
| `CHECKVU_CLI_APP_PROXY_PASSWORD` | Password of the application proxy of `checkvu` (`--app-proxy`). There is no option for it, so that it never shows in the process list or the CI logs. |
| `NLCLI_FORCE_SCHEMA` | URL or path of the as-code schema used by [`validate`](../commands/validate.md) and [`checkvu`](../commands/checkvu.md), instead of the schema matching `schemaVersion` and of `-s`. |
| `NL_MAX_WORKERS` | Maximum parallel NeoLoad Web API calls of [`report`](../commands/report.md). Default: 10. |
| `PYTHONUTF8` | Set to `1` on Windows before Python 3.15 (see [Troubleshooting](../about/troubleshooting.md#windows-and-non-utf-8-characters)). |

The CLI also detects that it runs in CI (Jenkins, Travis, Bamboo, AWS CodeBuild, Azure DevOps, GitLab, TeamCity, CircleCI, Google Cloud Build) from their own environment variables, and reports it to NeoLoad Web as an automated client.
