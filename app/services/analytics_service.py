from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document
from app.db.schemas import (
    AnalyticsPoint,
    AnalyticsSummary,
    Anomaly,
    AnomalyReport,
    VendorAnalytics,
    VendorStat,
)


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

    def vendor_analytics(self) -> VendorAnalytics:
        documents = list(self.session.scalars(select(Document)).all())
        groups: defaultdict[str, list[Document]] = defaultdict(list)
        for document in documents:
            groups[document.vendor_name or "Unknown"].append(document)

        stats: list[VendorStat] = []
        for vendor_name, group in groups.items():
            total_amount = sum((doc.total or Decimal("0")) for doc in group)
            total_tax = sum((doc.tax or Decimal("0")) for doc in group)
            count = len(group)
            average_amount = (
                (total_amount / count).quantize(Decimal("0.01")) if count else Decimal("0.00")
            )
            average_confidence = (
                sum(doc.confidence_score for doc in group) / count if count else 0.0
            )
            dates = [doc.invoice_date for doc in group if doc.invoice_date]
            currencies = sorted(
                {doc.currency for doc in group if doc.currency and doc.currency != "UNKNOWN"}
            )
            stats.append(
                VendorStat(
                    vendor_name=vendor_name,
                    document_count=count,
                    total_amount=Decimal(total_amount),
                    average_amount=average_amount,
                    total_tax=Decimal(total_tax),
                    average_confidence=round(average_confidence, 4),
                    last_invoice_date=max(dates) if dates else None,
                    currencies=currencies,
                )
            )
        stats.sort(key=lambda stat: stat.total_amount, reverse=True)
        return VendorAnalytics(vendors=stats)

    def anomalies(self, confidence_threshold: float = 0.75) -> AnomalyReport:
        documents = list(self.session.scalars(select(Document)).all())
        anomalies: list[Anomaly] = []

        # Per-vendor amount distribution for outlier detection.
        vendor_amounts: defaultdict[str, list[Decimal]] = defaultdict(list)
        for document in documents:
            if document.total is not None:
                vendor_amounts[document.vendor_name or "Unknown"].append(document.total)

        def add(document: Document, kind: str, severity: str, message: str) -> None:
            anomalies.append(
                Anomaly(
                    document_id=document.id,
                    vendor_name=document.vendor_name,
                    invoice_number=document.invoice_number,
                    kind=kind,  # type: ignore[arg-type]
                    severity=severity,  # type: ignore[arg-type]
                    message=message,
                )
            )

        for document in documents:
            if document.status == "failed":
                add(
                    document,
                    "failed_extraction",
                    "high",
                    "Extraction failed; document needs manual entry.",
                )
            if document.is_duplicate:
                add(
                    document,
                    "duplicate",
                    "high",
                    "Possible duplicate of an existing vendor and invoice-number pair.",
                )
            if document.total is None:
                add(document, "missing_total", "high", "No total amount was extracted.")
            if not document.invoice_number and document.document_type == "invoice":
                add(
                    document,
                    "missing_invoice_number",
                    "medium",
                    "Invoice is missing an invoice number.",
                )
            if document.confidence_score < confidence_threshold:
                add(
                    document,
                    "low_confidence",
                    "medium",
                    f"Confidence {document.confidence_score:.0%} is below the "
                    f"{confidence_threshold:.0%} threshold.",
                )
            if (
                document.subtotal is not None
                and document.total is not None
                and abs(
                    (document.subtotal + (document.tax or Decimal("0"))
                     - (document.discount or Decimal("0")))
                    - document.total
                )
                > Decimal("0.02")
            ):
                add(
                    document,
                    "arithmetic_mismatch",
                    "high",
                    "Subtotal + tax - discount does not equal the total.",
                )
            if (
                document.invoice_date is not None
                and document.due_date is not None
                and document.due_date < document.invoice_date
            ):
                add(
                    document,
                    "date_inconsistency",
                    "medium",
                    "Due date is earlier than the invoice date.",
                )

            # Statistical amount outlier within a vendor's history.
            if document.total is not None:
                peers = vendor_amounts[document.vendor_name or "Unknown"]
                if len(peers) >= 4:
                    mean = sum(peers) / len(peers)
                    variance = sum((amount - mean) ** 2 for amount in peers) / len(peers)
                    std = variance.sqrt()
                    if std > 0 and abs(document.total - mean) > 3 * std:
                        add(
                            document,
                            "amount_outlier",
                            "low",
                            f"Total {document.total} is unusual for this vendor "
                            f"(mean {mean:.2f}).",
                        )

        severity_counts = Counter(anomaly.severity for anomaly in anomalies)
        severity_rank = {"high": 0, "medium": 1, "low": 2}
        anomalies.sort(key=lambda anomaly: severity_rank[anomaly.severity])
        return AnomalyReport(
            anomalies=anomalies,
            total=len(anomalies),
            high_count=severity_counts["high"],
            medium_count=severity_counts["medium"],
            low_count=severity_counts["low"],
        )
