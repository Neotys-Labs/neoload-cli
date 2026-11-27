# neoload report

Build CSV, JSON or custom reports from test results with Jinja templates.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: report
    :prog_name: neoload report
    :style: table
    :depth: 2

## Examples

```bash
# Transactions of a result as CSV
neoload report --template builtin:transactions-csv --out-file transactions.csv "MyTest #12"

# Keep the data once, render several templates from it
neoload report --out-file data.json cur
neoload report --json-in data.json --template my-report.j2 --out-file report.html

# From halfway through the test to almost the end, only the elements matching AddToCart
neoload report --template builtin:transactions-csv --filter "timespan=50%-95%;elements=AddToCart" cur

# Several elements: pipe-delimited GUIDs, names, partial names or regular expressions
neoload report --template builtin:transactions-csv --filter "elements=Login|Checkout" cur
```

## Details

- Built-in templates: `builtin:transactions-csv`, `builtin:transactions-json`. Any other value is the path of a `.j2` file.
- `--filter` combines `timespan`, `elements`, `result`, `include` and `exclude`. `timespan=[Time]-[Time]`: each `[Time]` is a duration (`5m`) or a percentage of the test; omit one side to go from the start or to the end. Separate filters with `;`.
- `--type trends` compiles data across several results.
- `neoload report` without arguments prints the templates, examples and filters.
- `test-results` answers direct operational queries on the high-level API data; `report` exports and transforms the data of one or several results into a correlated model, through templates.
- Without `--template`, `--out-file` writes all the data of the result in the standard JSON model; render it later with `--json-in` and as many templates as needed. Built-in templates use a reduced data model and are faster.
- **Large result sets** (several hundred transactions, several load generators, several hours) are slow, up to hours, and can fail. `report` makes 2 API calls per transaction and 1 per monitor, up to 10 in parallel (`NL_MAX_WORKERS`). On NeoLoad Web SaaS, the rate limit of 300 calls per minute can be reached; the CLI then slows down. `--filter "exclude=monitors"` or `include=` reduce the calls; `--debug` shows them.

Full syntax: [Report and result filters](report-filters.md).
