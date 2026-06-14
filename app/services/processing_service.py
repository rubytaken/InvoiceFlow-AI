from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy.orm import Session

from app.services.ai_extraction_service import DocumentAnalyzer, VisionDocumentAnalyzer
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
        document_analyzer: DocumentAnalyzer | None = None,
        vision_document_analyzer: VisionDocumentAnalyzer | None = None,
    ) -> None:
        self.documents = DocumentService(session)
        self.ocr_service = ocr_service
        self.extraction = ExtractionService()
        self.confidence = ConfidenceService()
        self.validation = ValidationService(confidence_threshold)
        self.confidence_threshold = confidence_threshold
        self.document_analyzer = document_analyzer
        self.vision_document_analyzer = vision_document_analyzer

    def process(self, filename: str, file_path: Path, mime_type: str):
        ocr_result = self.ocr_service.process(file_path)
        extracted = self._extract(ocr_result.full_text, file_path)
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

    def reprocess(self, document_id: int):
        document = self.documents.get(document_id)
        ocr_result = self.ocr_service.process(Path(document.file_path))
        extracted = self._extract(ocr_result.full_text, Path(document.file_path))
        duplicate = self.documents.duplicate_exists(
            extracted.vendor_name,
            extracted.invoice_number,
            exclude_id=document.id,
        )
        validation = self.validation.validate(extracted, ocr_result.full_text, duplicate)
        score = self.confidence.document_score(extracted, ocr_result.full_text)
        return self.documents.replace_extraction(
            document_id=document.id,
            page_count=ocr_result.page_count,
            raw_text=ocr_result.full_text,
            extracted=extracted,
            validation=validation,
            confidence_score=score,
        )

    def _extract(self, raw_text: str, file_path: Path):
        baseline = self.extraction.extract(raw_text)
        if self.confidence.document_score(baseline, raw_text) >= self.confidence_threshold:
            return baseline
        with ThreadPoolExecutor(max_workers=2) as executor:
            vision_future = (
                executor.submit(
                    self.vision_document_analyzer.enrich_file,
                    file_path,
                    baseline,
                )
                if self.vision_document_analyzer is not None
                else None
            )
            text_future = (
                executor.submit(self.document_analyzer.enrich, raw_text, baseline)
                if self.document_analyzer is not None
                else None
            )
            vision_result = vision_future.result() if vision_future else baseline
            text_result = text_future.result() if text_future else baseline
        return self._merge_analyzer_results(baseline, vision_result, text_result)

    @staticmethod
    def _merge_analyzer_results(baseline, *results):
        data = baseline.model_dump()
        baseline_data = baseline.model_dump()
        confidence = dict(baseline.field_confidence)
        for result in results:
            result_data = result.model_dump()
            for field_name, value in result_data.items():
                if field_name in {"field_confidence", "line_items"}:
                    continue
                if value is not None and value != baseline_data[field_name]:
                    data[field_name] = value
            if result_data["line_items"] != baseline_data["line_items"]:
                data["line_items"] = result_data["line_items"]
            confidence.update(
                {
                    field_name: max(confidence.get(field_name, 0.0), value)
                    for field_name, value in result.field_confidence.items()
                }
            )
        data["field_confidence"] = confidence
        return type(baseline).model_validate(data)
