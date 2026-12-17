# GeoSource Watch

GeoSource Watch is a GitHub Action and local CLI that watches public geospatial and government data sources for schema changes and deprecations.

It turns the kind of HIFLD and NIFC migration work that usually shows up as a broken join into a reusable check anyone can schedule. You keep a reviewed baseline in git. The tool fetches live metadata on a schedule and fails when the schema drifts in a way that can break consumers.

## Why it exists

Public FEMA, NIFC, EPA, and NREL feeds rarely publish a clean breaking-change notice. The first signal is often a dashboard that stops joining, an ETL job that writes nulls, or a silent CRS shift.

GeoSource Watch makes that drift visible before production feels it:

1. Capture the schema you already depend on.
2. Compare live metadata against that reviewed snapshot.
3. Open a job summary and JSON report when something moves.
4. Update consumers and the baseline in the same change set.

## What ships today

Starter sources cover:

| Source id | Provider | Kind | What is watched |
| --- | --- | --- | --- |
| `fema-nfhl-flood-hazard-zones` | FEMA | `arcgis_layer` | NFHLWMS Flood Hazard Zones attributes, geometry, and CRS |
| `fema-openfema-disaster-declarations` | FEMA | `openfema` | OpenFEMA Disaster Declarations Summaries field set |
| `nifc-wfigs-current-perimeters` | NIFC | `arcgis_layer` | WFIGS current interagency fire perimeters |
| `epa-regions` | EPA | `arcgis_layer` | EPA region polygons |
| `nrel-afdc-stations` | NREL | `nrel_afdc` | Alternative Fuel Data Center station CSV columns |

Detected changes include removed and added fields, type changes, likely renames, geometry and spatial reference changes, deprecation language, and temporary outages.

## Quick start

Requirements:

- Python 3.10 or newer
- Network access to the public source endpoints

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Create or refresh a reviewed baseline
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json

# Compare live metadata to the baseline
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on breaking \
  --report-json geosource-watch-report.json
```

Commit the baseline only after you review it. The Action never writes a new baseline for you.

Expected healthy output:

```text
## GeoSource Watch

Found **0** change(s): 0 breaking, 0 warning, 0 info, 0 availability.

No schema drift detected against the reviewed baseline.
```

## Use as a GitHub Action

In this repository:

```yaml
name: GeoSource Watch

on:
  schedule:
    - cron: "0 14 * * 1"
  workflow_dispatch:

jobs:
  watch:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./
        with:
          config: config/sources.yaml
          baseline: baselines/sources.baseline.json
          fail-on: breaking
          report-json: geosource-watch-report.json
```

In another repository, point `uses` at this repo and a published ref once the Action is tagged.

This repository already runs the Action against its starter sources in `.github/workflows/watch.yml`.

### Action inputs

| Input | Default | Description |
| --- | --- | --- |
| `config` | `config/sources.yaml` | Source list |
| `baseline` | `baselines/sources.baseline.json` | Reviewed snapshot |
| `fail-on` | `breaking` | `breaking`, `warning`, or `none` |
| `report-json` | `geosource-watch-report.json` | Machine readable report path |
| `working-directory` | `.` | Directory that contains the config and baseline |

Set `AFDC_API_KEY` in the job environment if you do not want to use the public NREL `DEMO_KEY`.

For deeper Action setup, scheduling, and artifact handling, see [docs/github-action.md](docs/github-action.md).

## CLI overview

```bash
# Write a reviewed baseline from live metadata
python -m geosource_watch snapshot --config CONFIG --out BASELINE

# Diff live metadata against a reviewed baseline
python -m geosource_watch check --config CONFIG --baseline BASELINE [--fail-on breaking|warning|none]
```

Full flag and exit-code details live in [docs/cli-reference.md](docs/cli-reference.md).

## Severity model

| Severity | Examples | Default CI behavior |
| --- | --- | --- |
| `breaking` | removed field, type change, CRS change, deprecation notice | fails |
| `warning` | possible rename | passes unless `fail-on: warning` |
| `info` | added field, alias change, new source | passes |
| `error` | temporary source outage | fails with `fail-on: breaking` |

See [docs/change-kinds.md](docs/change-kinds.md) for every change kind and how to respond.

## How the baseline workflow works

```text
config/sources.yaml
        |
        v
   live collectors  -----> current source snapshots
        |
        +---- snapshot ----> baselines/sources.baseline.json  (reviewed, committed)
        |
        +---- check -------> markdown summary + JSON report
                                |
                                +--> fail job when severity threshold is met
```

Important operating rule: treat baseline updates like migration PRs. Update consumers first or in the same change set, then refresh the baseline.

## Project layout

```text
action.yml                 Composite GitHub Action
config/sources.yaml        Starter FEMA, NIFC, EPA, and NREL sources
baselines/                 Reviewed metadata snapshots
src/geosource_watch/       Collectors, compare engine, CLI
docs/                      Architecture, config, Action, and ops docs
tests/                     Offline unit tests, including HIFLD and NIFC examples
```

## Documentation

| Doc | Audience | Contents |
| --- | --- | --- |
| [docs/README.md](docs/README.md) | Everyone | Documentation index |
| [docs/architecture.md](docs/architecture.md) | Maintainers | Collectors, compare flow, design choices |
| [docs/configuration.md](docs/configuration.md) | Operators | Source config and baseline schema |
| [docs/cli-reference.md](docs/cli-reference.md) | Operators | CLI flags and exit codes |
| [docs/github-action.md](docs/github-action.md) | CI owners | Action inputs, schedules, secrets |
| [docs/adding-a-source.md](docs/adding-a-source.md) | Contributors | Add and baseline a new feed |
| [docs/sources.md](docs/sources.md) | Operators | Starter FEMA, NIFC, EPA, and NREL source notes |
| [docs/change-kinds.md](docs/change-kinds.md) | Responders | Change kinds and response guidance |
| [docs/migration-playbook.md](docs/migration-playbook.md) | Data engineers | HIFLD and NIFC style migration patterns |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Operators | Flaky endpoints, auth, and common failures |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contributors | Local setup, tests, and doc expectations |

## License

MIT
