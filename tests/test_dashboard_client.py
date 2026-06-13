from __future__ import annotations

from dashboard.api_client import APIClient, APIClientError


class FakeResponse:
    def __init__(self, status_code: int, payload=None, content: bytes = b"") -> None:
        self.status_code = status_code
        self._payload = payload
        self.content = content

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response
        self.last_request = None

    def request(self, method, url, timeout, **kwargs):
        self.last_request = (method, url, timeout, kwargs)
        return self.response


def test_api_client_sends_filters_and_returns_json() -> None:
    session = FakeSession(FakeResponse(200, {"items": [], "total": 0}))
    client = APIClient("http://api:8000", session=session)

    result = client.list_documents({"status": "needs_review", "search": ""})

    assert result["total"] == 0
    assert session.last_request[3]["params"] == {"status": "needs_review"}


def test_api_client_surfaces_backend_detail() -> None:
    client = APIClient(
        "http://api:8000",
        session=FakeSession(FakeResponse(415, {"detail": "Unsupported file type"})),
    )

    try:
        client.list_documents()
    except APIClientError as error:
        assert str(error) == "Unsupported file type"
    else:
        raise AssertionError("API error should be raised")
