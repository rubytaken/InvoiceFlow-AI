from __future__ import annotations

from app.db.schemas import ExtractedDocument


class ConfidenceService:
    WEIGHTS = {
        "document_type": 0.08,
        "vendor_name": 0.14,
        "invoice_number": 0.14,
        "receipt_number": 0.08,
        "invoice_date": 0.1,
        "due_date": 0.05,
        "currency": 0.08,
        "subtotal": 0.09,
        "tax": 0.08,
        "discount": 0.03,
        "total": 0.18,
        "payment_method": 0.03,
    }

    def document_score(self, document: ExtractedDocument, raw_text: str) -> float:
        relevant_weights = dict(self.WEIGHTS)
        if document.document_type == "receipt":
            relevant_weights["receipt_number"] = relevant_weights.pop("invoice_number")
            relevant_weights.pop("due_date", None)
        elif document.document_type == "invoice":
            relevant_weights.pop("receipt_number", None)

        total_weight = sum(relevant_weights.values())
        weighted = sum(
            document.field_confidence.get(field, 0.0) * weight
            for field, weight in relevant_weights.items()
        )
        score = weighted / total_weight if total_weight else 0.0
        if len(raw_text.strip()) < 30:
            score *= 0.45
        elif len(raw_text.strip()) < 80:
            score *= 0.8
        return round(max(0.0, min(1.0, score)), 4)
