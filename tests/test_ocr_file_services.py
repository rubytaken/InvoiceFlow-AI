from __future__ import annotations

from pathlib import Path

import fitz
from PIL import Image

from app.services.file_service import FileService
from app.services.ocr_service import OCRPage, OCRService, TesseractEngine


class FakeEngine:
    def __init__(self) -> None:
        self.calls = 0

    def extract(self, image: Image.Image, page_number: int) -> OCRPage:
        self.calls += 1
        return OCRPage(page_number=page_number, text=f"page {page_number} invoice text")


def test_file_service_rejects_unsupported_extensions(tmp_path: Path) -> None:
    service = FileService(tmp_path, max_upload_bytes=100)

    try:
        service.save("malware.exe", "application/octet-stream", b"abc")
    except ValueError as error:
        assert "Unsupported file type" in str(error)
    else:
        raise AssertionError("Unsupported file should be rejected")


def test_ocr_service_processes_image_and_pdf_pages(tmp_path: Path) -> None:
    image_path = tmp_path / "invoice.png"
    Image.new("RGB", (300, 100), "white").save(image_path)

    pdf_path = tmp_path / "invoice.pdf"
    document = fitz.open()
    document.new_page()
    document.new_page()
    document.save(pdf_path)
    document.close()

    service = OCRService(engine=FakeEngine())
    image_result = service.process(image_path)
    pdf_result = service.process(pdf_path)

    assert image_result.page_count == 1
    assert pdf_result.page_count == 2
    assert "page 2 invoice text" in pdf_result.full_text


def test_tesseract_engine_preserves_detected_line_boundaries(monkeypatch) -> None:
    captured = {}
    data = {
        "text": ["Invoice", "No:", "INV-1", "Grand", "Total:", "120.00"],
        "left": [0] * 6,
        "top": [0] * 6,
        "width": [10] * 6,
        "height": [10] * 6,
        "conf": ["90"] * 6,
        "block_num": [1] * 6,
        "par_num": [1] * 6,
        "line_num": [1, 1, 1, 2, 2, 2],
    }

    def fake_image_to_data(*args, **kwargs):
        captured.update(kwargs)
        return data

    monkeypatch.setattr("pytesseract.image_to_data", fake_image_to_data)

    page = TesseractEngine(
        language="tur+eng",
        tessdata_dir=Path("data/tessdata"),
    ).extract(Image.new("RGB", (100, 100)), page_number=1)

    assert page.text == "Invoice No: INV-1\nGrand Total: 120.00"
    assert captured["lang"] == "tur+eng"
    expected_dir = Path("data/tessdata").resolve().as_posix()
    assert captured["config"] == f"--tessdata-dir {expected_dir} --psm 6"


def test_ocr_service_prefers_embedded_pdf_text(tmp_path: Path) -> None:
    pdf_path = tmp_path / "digital-invoice.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text(
        (72, 72),
        "Invoice No: INV-NATIVE-1\nInvoice Date: 2025-06-14\nGrand Total: 120.00 USD",
    )
    document.save(pdf_path)
    document.close()
    engine = FakeEngine()

    result = OCRService(engine=engine).process(pdf_path)

    assert "INV-NATIVE-1" in result.full_text
    assert engine.calls == 0
