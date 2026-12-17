# Architecture

GeoSource Watch is a small Python package wrapped by a composite GitHub Action. The design goal is simple: compare live public metadata against a human-reviewed baseline stored in git.

## Goals

- Catch schema drift before dashboards and ETL jobs fail
- Keep the reviewed baseline under normal PR review
- Support multiple public provider shapes without a heavy dependency stack
- Separate temporary outages from real schema changes

## Non-goals

- Downloading full feature datasets on every run
- Automatically rewriting consumer SQL or layer definitions
- Auto-committing a new baseline from CI
- Authenticated private ArcGIS Enterprise monitoring beyond what a public URL already exposes

## High-level flow

```text
sources.yaml
    |
    | load config
    v
collectors (one per kind)
    |
    | SourceSnapshot per source
    v
+-----------+     reviewed      +------------------+
|  check    | <--------------- | baseline JSON    |
+-----------+                  +------------------+
    |
    | list[Change]
    v
markdown summary + JSON report + exit code
```

`snapshot` stops after collection and writes the baseline. `check` collects again, diffs against the baseline, then reports.

## Package layout

```text
src/geosource_watch/
  cli.py              argparse entrypoints for snapshot and check
  config.py           YAML and JSON source loading
  collectors/         provider-specific metadata fetchers
  compare.py          baseline vs current diff logic
  lifecycle.py        deprecation language detection
  models.py           FieldSpec, SourceSnapshot, Change, BaselineDocument
  report.py           markdown and JSON report rendering
  http.py             shared HTTP client with retries
```

## Collectors

Each source in config has a `kind`. The collector registry maps that kind to a function that returns a `SourceSnapshot`.

| Kind | Module | Metadata strategy |
| --- | --- | --- |
| `arcgis_layer` | `collectors/arcgis.py` | Layer `?f=json` fields, geometry type, spatial reference, description. Also reads ArcGIS Online item status when `serviceItemId` is present. |
| `openfema` | `collectors/openfema.py` | Requests one record with metadata enabled and infers field names and JSON types from the sample object. |
| `nrel_afdc` | `collectors/nrel_afdc.py` | Reads the Alternative Fuel Data Center CSV header as the field list. |

Collectors never need write access to the source. They only need read access to a stable public metadata endpoint.

### What a snapshot stores

A `SourceSnapshot` captures:

- identity: `id`, `provider`, `kind`, `url`
- timing: `fetched_at`
- schema: `fields`, `geometry_type`, `spatial_reference`
- lifecycle: description text, content status, deprecation signals
- optional extras from the provider
- `error` when the source could not be fetched

Field specs keep name, type, alias, length, and nullable when the provider exposes them.

## Compare engine

`compare.py` diffs baseline sources against current sources.

Per source it can emit:

- field removals, additions, type changes, and alias changes
- rename candidates when a removed field and an added field share type and similar names or aliases
- geometry type and spatial reference changes
- new deprecation signals
- availability errors when the live fetch failed

Across the whole run it can also emit:

- `source_new` when config has a source the baseline does not know yet
- `source_removed` when the baseline has a source that config no longer lists

Rename detection is conservative. It is a review signal, not an automatic rewrite.

## Reporting and exit codes

`check` always prints a markdown summary. In GitHub Actions it also appends to `$GITHUB_STEP_SUMMARY` when that environment variable is set.

Optional `--report-json` writes a machine-readable payload with counts and the full change list.

Exit behavior depends on `--fail-on`:

- `breaking` fails on `breaking` or `error`
- `warning` also fails on `warning`
- `none` always exits `0` after reporting

## GitHub Action wrapper

`action.yml` is a composite Action. It:

1. Sets up Python 3.12
2. Installs this package from the Action checkout
3. Runs `python -m geosource_watch check` in the caller working directory

The Action does not mutate the baseline. That keeps schema acceptance under normal code review.

## Reliability choices

- HTTP requests retry on connection failures and selected 5xx or rate-limit statuses
- Availability failures are classified as `error`, not as schema drift
- FEMA flood zones use the public NFHLWMS endpoint because the older NFHL MapServer layer URL is flaky from some networks

## Extension points

To support a new provider shape:

1. Add a collector module that returns `SourceSnapshot`
2. Register it in `collectors/__init__.py`
3. Document the kind in [configuration.md](configuration.md) and [adding-a-source.md](adding-a-source.md)
4. Add offline tests with mocked HTTP responses

Keep collectors focused on metadata. If a feed needs a full download to discover schema, prefer a documented schema endpoint or a tiny sample export instead.
