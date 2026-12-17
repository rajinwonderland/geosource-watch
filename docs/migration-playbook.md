# Migration playbook

This playbook turns GeoSource Watch findings into consumer work. It is based on the same patterns that show up in HIFLD catalog republishes and NIFC wildfire perimeter pipeline breaks.

## When to use this playbook

Use it when `check` reports one or more of:

- `field_removed`
- `field_type_changed`
- `field_rename_candidate`
- `geometry_type_changed`
- `spatial_reference_changed`
- `deprecation_notice`
- `source_removed`

Do not use it as the first response to `source_unavailable`. Retry and follow [troubleshooting.md](troubleshooting.md) first.

## Operating principles

1. The reviewed baseline is the contract you already accepted.
2. A green map tile does not mean joins and ETL still work.
3. Rename candidates need human confirmation.
4. Update consumers and the baseline in the same change set.
5. Keep availability issues out of the schema migration queue.

## Standard response workflow

### 1. Capture the finding

Save:

- the Actions summary or local markdown output
- the JSON report if you generated one
- the source id, provider, and change kind

### 2. Identify load-bearing consumers

Look for:

- SQL views and dbt models
- GeoJSON or Feature Service ETL jobs
- dashboard filters and joins
- validation schemas and typed clients
- stored field allow lists

Ask one question per field: what breaks if this name or type disappears tomorrow.

### 3. Classify the change

| Finding | Classification |
| --- | --- |
| removed field with no similar addition | hard drop |
| removed field plus similar addition | likely rename |
| same name, new type | type migration |
| geometry or CRS change | spatial contract change |
| deprecation language | upcoming cutover |
| source removed from config | intentional retirement or misconfig |

See [change-kinds.md](change-kinds.md) for severity details.

### 4. Implement the consumer change

Prefer additive transitions when the provider still emits both old and new fields for a while.

If the provider already cut over:

1. Update reads to the new field or type.
2. Backfill or rebuild derived tables if needed.
3. Update tests and sample fixtures.
4. Deploy or merge the consumer change.

### 5. Refresh the reviewed baseline

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json
```

Review the baseline diff. It should match the migration you just accepted, nothing more.

### 6. Re-run the check

```bash
python -m geosource_watch check \
  --config config/sources.yaml \
  --baseline baselines/sources.baseline.json \
  --fail-on breaking
```

The migration is done when consumers are updated and the check is clean.

## Example: HIFLD style rename

HIFLD style catalogs often shorten or normalize attribute names during republishing.

Baseline field:

```text
SUB_NAME (esriFieldTypeString)
```

Live field:

```text
SUBNAME (esriFieldTypeString)
```

GeoSource Watch should emit `field_rename_candidate`, not a silent pass.

Response:

1. Confirm the alias or sample values still represent the same attribute.
2. Update joins and selects from `SUB_NAME` to `SUBNAME`.
3. Search for the old name in SQL, Python, and Layer files.
4. Snapshot the new schema only after consumers are updated.

Why this matters: visual QA can still show labels while automated joins fail on the old column name.

## Example: NIFC perimeter identifier drift

Wildfire perimeter pipelines often join on IRWIN or incident identifiers.

Baseline fields might include:

```text
attr_IncidentName
poly_IRWINID
```

A republished layer might keep the incident name and replace the IRWIN id with another unique fire identifier.

Symptoms in production:

- the perimeter still draws
- incident joins return null
- enrichment jobs look healthy because geometry counts did not drop

Response:

1. Treat `field_removed` for `poly_IRWINID` as breaking even if the map looks fine.
2. Identify the replacement identifier from the added fields and provider docs.
3. Update join keys and uniqueness checks.
4. Rebuild dependent incident feature tables if historical linkage matters.
5. Refresh the baseline after the cutover.

## Example: CRS or geometry shift

A layer that moves from geographic WGS84 to Web Mercator can break:

- bounding box filters
- distance calculations that assumed degrees
- unit tests with hard-coded coordinates

A geometry type change from polygon to polyline breaks area calculations and fill symbology.

Response:

1. Update projection handling explicitly. Do not rely on accidental viewer reprojection.
2. Refresh golden files and fixture geometries.
3. Re-validate spatial joins and measures.
4. Then snapshot the new spatial contract.

## Example: deprecation notice before hard cutover

If lifecycle text starts saying a service is deprecated or replaced by another endpoint:

1. Add the replacement source to config early.
2. Snapshot both old and new sources.
3. Dual-run consumers where possible.
4. Remove the old source only after cutover.
5. Refresh the baseline so the retired source leaves the contract.

This is cheaper than waiting for `source_unavailable` on release day.

## Recommended operating model

- Schedule the Action weekly.
- Require a human reviewed baseline update.
- Fail CI on breaking changes for repos that depend on the feed.
- Keep source notes in `config/sources.yaml` so the next person knows why the feed matters.
- Store the JSON report as a CI artifact for later comparison.

## PR checklist for a migration

- [ ] Finding classified with change kind and severity
- [ ] Consumers updated or intentionally unchanged with rationale
- [ ] Tests or sample queries cover the new field, type, or CRS
- [ ] Baseline refreshed from a successful snapshot
- [ ] Local or CI `check` is clean
- [ ] Source notes updated if ownership or purpose changed
