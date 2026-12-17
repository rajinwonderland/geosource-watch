from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..http import FetchError, fetch_json
from ..lifecycle import extract_lifecycle
from ..models import FieldSpec, SourceSnapshot


def collect_arcgis_layer(source: dict[str, Any]) -> SourceSnapshot:
    url = _with_f_json(str(source["url"]))
    fetched_at = _utc_now()
    try:
        payload = fetch_json(url, headers=source.get("headers"))
    except FetchError as exc:
        return _error_snapshot(source, fetched_at, str(exc))

    if isinstance(payload.get("error"), dict):
        error = payload["error"]
        message = error.get("message") or str(error)
        return _error_snapshot(source, fetched_at, message)

    fields = [_field_from_arcgis(item) for item in payload.get("fields") or []]
    extent = payload.get("extent") or {}
    spatial_reference = _normalize_spatial_reference(
        extent.get("spatialReference") or payload.get("extent") or payload.get("spatialReference")
    )
    if spatial_reference is None and isinstance(payload.get("sourceSpatialReference"), dict):
        spatial_reference = _normalize_spatial_reference(payload["sourceSpatialReference"])

    description_parts = [
        payload.get("description"),
        payload.get("copyrightText"),
        payload.get("serviceDescription"),
    ]
    content_status = None
    service_item_id = payload.get("serviceItemId")
    extras: dict[str, Any] = {}
    if service_item_id:
        extras["service_item_id"] = service_item_id
        item = _fetch_agol_item(str(service_item_id), headers=source.get("headers"))
        if item:
            content_status = item.get("contentStatus")
            description_parts.append(item.get("description"))
            description_parts.append(item.get("snippet"))
            extras["agol_owner"] = item.get("owner")
            extras["agol_title"] = item.get("title")

    description = " ".join(str(part) for part in description_parts if part)
    lifecycle = extract_lifecycle(
        description=description or None,
        content_status=content_status,
    )

    return SourceSnapshot(
        id=str(source["id"]),
        provider=str(source["provider"]),
        kind=str(source["kind"]),
        url=str(source["url"]),
        fetched_at=fetched_at,
        name=payload.get("name") or payload.get("title"),
        geometry_type=payload.get("geometryType"),
        spatial_reference=spatial_reference,
        fields=fields,
        lifecycle=lifecycle,
        extras=extras,
    )


def _fetch_agol_item(item_id: str, headers: dict[str, str] | None = None) -> dict[str, Any] | None:
    item_url = f"https://www.arcgis.com/sharing/rest/content/items/{item_id}?f=json"
    try:
        payload = fetch_json(item_url, headers=headers)
    except FetchError:
        return None
    if not isinstance(payload, dict) or payload.get("error"):
        return None
    return payload


def _field_from_arcgis(raw: dict[str, Any]) -> FieldSpec:
    return FieldSpec(
        name=str(raw["name"]),
        type=str(raw.get("type") or "unknown"),
        alias=_as_str(raw.get("alias")),
        length=_as_int(raw.get("length")),
        nullable=_as_bool(raw.get("nullable")),
    )


def _normalize_spatial_reference(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    result: dict[str, Any] = {}
    for key in ("wkid", "latestWkid", "wkt"):
        if value.get(key) is not None:
            result[key] = value[key]
    return result or None


def _with_f_json(url: str) -> str:
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["f"] = "json"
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


def _as_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    return bool(value)
