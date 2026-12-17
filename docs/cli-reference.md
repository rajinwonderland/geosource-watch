# CLI reference

Install the package, then run it as a module:

```bash
pip install -e .
python -m geosource_watch --help
```

You can also use the console script after install:

```bash
geosource-watch --help
```

## Commands

### `snapshot`

Fetch live metadata and write a baseline JSON document.

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json
```

| Flag | Required | Description |
| --- | --- | --- |
| `--config` | yes | Path to `sources.yaml` or `sources.json` |
| `--out` | yes | Output path for the baseline JSON |
| `--include-errors` | no | Keep sources that failed to fetch in the baseline |

Behavior:

- Prints progress to stderr while scanning each source
- Writes only successful sources by default
- Returns exit code `1` if any source failed and was skipped
- Returns exit code `0` when every configured source was written

Use `--include-errors` only for debugging. A reviewed baseline should not encode an outage as the accepted schema.

### `check`

Compare live metadata against a reviewed baseline.

```bash
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on breaking \
  --report-json geosource-watch-report.json
```

| Flag | Required | Default | Description |
| --- | --- | --- | --- |
| `--config` | yes |  | Source list path |
| `--baseline` | yes |  | Reviewed baseline JSON path |
| `--fail-on` | no | `breaking` | `breaking`, `warning`, or `none` |
| `--report-json` | no | unset | Write a machine-readable report |
| `--summary-md` | no | `$GITHUB_STEP_SUMMARY` when set | Append markdown to this file |

Behavior:

- Fetches every configured source
- Diffs against the baseline
- Prints a markdown summary to stdout
- Appends the same summary to `--summary-md` or `$GITHUB_STEP_SUMMARY`
- Optionally writes JSON to `--report-json`

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success, or changes below the configured fail threshold |
| `1` | One or more changes met the fail threshold, or `snapshot` skipped failed sources |
| `2` | Argument or usage error from argparse |

### `--fail-on` details

| Value | Fails on |
| --- | --- |
| `breaking` | `breaking` and `error` |
| `warning` | `breaking`, `warning`, and `error` |
| `none` | nothing. The report is still written. |

Availability problems use severity `error`. That means a flaky endpoint fails CI under the default `breaking` threshold. See [troubleshooting.md](troubleshooting.md).

## Report formats

### Markdown summary

Example with no drift:

```markdown
## GeoSource Watch

Found **0** change(s): 0 breaking, 0 warning, 0 info, 0 availability.

No schema drift detected against the reviewed baseline.
```

Example with drift:

```markdown
## GeoSource Watch

Found **1** change(s): 1 breaking, 0 warning, 0 info, 0 availability.

| Severity | Provider | Source | Change |
| --- | --- | --- | --- |
| `breaking` | NIFC | `nifc-wfigs-current-perimeters` | Field removed: poly_IRWINID |
```

### JSON report

`--report-json` writes a document like:

```json
{
  "baseline": "baselines/sources.baseline.json",
  "config": "config/sources.yaml",
  "scanned_sources": 5,
  "change_count": 1,
  "counts": {
    "breaking": 1,
    "warning": 0,
    "info": 0,
    "error": 0
  },
  "changes": [
    {
      "source_id": "nifc-wfigs-current-perimeters",
      "provider": "NIFC",
      "kind": "field_removed",
      "severity": "breaking",
      "summary": "Field removed: poly_IRWINID",
      "details": {
        "field": {
          "name": "poly_IRWINID",
          "type": "esriFieldTypeString"
        }
      }
    }
  ]
}
```

## Common local recipes

Refresh the baseline after accepting a migration:

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json
```

Run a non-blocking audit:

```bash
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on none \
  --report-json /tmp/geosource-watch-report.json
```

Fail on rename candidates as well as breaking changes:

```bash
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on warning
```
