from __future__ import annotations

from difflib import SequenceMatcher
from typing import Iterable

from .models import (
    Change,
    ChangeKind,
    FieldSpec,
    Severity,
    SourceSnapshot,
)


def compare_baselines(
    baseline_sources: dict[str, SourceSnapshot],
    current_sources: dict[str, SourceSnapshot],
) -> list[Change]:
    changes: list[Change] = []

    for source_id in sorted(set(baseline_sources) - set(current_sources)):
        baseline = baseline_sources[source_id]
        changes.append(
            Change(
                source_id=source_id,
                provider=baseline.provider,
                kind=ChangeKind.SOURCE_REMOVED,
                severity=Severity.BREAKING,
                summary=f"Source '{source_id}' is missing from the current scan",
            )
        )

    for source_id in sorted(set(current_sources) - set(baseline_sources)):
        current = current_sources[source_id]
        if current.error:
            changes.append(
                Change(
                    source_id=source_id,
                    provider=current.provider,
                    kind=ChangeKind.SOURCE_UNAVAILABLE,
                    severity=Severity.ERROR,
                    summary=f"New source '{source_id}' could not be fetched",
                    details={"error": current.error},
                )
            )
        else:
            changes.append(
                Change(
                    source_id=source_id,
                    provider=current.provider,
                    kind=ChangeKind.SOURCE_NEW,
                    severity=Severity.INFO,
                    summary=f"New source '{source_id}' has no reviewed baseline yet",
                )
            )

    for source_id in sorted(set(baseline_sources) & set(current_sources)):
        changes.extend(
            compare_source(baseline_sources[source_id], current_sources[source_id])
        )

    return changes


def compare_source(baseline: SourceSnapshot, current: SourceSnapshot) -> list[Change]:
    if current.error:
        return [
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.SOURCE_UNAVAILABLE,
                severity=Severity.ERROR,
                summary=f"Source '{current.id}' is temporarily unavailable",
                details={"error": current.error},
            )
        ]

    changes: list[Change] = []
    baseline_fields = baseline.field_map()
    current_fields = current.field_map()

    removed = sorted(set(baseline_fields) - set(current_fields))
    added = sorted(set(current_fields) - set(baseline_fields))

    rename_pairs = _detect_renames(
        [baseline_fields[name] for name in removed],
        [current_fields[name] for name in added],
    )
    renamed_from = {pair[0].name for pair in rename_pairs}
    renamed_to = {pair[1].name for pair in rename_pairs}

    for old_field, new_field, score in rename_pairs:
        changes.append(
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.FIELD_RENAME_CANDIDATE,
                severity=Severity.WARNING,
                summary=(
                    f"Possible rename {old_field.name} -> {new_field.name} "
                    f"(similarity {score:.2f})"
                ),
                details={
                    "from": old_field.to_dict(),
                    "to": new_field.to_dict(),
                    "similarity": round(score, 3),
                },
            )
        )

    for name in removed:
        if name in renamed_from:
            continue
        changes.append(
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.FIELD_REMOVED,
                severity=Severity.BREAKING,
                summary=f"Field removed: {name}",
                details={"field": baseline_fields[name].to_dict()},
            )
        )

    for name in added:
        if name in renamed_to:
            continue
        changes.append(
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.FIELD_ADDED,
                severity=Severity.INFO,
                summary=f"Field added: {name}",
                details={"field": current_fields[name].to_dict()},
            )
        )

    for name in sorted(set(baseline_fields) & set(current_fields)):
        before = baseline_fields[name]
        after = current_fields[name]
        if before.type != after.type:
            changes.append(
                Change(
                    source_id=current.id,
                    provider=current.provider,
                    kind=ChangeKind.FIELD_TYPE_CHANGED,
                    severity=Severity.BREAKING,
                    summary=f"Field type changed: {name} ({before.type} -> {after.type})",
                    details={"before": before.to_dict(), "after": after.to_dict()},
                )
            )
        elif (before.alias or "") != (after.alias or ""):
            changes.append(
                Change(
                    source_id=current.id,
                    provider=current.provider,
                    kind=ChangeKind.FIELD_ALIAS_CHANGED,
                    severity=Severity.INFO,
                    summary=f"Field alias changed: {name}",
                    details={"before": before.alias, "after": after.alias},
                )
            )

    if (baseline.geometry_type or "") != (current.geometry_type or ""):
        changes.append(
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.GEOMETRY_TYPE_CHANGED,
                severity=Severity.BREAKING,
                summary=(
                    "Geometry type changed: "
                    f"{baseline.geometry_type} -> {current.geometry_type}"
                ),
                details={
                    "before": baseline.geometry_type,
                    "after": current.geometry_type,
                },
            )
        )

    if _spatial_reference_key(baseline.spatial_reference) != _spatial_reference_key(
        current.spatial_reference
    ):
        changes.append(
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.SPATIAL_REFERENCE_CHANGED,
                severity=Severity.BREAKING,
                summary="Spatial reference changed",
                details={
                    "before": baseline.spatial_reference,
                    "after": current.spatial_reference,
                },
            )
        )

    new_signals = [
        signal
        for signal in current.lifecycle.signals
        if signal not in set(baseline.lifecycle.signals)
    ]
    if new_signals or (
        current.lifecycle.content_status
        and current.lifecycle.content_status != baseline.lifecycle.content_status
        and "deprecated" in (current.lifecycle.content_status or "").lower()
    ):
        changes.append(
            Change(
                source_id=current.id,
                provider=current.provider,
                kind=ChangeKind.DEPRECATION_NOTICE,
                severity=Severity.BREAKING,
                summary="Deprecation or retirement language detected",
                details={
                    "signals": new_signals or current.lifecycle.signals,
                    "content_status": current.lifecycle.content_status,
                    "description": current.lifecycle.description,
                },
            )
        )

    return changes


def _detect_renames(
    removed: Iterable[FieldSpec],
    added: Iterable[FieldSpec],
) -> list[tuple[FieldSpec, FieldSpec, float]]:
    remaining_added = list(added)
    pairs: list[tuple[FieldSpec, FieldSpec, float]] = []

    for old in removed:
        best: tuple[FieldSpec, float] | None = None
        for candidate in remaining_added:
            if old.type != candidate.type:
                continue
            score = _similarity(old, candidate)
            if score < 0.62:
                continue
            if best is None or score > best[1]:
                best = (candidate, score)
        if best is None:
            continue
        candidate, score = best
        remaining_added.remove(candidate)
        pairs.append((old, candidate, score))
    return pairs


def _similarity(left: FieldSpec, right: FieldSpec) -> float:
    name_score = SequenceMatcher(None, left.name.lower(), right.name.lower()).ratio()
    alias_score = 0.0
    if left.alias and right.alias:
        alias_score = SequenceMatcher(
            None, left.alias.lower(), right.alias.lower()
        ).ratio()
    return max(name_score, alias_score)


def _spatial_reference_key(value: dict | None) -> tuple:
    if not value:
        return ()
    return (
        value.get("latestWkid") or value.get("wkid"),
        value.get("wkt"),
    )
