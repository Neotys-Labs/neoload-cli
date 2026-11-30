# Global options and chaining

Options of `neoload` itself, placed before the command, and how commands share their context.

## Global options

| Option | Description |
|---|---|
| `--debug` | Verbose logs, including the NeoLoad Web API calls. |
| `--batch` | Never ask a question nor read stdin: confirmations (for example of [`stop`](stop.md)) are answered yes. Use it in scripts. |
| `--version` | Print the version of the CLI. |
| `--help` | Print the list of commands; `neoload <command> --help` prints the options of a command. |

```bash
neoload --debug report cur
neoload --batch stop
```

## Chaining commands

Several commands can follow each other in one `neoload` call. They run in order, and the chain stops at the first failure.

```bash
neoload login "$NEOLOAD_TOKEN" \
        test-settings --zone defaultzone --lgs 1 --scenario smoke createorpatch MyTest \
        project --path . upload \
        run
```

On the Windows command line, replace the `\` line continuations with `^`.

The exit code of a chain is the exit code of its **last** command: do not chain `run` and `test-results junitsla`, or the SLA verdict of `run` is lost. See [Exit codes](../reference/exit-codes.md).

## Current context

The CLI remembers the last test, result and workspace you used, in its [configuration file](../reference/files-and-logs.md#data-folder). Commands that take a name or an ID accept `cur` for the current one, or nothing at all.

| Remembered | Set by | Used by |
|---|---|---|
| Test (test settings) | [`test-settings`](test-settings.md) `create`, `createorpatch`, `use`, `put`, `patch`; [`project upload`](project.md); [`run`](run.md) | `project`, `run`, `test-settings` |
| Test result | [`run`](run.md); [`test-results use`](test-results.md) | `wait`, `stop`, `fastfail`, `logs`, `logs-url`, `test-results`, `report` |
| Workspace | [`login --workspace`](login.md); [`workspaces use`](workspaces.md) | every NeoLoad Web command |

[`status`](status.md) prints the current context.
