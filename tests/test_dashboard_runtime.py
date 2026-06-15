from __future__ import annotations

from dashboard.runtime import resolve_api_url


def test_resolve_api_url_prefers_configured_backend() -> None:
    starts = 0

    def start_embedded_api() -> str:
        nonlocal starts
        starts += 1
        return "http://127.0.0.1:8123"

    result = resolve_api_url(
        " https://api.example.com/ ",
        start_embedded_api=start_embedded_api,
    )

    assert result == "https://api.example.com"
    assert starts == 0


def test_resolve_api_url_starts_embedded_backend_when_unconfigured() -> None:
    starts = 0

    def start_embedded_api() -> str:
        nonlocal starts
        starts += 1
        return "http://127.0.0.1:8123"

    result = resolve_api_url("", start_embedded_api=start_embedded_api)

    assert result == "http://127.0.0.1:8123"
    assert starts == 1
