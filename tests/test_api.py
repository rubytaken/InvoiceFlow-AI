from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings
from app.db.schemas import ExtractedDocument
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
    text = OCR_TEXT

    def extract(self, image: Image.Image, page_number: int) -> OCRPage:
        return OCRPage(page_number=page_number, text=self.text)


class FakeAnalyzer:
    def __init__(self) -> None:
        self.calls = 0

    def enrich(self, raw_text: str, baseline: ExtractedDocument) -> ExtractedDocument:
        self.calls += 1
        return baseline.model_copy(update={"vendor_name": "AI Verified Vendor"})


class FakeVisionAnalyzer:
    def __init__(self) -> None:
        self.calls = 0

    def enrich_file(
        self,
        file_path: Path,
        baseline: ExtractedDocument,
    ) -> ExtractedDocument:
        self.calls += 1
        return baseline.model_copy(update={"customer_name": "Vision Verified Customer"})


def make_client(
    tmp_path: Path,
    *,
    analyzer=None,
    vision_analyzer=None,
    engine=None,
    confidence_threshold: float = 0.75,
) -> TestClient:
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        upload_dir=tmp_path / "uploads",
        export_dir=tmp_path / "exports",
        nvidia_api_key=None,
        confidence_threshold=confidence_threshold,
    )
    app = create_app(
        settings=settings,
        ocr_engine=engine or FakeEngine(),
        document_analyzer=analyzer,
        vision_document_analyzer=vision_analyzer,
    )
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


def test_upload_uses_configured_ai_analyzer(tmp_path: Path) -> None:
    analyzer = FakeAnalyzer()
    vision_analyzer = FakeVisionAnalyzer()
    client = make_client(
        tmp_path,
        analyzer=analyzer,
        vision_analyzer=vision_analyzer,
        confidence_threshold=0.99,
    )

    response = client.post(
        "/api/upload",
        files={"file": ("invoice.png", b"image bytes", "image/png")},
    )

    assert response.status_code == 422

    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)
    with image_path.open("rb") as image:
        response = client.post(
            "/api/upload",
            files={"file": ("invoice.png", image, "image/png")},
        )

    assert response.status_code == 201
    assert response.json()["vendor_name"] == "AI Verified Vendor"
    assert response.json()["customer_name"] == "Vision Verified Customer"
    assert analyzer.calls == 1
    assert vision_analyzer.calls == 1


def test_high_confidence_upload_skips_ai_analyzers(tmp_path: Path) -> None:
    analyzer = FakeAnalyzer()
    vision_analyzer = FakeVisionAnalyzer()
    client = make_client(
        tmp_path,
        analyzer=analyzer,
        vision_analyzer=vision_analyzer,
        confidence_threshold=0.5,
    )
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)

    with image_path.open("rb") as image:
        response = client.post(
            "/api/upload",
            files={"file": ("invoice.png", image, "image/png")},
        )

    assert response.status_code == 201
    assert analyzer.calls == 0
    assert vision_analyzer.calls == 0


def test_reprocess_updates_existing_document_from_source_file(tmp_path: Path) -> None:
    engine = FakeEngine()
    client = make_client(tmp_path, engine=engine)
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)
    with image_path.open("rb") as image:
        uploaded = client.post(
            "/api/upload",
            files={"file": ("invoice.png", image, "image/png")},
        ).json()

    engine.text = OCR_TEXT.replace("INV-API-1", "INV-REPROCESSED-2")
    response = client.post(f"/api/documents/{uploaded['id']}/reprocess")

    assert response.status_code == 200
    assert response.json()["invoice_number"] == "INV-REPROCESSED-2"
