# Troubleshooting

Use this page when `check` fails for reasons that do not look like a clean schema migration.

## Quick diagnosis

| Symptom | Likely cause | First move |
| --- | --- | --- |
| `source_unavailable` for one source | Provider outage, TLS reset, or bad URL | Retry, then open the URL in a browser or with `curl` |
| Every source fails | Local network, proxy, or DNS issue | Check general HTTPS access |
| Only NREL fails | API key quota or missing key | Set `AFDC_API_KEY` or retry later |
| Job fails with no schema rows | Availability classified as `error` | Inspect the summary table severity column |
| Baseline write missing a source | `snapshot` skipped a failed fetch | Fix the fetch, then snapshot again |

## FEMA NFHL availability errors

`hazards.fema.gov` can reset connections from some networks. The starter config uses the public NFHLWMS Flood Hazard Zones layer for that reason:

```text
https://hazards.fema.gov/arcgis/rest/services/public/NFHLWMS/MapServer/28
```

If you still see intermittent failures:

1. Re-run the check. The HTTP client retries transient connection and 5xx failures.
2. Confirm the service root responds:

```bash
curl -I "https://hazards.fema.gov/arcgis/rest/services/public/NFHLWMS/MapServer?f=json"
```

3. Confirm the layer metadata responds:

```bash
curl -I "https://hazards.fema.gov/arcgis/rest/services/public/NFHLWMS/MapServer/28?f=json"
```

4. Do not accept a failed fetch into the baseline.

If the provider moves the layer again, update `url` in `config/sources.yaml`, verify the field list, then refresh the baseline.

## NIFC or ArcGIS Online item lookup issues

The ArcGIS collector can enrich a layer with ArcGIS Online item metadata when `serviceItemId` is present. If that secondary lookup fails, collection still succeeds with layer metadata alone.

If the layer itself fails:

1. Open the FeatureServer layer URL with `?f=json`.
2. Confirm the org has not replaced the view layer.
3. Update the URL and notes in config if the authoritative item moved.
4. Snapshot only after the new schema is reviewed.

## OpenFEMA sample inference surprises

OpenFEMA field types are inferred from one sample record. That means:

- a field that is `null` in the sample is stored as type `null`
- a field absent from the sample will not appear until a later sample includes it

If OpenFEMA noise becomes a problem:

- prefer a more stable metadata document if FEMA publishes one for that entity
- review OpenFEMA findings before treating every type flip as a migration

## NREL Alternative Fuel Data Center failures

The starter source uses:

```text
https://developer.nlr.gov/api/alt-fuel-stations/v1.csv
```

Common issues:

- `DEMO_KEY` rate limits during busy periods
- missing or invalid `AFDC_API_KEY`
- CSV shape changed and the report correctly shows added or removed columns

Set a real key in local shells or Actions:

```bash
export AFDC_API_KEY=your_key
```

```yaml
env:
  AFDC_API_KEY: ${{ secrets.AFDC_API_KEY }}
```

## Baseline and config mismatches

### `source_new`

You added a source to config but have not snapshotted it yet.

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json
```

Review the diff, then commit both files.

### `source_removed`

Config no longer lists a source that still exists in the baseline. Either restore the config entry or accept the removal and refresh the baseline.

### Duplicate source ids

Config loading fails if two sources share an `id`. Keep ids stable and unique.

## Local install problems

### `PyYAML is required`

Install runtime deps:

```bash
pip install -e .
```

Or install requirements directly:

```bash
pip install -r requirements.txt
```

### Module not found

Run from an environment where the package is installed editable:

```bash
pip install -e ".[dev]"
python -m geosource_watch check --help
```

### Tests fail offline

Unit tests mock HTTP and should not need network access:

```bash
pytest -q
```

If a test needs network, that is a bug. Prefer fixtures and monkeypatched collectors.

## Interpreting exit code 1

`check` exits `1` when findings meet the fail threshold. That includes:

- schema `breaking` changes under the default settings
- availability `error` findings under the default settings
- `warning` findings when you passed `--fail-on warning`

To inspect without failing a script:

```bash
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on none \
  --report-json /tmp/geosource-watch-report.json
echo $?
```

## Still stuck

1. Capture the markdown summary and JSON report.
2. Note the exact source id and URL.
3. Try a manual `curl` or browser fetch of the metadata endpoint.
4. Compare the live field list to the baseline entry for that source.
5. If the provider schema truly changed, follow [change-kinds.md](change-kinds.md) and [migration-playbook.md](migration-playbook.md).
