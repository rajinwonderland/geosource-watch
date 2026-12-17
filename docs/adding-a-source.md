# Adding a source

This guide walks through onboarding a new public geospatial or government feed end to end.

## Before you start

A good watch target has:

- a stable public metadata endpoint
- a schema that consumers actually depend on
- an owner or team who will respond when the check fails

Prefer metadata over full downloads:

- ArcGIS layer `?f=json`
- OpenFEMA entity URLs
- documented CSV or JSON sample exports with stable headers or keys

Avoid endpoints that require interactive login, rotate daily without a schema contract, or only expose tiles with no attribute metadata.

## Step 1: Choose the collector kind

| If the feed looks like | Use kind |
| --- | --- |
| ArcGIS MapServer or FeatureServer layer | `arcgis_layer` |
| OpenFEMA API entity | `openfema` |
| NREL Alternative Fuel Data Center CSV export | `nrel_afdc` |

If none of those fit, add a new collector. See [architecture.md](architecture.md).

## Step 2: Verify the endpoint manually

### ArcGIS layer

```bash
curl -fsSL "https://example.gov/arcgis/rest/services/Example/MapServer/0?f=json" | python -m json.tool | less
```

Confirm:

- `fields` is present
- `geometryType` matches expectations
- `extent.spatialReference` or equivalent CRS metadata is present
- description text does not already say the layer is retired

### OpenFEMA

```bash
curl -fsSL "https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries?\$top=1" | python -m json.tool | less
```

Confirm the entity name and sample attributes look stable.

### NREL AFDC

```bash
curl -fsSL "https://developer.nlr.gov/api/alt-fuel-stations/v1.csv?limit=1&api_key=DEMO_KEY" | head
```

Confirm the header row is the schema you want to pin.

## Step 3: Add the config entry

Edit `config/sources.yaml`:

```yaml
  - id: epa-regions
    provider: EPA
    kind: arcgis_layer
    url: https://geopub.epa.gov/arcgis/rest/services/OW/EligibleAreasEPAregions/MapServer/1
    notes: EPA region polygons used by regional reporting dashboards
```

Rules for `id`:

- keep it lowercase and stable
- include provider and dataset intent
- never reuse an old id for a different feed

Put real context in `notes`. The next reviewer should understand why the source matters without digging through chat history.

## Step 4: Snapshot and review

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json
```

Review the baseline diff carefully:

- field names and types
- geometry type
- spatial reference
- lifecycle description and signals

If the snapshot skipped your source because of a fetch error, fix the URL or network issue first. Do not commit an empty or errored acceptance state.

## Step 5: Prove the check path

```bash
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on breaking \
  --report-json /tmp/geosource-watch-report.json
```

Expected result for a newly accepted source with no drift:

- `0` changes
- exit code `0`

## Step 6: Commit and wire CI

Commit:

- `config/sources.yaml`
- `baselines/sources.baseline.json`

If the consumer repo uses the Action, make sure the workflow points at those paths. See [github-action.md](github-action.md).

## Step 7: Document consumer impact

In the PR description, note:

- which pipelines or layers depend on the feed
- which fields are load bearing
- who should be notified when the check fails

You can keep that in the source `notes` field for durable context.

## Updating an existing source URL

Sometimes the schema is the same but the provider moved the endpoint. Example: FEMA NFHL layer availability moved from the older NFHL MapServer URL to NFHLWMS.

Process:

1. Update `url` and `notes` in config.
2. Run `snapshot`.
3. Confirm the field list is still acceptable.
4. Run `check`.
5. Commit config and baseline together.

If the field list also changed, treat it as a migration. Follow [migration-playbook.md](migration-playbook.md).

## Removing a source

1. Remove consumer dependencies first.
2. Delete the config entry.
3. Refresh the baseline so the source disappears from `sources`.
4. Commit both changes together.

If you remove config without refreshing the baseline, `check` reports `source_removed`.

## Checklist

- [ ] Endpoint verified manually
- [ ] Stable unique `id`
- [ ] Correct `kind`
- [ ] Useful `notes`
- [ ] Snapshot succeeded without fetch errors
- [ ] Baseline diff reviewed
- [ ] Local `check` passes
- [ ] Config and baseline committed together
- [ ] CI workflow path still correct
