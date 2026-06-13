from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base, create_database_engine
from app.db.schemas import (
    DocumentUpdate,
    ExtractedDocument,
    LineItemData,
    ValidationResult,
)
from app.services.analytics_service import AnalyticsService
from app.services.document_service import DocumentService
from app.services.export_service import ExportService


@pytest.fixture()
def session() -> Session:
    engine = create_database_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        yield db


def extracted(invoice_number: str = "INV-1") -> ExtractedDocument:
    return ExtractedDocument(
        document_type="invoice",
        vendor_name="ACME",
        invoice_number=invoice_number,
        invoice_date=date(2025, 4, 12),
        due_date=date(2025, 5, 12),
        currency="USD",
        subtotal=Decimal("100.00"),
        tax=Decimal("20.00"),
        discount=Decimal("0.00"),
        total=Decimal("120.00"),
        line_items=[
            LineItemData(
                description="Consulting",
                quantity=Decimal("1"),
                unit_price=Decimal("100.00"),
                tax=Decimal("20.00"),
                line_total=Decimal("120.00"),
            )
        ],
        field_confidence={"vendor_name": 0.9, "invoice_number": 0.95, "total": 0.95},
    )


def create_document(
    session: Session,
    invoice_number: str = "INV-1",
    file_path: str | None = None,
):
    return DocumentService(session).create(
        filename=f"{invoice_number}.pdf",
        file_path=file_path or f"data/uploads/{invoice_number}.pdf",
        mime_type="application/pdf",
        page_count=1,
        raw_text="x" * 100,
        extracted=extracted(invoice_number),
        validation=ValidationResult(status="processed"),
        confidence_score=0.91,
    )


def test_document_creation_persists_line_items(session: Session) -> None:
    document = create_document(session)

    stored = DocumentService(session).get(document.id)
    assert stored.vendor_name == "ACME"
    assert stored.total == Decimal("120.00")
    assert stored.line_items[0].description == "Consulting"


def test_update_creates_correction_logs_and_replaces_line_items(session: Session) -> None:
    document = create_document(session)
    update = DocumentUpdate(
        vendor_name="ACME International",
        line_items=[
            LineItemData(
                description="Updated consulting",
                quantity=Decimal("2"),
                unit_price=Decimal("50.00"),
                tax=Decimal("20.00"),
                line_total=Decimal("120.00"),
            )
        ],
    )

    updated = DocumentService(session).update(document.id, update)

    assert updated.vendor_name == "ACME International"
    assert updated.field_confidence["vendor_name"] == 1.0
    assert updated.line_items[0].description == "Updated consulting"
    assert {log.field_name for log in updated.correction_logs} == {"vendor_name", "line_items"}
    vendor_log = next(log for log in updated.correction_logs if log.field_name == "vendor_name")
    assert vendor_log.original_value == "ACME"
    assert vendor_log.corrected_value == "ACME International"


def test_duplicate_detection_uses_vendor_and_invoice_number(session: Session) -> None:
    first = create_document(session)

    assert DocumentService(session).duplicate_exists("ACME", "INV-1", exclude_id=first.id) is False
    create_document(session, invoice_number="INV-2")
    assert DocumentService(session).duplicate_exists("ACME", "INV-2", exclude_id=first.id) is True


def test_analytics_summary_contains_business_metrics(session: Session) -> None:
    create_document(session)

    summary = AnalyticsService(session).summary()

    assert summary.total_documents == 1
    assert summary.total_invoice_amount == Decimal("120.00")
    assert summary.vendor_distribution[0].label == "ACME"
    assert summary.monthly_spending[0].value == Decimal("120.00")


def test_export_service_builds_json_csv_and_three_sheet_excel(session: Session) -> None:
    create_document(session)
    service = ExportService(session)

    json_data = json.loads(service.to_json())
    csv_data = service.to_csv().decode("utf-8")
    workbook = pd.ExcelFile(BytesIO(service.to_excel()))

    assert json_data[0]["line_items"][0]["description"] == "Consulting"
    assert "invoice_number" in csv_data
    assert workbook.sheet_names == ["Documents", "Line Items", "Correction Logs"]


def test_delete_removes_stored_file(session: Session, tmp_path: Path) -> None:
    stored_file = tmp_path / "invoice.pdf"
    stored_file.write_bytes(b"pdf")
    document = create_document(session, file_path=str(stored_file))

    DocumentService(session).delete(document.id)

    assert stored_file.exists() is False
