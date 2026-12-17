from geosource_watch.compare import compare_source
from geosource_watch.models import (
    ChangeKind,
    FieldSpec,
    LifecycleInfo,
    Severity,
    SourceSnapshot,
)


def _snapshot(
    *,
    fields: list[FieldSpec],
    geometry_type: str = "esriGeometryPolygon",
    spatial_reference: dict | None = None,
    signals: list[str] | None = None,
) -> SourceSnapshot:
    return SourceSnapshot(
        id="demo",
        provider="FEMA",
        kind="arcgis_layer",
        url="https://example.test/layer",
        fetched_at="2026-01-01T00:00:00Z",
        name="Demo",
        geometry_type=geometry_type,
        spatial_reference=spatial_reference or {"wkid": 4326},
        fields=fields,
        lifecycle=LifecycleInfo(signals=signals or []),
    )


def test_detects_removed_and_added_fields():
    baseline = _snapshot(
        fields=[
            FieldSpec(name="OBJECTID", type="esriFieldTypeOID"),
            FieldSpec(name="ZONE_SUBTY", type="esriFieldTypeString"),
        ]
    )
    current = _snapshot(
        fields=[
            FieldSpec(name="OBJECTID", type="esriFieldTypeOID"),
            FieldSpec(name="FLD_ZONE", type="esriFieldTypeString"),
        ]
    )

    kinds = {change.kind for change in compare_source(baseline, current)}
    assert ChangeKind.FIELD_REMOVED in kinds
    assert ChangeKind.FIELD_ADDED in kinds


def test_detects_type_and_geometry_changes():
    baseline = _snapshot(
        fields=[FieldSpec(name="acres", type="esriFieldTypeDouble")],
        geometry_type="esriGeometryPolygon",
        spatial_reference={"wkid": 4326},
    )
    current = _snapshot(
        fields=[FieldSpec(name="acres", type="esriFieldTypeString")],
        geometry_type="esriGeometryPolyline",
        spatial_reference={"wkid": 3857},
    )

    changes = compare_source(baseline, current)
    kinds = {change.kind for change in changes}
    assert ChangeKind.FIELD_TYPE_CHANGED in kinds
    assert ChangeKind.GEOMETRY_TYPE_CHANGED in kinds
    assert ChangeKind.SPATIAL_REFERENCE_CHANGED in kinds
    assert any(change.severity == Severity.BREAKING for change in changes)


def test_marks_source_unavailable_separately():
    baseline = _snapshot(fields=[FieldSpec(name="id", type="string")])
    current = SourceSnapshot(
        id="demo",
        provider="FEMA",
        kind="arcgis_layer",
        url="https://example.test/layer",
        fetched_at="2026-01-02T00:00:00Z",
        error="HTTP 503",
    )

    changes = compare_source(baseline, current)
    assert len(changes) == 1
    assert changes[0].kind == ChangeKind.SOURCE_UNAVAILABLE
    assert changes[0].severity == Severity.ERROR


def test_detects_deprecation_signals():
    baseline = _snapshot(fields=[FieldSpec(name="id", type="string")])
    current = _snapshot(
        fields=[FieldSpec(name="id", type="string")],
        signals=["deprecated"],
    )

    changes = compare_source(baseline, current)
    assert any(change.kind == ChangeKind.DEPRECATION_NOTICE for change in changes)
