from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from app.services.confidence_service import ConfidenceService
from app.services.document_service import DocumentService
from app.services.extraction_service import ExtractionService
from app.services.ocr_service import OCRService
from app.services.validation_service import ValidationService


class ProcessingService:
    def __init__(
        self,
        session: Session,
        ocr_service: OCRService,
        confidence_threshold: float = 0.75,
    ) -> None:
        self.documents = DocumentService(session)
        self.ocr_service = ocr_service
        self.extraction = ExtractionService()
        self.confidence = ConfidenceService()
        self.validation = ValidationService(confidence_threshold)

    def process(self, filename: str, file_path: Path, mime_type: str):
        ocr_result = self.ocr_service.process(file_path)
        extracted = self.extraction.extract(ocr_result.full_text)
        duplicate = self.documents.duplicate_exists(
            extracted.vendor_name,
            extracted.invoice_number,
        )
        validation = self.validation.validate(extracted, ocr_result.full_text, duplicate)
        score = self.confidence.document_score(extracted, ocr_result.full_text)
        return self.documents.create(
            filename=filename,
            file_path=str(file_path),
            mime_type=mime_type,
            page_count=ocr_result.page_count,
            raw_text=ocr_result.full_text,
            extracted=extracted,
            validation=validation,
            confidence_score=score,
        )
