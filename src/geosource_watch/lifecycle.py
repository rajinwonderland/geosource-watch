from __future__ import annotations

import re

from .models import LifecycleInfo

DEPRECATION_PATTERNS = (
    r"\bdeprecat(?:e|ed|ion|ing)\b",
    r"\bretir(?:e|ed|ing|ement)\b",
    r"\bsunset(?:ting|ted)?\b",
    r"\bno longer supported\b",
    r"\bwill be removed\b",
    r"\breplaced by\b",
    r"\blegacy\b",
    r"\bobsolete\b",
    r"\bend of (?:life|support)\b",
)

_COMPILED = [re.compile(pattern, re.IGNORECASE) for pattern in DEPRECATION_PATTERNS]


def extract_lifecycle(
    *,
    description: str | None = None,
    content_status: str | None = None,
    extra_text: str | None = None,
) -> LifecycleInfo:
    chunks = [part for part in (description, content_status, extra_text) if part]
    combined = "\n".join(chunks)
    signals: list[str] = []
    for pattern in _COMPILED:
        match = pattern.search(combined)
        if match:
            signals.append(match.group(0).lower())

    # Deduplicate while preserving order.
    unique_signals = list(dict.fromkeys(signals))
    return LifecycleInfo(
        content_status=content_status,
        description=_truncate(description),
        signals=unique_signals,
    )


def _truncate(value: str | None, limit: int = 1200) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", value).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."
