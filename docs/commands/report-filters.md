# Report and result filters

The `--filter` option of [`report`](report.md) and of [`test-results ls`](test-results.md).

## `report --filter`

Filters are `key=value` pairs separated by `;`. A filter without `=` is rejected.

| Key | Value | Effect |
|---|---|---|
| `timespan` | `[Time]-[Time]` | Statistics computed on a part of the test only. Each `[Time]` is a duration (`5m`, `1h30m`) or a percentage of the test duration (`15%`). Omit the end to go to the end of the test, omit the start to begin at the start of the test. |
| `elements` | `A\|B\|…` | Only these transactions or requests: pipe-separated element GUIDs, full names, partial names, or Python regular expressions. A partial name matches the element name, its user path or its parent element. |
| `result` | `A\|B\|…` | For `--type trends`: the results to compare. Result IDs, `cur`, or a relative count such as `-5` (the 5 previous results) or `+2`. |
| `include` | `a,b,…` | Retrieve only these data components (comma-separated). |
| `exclude` | `a,b,…` | Retrieve all the data components except these. |

Data components: `summary` (always retrieved), `statistics`, `slas`, `events`, `transactions`, `all_requests`, `ext_data`, `monitors`, `controller_points`.

```bash
# From 5 minutes after the start to 95% of the test
neoload report --template builtin:transactions-csv --filter "timespan=5m-95%" cur

# The first 15% of the test, or everything up to 90%
neoload report --template builtin:transactions-csv --filter "timespan=15%" cur
neoload report --template builtin:transactions-csv --filter "timespan=-90%" cur

# Only the elements matching Login
neoload report --template builtin:transactions-csv --filter "elements=Login" cur

# Both: AddToCart elements, from half of the test to almost the end
neoload report --template builtin:transactions-csv --filter "timespan=50%-95%;elements=AddToCart" cur

# Everything but the monitors, to reduce the number of API calls
neoload report --out-file data.json --filter "exclude=monitors" cur
```

## `test-results ls --filter`

Filters are `field=value` pairs on the fields of the results, separated by `;` or by `|` (not both in the same filter). The most used fields are `name`, `scenario`, `project` and `status`; `project`, `status`, `author` and `sort` are passed to the NeoLoad Web API, the others are applied by the CLI.

```bash
neoload test-results --filter "project=MyProject;scenario=fullTest" ls
neoload test-results --filter "status=TERMINATED|qualityStatus=FAILED" ls
```
