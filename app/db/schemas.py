from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


DocumentType = Literal["invoice", "receipt", "unknown"]
DocumentStatus = Literal["processed", "needs_review", "failed"]


class LineItemData(BaseModel):
    description: str
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    tax: Decimal | None = None
    line_total: Decimal | None = None


class ExtractedDocument(BaseModel):
    document_type: DocumentType = "unknown"
    vendor_name: str | None = None
    invoice_number: str | None = None
    receipt_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str = "UNKNOWN"
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    discount: Decimal | None = None
    total: Decimal | None = None
    payment_method: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    vendor_address: str | None = None
    line_items: list[LineItemData] = Field(default_factory=list)
    field_confidence: dict[str, float] = Field(default_factory=dict)


class ValidationResult(BaseModel):
    warnings: list[str] = Field(default_factory=list)
    status: DocumentStatus = "processed"
    is_duplicate: bool = False


class DocumentUpdate(BaseModel):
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
    line_items: list[LineItemData] | None = None
    status: DocumentStatus | None = None


class LineItemRead(LineItemData):
    id: int
    document_id: int
    model_config = ConfigDict(from_attributes=True)


class CorrectionLogRead(BaseModel):
    id: int
    document_id: int
    field_name: str
    original_value: str | None
    corrected_value: str | None
    corrected_by: str
    corrected_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DocumentRead(BaseModel):
    id: int
    filename: str
    file_path: str
    mime_type: str
    page_count: int
    document_type: DocumentType
    vendor_name: str | None
    invoice_number: str | None
    receipt_number: str | None
    invoice_date: date | None
    due_date: date | None
    currency: str
    subtotal: Decimal | None
    tax: Decimal | None
    discount: Decimal | None
    total: Decimal | None
    payment_method: str | None
    customer_name: str | None
    customer_address: str | None
    vendor_address: str | None
    field_confidence: dict[str, float]
    confidence_score: float
    status: DocumentStatus
    warnings: list[str]
    is_duplicate: bool
    created_at: datetime
    updated_at: datetime
    line_items: list[LineItemRead] = Field(default_factory=list)
    correction_logs: list[CorrectionLogRead] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)


class DocumentList(BaseModel):
    items: list[DocumentRead]
    total: int
    offset: int
    limit: int


class RawTextResponse(BaseModel):
    document_id: int
    raw_text: str


class AnalyticsPoint(BaseModel):
    label: str
    value: Decimal | int | float


class AnalyticsSummary(BaseModel):
    total_documents: int
    total_invoice_amount: Decimal
    average_confidence_score: float
    needs_review_count: int
    duplicate_count: int
    failed_count: int
    vendor_distribution: list[AnalyticsPoint]
    monthly_spending: list[AnalyticsPoint]
    status_breakdown: list[AnalyticsPoint]
    confidence_distribution: list[AnalyticsPoint]
    tax_over_time: list[AnalyticsPoint]


class VendorStat(BaseModel):
    vendor_name: str
    document_count: int
    total_amount: Decimal
    average_amount: Decimal
    total_tax: Decimal
    average_confidence: float
    last_invoice_date: date | None = None
    currencies: list[str] = Field(default_factory=list)


class VendorAnalytics(BaseModel):
    vendors: list[VendorStat]


AnomalySeverity = Literal["high", "medium", "low"]
AnomalyKind = Literal[
    "duplicate",
    "amount_outlier",
    "arithmetic_mismatch",
    "missing_total",
    "missing_invoice_number",
    "low_confidence",
    "date_inconsistency",
    "failed_extraction",
]


class Anomaly(BaseModel):
    document_id: int
    vendor_name: str | None = None
    invoice_number: str | None = None
    kind: AnomalyKind
    severity: AnomalySeverity
    message: str


class AnomalyReport(BaseModel):
    anomalies: list[Anomaly]
    total: int
    high_count: int
    medium_count: int
    low_count: int


class BatchUploadItem(BaseModel):
    filename: str
    success: bool
    document: DocumentRead | None = None
    error: str | None = None


class BatchUploadResult(BaseModel):
    total: int
    succeeded: int
    failed: int
    items: list[BatchUploadItem]
