import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def evaluate_anomaly_detection(
    test_results: pd.DataFrame,
) -> dict[str, object]:
    """Evaluate anomaly detection using synthetic event labels."""

    required_columns = {
        "synthetic_event",
        "is_anomaly",
    }

    if test_results.empty:
        raise ValueError("Testing data cannot be empty.")

    if not required_columns.issubset(test_results.columns):
        raise ValueError("Testing data is missing evaluation columns.")

    if test_results[list(required_columns)].isnull().any().any():
        raise ValueError("Evaluation columns contain missing values.")

    actual = test_results["synthetic_event"].astype(bool)
    predicted = test_results["is_anomaly"].astype(bool)

    accuracy = accuracy_score(actual, predicted)
    precision = precision_score(
        actual,
        predicted,
        zero_division=0,
    )
    recall = recall_score(
        actual,
        predicted,
        zero_division=0,
    )
    f1 = f1_score(
        actual,
        predicted,
        zero_division=0,
    )

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=[False, True],
    )

    report = classification_report(
        actual,
        predicted,
        labels=[False, True],
        target_names=["Normal", "Synthetic Event"],
        zero_division=0,
    )

    metrics = {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "confusion_matrix": matrix,
        "classification_report": report,
    }

    print("\nAnomaly Detection Evaluation")
    print("----------------------------")
    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1-score:  {f1:.4f}")

    print("\nConfusion Matrix:")
    print(matrix)

    print("\nClassification Report:")
    print(report)

    return metrics
