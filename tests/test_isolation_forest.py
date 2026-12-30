import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest

from app.ml.anomaly_detection.isolation_forest import (
    ANOMALY_FEATURES,
    predict_isolation_forest_anomalies,
    train_isolation_forest_models,
)


@pytest.fixture
def training_data():
    return pd.DataFrame(
        {
            "meter_id": [1, 1, 1, 2, 2, 2],
            "daily_ratio": [1.0, 1.1, 0.9, 1.0, 1.2, 0.8],
            "max_interval_ratio": [1.0, 1.2, 0.9, 1.1, 1.3, 0.8],
            "std_interval_ratio": [1.0, 0.9, 1.1, 1.0, 1.2, 0.8],
            "p95_interval_ratio": [1.0, 1.1, 0.9, 1.0, 1.2, 0.8],
            "high_interval_count": [2, 3, 1, 2, 4, 1],
            "total_excess_kwh": [0.2, 0.3, 0.1, 0.2, 0.4, 0.1],
            "max_excess_kwh": [0.1, 0.2, 0.1, 0.1, 0.3, 0.1],
        }
    )


@pytest.fixture
def trained_models(training_data):
    return train_isolation_forest_models(training_data)


@pytest.fixture
def prediction_data():
    return pd.DataFrame(
        {
            "meter_id": [1, 1, 2, 2],
            "date": pd.to_datetime(
                [
                    "2026-01-01",
                    "2026-01-02",
                    "2026-01-01",
                    "2026-01-02",
                ]
            ),
            "daily_ratio": [1.0, 1.1, 1.0, 1.2],
            "max_interval_ratio": [1.0, 1.2, 1.1, 1.3],
            "std_interval_ratio": [1.0, 0.9, 1.0, 1.2],
            "p95_interval_ratio": [1.0, 1.1, 1.0, 1.2],
            "high_interval_count": [2, 3, 2, 4],
            "total_excess_kwh": [0.2, 0.3, 0.2, 0.4],
            "max_excess_kwh": [0.1, 0.2, 0.1, 0.3],
        }
    )


# Training tests


def test_train_isolation_forest_models_success(training_data):
    models = train_isolation_forest_models(training_data)

    assert set(models.keys()) == {1, 2}
    assert all(isinstance(model, IsolationForest) for model in models.values())


def test_train_isolation_forest_models_separate_models(training_data):
    models = train_isolation_forest_models(training_data)

    assert models[1] is not models[2]


def test_train_isolation_forest_models_empty_data():
    with pytest.raises(
        ValueError,
        match="Training data cannot be empty",
    ):
        train_isolation_forest_models(pd.DataFrame())


def test_train_isolation_forest_models_missing_columns(training_data):
    data = training_data.drop(columns=["daily_ratio"])

    with pytest.raises(
        ValueError,
        match="Training data is missing required columns",
    ):
        train_isolation_forest_models(data)


def test_train_isolation_forest_models_missing_values(training_data):
    data = training_data.copy()
    data["daily_ratio"] = data["daily_ratio"].astype(float)
    data.loc[0, "daily_ratio"] = np.nan

    with pytest.raises(
        ValueError,
        match="Training features contain missing values",
    ):
        train_isolation_forest_models(data)


def test_train_isolation_forest_models_insufficient_records(training_data):
    data = training_data[training_data["meter_id"] == 1].copy()
    data = pd.concat([data, training_data.iloc[[3]]], ignore_index=True)
    data = data[data["meter_id"] == 1].iloc[:1]

    with pytest.raises(
        ValueError,
        match="Meter 1 needs at least 2 training records",
    ):
        train_isolation_forest_models(data)


def test_train_isolation_forest_models_input_unchanged(training_data):
    original = training_data.copy(deep=True)

    train_isolation_forest_models(training_data)

    pd.testing.assert_frame_equal(training_data, original)


def test_train_isolation_forest_models_uses_seven_features(training_data):
    models = train_isolation_forest_models(training_data)

    for model in models.values():
        assert model.n_features_in_ == len(ANOMALY_FEATURES)


# Prediction tests


def test_predict_isolation_forest_anomalies_success(
    prediction_data,
    trained_models,
):
    result = predict_isolation_forest_anomalies(
        prediction_data,
        trained_models,
    )

    assert len(result) == 4
    assert "prediction" in result.columns
    assert "is_anomaly" in result.columns
    assert "anomaly_score" in result.columns
    assert set(result["meter_id"]) == {1, 2}


def test_predict_isolation_forest_anomalies_prediction_values(
    prediction_data,
    trained_models,
):
    result = predict_isolation_forest_anomalies(
        prediction_data,
        trained_models,
    )

    assert result["prediction"].isin([-1, 1]).all()
    assert result["is_anomaly"].isin([True, False]).all()
    assert (result["is_anomaly"] == (result["prediction"] == -1)).all()


def test_predict_isolation_forest_anomalies_empty_data():
    with pytest.raises(
        ValueError,
        match="Input data cannot be empty",
    ):
        predict_isolation_forest_anomalies(
            pd.DataFrame(),
            {},
        )


def test_predict_isolation_forest_anomalies_missing_columns(
    prediction_data,
    trained_models,
):
    data = prediction_data.drop(columns=["daily_ratio"])

    with pytest.raises(
        ValueError,
        match="Input data is missing required columns",
    ):
        predict_isolation_forest_anomalies(data, trained_models)


def test_predict_isolation_forest_anomalies_missing_values(
    prediction_data,
    trained_models,
):
    data = prediction_data.copy()
    data.loc[0, "daily_ratio"] = np.nan

    with pytest.raises(
        ValueError,
        match="Input features contain missing values",
    ):
        predict_isolation_forest_anomalies(data, trained_models)


def test_predict_isolation_forest_anomalies_unknown_meter(
    prediction_data,
    trained_models,
):
    data = prediction_data.copy()
    data["meter_id"] = 999

    with pytest.raises(
        ValueError,
        match="No trained model found for meter 999",
    ):
        predict_isolation_forest_anomalies(data, trained_models)


def test_predict_isolation_forest_anomalies_input_unchanged(
    prediction_data,
    trained_models,
):
    original = prediction_data.copy(deep=True)

    predict_isolation_forest_anomalies(
        prediction_data,
        trained_models,
    )

    pd.testing.assert_frame_equal(prediction_data, original)


def test_predict_isolation_forest_anomalies_finite_scores(
    prediction_data,
    trained_models,
):
    result = predict_isolation_forest_anomalies(
        prediction_data,
        trained_models,
    )

    assert np.isfinite(result["anomaly_score"]).all()
