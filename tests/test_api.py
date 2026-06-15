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


def test_batch_upload_processes_multiple_files_and_isolates_failures(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)

    with image_path.open("rb") as good:
        response = client.post(
            "/api/upload/batch",
            files=[
                ("files", ("invoice.png", good, "image/png")),
                ("files", ("bad.txt", b"not an invoice", "text/plain")),
            ],
        )

    assert response.status_code == 201
    body = response.json()
    assert body["total"] == 2
    assert body["succeeded"] == 1
    assert body["failed"] == 1

    by_name = {item["filename"]: item for item in body["items"]}
    assert by_name["invoice.png"]["success"] is True
    assert by_name["invoice.png"]["document"]["invoice_number"] == "INV-API-1"
    assert by_name["bad.txt"]["success"] is False
    assert by_name["bad.txt"]["error"]


def test_vendor_analytics_aggregates_by_vendor(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)
    for _ in range(2):
        with image_path.open("rb") as image:
            client.post("/api/upload", files={"file": ("invoice.png", image, "image/png")})

    response = client.get("/api/analytics/vendors")
    assert response.status_code == 200
    vendors = response.json()["vendors"]
    assert len(vendors) == 1
    assert vendors[0]["document_count"] == 2
    assert float(vendors[0]["total_amount"]) == 240.0
    assert float(vendors[0]["average_amount"]) == 120.0


def test_anomaly_report_flags_low_confidence_and_duplicates(tmp_path: Path) -> None:
    client = make_client(tmp_path, confidence_threshold=0.99)
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)
    for _ in range(2):
        with image_path.open("rb") as image:
            client.post("/api/upload", files={"file": ("invoice.png", image, "image/png")})

    response = client.get("/api/analytics/anomalies")
    assert response.status_code == 200
    report = response.json()
    kinds = {anomaly["kind"] for anomaly in report["anomalies"]}
    assert "low_confidence" in kinds
    assert "duplicate" in kinds
    assert report["total"] == report["high_count"] + report["medium_count"] + report["low_count"]
