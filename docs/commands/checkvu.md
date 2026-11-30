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
```

## Details

- `PROJECT_FILE` is first validated against the as-code schema, as with [`validate`](validate.md); `-s` overrides the schema.
- **Engine**: without `-e`, the CLI reuses the cached engine JAR if there is one, without network call; otherwise it downloads the latest engine for your OS and caches it (see [Files and logs](../reference/files-and-logs.md)). The cached engine is reused as long as it exists: if a valid project is refused with `Unrecognized field`, the cached engine is older than the schema; delete the cache folder to download the current one. `-e` takes a local JAR (hotfix, air-gapped machine) or a download URL.
- **Java**: `-j`, else `$JAVA_HOME/bin/java`, else `java` on the `PATH`. Java 21 is required and checked; other major versions are rejected. Use a JDK, not a JRE: the CLI checks with `jarsigner` that the JAR is signed by Tricentis (`--unsafe-skip-jar-verification` skips the check). The engine runs with `-XX:TieredStopAtLevel=1 -Xms256m -Xmx512m -XX:+UseSerialGC -XX:+ExitOnOutOfMemoryError -XX:-UseBASE64Intrinsics`, and `JAVA_TOOL_OPTIONS` is emptied for it.
- **Output**: `-o` receives `checkvu-result.json` and the `checkvu-content/` request and response dump; without it, nothing is written. Relative paths resolve from the current folder. The dump is not redacted: treat it as confidential.
- **Work folder**: `-w` holds the engine files and logs ([what is in it](../reference/files-and-logs.md#checkvu-work-folder)); the default temporary folder is deleted at the end unless `--keep-temp-work-dir` is set, and a folder you give is never deleted.
- **Think times**: not played unless `--play-think-time` is set.
- **Application proxy**: `--app-proxy`, `--app-proxy-username` and `--app-proxy-bypass`; the password comes from `CHECKVU_CLI_APP_PROXY_PASSWORD` only.
- **Advanced**: `--controller-properties` and `--load-generator-properties` merge a `.properties` file into the engine's `controller.properties` and `agent.properties`. After `neoload login`, CheckVU reuses the saved URL and token through a temporary overlay; when the work folder is kept, its `conf/controller.properties` contains the token in clear text: treat that folder as confidential.

!!! warning "Secret Vault variables"
    They are resolved by NeoLoad Web: run `neoload login` before `checkvu`.

See also [project](project.md), [exit codes](../reference/exit-codes.md).

Guides in the NeoLoad Web documentation: [NeoLoad CheckVU](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/neoload_checkvu_reference.htm), [The NeoLoad CheckVU result file](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/checkvu_result_json.htm), [Check your first user path](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/check_your_first_user_path.htm).
