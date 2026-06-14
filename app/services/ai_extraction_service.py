from __future__ import annotations

import base64
import io
import json
import logging
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Protocol

import fitz
import requests
from PIL import Image
from pydantic import BaseModel, Field, ValidationError

from app.db.schemas import DocumentType, ExtractedDocument, LineItemData


logger = logging.getLogger(__name__)


class DocumentAnalyzer(Protocol):
    def enrich(self, raw_text: str, baseline: ExtractedDocument) -> ExtractedDocument: ...


class VisionDocumentAnalyzer(Protocol):
    def enrich_file(
        self,
        file_path: Path,
        baseline: ExtractedDocument,
    ) -> ExtractedDocument: ...


class AIExtractionPayload(BaseModel):
    document_type: DocumentType | None = None
    vendor_name: str | None = None
    invoice_number: str | None = None
    receipt_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str | None = None
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    discount: Decimal | None = None
    total: Decimal | None = None
    payment_method: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    vendor_address: str | None = None
    line_items: list[LineItemData] = Field(default_factory=list)


class NvidiaExtractionService:
    API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
    SCALAR_FIELDS = (
        "document_type",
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

    def __init__(
        self,
        api_key: str | None,
        model: str = "mistralai/mistral-medium-3.5-128b",
        api_url: str = API_URL,
        timeout: float = 60.0,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.api_url = api_url
        self.timeout = timeout
        self.session = session or requests.Session()

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def enrich(self, raw_text: str, baseline: ExtractedDocument) -> ExtractedDocument:
        if not self.enabled or not raw_text.strip():
            return baseline
        try:
            response = self.session.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": self._system_prompt(),
                        },
                        {
                            "role": "user",
                            "content": raw_text[:30000],
                        },
                    ],
                    "max_tokens": 2048,
                    "temperature": 0.1,
                    "top_p": 1.0,
                    "stream": False,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            payload = AIExtractionPayload.model_validate(self._parse_json(content))
        except (
            requests.RequestException,
            ValidationError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
        ) as error:
            logger.warning("NVIDIA document analysis failed; using local extraction: %s", error)
            return baseline
        return self._merge(baseline, payload)

    @staticmethod
    def _system_prompt() -> str:
        return (
            "You extract invoice and receipt data from OCR text. Return one JSON object only. "
            "Never infer values that are absent. Use null for missing scalar fields and [] for "
            "missing line items. Dates must use YYYY-MM-DD. Amounts must be decimal numbers "
            "without currency symbols. document_type must be invoice, receipt, or unknown. "
            "currency must be an ISO 4217 code such as TRY, USD, or EUR. Required JSON keys: "
            "document_type, vendor_name, invoice_number, receipt_number, invoice_date, "
            "due_date, currency, subtotal, tax, discount, total, payment_method, "
            "customer_name, customer_address, vendor_address, line_items. Each line item "
            "contains description, quantity, unit_price, tax, and line_total."
        )

    @staticmethod
    def _parse_json(content: object) -> dict[str, object]:
        if not isinstance(content, str):
            raise TypeError("Assistant content must be text.")
        start = content.find("{")
        end = content.rfind("}")
        if start < 0 or end < start:
            raise ValueError("Assistant response did not contain a JSON object.")
        parsed = json.loads(content[start : end + 1])
        if not isinstance(parsed, dict):
            raise ValueError("Assistant JSON must be an object.")
        return parsed

    @classmethod
    def _merge(
        cls,
        baseline: ExtractedDocument,
        payload: AIExtractionPayload,
    ) -> ExtractedDocument:
        data = baseline.model_dump()
        confidence = dict(baseline.field_confidence)
        for field_name in cls.SCALAR_FIELDS:
            value = getattr(payload, field_name)
            if value is None or value == "UNKNOWN":
                continue
            data[field_name] = value
            confidence[field_name] = max(confidence.get(field_name, 0.0), 0.9)
        if payload.line_items:
            data["line_items"] = payload.line_items
        data["field_confidence"] = confidence
        return ExtractedDocument.model_validate(data)


class NvidiaVisionExtractionService:
    API_URL = NvidiaExtractionService.API_URL

    def __init__(
        self,
        api_key: str | None,
        model: str = "minimaxai/minimax-m3",
        api_url: str = API_URL,
        timeout: float = 90.0,
        session: requests.Session | None = None,
        max_pages: int = 3,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.api_url = api_url
        self.timeout = timeout
        self.session = session or requests.Session()
        self.max_pages = max_pages

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def enrich_file(
        self,
        file_path: Path,
        baseline: ExtractedDocument,
    ) -> ExtractedDocument:
        if not self.enabled:
            return baseline
        try:
            image_parts = [
                {
                    "type": "image_url",
                    "image_url": {"url": self._as_data_url(image)},
                }
                for image in self._load_images(file_path)
            ]
            response = self.session.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": NvidiaExtractionService._system_prompt(),
                                },
                                *image_parts,
                            ],
                        }
                    ],
                    "max_tokens": 2048,
                    "temperature": 0.1,
                    "top_p": 0.95,
                    "stream": False,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            payload = AIExtractionPayload.model_validate(
                NvidiaExtractionService._parse_json(content)
            )
        except (
            requests.RequestException,
            ValidationError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            OSError,
            fitz.FileDataError,
        ) as error:
            logger.warning("NVIDIA vision analysis failed; using prior extraction: %s", error)
            return baseline
        return NvidiaExtractionService._merge(baseline, payload)

    def _load_images(self, file_path: Path) -> list[Image.Image]:
        if file_path.suffix.lower() != ".pdf":
            with Image.open(file_path) as image:
                return [image.convert("RGB")]
        document = fitz.open(file_path)
        try:
            images = []
            for page in list(document)[: self.max_pages]:
                pixmap = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                images.append(
                    Image.frombytes(
                        "RGB",
                        (pixmap.width, pixmap.height),
                        pixmap.samples,
                    )
                )
            return images
        finally:
            document.close()

    @staticmethod
    def _as_data_url(image: Image.Image) -> str:
        prepared = image.copy()
        prepared.thumbnail((1600, 1600))
        encoded = b""
        for quality in (75, 60, 45):
            buffer = io.BytesIO()
            prepared.save(buffer, format="JPEG", quality=quality, optimize=True)
            encoded = buffer.getvalue()
            if len(encoded) <= 180_000:
                break
        return f"data:image/jpeg;base64,{base64.b64encode(encoded).decode('ascii')}"
