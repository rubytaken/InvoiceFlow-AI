from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document
from app.db.schemas import AnalyticsPoint, AnalyticsSummary


class AnalyticsService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def summary(self) -> AnalyticsSummary:
        documents = list(self.session.scalars(select(Document)).all())
        invoice_total = sum(
            (document.total or Decimal("0"))
            for document in documents
            if document.document_type == "invoice"
        )
        average_confidence = (
            sum(document.confidence_score for document in documents) / len(documents)
            if documents
            else 0.0
        )
        vendors = Counter(document.vendor_name or "Unknown" for document in documents)
        statuses = Counter(document.status for document in documents)
        monthly: defaultdict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        monthly_tax: defaultdict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        for document in documents:
            if document.invoice_date:
                month = document.invoice_date.strftime("%Y-%m")
                monthly[month] += document.total or Decimal("0")
                monthly_tax[month] += document.tax or Decimal("0")

        confidence_buckets = Counter()
        for document in documents:
            if document.confidence_score >= 0.85:
                confidence_buckets["High (85-100%)"] += 1
            elif document.confidence_score >= 0.65:
                confidence_buckets["Medium (65-84%)"] += 1
            else:
                confidence_buckets["Low (0-64%)"] += 1

        return AnalyticsSummary(
            total_documents=len(documents),
            total_invoice_amount=invoice_total,
            average_confidence_score=round(average_confidence, 4),
            needs_review_count=statuses["needs_review"],
            duplicate_count=sum(document.is_duplicate for document in documents),
            failed_count=statuses["failed"],
            vendor_distribution=[
                AnalyticsPoint(label=label, value=value) for label, value in vendors.most_common()
            ],
            monthly_spending=[
                AnalyticsPoint(label=label, value=value) for label, value in sorted(monthly.items())
            ],
            status_breakdown=[
                AnalyticsPoint(label=label, value=value) for label, value in statuses.items()
            ],
            confidence_distribution=[
                AnalyticsPoint(label=label, value=confidence_buckets[label])
                for label in ("High (85-100%)", "Medium (65-84%)", "Low (0-64%)")
            ],
            tax_over_time=[
                AnalyticsPoint(label=label, value=value)
                for label, value in sorted(monthly_tax.items())
            ],
        )
