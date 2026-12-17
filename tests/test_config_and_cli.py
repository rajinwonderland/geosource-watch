import json
from pathlib import Path

from geosource_watch.cli import run_check, run_snapshot
from geosource_watch.config import load_sources_config
from geosource_watch.models import FieldSpec, SourceSnapshot
from geosource_watch.report import render_markdown_summary
from geosource_watch.compare import compare_baselines
from geosource_watch.models import ChangeKind


def test_load_yaml_sources(tmp_path: Path):
    config = tmp_path / "sources.yaml"
    config.write_text(
        """
sources:
  - id: demo
    provider: FEMA
    kind: arcgis_layer
    url: https://example.test/layer
""".strip()
        + "\n",
        encoding="utf-8",
    )
    sources = load_sources_config(config)
    assert sources[0]["id"] == "demo"


def test_snapshot_and_check_roundtrip(tmp_path: Path, monkeypatch):
    config = tmp_path / "sources.yaml"
    config.write_text(
        """
sources:
  - id: demo
    provider: FEMA
    kind: arcgis_layer
    url: https://example.test/layer
""".strip()
        + "\n",
        encoding="utf-8",
    )

    def fake_collect(source):
        return SourceSnapshot(
            id=source["id"],
            provider=source["provider"],
            kind=source["kind"],
            url=source["url"],
            fetched_at="2026-01-01T00:00:00Z",
            fields=[FieldSpec(name="OBJECTID", type="esriFieldTypeOID")],
            geometry_type="esriGeometryPoint",
            spatial_reference={"wkid": 4326},
        )

    monkeypatch.setattr("geosource_watch.cli.collect_source", fake_collect)

    baseline = tmp_path / "baseline.json"
    assert run_snapshot(str(config), str(baseline)) == 0
    payload = json.loads(baseline.read_text(encoding="utf-8"))
    assert "demo" in payload["sources"]

    report = tmp_path / "report.json"
    summary = tmp_path / "summary.md"
    assert (
        run_check(
            config_path=str(config),
            baseline_path=str(baseline),
            fail_on="breaking",
            report_json=str(report),
            summary_md=str(summary),
        )
        == 0
    )
    assert report.exists()
    assert "No schema drift" in summary.read_text(encoding="utf-8")


def test_check_fails_on_breaking_change(tmp_path: Path, monkeypatch):
    config = tmp_path / "sources.yaml"
    config.write_text(
        """
sources:
  - id: demo
    provider: NIFC
    kind: arcgis_layer
    url: https://example.test/layer
""".strip()
        + "\n",
        encoding="utf-8",
    )
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        json.dumps(
            {
                "version": 1,
                "generated_at": "2026-01-01T00:00:00Z",
                "sources": {
                    "demo": {
                        "id": "demo",
                        "provider": "NIFC",
                        "kind": "arcgis_layer",
                        "url": "https://example.test/layer",
                        "fetched_at": "2026-01-01T00:00:00Z",
                        "geometry_type": "esriGeometryPolygon",
                        "spatial_reference": {"wkid": 4326},
                        "fields": [
                            {"name": "OBJECTID", "type": "esriFieldTypeOID"},
                            {"name": "poly_IRWINID", "type": "esriFieldTypeString"},
                        ],
                        "lifecycle": {"content_status": None, "description": None, "signals": []},
                        "extras": {},
                        "error": None,
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    def fake_collect(source):
        return SourceSnapshot(
            id=source["id"],
            provider=source["provider"],
            kind=source["kind"],
            url=source["url"],
            fetched_at="2026-02-01T00:00:00Z",
            fields=[FieldSpec(name="OBJECTID", type="esriFieldTypeOID")],
            geometry_type="esriGeometryPolygon",
            spatial_reference={"wkid": 4326},
        )

    monkeypatch.setattr("geosource_watch.cli.collect_source", fake_collect)
    code = run_check(
        config_path=str(config),
        baseline_path=str(baseline),
        fail_on="breaking",
        report_json=None,
        summary_md=None,
    )
    assert code == 1


def test_check_fails_when_every_source_is_unavailable(tmp_path: Path, monkeypatch):
    config = tmp_path / "sources.yaml"
    config.write_text(
        """
sources:
  - id: one
    provider: FEMA
    kind: arcgis_layer
    url: https://example.test/one
  - id: two
    provider: NIFC
    kind: arcgis_layer
    url: https://example.test/two
""".strip()
        + "\n",
        encoding="utf-8",
    )
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        json.dumps(
            {
                "version": 1,
                "generated_at": "2026-01-01T00:00:00Z",
                "sources": {
                    "one": {
                        "id": "one",
                        "provider": "FEMA",
                        "kind": "arcgis_layer",
                        "url": "https://example.test/one",
                        "fetched_at": "2026-01-01T00:00:00Z",
                        "fields": [{"name": "OBJECTID", "type": "esriFieldTypeOID"}],
                        "geometry_type": None,
                        "spatial_reference": None,
                        "lifecycle": {
                            "content_status": None,
                            "description": None,
                            "signals": [],
                        },
                        "extras": {},
                        "error": None,
                    },
                    "two": {
                        "id": "two",
                        "provider": "NIFC",
                        "kind": "arcgis_layer",
                        "url": "https://example.test/two",
                        "fetched_at": "2026-01-01T00:00:00Z",
                        "fields": [{"name": "OBJECTID", "type": "esriFieldTypeOID"}],
                        "geometry_type": None,
                        "spatial_reference": None,
                        "lifecycle": {
                            "content_status": None,
                            "description": None,
                            "signals": [],
                        },
                        "extras": {},
                        "error": None,
                    },
                },
            }
        ),
        encoding="utf-8",
    )

    def fake_collect(source):
        return SourceSnapshot(
            id=source["id"],
            provider=source["provider"],
            kind=source["kind"],
            url=source["url"],
            fetched_at="2026-02-01T00:00:00Z",
            fields=[],
            error="connection refused",
        )

    monkeypatch.setattr("geosource_watch.cli.collect_source", fake_collect)
    code = run_check(
        config_path=str(config),
        baseline_path=str(baseline),
        fail_on="breaking",
        report_json=None,
        summary_md=None,
    )
    assert code == 1


def test_markdown_summary_lists_changes():
    baseline = {
        "demo": SourceSnapshot(
            id="demo",
            provider="EPA",
            kind="arcgis_layer",
            url="https://example.test",
            fetched_at="2026-01-01T00:00:00Z",
            fields=[FieldSpec(name="REGION", type="esriFieldTypeSmallInteger")],
        )
    }
    current = {
        "demo": SourceSnapshot(
            id="demo",
            provider="EPA",
            kind="arcgis_layer",
            url="https://example.test",
            fetched_at="2026-01-02T00:00:00Z",
            fields=[],
        )
    }
    changes = compare_baselines(baseline, current)
    assert any(change.kind == ChangeKind.FIELD_REMOVED for change in changes)
    markdown = render_markdown_summary(changes)
    assert "Field removed: REGION" in markdown
    assert "`breaking`" in markdown
