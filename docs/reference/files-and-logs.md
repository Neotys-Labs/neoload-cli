# Files and logs

Where the CLI keeps its data, what each command writes, and where to look when something fails.

## Data folder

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
| `checkvu/` (data folder) | The cached CheckVU engine JAR, a single one at a time | [`checkvu`](../commands/checkvu.md), on first use and when the selected version changes | replaced when another version is selected; delete the folder by hand to free the space |

The token is stored in clear text in `config.yaml` or `.neoload_cli.yaml`: do not commit `.neoload_cli.yaml`, and prefer passing the token from a CI secret.

## What the commands write

| Command | File | Where |
|---|---|---|
| [`checkvu --output DIR`](../commands/checkvu.md) | `checkvu-result.json`: the report (summary and verdict of each user path) | `DIR/` |
| | `checkvu-content/index.json`, and `checkvu-content/<user path>/0001_request.http`, `0001_response.http`…: every request and response, in clear text | `DIR/` |
| [`checkvu --work-dir DIR`](../commands/checkvu.md) | the engine files and logs (see below) | `DIR/`; without `--work-dir`, a temporary folder deleted at the end unless `--keep-temp-work-dir` is set |
| [`test-results junitsla`](../commands/test-results.md) | the SLA results as JUnit XML | `--junit-file`, default `junit-sla.xml` in the current folder |
| [`report --out-file FILE`](../commands/report.md) | the report, or the data of the result in JSON without `--template` | `FILE`; without `--out-file`, the console |
| [`project create NAME`](../commands/project.md) | `default.yaml` | `NAME/` in the current folder |
| [`project upload --save FILE`](../commands/project.md) | a copy of what was uploaded | `FILE` (`.zip`) |

The CLI itself writes no log file: its messages, and with `--debug` its NeoLoad Web API calls, go to the console.

## CheckVU work folder

Kept with `--work-dir DIR` or `--keep-temp-work-dir`:

| File | Content |
|---|---|
| `logs/checkvu/<user path>_log.zip` | The log of each user path (`loadgenerator-checkvu.log`): the first file to read when a user path fails. |
| `logs/neoload.log` | Log of the controller part of the engine. |
| `logs/agent.log`, `logs/loadgenerator.log` | Logs of the load generator part of the engine. |
| `conf/controller.properties` | Configuration of the engine. After `neoload login`, it contains the NeoLoad Web token in clear text. |
| `project-input/` | The copy of the project folder that the engine replays. |

```bash
neoload checkvu --work-dir ./work --output ./out default.yaml
unzip -p ./work/logs/checkvu/*_log.zip      # the log of the user path
```

The `--output` dump and a kept work folder contain the requests, the responses and possibly the token: treat them as confidential, and do not commit them.

## When something fails

| Symptom | Look at |
|---|---|
| A `checkvu` user path fails | The verdict tree in the console, then `logs/checkvu/<user path>_log.zip` of the work folder, then the request and response in `checkvu-content/` of the output folder. See also [Check your first user path › Investigate a failure](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm). |
| `checkvu` fails with no verdict per user path | A validation or startup problem: the message in the console, then `logs/neoload.log` and `logs/agent.log` of the work folder. |
| A NeoLoad Web command fails | The error message gives the HTTP status; `neoload --debug <command>` shows the API calls (method, URL, status) and the bodies sent. |
| A test on NeoLoad Web fails | [`neoload logs`](../commands/logs.md) prints its logs; [`neoload logs-url`](../commands/logs-url.md) gives the link to the result. |
