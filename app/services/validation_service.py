from __future__ import annotations

from decimal import Decimal

from app.db.schemas import ExtractedDocument, ValidationResult
from app.services.confidence_service import ConfidenceService


class ValidationService:
    def __init__(self, confidence_threshold: float = 0.75) -> None:
        self.confidence_threshold = confidence_threshold
        self.confidence_service = ConfidenceService()

    def validate(
        self,
        document: ExtractedDocument,
        raw_text: str,
        duplicate_exists: bool = False,
    ) -> ValidationResult:
        warnings: list[str] = []
        if len(raw_text.strip()) < 30:
            warnings.append("Low OCR quality")
        if document.document_type == "invoice" and not document.invoice_number:
            warnings.append("Invoice number missing")
        if document.total is None:
            warnings.append("Total amount missing")

        for field_name in ("subtotal", "tax", "discount", "total"):
            value = getattr(document, field_name)
            if value is not None and value < 0:
                warnings.append(f"{field_name.replace('_', ' ').title()} must be positive")

        if document.invoice_date and document.due_date:
            if document.due_date < document.invoice_date:
                warnings.append("Due date is earlier than invoice date")

        if document.subtotal is not None and document.total is not None:
            expected = (
                document.subtotal
                + (document.tax or Decimal("0"))
                - (document.discount or Decimal("0"))
            )
            if abs(document.total - expected) > Decimal("0.02"):
                warnings.append("Total does not match subtotal + tax - discount")

        if document.currency == "UNKNOWN":
            warnings.append("Currency could not be detected")
        if duplicate_exists:
            warnings.append("Possible duplicate invoice")

        confidence = self.confidence_service.document_score(document, raw_text)
        if confidence < self.confidence_threshold:
            warnings.append("Processing confidence is below the review threshold")

        if len(raw_text.strip()) < 30:
            status = "failed"
        elif warnings:
            status = "needs_review"
        else:
            status = "processed"
        return ValidationResult(
            warnings=list(dict.fromkeys(warnings)),
            status=status,
            is_duplicate=duplicate_exists,
        )
