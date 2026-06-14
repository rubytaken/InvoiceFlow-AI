from __future__ import annotations

from pathlib import Path
import subprocess
import sys

from app.ml.predict_document_type import DocumentTypePredictor
from app.ml.train_document_classifier import train_classifier
from scripts.generate_synthetic_invoices import generate_demo_files, generate_training_examples


def test_synthetic_training_examples_are_deterministic() -> None:
    first = generate_training_examples(seed=42, count_per_class=4)
    second = generate_training_examples(seed=42, count_per_class=4)

    assert first == second
    assert {record["label"] for record in first} == {"invoice", "receipt", "unknown"}
    assert len(first) == 12
    assert any("Fatura No" in record["text"] for record in first)


def test_demo_generator_creates_pdf_and_image_samples(tmp_path: Path) -> None:
    paths = generate_demo_files(tmp_path, seed=7)

    assert any(path.suffix == ".pdf" for path in paths)
    assert any(path.suffix == ".png" for path in paths)
    assert all(path.exists() for path in paths)


def test_trained_classifier_can_be_loaded(tmp_path: Path) -> None:
    model_path = tmp_path / "classifier.joblib"
    records = generate_training_examples(seed=4, count_per_class=30)

    metrics = train_classifier(records, model_path)
    prediction = DocumentTypePredictor(model_path).predict(
        "INVOICE Invoice No INV-100 Invoice Date 2025-01-01 Amount Due USD 900"
    )

    assert model_path.exists()
    assert metrics["accuracy"] >= 0.8
    assert prediction.label == "invoice"
    assert prediction.source in {"model", "rules"}

    turkish_prediction = DocumentTypePredictor(model_path).predict(
        "e-Arşiv Fatura Fatura No ARS202600001 Fatura Tarihi 14-06-2026 Ödenecek Tutar 125,00TL"
    )
    assert turkish_prediction.label == "invoice"


def test_run_demo_script_can_be_invoked_directly(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parents[1] / "scripts" / "run_demo.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Classifier accuracy" in result.stdout
