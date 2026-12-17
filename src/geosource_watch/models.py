from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ChangeKind(str, Enum):
    FIELD_REMOVED = "field_removed"
    FIELD_ADDED = "field_added"
    FIELD_TYPE_CHANGED = "field_type_changed"
    FIELD_ALIAS_CHANGED = "field_alias_changed"
    FIELD_RENAME_CANDIDATE = "field_rename_candidate"
    GEOMETRY_TYPE_CHANGED = "geometry_type_changed"
    SPATIAL_REFERENCE_CHANGED = "spatial_reference_changed"
    DEPRECATION_NOTICE = "deprecation_notice"
    SOURCE_UNAVAILABLE = "source_unavailable"
    SOURCE_NEW = "source_new"
    SOURCE_REMOVED = "source_removed"


class Severity(str, Enum):
    BREAKING = "breaking"
    WARNING = "warning"
    INFO = "info"
    ERROR = "error"


@dataclass(frozen=True)
class FieldSpec:
    name: str
    type: str
    alias: str | None = None
    length: int | None = None
    nullable: bool | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FieldSpec:
        return cls(
            name=str(data["name"]),
            type=str(data["type"]),
            alias=_optional_str(data.get("alias")),
            length=_optional_int(data.get("length")),
            nullable=_optional_bool(data.get("nullable")),
        )

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"name": self.name, "type": self.type}
        if self.alias is not None:
            payload["alias"] = self.alias
        if self.length is not None:
            payload["length"] = self.length
        if self.nullable is not None:
            payload["nullable"] = self.nullable
        return payload


@dataclass
class LifecycleInfo:
    content_status: str | None = None
    description: str | None = None
    signals: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> LifecycleInfo:
        if not data:
            return cls()
        return cls(
            content_status=_optional_str(data.get("content_status")),
            description=_optional_str(data.get("description")),
            signals=[str(item) for item in data.get("signals", [])],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "content_status": self.content_status,
            "description": self.description,
            "signals": list(self.signals),
        }


@dataclass
class SourceSnapshot:
    id: str
    provider: str
    kind: str
    url: str
    fetched_at: str
    name: str | None = None
    geometry_type: str | None = None
    spatial_reference: dict[str, Any] | None = None
    fields: list[FieldSpec] = field(default_factory=list)
    lifecycle: LifecycleInfo = field(default_factory=LifecycleInfo)
    extras: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SourceSnapshot:
        return cls(
            id=str(data["id"]),
            provider=str(data["provider"]),
            kind=str(data["kind"]),
            url=str(data["url"]),
            fetched_at=str(data.get("fetched_at", "")),
            name=_optional_str(data.get("name")),
            geometry_type=_optional_str(data.get("geometry_type")),
            spatial_reference=data.get("spatial_reference"),
            fields=[FieldSpec.from_dict(item) for item in data.get("fields", [])],
            lifecycle=LifecycleInfo.from_dict(data.get("lifecycle")),
            extras=dict(data.get("extras") or {}),
            error=_optional_str(data.get("error")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "provider": self.provider,
            "kind": self.kind,
            "url": self.url,
            "fetched_at": self.fetched_at,
            "name": self.name,
            "geometry_type": self.geometry_type,
            "spatial_reference": self.spatial_reference,
            "fields": [item.to_dict() for item in self.fields],
            "lifecycle": self.lifecycle.to_dict(),
            "extras": self.extras,
            "error": self.error,
        }

    def field_map(self) -> dict[str, FieldSpec]:
        return {item.name: item for item in self.fields}


@dataclass(frozen=True)
class Change:
    source_id: str
    provider: str
    kind: ChangeKind
    severity: Severity
    summary: str
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["kind"] = self.kind.value
        payload["severity"] = self.severity.value
        return payload


@dataclass
class BaselineDocument:
    version: int
    generated_at: str
    sources: dict[str, SourceSnapshot]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BaselineDocument:
        raw_sources = data.get("sources") or {}
        sources = {
            key: SourceSnapshot.from_dict({"id": key, **value} if "id" not in value else value)
            for key, value in raw_sources.items()
        }
        return cls(
            version=int(data.get("version", 1)),
            generated_at=str(data.get("generated_at", "")),
            sources=sources,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "generated_at": self.generated_at,
            "sources": {key: value.to_dict() for key, value in sorted(self.sources.items())},
        }


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def _optional_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    return bool(value)
