from __future__ import annotations

from typing import Any

import requests


MAX_DOCUMENT_LIST_LIMIT = 200


class APIClientError(RuntimeError):
    pass


class APIClient:
    def __init__(
        self,
        base_url: str,
        session: requests.Session | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/")

    def upload(self, filename: str, content_type: str, content: bytes) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/upload",
            files={"file": (filename, content, content_type)},
            timeout=max(self.timeout, 180.0),
        )

    def upload_batch(
        self, files: list[tuple[str, str, bytes]]
    ) -> dict[str, Any]:
        payload = [
            ("files", (filename, content, content_type))
            for filename, content_type, content in files
        ]
        return self._request(
            "POST",
            "/api/upload/batch",
            files=payload,
            timeout=max(self.timeout, 600.0),
        )

    def list_documents(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        params = {key: value for key, value in (filters or {}).items() if value not in ("", None)}
        if "limit" in params:
            params["limit"] = min(params["limit"], MAX_DOCUMENT_LIST_LIMIT)
        return self._request("GET", "/api/documents", params=params)

    def get_document(self, document_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/documents/{document_id}")

    def update_document(self, document_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/documents/{document_id}", json=payload)

    def reprocess_document(self, document_id: int) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/documents/{document_id}/reprocess",
            timeout=max(self.timeout, 180.0),
        )

    def delete_document(self, document_id: int) -> None:
        self._request("DELETE", f"/api/documents/{document_id}", expect_json=False)

    def analytics(self) -> dict[str, Any]:
        return self._request("GET", "/api/analytics/summary")

    def vendor_analytics(self) -> dict[str, Any]:
        return self._request("GET", "/api/analytics/vendors")

    def anomalies(self) -> dict[str, Any]:
        return self._request("GET", "/api/analytics/anomalies")

    def export(self, file_format: str, document_ids: list[int] | None = None) -> bytes:
        params = [("document_id", document_id) for document_id in (document_ids or [])]
        return self._request(
            "GET",
            f"/api/export/{file_format}",
            params=params,
            expect_json=False,
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        expect_json: bool = True,
        timeout: float | None = None,
        **kwargs: Any,
    ):
        try:
            response = self.session.request(
                method,
                f"{self.base_url}{path}",
                timeout=timeout or self.timeout,
                **kwargs,
            )
        except requests.RequestException as error:
            raise APIClientError(
                "The InvoiceFlow API is unavailable. Start the FastAPI backend and try again."
            ) from error
        if response.status_code >= 400:
            try:
                payload = response.json()
                detail = payload.get("detail") or payload.get("error")
            except (ValueError, AttributeError):
                detail = None
            raise APIClientError(
                detail or f"API request failed with status {response.status_code}."
            )
        return response.json() if expect_json else response.content
