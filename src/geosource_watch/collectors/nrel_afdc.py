from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..http import FetchError, fetch_text
from ..lifecycle import extract_lifecycle
from ..models import FieldSpec, SourceSnapshot


def collect_nrel_afdc(source: dict[str, Any]) -> SourceSnapshot:
    """Collect schema from NREL Alternative Fuel Data Center CSV export.

    Uses the public DEMO_KEY by default. Override with source.api_key or
    AFDC_API_KEY when calling from a private workflow.
    """
    api_key = str(source.get("api_key") or "DEMO_KEY")
    base_url = str(source["url"])
    url = _with_query(base_url, {"limit": "1", "api_key": api_key})
    fetched_at = _utc_now()
    try:
        text = fetch_text(url, headers=source.get("headers"))
    except FetchError as exc:
        return _error_snapshot(source, fetched_at, str(exc))

    reader = csv.reader(io.StringIO(text))
    try:
        headers = next(reader)
    except StopIteration:
        return _error_snapshot(source, fetched_at, "Empty CSV response from AFDC")

    fields = [
        FieldSpec(name=name, type="string", alias=name)
        for name in headers
        if name.strip()
    ]
    lifecycle = extract_lifecycle(
        description="NREL Alternative Fuel Data Center station locator export",
    )

    return SourceSnapshot(
        id=str(source["id"]),
        provider=str(source["provider"]),
        kind=str(source["kind"]),
        url=base_url,
        fetched_at=fetched_at,
        name="Alternative Fuel Stations",
        geometry_type="point",
        spatial_reference={"wkid": 4326},
        fields=fields,
        lifecycle=lifecycle,
        extras={"format": "csv", "auth": "api_key"},
    )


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
