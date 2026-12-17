# GitHub Action guide

GeoSource Watch ships as a composite Action in `action.yml`. The Action installs the Python package from the Action repository, then runs `check` against files in the caller repository.

## What the Action does

1. Sets up Python 3.12
2. Installs runtime dependencies from `requirements.txt`
3. Installs the local `geosource-watch` package
4. Runs:

```bash
python -m geosource_watch check \
  --config <config> \
  --baseline <baseline> \
  --fail-on <fail-on> \
  --report-json <report-json>
```

If `$GITHUB_STEP_SUMMARY` is present, the markdown summary is appended automatically.

The Action never updates `baselines/`. Accepted schema changes stay under PR review.

## Minimal workflow

```yaml
name: GeoSource Watch

on:
  schedule:
    - cron: "0 14 * * 1"
  workflow_dispatch:

permissions:
  contents: read

jobs:
  watch:
    runs-on: ubuntu-latest
    steps:
      - name: Check out repository
        uses: actions/checkout@v4

      - name: Run GeoSource Watch
        uses: ./
        with:
          config: config/sources.yaml
          baseline: baselines/sources.baseline.json
          fail-on: breaking
          report-json: geosource-watch-report.json
```

Use `uses: ./` inside this repository. In another repository, point `uses` at the published GeoSource Watch repo and ref.

## Inputs

| Input | Required | Default | Description |
| --- | --- | --- | --- |
| `config` | no | `config/sources.yaml` | Path to the source list, relative to `working-directory` |
| `baseline` | no | `baselines/sources.baseline.json` | Path to the reviewed baseline |
| `fail-on` | no | `breaking` | `breaking`, `warning`, or `none` |
| `report-json` | no | `geosource-watch-report.json` | Path for the JSON report |
| `working-directory` | no | `.` | Directory that contains the config and baseline |

## Secrets and environment

| Name | Required | Purpose |
| --- | --- | --- |
| `AFDC_API_KEY` | no | Replaces the public NREL `DEMO_KEY` for Alternative Fuel Data Center requests |

Example:

```yaml
- name: Run GeoSource Watch
  uses: ./
  env:
    AFDC_API_KEY: ${{ secrets.AFDC_API_KEY }}
  with:
    config: config/sources.yaml
    baseline: baselines/sources.baseline.json
```

No other secrets are required for the starter FEMA, NIFC, and EPA sources.

## Recommended schedule

Weekly is a good default for public feeds that change occasionally:

```yaml
on:
  schedule:
    - cron: "0 14 * * 1"
  workflow_dispatch:
```

Also trigger on config or baseline edits so reviewers see the same check that production will run:

```yaml
on:
  push:
    paths:
      - "config/**"
      - "baselines/**"
      - "src/**"
      - "action.yml"
```

This repository uses that pattern in `.github/workflows/watch.yml`.

## Artifacts and summaries

Upload the JSON report even when the job fails:

```yaml
- name: Upload drift report
  if: always()
  uses: actions/upload-artifact@v4
  with:
    name: geosource-watch-report
    path: geosource-watch-report.json
    if-no-files-found: ignore
```

The markdown summary appears on the Actions run summary page through `$GITHUB_STEP_SUMMARY`.

## Permissions

The default watch workflow only needs:

```yaml
permissions:
  contents: read
```

Do not grant contents write just to refresh baselines from CI. Baseline acceptance should stay a human reviewed commit.

## Using the Action from another repository

1. Publish or tag this repository.
2. Copy or create `config/sources.yaml` and a reviewed baseline in the consumer repo.
3. Call the Action with the published ref:

```yaml
- uses: OWNER/geosource-watch@v1
  with:
    config: config/sources.yaml
    baseline: baselines/sources.baseline.json
```

4. Keep baseline updates in the consumer repository, next to the pipelines that depend on those fields.

## Failure handling in CI

| Result | Likely meaning | Next step |
| --- | --- | --- |
| Job failed with `breaking` rows | Schema drift | Follow [change-kinds.md](change-kinds.md) and [migration-playbook.md](migration-playbook.md) |
| Job failed with `error` rows | Source unavailable | Retry, then follow [troubleshooting.md](troubleshooting.md) |
| Job passed with `info` or `warning` | Non-blocking change | Review and decide whether to tighten `--fail-on` |

If you want a scheduled soft audit that never fails the workflow, set `fail-on: none` and still upload the report artifact.
