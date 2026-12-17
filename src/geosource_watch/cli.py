from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from .collectors import collect_source
from .compare import compare_baselines
from .config import load_sources_config
from .models import BaselineDocument, Change, ChangeKind, Severity, SourceSnapshot
from .report import (
    append_github_summary,
    build_report_payload,
    render_markdown_summary,
    write_json_report,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="geosource-watch",
        description="Watch public geospatial data sources for schema changes and deprecations",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot = subparsers.add_parser(
        "snapshot",
        help="Fetch live metadata and write a reviewed baseline document",
    )
    snapshot.add_argument("--config", required=True, help="Path to sources.yaml or sources.json")
    snapshot.add_argument("--out", required=True, help="Baseline JSON output path")
    snapshot.add_argument(
        "--include-errors",
        action="store_true",
        help="Write sources that failed to fetch into the baseline",
    )

    check = subparsers.add_parser(
        "check",
        help="Compare live metadata against a reviewed baseline",
    )
    check.add_argument("--config", required=True, help="Path to sources.yaml or sources.json")
    check.add_argument("--baseline", required=True, help="Reviewed baseline JSON path")
    check.add_argument(
        "--fail-on",
        choices=("breaking", "warning", "none"),
        default="breaking",
        help="Minimum severity that fails the process",
    )
    check.add_argument("--report-json", help="Optional machine-readable report path")
    check.add_argument(
        "--summary-md",
        help="Optional markdown summary path. Defaults to $GITHUB_STEP_SUMMARY when set.",
    )

    args = parser.parse_args(argv)
    if args.command == "snapshot":
        return run_snapshot(args.config, args.out, include_errors=args.include_errors)
    if args.command == "check":
        summary_path = args.summary_md or os.environ.get("GITHUB_STEP_SUMMARY")
        return run_check(
            config_path=args.config,
            baseline_path=args.baseline,
            fail_on=args.fail_on,
            report_json=args.report_json,
            summary_md=summary_path,
        )
    parser.error(f"Unknown command: {args.command}")
    return 2


def run_snapshot(config_path: str, out_path: str, *, include_errors: bool = False) -> int:
    sources = load_sources_config(config_path)
    snapshots = _collect_all(sources)
    kept: dict[str, SourceSnapshot] = {}
    failures = 0
    for snapshot in snapshots:
        if snapshot.error and not include_errors:
            failures += 1
            print(f"ERROR {snapshot.id}: {snapshot.error}", file=sys.stderr)
            continue
        kept[snapshot.id] = snapshot

    document = BaselineDocument(
        version=1,
        generated_at=_utc_now(),
        sources=kept,
    )
    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote baseline with {len(kept)} source(s) to {output}")
    return 1 if failures else 0


def run_check(
    *,
    config_path: str,
    baseline_path: str,
    fail_on: str,
    report_json: str | None,
    summary_md: str | None,
) -> int:
    sources = load_sources_config(config_path)
    baseline = BaselineDocument.from_dict(
        json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    )
    current_list = _collect_all(sources)
    current = {item.id: item for item in current_list}
    changes = compare_baselines(baseline.sources, current)

    payload = build_report_payload(
        changes=changes,
        scanned=len(current_list),
        baseline_path=baseline_path,
        config_path=config_path,
    )
    if report_json:
        write_json_report(report_json, payload)

    markdown = render_markdown_summary(changes)
    print(markdown)
    append_github_summary(markdown, summary_md)

    unavailable_ids = {item.id for item in current_list if item.error}
    unavailable_ids.update(
        change.source_id
        for change in changes
        if change.kind == ChangeKind.SOURCE_UNAVAILABLE
    )

    return _exit_code(
        changes,
        fail_on,
        scanned=len(current_list),
        unavailable=len(unavailable_ids),
    )


def _collect_all(sources: list[dict]) -> list[SourceSnapshot]:
    results: list[SourceSnapshot] = []
    for source in sources:
        source_copy = dict(source)
        if source_copy.get("kind") == "nrel_afdc" and not source_copy.get("api_key"):
            env_key = os.environ.get("AFDC_API_KEY")
            if env_key:
                source_copy["api_key"] = env_key
        print(f"Scanning {source_copy['id']} ({source_copy['provider']})...", file=sys.stderr)
        results.append(collect_source(source_copy))
    return results


def _exit_code(
    changes: list[Change],
    fail_on: str,
    *,
    scanned: int = 0,
    unavailable: int = 0,
) -> int:
    if fail_on == "none":
        return 0

    # A total outage is never a clean pass, even if severities were mislabeled.
    if scanned > 0 and unavailable >= scanned:
        return 1

    blocking = {Severity.BREAKING, Severity.ERROR}
    if fail_on == "warning":
        blocking.add(Severity.WARNING)

    for change in changes:
        if change.severity in blocking:
            return 1
        if change.kind == ChangeKind.SOURCE_UNAVAILABLE:
            return 1
    return 0


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


if __name__ == "__main__":
    raise SystemExit(main())
