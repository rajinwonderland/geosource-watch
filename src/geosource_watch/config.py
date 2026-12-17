from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - exercised in environments without PyYAML
    yaml = None


REQUIRED_SOURCE_KEYS = ("id", "provider", "kind", "url")


def load_sources_config(path: str | Path) -> list[dict[str, Any]]:
    config_path = Path(path)
    raw = config_path.read_text(encoding="utf-8")
    suffix = config_path.suffix.lower()

    if suffix in {".yaml", ".yml"}:
        data = _load_yaml(raw, config_path)
    elif suffix == ".json":
        data = json.loads(raw)
    else:
        raise ValueError(f"Unsupported config format: {config_path.suffix}")

    if isinstance(data, dict) and "sources" in data:
        sources = data["sources"]
    else:
        sources = data

    if not isinstance(sources, list):
        raise ValueError("Config must contain a list of sources under 'sources'")

    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(sources):
        if not isinstance(item, dict):
            raise ValueError(f"Source at index {index} must be a mapping")
        for key in REQUIRED_SOURCE_KEYS:
            if key not in item or item[key] in (None, ""):
                raise ValueError(f"Source at index {index} is missing required key '{key}'")
        source_id = str(item["id"])
        if source_id in seen_ids:
            raise ValueError(f"Duplicate source id: {source_id}")
        seen_ids.add(source_id)
        normalized.append(dict(item))
    return normalized


def _load_yaml(raw: str, config_path: Path) -> Any:
    if yaml is None:
        raise RuntimeError(
            f"PyYAML is required to load {config_path}. Install with: pip install pyyaml"
        )
    return yaml.safe_load(raw)
