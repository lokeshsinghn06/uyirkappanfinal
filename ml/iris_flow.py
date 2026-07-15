from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


@dataclass
class IrisModelResult:
    accuracy: float
    report: str
    model_path: Path


def load_dataset() -> tuple[np.ndarray, np.ndarray, list[str]]:
    iris = load_iris()
    X = iris.data
    y = iris.target
    target_names = iris.target_names.tolist()
    return X, y, target_names


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=100,
                    random_state=42,
                    max_depth=5,
                    n_jobs=-1,
                ),
            ),
        ]
    )


def train_model(X: np.ndarray, y: np.ndarray) -> Pipeline:
    pipeline = build_pipeline()
    pipeline.fit(X, y)
    return pipeline


def evaluate_model(pipeline: Pipeline, X_test: np.ndarray, y_test: np.ndarray, target_names: list[str]) -> IrisModelResult:
    y_pred = pipeline.predict(X_test)
    accuracy = float(accuracy_score(y_test, y_pred))
    report = classification_report(y_test, y_pred, target_names=target_names, zero_division=0)
    model_path = Path(__file__).resolve().parent / "iris_classifier.joblib"
    return IrisModelResult(accuracy=accuracy, report=report, model_path=model_path)


def save_model(pipeline: Pipeline, path: Path) -> None:
    joblib.dump(pipeline, path)


def load_model(path: Path) -> Pipeline:
    return joblib.load(path)


def predict_sample(pipeline: Pipeline, sample: list[float], target_names: list[str]) -> dict[str, object]:
    features = np.array(sample, dtype=float).reshape(1, -1)
    prediction = int(pipeline.predict(features)[0])
    probabilities = pipeline.predict_proba(features)[0].tolist()
    return {
        "prediction": prediction,
        "prediction_name": target_names[prediction],
        "probabilities": probabilities,
        "sample": sample,
    }


def create_sample_values() -> list[float]:
    X, _, _ = load_dataset()
    return X.mean(axis=0).tolist()


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train and evaluate an Iris dataset model flow.")
    parser.add_argument(
        "--predict",
        nargs=4,
        type=float,
        metavar=("sepal_length", "sepal_width", "petal_length", "petal_width"),
        help="Predict the iris class for a single sample.",
    )
    parser.add_argument(
        "--force-train",
        action="store_true",
        help="Force training a new model even if one already exists.",
    )
    parser.add_argument(
        "--output-json",
        action="store_true",
        help="Print evaluation or prediction output as JSON.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    X, y, target_names = load_dataset()

    model_path = Path(__file__).resolve().parent / "iris_classifier.joblib"
    pipeline: Pipeline

    if model_path.exists() and not args.force_train:
        pipeline = load_model(model_path)
        trained = False
    else:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        pipeline = train_model(X_train, y_train)
        result = evaluate_model(pipeline, X_test, y_test, target_names)
        save_model(pipeline, result.model_path)
        trained = True

    if args.predict:
        prediction = predict_sample(pipeline, args.predict, target_names)
        if args.output_json:
            print(json.dumps(prediction, indent=2))
        else:
            print("Iris prediction")
            print("--------------")
            print(f"Sample: {prediction['sample']}")
            print(f"Predicted class: {prediction['prediction_name']} ({prediction['prediction']})")
            print(f"Class probabilities: {prediction['probabilities']}")
        return 0

    if trained:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        result = evaluate_model(pipeline, X_test, y_test, target_names)
        output = {
            "accuracy": result.accuracy,
            "classification_report": result.report,
            "model_path": str(result.model_path),
        }
    else:
        sample = create_sample_values()
        prediction = predict_sample(pipeline, sample, target_names)
        output = {
            "message": "Loaded saved model. Use --predict to classify custom samples.",
            "example_prediction": prediction,
            "model_path": str(model_path),
        }

    if args.output_json:
        print(json.dumps(output, indent=2))
    else:
        if trained:
            print("Iris dataset model flow completed successfully.")
            print(f"Accuracy: {output['accuracy']:.4f}")
            print("Classification report:")
            print(output["classification_report"])
            print(f"Saved model: {output['model_path']}" )
        else:
            print(output["message"])
            print(f"Example prediction: {output['example_prediction']}")
            print(f"Loaded model: {output['model_path']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
