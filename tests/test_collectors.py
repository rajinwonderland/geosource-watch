import json

from geosource_watch.collectors.arcgis import collect_arcgis_layer
from geosource_watch.collectors.nrel_afdc import collect_nrel_afdc
from geosource_watch.collectors.openfema import collect_openfema
from geosource_watch.lifecycle import extract_lifecycle


def test_arcgis_collector_parses_fields(monkeypatch):
    payload = {
        "name": "Flood Hazard Zones",
        "geometryType": "esriGeometryPolygon",
        "description": "Authoritative flood zones",
        "extent": {"spatialReference": {"wkid": 4269, "latestWkid": 4269}},
        "fields": [
            {"name": "OBJECTID", "type": "esriFieldTypeOID", "alias": "OBJECTID"},
            {
                "name": "FLD_ZONE",
                "type": "esriFieldTypeString",
                "alias": "Flood Zone",
                "length": 17,
                "nullable": True,
            },
        ],
    }

    monkeypatch.setattr(
        "geosource_watch.collectors.arcgis.fetch_json",
        lambda url, headers=None: payload,
    )

    snapshot = collect_arcgis_layer(
        {
            "id": "fema-nfhl-flood-hazard-zones",
            "provider": "FEMA",
            "kind": "arcgis_layer",
            "url": "https://example.test/nfhl/28",
        }
    )

    assert snapshot.error is None
    assert snapshot.geometry_type == "esriGeometryPolygon"
    assert snapshot.spatial_reference == {"wkid": 4269, "latestWkid": 4269}
    assert [field.name for field in snapshot.fields] == ["OBJECTID", "FLD_ZONE"]


def test_openfema_collector_infers_types(monkeypatch):
    payload = {
        "metadata": {
            "entityname": "DisasterDeclarationsSummaries",
            "version": "v2",
            "url": "/api/open/v2/DisasterDeclarationsSummaries",
        },
        "DisasterDeclarationsSummaries": [
            {
                "disasterNumber": 5542,
                "state": "CT",
                "ihProgramDeclared": False,
                "incidentEndDate": None,
            }
        ],
    }
    monkeypatch.setattr(
        "geosource_watch.collectors.openfema.fetch_json",
        lambda url, headers=None: payload,
    )

    snapshot = collect_openfema(
        {
            "id": "fema-openfema-disaster-declarations",
            "provider": "FEMA",
            "kind": "openfema",
            "url": "https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries",
        }
    )

    types = {field.name: field.type for field in snapshot.fields}
    assert types["disasterNumber"] == "integer"
    assert types["state"] == "string"
    assert types["ihProgramDeclared"] == "boolean"
    assert types["incidentEndDate"] == "null"
    assert snapshot.extras["api_version"] == "v2"


def test_nrel_collector_reads_csv_header(monkeypatch):
    csv_body = "Fuel Type Code,Station Name,Latitude,Longitude\nELEC,Demo,39.7,-105.0\n"
    monkeypatch.setattr(
        "geosource_watch.collectors.nrel_afdc.fetch_text",
        lambda url, headers=None: csv_body,
    )

    snapshot = collect_nrel_afdc(
        {
            "id": "nrel-afdc-stations",
            "provider": "NREL",
            "kind": "nrel_afdc",
            "url": "https://developer.nlr.gov/api/alt-fuel-stations/v1.csv",
            "api_key": "DEMO_KEY",
        }
    )

    assert [field.name for field in snapshot.fields] == [
        "Fuel Type Code",
        "Station Name",
        "Latitude",
        "Longitude",
    ]
    assert snapshot.geometry_type == "point"


def test_arcgis_collector_records_fetch_errors(monkeypatch):
    from geosource_watch.http import FetchError

    def boom(url, headers=None):
        raise FetchError("HTTP 503", status=503)

    monkeypatch.setattr("geosource_watch.collectors.arcgis.fetch_json", boom)
    snapshot = collect_arcgis_layer(
        {
            "id": "epa-regions",
            "provider": "EPA",
            "kind": "arcgis_layer",
            "url": "https://example.test/epa",
        }
    )
    assert snapshot.error == "HTTP 503"


def test_lifecycle_detects_deprecation_language():
    info = extract_lifecycle(
        description="This legacy endpoint is deprecated and will be replaced by WFIGS."
    )
    assert "deprecated" in info.signals
    assert "legacy" in info.signals
    assert "replaced by" in info.signals


def test_arcgis_payload_roundtrip_fixture():
    raw = json.dumps(
        {
            "name": "EPA Regions",
            "geometryType": "esriGeometryPolygon",
            "fields": [{"name": "REGION", "type": "esriFieldTypeSmallInteger"}],
            "extent": {"spatialReference": {"wkid": 102100, "latestWkid": 3857}},
        }
    )
    payload = json.loads(raw)
    assert payload["fields"][0]["name"] == "REGION"
