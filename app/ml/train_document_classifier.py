from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


def train_classifier(
    records: list[dict[str, str]],
    model_path: Path,
) -> dict[str, Any]:
    texts = [record["text"] for record in records]
    labels = [record["label"] for record in records]
    train_texts, test_texts, train_labels, test_labels = train_test_split(
        texts,
        labels,
        test_size=0.25,
        random_state=42,
        stratify=labels,
    )
    pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    min_df=1,
                    max_features=12000,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )
    pipeline.fit(train_texts, train_labels)
    predictions = pipeline.predict(test_texts)
    accuracy = float(accuracy_score(test_labels, predictions))
    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_path)
    return {
        "accuracy": accuracy,
        "training_examples": len(train_texts),
        "test_examples": len(test_texts),
        "model_path": str(model_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the document type classifier.")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("sample_data/training_examples.json"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("app/ml/model_artifacts/document_classifier.joblib"),
    )
    args = parser.parse_args()
    records = json.loads(args.data.read_text(encoding="utf-8"))
    metrics = train_classifier(records, args.output)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
