from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any


DEFAULT_TIMEOUT = 30
DEFAULT_RETRIES = 3
DEFAULT_BACKOFF_SECONDS = 1.5
DEFAULT_USER_AGENT = (
    "geosource-watch/0.1 (+https://github.com/rajinwonderland/geosource-watch)"
)
RETRYABLE_STATUS_CODES = {408, 425, 429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    def __init__(self, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


def fetch_bytes(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_seconds: float = DEFAULT_BACKOFF_SECONDS,
) -> tuple[bytes, dict[str, str]]:
    request_headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "*/*"}
    if headers:
        request_headers.update(headers)

    attempts = max(1, retries)
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(url, headers=request_headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read()
                response_headers = {
                    key.lower(): value for key, value in response.headers.items()
                }
                return body, response_headers
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            error = FetchError(
                f"HTTP {exc.code} for {url}: {detail or exc.reason}",
                status=exc.code,
            )
            last_error = error
            if exc.code not in RETRYABLE_STATUS_CODES or attempt >= attempts:
                raise error from exc
        except urllib.error.URLError as exc:
            error = FetchError(f"Request failed for {url}: {exc.reason}")
            last_error = error
            if attempt >= attempts:
                raise error from exc
        except TimeoutError as exc:
            error = FetchError(f"Request timed out for {url}")
            last_error = error
            if attempt >= attempts:
                raise error from exc

        time.sleep(backoff_seconds * attempt)

    assert last_error is not None
    raise last_error


def fetch_json(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
) -> Any:
    body, _ = fetch_bytes(url, headers=headers, timeout=timeout, retries=retries)
    try:
        return json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise FetchError(f"Invalid JSON from {url}: {exc}") from exc


def fetch_text(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
) -> str:
    body, _ = fetch_bytes(url, headers=headers, timeout=timeout, retries=retries)
    return body.decode("utf-8")
