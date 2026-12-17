from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from .models import Change, Severity


def write_json_report(path: str | Path, payload: dict[str, Any]) -> None:
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def render_markdown_summary(changes: list[Change], *, title: str = "GeoSource Watch") -> str:
    counts = Counter(change.severity.value for change in changes)
    lines = [
        f"## {title}",
        "",
        (
            f"Found **{len(changes)}** change(s): "
            f"{counts.get(Severity.BREAKING.value, 0)} breaking, "
            f"{counts.get(Severity.WARNING.value, 0)} warning, "
            f"{counts.get(Severity.INFO.value, 0)} info, "
            f"{counts.get(Severity.ERROR.value, 0)} availability."
        ),
        "",
    ]

    if not changes:
        lines.append("No schema drift detected against the reviewed baseline.")
        lines.append("")
        return "\n".join(lines)

    lines.extend(
        [
            "| Severity | Provider | Source | Change |",
            "| --- | --- | --- | --- |",
        ]
    )
    for change in changes:
        summary = change.summary.replace("|", "\\|")
        lines.append(
            f"| `{change.severity.value}` | {change.provider} | `{change.source_id}` | {summary} |"
        )
    lines.append("")
    return "\n".join(lines)


def append_github_summary(markdown: str, summary_path: str | Path | None = None) -> None:
    if summary_path is None:
        return
    path = Path(summary_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(markdown)
        if not markdown.endswith("\n"):
            handle.write("\n")


def build_report_payload(
    *,
    changes: list[Change],
    scanned: int,
    baseline_path: str,
    config_path: str,
) -> dict[str, Any]:
    counts = Counter(change.severity.value for change in changes)
    return {
        "baseline": baseline_path,
        "config": config_path,
        "scanned_sources": scanned,
        "change_count": len(changes),
        "counts": {
            "breaking": counts.get(Severity.BREAKING.value, 0),
            "warning": counts.get(Severity.WARNING.value, 0),
            "info": counts.get(Severity.INFO.value, 0),
            "error": counts.get(Severity.ERROR.value, 0),
        },
        "changes": [change.to_dict() for change in changes],
    }
