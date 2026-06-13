from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    from app.ml.train_document_classifier import train_classifier
    from scripts.generate_synthetic_invoices import (
        generate_demo_files,
        generate_training_examples,
    )

    print("Generating synthetic InvoiceFlow data...")
    generate_demo_files(Path("sample_data"), seed=42)
    metrics = train_classifier(
        generate_training_examples(seed=42, count_per_class=100),
        Path("app/ml/model_artifacts/document_classifier.joblib"),
    )
    print(f"Classifier accuracy: {metrics['accuracy']:.1%}")
    print("Start the API: uvicorn app.main:app --reload")
    print("Start the UI:  streamlit run dashboard/streamlit_app.py")


if __name__ == "__main__":
    main()
