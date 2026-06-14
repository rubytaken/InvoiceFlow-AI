from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib


@dataclass(frozen=True)
class DocumentTypePrediction:
    label: str
    confidence: float
    source: str


class DocumentTypePredictor:
    def __init__(self, model_path: str | Path | None = None, threshold: float = 0.55) -> None:
        default_path = Path(__file__).parent / "model_artifacts" / "document_classifier.joblib"
        self.model_path = Path(model_path) if model_path else default_path
        self.threshold = threshold
        self._model = None
        if self.model_path.exists():
            try:
                self._model = joblib.load(self.model_path)
            except (OSError, ValueError):
                self._model = None

    def predict(self, text: str) -> DocumentTypePrediction:
        rule_prediction = self._rule_based_prediction(text)
        if self._model is not None:
            probabilities = self._model.predict_proba([text])[0]
            classes = self._model.classes_
            best_index = int(probabilities.argmax())
            confidence = float(probabilities[best_index])
            label = str(classes[best_index]) if confidence >= self.threshold else "unknown"
            if rule_prediction.label != "unknown" and (
                label == "unknown" or rule_prediction.confidence > confidence
            ):
                return rule_prediction
            return DocumentTypePrediction(label, confidence, "model")
        return rule_prediction

    @staticmethod
    def _rule_based_prediction(text: str) -> DocumentTypePrediction:
        lower = text.lower()
        invoice_terms = (
            "invoice no",
            "invoice #",
            "invoice date",
            "amount due",
            "bill to",
            "fatura no",
            "fatura tarihi",
            "ödenecek tutar",
            "odenecek tutar",
            "e-arşiv fatura",
            "e-arsiv fatura",
        )
        receipt_terms = ("receipt no", "transaction id", "cash", "card", "paid", "change")
        invoice_score = sum(term in lower for term in invoice_terms)
        receipt_score = sum(term in lower for term in receipt_terms)
        if invoice_score >= 2 and invoice_score > receipt_score:
            return DocumentTypePrediction("invoice", min(0.95, 0.55 + invoice_score * 0.1), "rules")
        if receipt_score >= 2 and receipt_score > invoice_score:
            return DocumentTypePrediction("receipt", min(0.95, 0.55 + receipt_score * 0.1), "rules")
        return DocumentTypePrediction("unknown", 0.35, "rules")
