from geosource_watch.compare import compare_source
from geosource_watch.models import ChangeKind, FieldSpec, LifecycleInfo, SourceSnapshot


def test_hifld_style_rename_candidate():
    """Model a HIFLD-style field rename that should be flagged for review."""
    baseline = SourceSnapshot(
        id="hifld-electric-substations",
        provider="HIFLD",
        kind="arcgis_layer",
        url="https://example.test/hifld/substations",
        fetched_at="2024-01-01T00:00:00Z",
        geometry_type="esriGeometryPoint",
        spatial_reference={"wkid": 4326},
        fields=[
            FieldSpec(name="OBJECTID", type="esriFieldTypeOID"),
            FieldSpec(name="SUB_NAME", type="esriFieldTypeString", alias="Substation Name"),
            FieldSpec(name="OWNER", type="esriFieldTypeString", alias="Owner"),
        ],
        lifecycle=LifecycleInfo(),
    )
    current = SourceSnapshot(
        id="hifld-electric-substations",
        provider="HIFLD",
        kind="arcgis_layer",
        url="https://example.test/hifld/substations",
        fetched_at="2026-01-01T00:00:00Z",
        geometry_type="esriGeometryPoint",
        spatial_reference={"wkid": 4326},
        fields=[
            FieldSpec(name="OBJECTID", type="esriFieldTypeOID"),
            FieldSpec(name="SUBNAME", type="esriFieldTypeString", alias="Substation Name"),
            FieldSpec(name="OWNER", type="esriFieldTypeString", alias="Owner"),
        ],
        lifecycle=LifecycleInfo(),
    )

    changes = compare_source(baseline, current)
    rename = next(change for change in changes if change.kind == ChangeKind.FIELD_RENAME_CANDIDATE)
    assert "SUB_NAME" in rename.summary
    assert "SUBNAME" in rename.summary
    assert not any(change.kind == ChangeKind.FIELD_REMOVED for change in changes)
    assert not any(change.kind == ChangeKind.FIELD_ADDED for change in changes)


def test_nifc_perimeter_migration_flags_dropped_irwin_id():
    """Model the kind of NIFC perimeter attribute drop that breaks joins."""
    baseline = SourceSnapshot(
        id="nifc-wfigs-current-perimeters",
        provider="NIFC",
        kind="arcgis_layer",
        url="https://example.test/nifc/perimeters",
        fetched_at="2024-06-01T00:00:00Z",
        geometry_type="esriGeometryPolygon",
        spatial_reference={"wkid": 4326},
        fields=[
            FieldSpec(name="OBJECTID", type="esriFieldTypeOID"),
            FieldSpec(name="attr_IncidentName", type="esriFieldTypeString"),
            FieldSpec(name="poly_IRWINID", type="esriFieldTypeString"),
        ],
        lifecycle=LifecycleInfo(),
    )
    current = SourceSnapshot(
        id="nifc-wfigs-current-perimeters",
        provider="NIFC",
        kind="arcgis_layer",
        url="https://example.test/nifc/perimeters",
        fetched_at="2026-01-01T00:00:00Z",
        geometry_type="esriGeometryPolygon",
        spatial_reference={"wkid": 4326},
        fields=[
            FieldSpec(name="OBJECTID", type="esriFieldTypeOID"),
            FieldSpec(name="attr_IncidentName", type="esriFieldTypeString"),
            FieldSpec(name="attr_UniqueFireIdentifier", type="esriFieldTypeString"),
        ],
        lifecycle=LifecycleInfo(),
    )

    changes = compare_source(baseline, current)
    removed = [change for change in changes if change.kind == ChangeKind.FIELD_REMOVED]
    assert any(change.details["field"]["name"] == "poly_IRWINID" for change in removed)
