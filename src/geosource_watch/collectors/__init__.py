from __future__ import annotations

from typing import Any, Callable

from ..models import SourceSnapshot
from .arcgis import collect_arcgis_layer
from .nrel_afdc import collect_nrel_afdc
from .openfema import collect_openfema

Collector = Callable[[dict[str, Any]], SourceSnapshot]

COLLECTORS: dict[str, Collector] = {
    "arcgis_layer": collect_arcgis_layer,
    "openfema": collect_openfema,
    "nrel_afdc": collect_nrel_afdc,
}


def collect_source(source: dict[str, Any]) -> SourceSnapshot:
    kind = str(source["kind"])
    try:
        collector = COLLECTORS[kind]
    except KeyError as exc:
        raise ValueError(f"Unsupported source kind: {kind}") from exc
    return collector(source)


__all__ = ["COLLECTORS", "collect_source"]
