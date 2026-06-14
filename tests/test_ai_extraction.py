from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import requests
from PIL import Image

from app.db.schemas import ExtractedDocument
from app.services.ai_extraction_service import (
    NvidiaExtractionService,
    NvidiaVisionExtractionService,
)


class FakeResponse:
    def __init__(self, content: str, status_code: int = 200) -> None:
        self.content = content
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")

    def json(self) -> dict[str, object]:
        return {"choices": [{"message": {"content": self.content}}]}


class FakeSession:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response
        self.request: dict[str, object] = {}

    def post(self, url: str, **kwargs: object) -> FakeResponse:
        self.request = {"url": url, **kwargs}
        return self.response


def test_nvidia_analysis_enriches_structured_invoice_fields() -> None:
    response_content = json.dumps(
        {
            "document_type": "invoice",
            "vendor_name": "Haymen Bilişim",
            "invoice_number": "ARS2023000195523",
            "invoice_date": "2023-11-12",
            "currency": "TRY",
            "subtotal": "5.36",
            "tax": "0.00",
            "discount": "0.00",
            "total": "5.36",
            "customer_name": "Emre Tosman",
            "line_items": [
                {
                    "description": "DIGITAL PIN",
                    "quantity": "1",
                    "unit_price": "5.36",
                    "tax": "0.00",
                    "line_total": "5.36",
                }
            ],
        }
    )
    session = FakeSession(FakeResponse(f"```json\n{response_content}\n```"))
    service = NvidiaExtractionService(
        api_key="test-key",
        model="mistralai/mistral-medium-3.5-128b",
        session=session,
    )

    result = service.enrich(
        "e-Arşiv Fatura Fatura No ARS2023000195523 Ödenecek Tutar 5,36TL",
        ExtractedDocument(),
    )

    assert result.document_type == "invoice"
    assert result.invoice_number == "ARS2023000195523"
    assert result.total == Decimal("5.36")
    assert result.line_items[0].description == "DIGITAL PIN"
    assert result.field_confidence["total"] == 0.9
    assert session.request["url"] == "https://integrate.api.nvidia.com/v1/chat/completions"
    assert session.request["headers"] == {
        "Authorization": "Bearer test-key",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    payload = session.request["json"]
    assert isinstance(payload, dict)
    assert payload["model"] == "mistralai/mistral-medium-3.5-128b"
    assert payload["temperature"] == 0.1


def test_nvidia_analysis_falls_back_to_local_extraction_on_api_error() -> None:
    session = FakeSession(FakeResponse("unavailable", status_code=503))
    service = NvidiaExtractionService(api_key="test-key", session=session)
    baseline = ExtractedDocument(
        document_type="invoice",
        vendor_name="Local Vendor",
        total=Decimal("42.00"),
    )

    result = service.enrich("Invoice Total 42.00", baseline)

    assert result == baseline


def test_nvidia_vision_analysis_sends_base64_image(tmp_path: Path) -> None:
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 200), "white").save(image_path)
    response_content = json.dumps(
        {
            "document_type": "invoice",
            "vendor_name": "Vision Vendor",
            "currency": "TRY",
            "total": "99.50",
            "line_items": [],
        }
    )
    session = FakeSession(FakeResponse(response_content))
    service = NvidiaVisionExtractionService(
        api_key="test-key",
        model="minimaxai/minimax-m3",
        session=session,
    )

    result = service.enrich_file(image_path, ExtractedDocument())

    assert result.vendor_name == "Vision Vendor"
    payload = session.request["json"]
    assert isinstance(payload, dict)
    assert payload["model"] == "minimaxai/minimax-m3"
    content = payload["messages"][0]["content"]
    assert content[0]["type"] == "text"
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
