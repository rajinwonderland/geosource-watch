# Starter sources

This page describes the sources shipped in `config/sources.yaml` and pinned by `baselines/sources.baseline.json`.

## Catalog

| id | Provider | Kind | Endpoint role |
| --- | --- | --- | --- |
| `fema-nfhl-flood-hazard-zones` | FEMA | `arcgis_layer` | Flood Hazard Zones attributes and geometry from the public NFHLWMS service |
| `fema-openfema-disaster-declarations` | FEMA | `openfema` | OpenFEMA Disaster Declarations Summaries field inventory |
| `nifc-wfigs-current-perimeters` | NIFC | `arcgis_layer` | WFIGS current interagency fire perimeters |
| `epa-regions` | EPA | `arcgis_layer` | EPA administrative region polygons |
| `nrel-afdc-stations` | NREL | `nrel_afdc` | Alternative Fuel Data Center station export columns |

## FEMA flood hazard zones

- Config id: `fema-nfhl-flood-hazard-zones`
- URL: `https://hazards.fema.gov/arcgis/rest/services/public/NFHLWMS/MapServer/28`
- Why this URL: the older NFHL MapServer layer path is flaky from some networks. NFHLWMS exposes the same Flood Hazard Zones layer with a more reliable metadata response.
- What matters for consumers: flood zone attributes, polygon geometry, and CRS.

## FEMA OpenFEMA disaster declarations

- Config id: `fema-openfema-disaster-declarations`
- URL: `https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries`
- What matters for consumers: declaration identifiers, dates, program flags, and geography fields inferred from a sample record.

## NIFC WFIGS current perimeters

- Config id: `nifc-wfigs-current-perimeters`
- URL: `https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/WFIGS_Interagency_Perimeters_Current/FeatureServer/0`
- What matters for consumers: incident attributes, perimeter geometry, and stable join keys used by wildfire pipelines.
- Extra signal: ArcGIS Online item status when the layer exposes `serviceItemId`.

## EPA regions

- Config id: `epa-regions`
- URL: `https://geopub.epa.gov/arcgis/rest/services/OW/EligibleAreasEPAregions/MapServer/1`
- What matters for consumers: region id attribute, polygon geometry, and CRS.

## NREL Alternative Fuel Data Center stations

- Config id: `nrel-afdc-stations`
- URL: `https://developer.nlr.gov/api/alt-fuel-stations/v1.csv`
- Auth: public `DEMO_KEY` by default, or `AFDC_API_KEY` when set
- What matters for consumers: CSV column names used by station locator imports

## Changing the starter set

1. Edit `config/sources.yaml`.
2. Follow [adding-a-source.md](adding-a-source.md).
3. Refresh and review the baseline.
4. Update this page if the starter catalog itself changed.
