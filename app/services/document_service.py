from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import DocumentNotFoundError
from app.db.models import CorrectionLog, Document, LineItem
from app.db.schemas import DocumentUpdate, ExtractedDocument, ValidationResult
from app.services.confidence_service import ConfidenceService
from app.services.validation_service import ValidationService


class DocumentService:
    EDITABLE_FIELDS = (
        "vendor_name",
        "invoice_number",
        "receipt_number",
        "invoice_date",
        "due_date",
        "currency",
        "subtotal",
        "tax",
        "discount",
        "total",
        "payment_method",
        "customer_name",
        "customer_address",
        "vendor_address",
    )

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        *,
        filename: str,
        file_path: str,
        mime_type: str,
        page_count: int,
        raw_text: str,
        extracted: ExtractedDocument,
        validation: ValidationResult,
        confidence_score: float,
    ) -> Document:
        data = extracted.model_dump(exclude={"line_items"})
        document = Document(
            filename=filename,
            file_path=file_path,
            mime_type=mime_type,
            page_count=page_count,
            raw_text=raw_text,
            confidence_score=confidence_score,
            warnings=validation.warnings,
            status=validation.status,
            is_duplicate=validation.is_duplicate,
            **data,
        )
        document.line_items = [LineItem(**item.model_dump()) for item in extracted.line_items]
        self.session.add(document)
        self.session.commit()
        return self.get(document.id)

    def replace_extraction(
        self,
        *,
        document_id: int,
        page_count: int,
        raw_text: str,
        extracted: ExtractedDocument,
        validation: ValidationResult,
        confidence_score: float,
    ) -> Document:
        document = self.get(document_id)
        for field_name, value in extracted.model_dump(exclude={"line_items"}).items():
            setattr(document, field_name, value)
        document.page_count = page_count
        document.raw_text = raw_text
        document.confidence_score = confidence_score
        document.warnings = validation.warnings
        document.status = validation.status
        document.is_duplicate = validation.is_duplicate
        document.line_items = [LineItem(**item.model_dump()) for item in extracted.line_items]
        self.session.commit()
        return self.get(document.id)

    def get(self, document_id: int) -> Document:
        statement = (
            select(Document)
            .where(Document.id == document_id)
            .options(selectinload(Document.line_items), selectinload(Document.correction_logs))
        )
        document = self.session.scalar(statement)
        if document is None:
            raise DocumentNotFoundError(f"Document {document_id} was not found.")
        return document

    def list(
        self,
        *,
        search: str | None = None,
        document_type: str | None = None,
        status: str | None = None,
        min_confidence: float | None = None,
        max_confidence: float | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Document], int]:
        filters = []
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    Document.vendor_name.ilike(pattern),
                    Document.invoice_number.ilike(pattern),
                    Document.receipt_number.ilike(pattern),
                    Document.filename.ilike(pattern),
                )
            )
        if document_type:
            filters.append(Document.document_type == document_type)
        if status:
            filters.append(Document.status == status)
        if min_confidence is not None:
            filters.append(Document.confidence_score >= min_confidence)
        if max_confidence is not None:
            filters.append(Document.confidence_score <= max_confidence)
        if date_from:
            filters.append(Document.invoice_date >= date_from)
        if date_to:
            filters.append(Document.invoice_date <= date_to)

        total = self.session.scalar(select(func.count(Document.id)).where(*filters)) or 0
        statement = (
            select(Document)
            .where(*filters)
            .options(selectinload(Document.line_items), selectinload(Document.correction_logs))
            .order_by(Document.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self.session.scalars(statement).all()), int(total)

    def duplicate_exists(
        self,
        vendor_name: str | None,
        invoice_number: str | None,
        exclude_id: int | None = None,
    ) -> bool:
        if not vendor_name or not invoice_number:
            return False
        statement = select(func.count(Document.id)).where(
            func.lower(Document.vendor_name) == vendor_name.lower(),
            func.lower(Document.invoice_number) == invoice_number.lower(),
        )
        if exclude_id is not None:
            statement = statement.where(Document.id != exclude_id)
        return bool(self.session.scalar(statement))

    def update(self, document_id: int, update: DocumentUpdate) -> Document:
        document = self.get(document_id)
        fields_set = update.model_fields_set
        confidence = dict(document.field_confidence or {})

        for field_name in self.EDITABLE_FIELDS:
            if field_name not in fields_set:
                continue
            original = getattr(document, field_name)
            corrected = getattr(update, field_name)
            if original == corrected:
                continue
            self._log_change(document, field_name, original, corrected)
            setattr(document, field_name, corrected)
            confidence[field_name] = 1.0

        if "line_items" in fields_set and update.line_items is not None:
            original_items = [self._line_item_dict(item) for item in document.line_items]
            corrected_items = [item.model_dump(mode="json") for item in update.line_items]
            if original_items != corrected_items:
                self._log_change(document, "line_items", original_items, corrected_items)
                document.line_items = [LineItem(**item.model_dump()) for item in update.line_items]

        document.field_confidence = confidence
        extracted = self._as_extracted(document)
        duplicate = self.duplicate_exists(
            document.vendor_name,
            document.invoice_number,
            exclude_id=document.id,
        )
        validation = ValidationService().validate(extracted, document.raw_text, duplicate)
        document.warnings = validation.warnings
        document.is_duplicate = duplicate
        document.confidence_score = ConfidenceService().document_score(extracted, document.raw_text)
        document.status = (
            update.status if "status" in fields_set and update.status else validation.status
        )
        self.session.commit()
        return self.get(document.id)

    def delete(self, document_id: int) -> None:
        document = self.get(document_id)
        file_path = Path(document.file_path)
        self.session.delete(document)
        self.session.commit()
        if file_path.is_file():
            file_path.unlink()

    def _log_change(
        self,
        document: Document,
        field_name: str,
        original: object,
        corrected: object,
    ) -> None:
        document.correction_logs.append(
            CorrectionLog(
                field_name=field_name,
                original_value=self._serialize(original),
                corrected_value=self._serialize(corrected),
                corrected_by="user",
            )
        )

    @staticmethod
    def _serialize(value: object) -> str | None:
        if value is None:
            return None
        if isinstance(value, (str, date, Decimal)):
            return str(value)
        return json.dumps(value, default=str, ensure_ascii=False)

    @staticmethod
    def _line_item_dict(item: LineItem) -> dict[str, object]:
        return {
            "description": item.description,
            "quantity": str(item.quantity) if item.quantity is not None else None,
            "unit_price": str(item.unit_price) if item.unit_price is not None else None,
            "tax": str(item.tax) if item.tax is not None else None,
            "line_total": str(item.line_total) if item.line_total is not None else None,
        }

    @staticmethod
    def _as_extracted(document: Document) -> ExtractedDocument:
        return ExtractedDocument(
            document_type=document.document_type,
            vendor_name=document.vendor_name,
            invoice_number=document.invoice_number,
            receipt_number=document.receipt_number,
            invoice_date=document.invoice_date,
            due_date=document.due_date,
            currency=document.currency,
            subtotal=document.subtotal,
            tax=document.tax,
            discount=document.discount,
            total=document.total,
            payment_method=document.payment_method,
            customer_name=document.customer_name,
            customer_address=document.customer_address,
            vendor_address=document.vendor_address,
            line_items=[DocumentService._line_item_dict(item) for item in document.line_items],
            field_confidence=document.field_confidence,
        )
