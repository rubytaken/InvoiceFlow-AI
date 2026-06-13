from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings
from app.main import create_app
from app.services.ocr_service import OCRPage


OCR_TEXT = """
ACME Ltd.
Invoice No: INV-API-1
Invoice Date: 12/04/2025
Subtotal: $100.00
Tax: $20.00
Grand Total: $120.00
"""


class FakeEngine:
    def extract(self, image: Image.Image, page_number: int) -> OCRPage:
        return OCRPage(page_number=page_number, text=OCR_TEXT)


def make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        upload_dir=tmp_path / "uploads",
        export_dir=tmp_path / "exports",
    )
    app = create_app(settings=settings, ocr_engine=FakeEngine())
    return TestClient(app)


def test_upload_crud_analytics_and_exports(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)

    with image_path.open("rb") as image:
        response = client.post(
            "/api/upload",
            files={"file": ("invoice.png", image, "image/png")},
        )

    assert response.status_code == 201
    document = response.json()
    assert document["invoice_number"] == "INV-API-1"

    document_id = document["id"]
    assert client.get("/api/documents").json()["total"] == 1
    assert client.get(f"/api/documents/{document_id}/raw-text").json()["raw_text"].strip()

    update = client.put(
        f"/api/documents/{document_id}",
        json={"vendor_name": "Corrected ACME"},
    )
    assert update.status_code == 200
    assert update.json()["vendor_name"] == "Corrected ACME"

    assert client.get("/api/analytics/summary").json()["total_documents"] == 1
    assert client.get("/api/export/json").status_code == 200
    assert client.get("/api/export/csv").status_code == 200
    assert client.get("/api/export/excel").status_code == 200

    assert client.delete(f"/api/documents/{document_id}").status_code == 204


def test_upload_rejects_unsupported_file(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    response = client.post(
        "/api/upload",
        files={"file": ("bad.txt", b"not an invoice", "text/plain")},
    )

    assert response.status_code == 415
