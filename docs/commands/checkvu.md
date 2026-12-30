# neoload checkvu

Replay an as-code project with a single virtual user, locally, to check that it runs.

!!! note "Generated section"
    The *Usage and options* section below is generated from the code of the CLI. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: checkvu
    :prog_name: neoload checkvu
    :style: table
    :depth: 2

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Every user path passed. |
| 1 | Anything else: a request or an assertion failed, or the project could not be loaded or started (schema, engine, Java). A failure with no per-path verdict is a validation or startup problem, not the application. |

With the CheckVU engine 2026.3.0: `0` on success, `1` on an assertion failure as well as on a project the engine refused to load.

## Examples

```bash
neoload checkvu default.yaml
neoload checkvu -o out/ --play-think-time default.yaml
neoload checkvu -j /opt/jdk-21/bin/java default.yaml
neoload checkvu --version 2026.3 default.yaml
```

## Details

- `PROJECT_FILE` is first validated against the as-code schema, as with [`validate`](validate.md); `-s` overrides the schema.
- **Engine version**: `--version` for one run, else `checkvu.version` in the [configuration](config.md) (kept after `neoload logout`). It takes a release line (`2026.3`: the newest published fix of that line), an exact version (`2026.3.0`) or `latest`. Pin the release line of your load generators; `latest` suits cloud load generators, which follow the current release.
- **Engine download and cache**: with a version, the CLI reads the list of published engines and downloads the one it resolves to when the cached engine is a different version; an exact version already in the cache runs without network call. If the list cannot be reached, the cached engine runs and the CLI prints an error. With no version configured, the cached engine runs offline with a warning; with an empty cache the command stops and prints the `neoload config set checkvu.version=…` command to run. The cache keeps a single engine ([where](../reference/files-and-logs.md)). If a valid project is refused with `Unrecognized field`, the engine is older than the schema: select a newer version.
- **Local engine**: `-e` skips the version selection and takes a local JAR (hotfix, air-gapped machine) or a download URL.
- **Java**: `-j` for one run, else `checkvu.java.path` in the configuration, else `$JAVA_HOME/bin/java`, else `java` on the `PATH`. The engine declares the Java major version it needs (21 for engines that do not declare it); the CLI checks it before running. Use a JDK, not a JRE: the CLI checks with `jarsigner` that the JAR is signed by Tricentis (`--unsafe-skip-jar-verification` skips the check). The engine runs with `-XX:TieredStopAtLevel=1 -Xms256m -Xmx512m -XX:+UseSerialGC -XX:+ExitOnOutOfMemoryError -XX:-UseBASE64Intrinsics`, and `JAVA_TOOL_OPTIONS` is emptied for it.
- **Output**: `-o` receives `checkvu-result.json` and the `checkvu-content/` request and response dump; without it, nothing is written. Relative paths resolve from the current folder. The dump is not redacted: treat it as confidential.
- **Work folder**: `-w` holds the engine files and logs ([what is in it](../reference/files-and-logs.md#checkvu-work-folder)); the default temporary folder is deleted at the end unless `--keep-temp-work-dir` is set, and a folder you give is never deleted.
- **Think times**: not played unless `--play-think-time` is set.
- **Application proxy**: `--app-proxy`, `--app-proxy-username` and `--app-proxy-bypass`; the password comes from `CHECKVU_CLI_APP_PROXY_PASSWORD` only.
- **Advanced**: `--controller-properties` and `--load-generator-properties` merge a `.properties` file into the engine's `controller.properties` and `agent.properties`. After `neoload login`, CheckVU reuses the saved URL and token through a temporary overlay; when the work folder is kept, its `conf/controller.properties` contains the token in clear text: treat that folder as confidential.

!!! warning "Secret Vault variables"
    They are resolved by NeoLoad Web: run `neoload login` before `checkvu`.

See also [project](project.md), [exit codes](../reference/exit-codes.md).

Guides in the NeoLoad Web documentation: [NeoLoad CheckVU](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/neoload_checkvu_reference.htm), [The NeoLoad CheckVU result file](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/checkvu_result_json.htm), [Check your first user path](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm).
