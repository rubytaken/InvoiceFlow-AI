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


def test_api_client_caps_document_limit_at_backend_maximum() -> None:
    session = FakeSession(FakeResponse(200, {"items": [], "total": 0}))
    client = APIClient("http://api:8000", session=session)

    client.list_documents({"limit": 500})

    assert session.last_request[3]["params"]["limit"] == 200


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


def test_api_client_batch_upload_sends_multiple_files() -> None:
    session = FakeSession(FakeResponse(201, {"total": 2, "succeeded": 2, "failed": 0}))
    client = APIClient("http://api:8000", session=session)

    result = client.upload_batch(
        [
            ("a.png", "image/png", b"a-bytes"),
            ("b.pdf", "application/pdf", b"b-bytes"),
        ]
    )

    assert result["total"] == 2
    method, url, _timeout, kwargs = session.last_request
    assert method == "POST"
    assert url.endswith("/api/upload/batch")
    sent = kwargs["files"]
    assert len(sent) == 2
    assert [field for field, _ in sent] == ["files", "files"]
    assert sent[0][1][0] == "a.png"


def test_api_client_vendor_and_anomaly_endpoints() -> None:
    session = FakeSession(FakeResponse(200, {"vendors": []}))
    client = APIClient("http://api:8000", session=session)

    assert client.vendor_analytics() == {"vendors": []}
    assert session.last_request[1].endswith("/api/analytics/vendors")

    session.response = FakeResponse(200, {"anomalies": [], "total": 0})
    assert client.anomalies()["total"] == 0
    assert session.last_request[1].endswith("/api/analytics/anomalies")
