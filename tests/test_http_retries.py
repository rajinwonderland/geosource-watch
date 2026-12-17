import urllib.error
from io import BytesIO

from geosource_watch.http import FetchError, fetch_bytes


class _FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body
        self.headers = {"Content-Type": "application/json"}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


def test_fetch_retries_transient_url_errors(monkeypatch):
    calls = {"count": 0}
    sleeps: list[float] = []

    def fake_urlopen(request, timeout=30):
        calls["count"] += 1
        if calls["count"] < 3:
            raise urllib.error.URLError("Connection reset by peer")
        return _FakeResponse(b'{"ok": true}')

    monkeypatch.setattr("geosource_watch.http.urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr("geosource_watch.http.time.sleep", sleeps.append)

    body, headers = fetch_bytes("https://example.test/layer", retries=3, backoff_seconds=0.01)

    assert body == b'{"ok": true}'
    assert headers["content-type"] == "application/json"
    assert calls["count"] == 3
    assert sleeps == [0.01, 0.02]


def test_fetch_does_not_retry_client_errors(monkeypatch):
    calls = {"count": 0}

    def fake_urlopen(request, timeout=30):
        calls["count"] += 1
        raise urllib.error.HTTPError(
            url="https://example.test/layer",
            code=404,
            msg="Not Found",
            hdrs=None,
            fp=BytesIO(b"missing"),
        )

    monkeypatch.setattr("geosource_watch.http.urllib.request.urlopen", fake_urlopen)

    try:
        fetch_bytes("https://example.test/layer", retries=3, backoff_seconds=0.01)
        raise AssertionError("expected FetchError")
    except FetchError as exc:
        assert exc.status == 404
    assert calls["count"] == 1
