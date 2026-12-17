# Configuration

GeoSource Watch has two configuration artifacts:

1. `config/sources.yaml` lists what to watch
2. `baselines/sources.baseline.json` stores the reviewed schema snapshot

Keep them in the same repository as the consumers that depend on those feeds when possible. That makes drift review land next to the code that must change.

## Source config

Supported formats:

- YAML: `.yaml` or `.yml` (requires PyYAML)
- JSON: `.json`

Shape:

```yaml
sources:
  - id: nifc-wfigs-current-perimeters
    provider: NIFC
    kind: arcgis_layer
    url: https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Interagency_Perimeters_Current/FeatureServer/0
    notes: WFIGS current interagency fire perimeters
```

### Required fields

| Field | Description |
| --- | --- |
| `id` | Stable unique id used in reports and the baseline map key |
| `provider` | Human label such as `FEMA`, `NIFC`, `EPA`, or `NREL` |
| `kind` | Collector kind. See below. |
| `url` | Public metadata or sample endpoint |

### Optional fields

| Field | Description |
| --- | --- |
| `notes` | Why this feed matters. Useful for the next reviewer. |
| `headers` | Extra HTTP headers as a string map |
| `api_key` | Only for `nrel_afdc`. Prefer `AFDC_API_KEY` in the environment instead of committing keys. |

### Supported kinds

#### `arcgis_layer`

Use a MapServer or FeatureServer **layer** URL, not only the service root.

Good:

```text
https://example.arcgis.com/.../FeatureServer/0
https://hazards.fema.gov/arcgis/rest/services/public/NFHLWMS/MapServer/28
```

The collector requests `f=json`, then stores:

- field name, type, alias, length, nullable
- geometry type
- spatial reference
- description and ArcGIS Online content status when available

#### `openfema`

Use an OpenFEMA entity URL such as:

```text
https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries
```

The collector requests one record with metadata enabled and infers field types from the sample JSON values.

#### `nrel_afdc`

Use the Alternative Fuel Data Center CSV export:

```text
https://developer.nlr.gov/api/alt-fuel-stations/v1.csv
```

The collector treats CSV headers as the schema. It uses `DEMO_KEY` unless `AFDC_API_KEY` or `api_key` is set.

### Starter sources

The repository ships these ids in `config/sources.yaml`:

| id | provider | kind |
| --- | --- | --- |
| `fema-nfhl-flood-hazard-zones` | FEMA | `arcgis_layer` |
| `fema-openfema-disaster-declarations` | FEMA | `openfema` |
| `nifc-wfigs-current-perimeters` | NIFC | `arcgis_layer` |
| `epa-regions` | EPA | `arcgis_layer` |
| `nrel-afdc-stations` | NREL | `nrel_afdc` |

## Baseline document

Create or refresh with:

```bash
python -m geosource_watch snapshot \
  --config config/sources.yaml \
  --out baselines/sources.baseline.json
```

Top-level shape:

```json
{
  "version": 1,
  "generated_at": "2026-12-17T20:07:21Z",
  "sources": {
    "epa-regions": {
      "id": "epa-regions",
      "provider": "EPA",
      "kind": "arcgis_layer",
      "url": "https://geopub.epa.gov/...",
      "fetched_at": "2026-12-17T20:07:20Z",
      "name": "EPA Regions",
      "geometry_type": "esriGeometryPolygon",
      "spatial_reference": {
        "wkid": 102100,
        "latestWkid": 3857
      },
      "fields": [
        {
          "name": "REGION",
          "type": "esriFieldTypeSmallInteger",
          "alias": "Region",
          "nullable": true
        }
      ],
      "lifecycle": {
        "content_status": null,
        "description": "...",
        "signals": []
      },
      "extras": {},
      "error": null
    }
  }
}
```

### Baseline rules

- Treat the baseline as reviewed contract state, not as a cache.
- Do not commit a baseline that still contains fetch errors unless you intentionally passed `--include-errors`.
- Commit config and baseline together when a source is added, removed, or intentionally accepted after migration.
- Prefer one baseline file per repo unless you have a clear split by team or environment.

## Environment variables

| Variable | Used by | Purpose |
| --- | --- | --- |
| `AFDC_API_KEY` | `nrel_afdc` collector | NREL Alternative Fuel Data Center API key |
| `GITHUB_STEP_SUMMARY` | `check` | When set, markdown is appended for the Actions job summary |

## Validation behavior

Config loading fails fast when:

- the file extension is unsupported
- `sources` is missing or not a list
- a source is missing `id`, `provider`, `kind`, or `url`
- two sources share the same `id`

Unknown kinds fail when collection starts.
