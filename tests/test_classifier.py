from app.ml.predict_document_type import DocumentTypePredictor


def test_rule_based_classifier_fallback() -> None:
    predictor = DocumentTypePredictor(model_path="missing-model.joblib")

    assert predictor.predict("Invoice No INV-100 Amount Due 120 USD").label == "invoice"
    assert predictor.predict("Receipt No R-10 Cash Paid Total 20").label == "receipt"
    assert predictor.predict("A short unrelated memo").label == "unknown"


def test_classifier_recognizes_turkish_invoice_terms() -> None:
    predictor = DocumentTypePredictor()

    prediction = predictor.predict(
        "e-Arşiv Fatura Fatura No ARS2023000195523 Fatura Tarihi 12-11-2023 Ödenecek Tutar 5,36TL"
    )

    assert prediction.label == "invoice"
    assert prediction.confidence >= 0.75
