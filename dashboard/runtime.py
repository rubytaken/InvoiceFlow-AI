from __future__ import annotations

import socket
import threading
import time
from collections.abc import Callable

import requests


_API_HOST = "127.0.0.1"
_DEFAULT_API_PORT = 8000
_STARTUP_TIMEOUT_SECONDS = 20.0
_runtime_lock = threading.Lock()
_runtime_url: str | None = None


def resolve_api_url(
    configured_url: str | None,
    *,
    start_embedded_api: Callable[[], str] | None = None,
) -> str:
    if configured_url and configured_url.strip():
        return configured_url.strip().rstrip("/")

    starter = start_embedded_api or start_embedded_api_server
    return starter()


def start_embedded_api_server() -> str:
    global _runtime_url

    if _runtime_url and _is_invoiceflow_api(_runtime_url):
        return _runtime_url

    with _runtime_lock:
        if _runtime_url and _is_invoiceflow_api(_runtime_url):
            return _runtime_url

        port = _available_port(_DEFAULT_API_PORT)
        url = f"http://{_API_HOST}:{port}"

        from app.main import app
        import uvicorn

        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host=_API_HOST,
                port=port,
                log_level="warning",
                access_log=False,
            )
        )
        thread = threading.Thread(
            target=server.run,
            name="invoiceflow-embedded-api",
            daemon=True,
        )
        thread.start()

        deadline = time.monotonic() + _STARTUP_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if _is_invoiceflow_api(url):
                _runtime_url = url
                return url
            if not thread.is_alive():
                break
            time.sleep(0.1)

        raise RuntimeError("The embedded InvoiceFlow API could not be started.")


def _available_port(preferred_port: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        try:
            candidate.bind((_API_HOST, preferred_port))
        except OSError:
            candidate.bind((_API_HOST, 0))
        return int(candidate.getsockname()[1])


def _is_invoiceflow_api(url: str) -> bool:
    try:
        response = requests.get(url, timeout=0.5)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return False
    return payload.get("status") == "ok" and payload.get("service") == "InvoiceFlow AI"
