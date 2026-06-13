from datetime import date
from decimal import Decimal

from app.db.schemas import ExtractedDocument
from app.services.confidence_service import ConfidenceService
from app.services.validation_service import ValidationService


def make_document(**overrides: object) -> ExtractedDocument:
    values: dict[str, object] = {
        "document_type": "invoice",
        "vendor_name": "ACME",
        "invoice_number": "INV-1",
        "invoice_date": date(2025, 4, 12),
        "due_date": date(2025, 5, 12),
        "currency": "USD",
        "subtotal": Decimal("100.00"),
        "tax": Decimal("20.00"),
        "discount": Decimal("0.00"),
        "total": Decimal("120.00"),
        "field_confidence": {
            "vendor_name": 0.9,
            "invoice_number": 0.95,
            "invoice_date": 0.9,
            "total": 0.95,
        },
    }
    values.update(overrides)
    return ExtractedDocument(**values)


def test_validation_flags_arithmetic_and_date_problems() -> None:
    document = make_document(
        total=Decimal("90.00"),
        due_date=date(2025, 4, 1),
    )

    result = ValidationService().validate(document, raw_text="x" * 100)

    assert "Total does not match subtotal + tax - discount" in result.warnings
    assert "Due date is earlier than invoice date" in result.warnings
    assert result.status == "needs_review"


def test_validation_marks_short_ocr_as_failed() -> None:
    result = ValidationService().validate(make_document(), raw_text="too short")

    assert result.status == "failed"
    assert "Low OCR quality" in result.warnings


def test_confidence_service_penalizes_missing_fields_and_short_ocr() -> None:
    document = make_document(invoice_number=None)

    score = ConfidenceService().document_score(document, raw_text="short")

    assert score < 0.75


def test_duplicate_invoice_is_flagged() -> None:
    result = ValidationService().validate(
        make_document(),
        raw_text="x" * 100,
        duplicate_exists=True,
    )

    assert result.is_duplicate is True
    assert "Possible duplicate invoice" in result.warnings
