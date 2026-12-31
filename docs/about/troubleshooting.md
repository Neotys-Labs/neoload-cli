# Troubleshooting

## Where to look when something fails

See [Files and logs › When something fails](../reference/files-and-logs.md#when-something-fails).

## Set the debug log level

Use `neoload --debug ...` to show verbose logs from the CLI, including the NeoLoad Web API calls.

```bash
neoload --debug report
```

## SSL errors during installation

If `pip install neoload` fails with SSL download errors, install the trusted root certificates:

```bash
pip install certifi
```

## Windows and non-UTF-8 characters

Windows uses ASCII as the default encoding, but the CLI requires UTF-8. Before running commands such as `neoload report` on Windows, set the environment variable:

```bat
set PYTHONUTF8=1
```

For more information, see [the Windows UTF-8 mode docs](https://docs.python.org/3/using/windows.html#utf-8-mode) and [the os module docs](https://docs.python.org/3/library/os.html#utf8-mode). Starting with Python 3.15, this is no longer necessary; see [PEP 686 – Make UTF-8 mode default](https://peps.python.org/pep-0686/).
