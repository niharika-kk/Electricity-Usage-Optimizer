import numpy as np
import pandas as pd
import pytest

from app.ml.anomaly_detection.anomaly_model_evaluation import (
    evaluate_anomaly_detection,
)


@pytest.fixture
def sample_results():
    return pd.DataFrame(
        {
            "synthetic_event": [False, False, True, True, False, True],
            "is_anomaly": [False, True, True, True, False, False],
        }
    )


def test_evaluate_anomaly_detection_success(sample_results):
    result = evaluate_anomaly_detection(sample_results)

    assert result["accuracy"] == pytest.approx(4 / 6)
    assert result["precision"] == pytest.approx(2 / 3)
    assert result["recall"] == pytest.approx(2 / 3)
    assert result["f1_score"] == pytest.approx(2 / 3)


def test_evaluate_anomaly_detection_confusion_matrix(sample_results):
    result = evaluate_anomaly_detection(sample_results)

    expected_matrix = np.array(
        [
            [2, 1],
            [1, 2],
        ]
    )

    np.testing.assert_array_equal(
        result["confusion_matrix"],
        expected_matrix,
    )


def test_evaluate_anomaly_detection_classification_report(sample_results):
    result = evaluate_anomaly_detection(sample_results)

    assert isinstance(result["classification_report"], str)
    assert "Normal" in result["classification_report"]
    assert "Synthetic Event" in result["classification_report"]


def test_evaluate_anomaly_detection_all_predictions_correct():
    data = pd.DataFrame(
        {
            "synthetic_event": [False, False, True, True],
            "is_anomaly": [False, False, True, True],
        }
    )

    result = evaluate_anomaly_detection(data)

    assert result["accuracy"] == 1.0
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0


def test_evaluate_anomaly_detection_all_predictions_wrong():
    data = pd.DataFrame(
        {
            "synthetic_event": [False, False, True, True],
            "is_anomaly": [True, True, False, False],
        }
    )

    result = evaluate_anomaly_detection(data)

    assert result["accuracy"] == 0.0
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1_score"] == 0.0


def test_evaluate_anomaly_detection_no_predicted_anomalies():
    data = pd.DataFrame(
        {
            "synthetic_event": [False, False, True, True],
            "is_anomaly": [False, False, False, False],
        }
    )

    result = evaluate_anomaly_detection(data)

    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1_score"] == 0.0


def test_evaluate_anomaly_detection_no_actual_events():
    data = pd.DataFrame(
        {
            "synthetic_event": [False, False, False],
            "is_anomaly": [False, True, False],
        }
    )

    result = evaluate_anomaly_detection(data)

    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1_score"] == 0.0


def test_evaluate_anomaly_detection_empty_data():
    with pytest.raises(ValueError, match="Testing data cannot be empty"):
        evaluate_anomaly_detection(pd.DataFrame())


def test_evaluate_anomaly_detection_missing_columns(sample_results):
    data = sample_results.drop(columns=["is_anomaly"])

    with pytest.raises(
        ValueError,
        match="Testing data is missing evaluation columns",
    ):
        evaluate_anomaly_detection(data)


def test_evaluate_anomaly_detection_missing_values(sample_results):
    sample_results["synthetic_event"] = sample_results["synthetic_event"].astype(object)
    sample_results.loc[0, "synthetic_event"] = np.nan

    with pytest.raises(
        ValueError,
        match="Evaluation columns contain missing values",
    ):
        evaluate_anomaly_detection(sample_results)


def test_evaluate_anomaly_detection_returns_expected_keys(sample_results):
    result = evaluate_anomaly_detection(sample_results)

    expected_keys = {
        "accuracy",
        "precision",
        "recall",
        "f1_score",
        "confusion_matrix",
        "classification_report",
    }

    assert set(result.keys()) == expected_keys
