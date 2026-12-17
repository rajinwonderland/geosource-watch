from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..http import FetchError, fetch_json
from ..lifecycle import extract_lifecycle
from ..models import FieldSpec, SourceSnapshot


def collect_openfema(source: dict[str, Any]) -> SourceSnapshot:
    url = _with_query(str(source["url"]), {"$top": "1", "$metadata": "true"})
    fetched_at = _utc_now()
    try:
        payload = fetch_json(url, headers=source.get("headers"))
    except FetchError as exc:
        return _error_snapshot(source, fetched_at, str(exc))

    if not isinstance(payload, dict):
        return _error_snapshot(source, fetched_at, "Unexpected OpenFEMA payload")

    metadata = payload.get("metadata") or {}
    entity_name = metadata.get("entityname")
    records = []
    if entity_name and isinstance(payload.get(entity_name), list):
        records = payload[entity_name]
    else:
        for key, value in payload.items():
            if key == "metadata":
                continue
            if isinstance(value, list):
                records = value
                entity_name = entity_name or key
                break

    sample = records[0] if records else {}
    fields = [
        FieldSpec(name=key, type=_infer_type(value), alias=key)
        for key, value in sample.items()
    ]

    description = " ".join(
        str(part)
        for part in (
            metadata.get("url"),
            f"OpenFEMA entity {entity_name}" if entity_name else None,
            f"API version {metadata.get('version')}" if metadata.get("version") else None,
        )
        if part
    )
    lifecycle = extract_lifecycle(description=description or None)

    return SourceSnapshot(
        id=str(source["id"]),
        provider=str(source["provider"]),
        kind=str(source["kind"]),
        url=str(source["url"]),
        fetched_at=fetched_at,
        name=entity_name,
        geometry_type=None,
        spatial_reference=None,
        fields=fields,
        lifecycle=lifecycle,
        extras={
            "api_version": metadata.get("version"),
            "entity_name": entity_name,
            "metadata_url": metadata.get("url"),
        },
    )


def _infer_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "string"


def _with_query(url: str, extra: dict[str, str]) -> str:
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update(extra)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _error_snapshot(source: dict[str, Any], fetched_at: str, error: str) -> SourceSnapshot:
    return SourceSnapshot(
        id=str(source["id"]),
        provider=str(source["provider"]),
        kind=str(source["kind"]),
        url=str(source["url"]),
        fetched_at=fetched_at,
        error=error,
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
