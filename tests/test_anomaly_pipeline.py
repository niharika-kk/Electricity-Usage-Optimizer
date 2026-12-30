import pandas as pd
import pytest

from app.ml.anomaly_detection import anomaly_pipeline


@pytest.fixture
def pipeline_data():
    readings = pd.DataFrame(
        {
            "meter_id": [1, 1, 2, 2],
            "reading_timestamp": pd.to_datetime(
                [
                    "2026-01-01 00:00",
                    "2026-01-01 00:15",
                    "2026-01-01 00:00",
                    "2026-01-01 00:15",
                ]
            ),
        }
    )

    training_readings = readings.iloc[:2].copy()
    testing_readings = readings.iloc[2:].copy()

    training_features = pd.DataFrame(
        {
            "meter_id": [1],
            "date": pd.to_datetime(["2026-01-01"]),
            "daily_ratio": [1.0],
        }
    )

    testing_features = pd.DataFrame(
        {
            "meter_id": [2],
            "date": pd.to_datetime(["2026-01-01"]),
            "daily_ratio": [1.2],
        }
    )

    hourly_baselines = pd.DataFrame({"baseline": [1.0]})
    seasonal_baselines = pd.DataFrame({"baseline": [1.0]})

    models = {1: "model_1", 2: "model_2"}

    training_results = training_features.copy()
    training_results["is_anomaly"] = False

    testing_results = testing_features.copy()
    testing_results["is_anomaly"] = True

    daily_labels = pd.DataFrame(
        {
            "meter_id": [2],
            "date": pd.to_datetime(["2026-01-01"]),
            "synthetic_event": [True],
        }
    )

    metrics = {"accuracy": 0.95}

    return {
        "readings": readings,
        "training_readings": training_readings,
        "testing_readings": testing_readings,
        "training_features": training_features,
        "testing_features": testing_features,
        "hourly_baselines": hourly_baselines,
        "seasonal_baselines": seasonal_baselines,
        "models": models,
        "training_results": training_results,
        "testing_results": testing_results,
        "daily_labels": daily_labels,
        "metrics": metrics,
    }


def test_run_anomaly_detection_pipeline_success(
    monkeypatch,
    tmp_path,
    pipeline_data,
):
    data = pipeline_data

    monkeypatch.setattr(
        anomaly_pipeline,
        "load_historical_readings",
        lambda: data["readings"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "split_anomaly_data",
        lambda readings: (
            data["training_readings"],
            data["testing_readings"],
        ),
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_training_baselines",
        lambda readings: (
            data["hourly_baselines"],
            data["seasonal_baselines"],
        ),
    )

    feature_calls = []

    def mock_create_features(readings, hourly, seasonal):
        feature_calls.append(readings)
        if readings is data["training_readings"]:
            return data["training_features"]
        return data["testing_features"]

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_daily_anomaly_features",
        mock_create_features,
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "train_isolation_forest_models",
        lambda features: data["models"],
    )

    prediction_calls = []

    def mock_predict(features, models):
        prediction_calls.append(features)
        if features is data["training_features"]:
            return data["training_results"]
        return data["testing_results"]

    monkeypatch.setattr(
        anomaly_pipeline,
        "predict_isolation_forest_anomalies",
        mock_predict,
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_synthetic_event_labels",
        lambda readings: data["daily_labels"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "evaluate_anomaly_detection",
        lambda results: data["metrics"],
    )

    model_directory = tmp_path / "models"

    monkeypatch.setattr(
        anomaly_pipeline.Path,
        "resolve",
        lambda self: model_directory / "anomaly_pipeline.py",
    )

    saved_objects = []

    def mock_dump(obj, path):
        saved_objects.append((obj, path))

    monkeypatch.setattr(anomaly_pipeline.joblib, "dump", mock_dump)

    result = anomaly_pipeline.run_anomaly_detection_pipeline()

    assert result["models"] is data["models"]
    assert result["hourly_baselines"] is data["hourly_baselines"]
    assert result["seasonal_baselines"] is data["seasonal_baselines"]
    assert result["training_results"] is data["training_results"]
    assert result["metrics"] is data["metrics"]

    assert len(feature_calls) == 2
    assert len(prediction_calls) == 2

    assert len(saved_objects) == 2
    assert saved_objects[0][0] is data["models"]
    assert saved_objects[1][0]["hourly_baselines"] is data["hourly_baselines"]
    assert saved_objects[1][0]["seasonal_baselines"] is data["seasonal_baselines"]

    assert (model_directory / "anomaly_isolation_forest.joblib").exists() is False
    assert (model_directory / "anomaly_baselines.joblib").exists() is False


def test_run_anomaly_detection_pipeline_missing_event_labels(
    monkeypatch,
    pipeline_data,
):
    data = pipeline_data

    monkeypatch.setattr(
        anomaly_pipeline,
        "load_historical_readings",
        lambda: data["readings"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "split_anomaly_data",
        lambda readings: (
            data["training_readings"],
            data["testing_readings"],
        ),
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_training_baselines",
        lambda readings: (
            data["hourly_baselines"],
            data["seasonal_baselines"],
        ),
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_daily_anomaly_features",
        lambda *args: data["testing_features"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "train_isolation_forest_models",
        lambda features: data["models"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "predict_isolation_forest_anomalies",
        lambda features, models: data["testing_results"],
    )

    incomplete_labels = pd.DataFrame(
        {
            "meter_id": [999],
            "date": pd.to_datetime(["2026-01-01"]),
            "synthetic_event": [True],
        }
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_synthetic_event_labels",
        lambda readings: incomplete_labels,
    )

    with pytest.raises(
        ValueError,
        match="Some testing records have no synthetic event labels",
    ):
        anomaly_pipeline.run_anomaly_detection_pipeline()


def test_run_anomaly_detection_pipeline_evaluation_called(
    monkeypatch,
    tmp_path,
    pipeline_data,
):
    data = pipeline_data
    evaluation_calls = []

    monkeypatch.setattr(
        anomaly_pipeline,
        "load_historical_readings",
        lambda: data["readings"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "split_anomaly_data",
        lambda readings: (
            data["training_readings"],
            data["testing_readings"],
        ),
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_training_baselines",
        lambda readings: (
            data["hourly_baselines"],
            data["seasonal_baselines"],
        ),
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_daily_anomaly_features",
        lambda *args: data["testing_features"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "train_isolation_forest_models",
        lambda features: data["models"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "predict_isolation_forest_anomalies",
        lambda features, models: data["testing_results"],
    )

    monkeypatch.setattr(
        anomaly_pipeline,
        "create_synthetic_event_labels",
        lambda readings: data["daily_labels"],
    )

    def mock_evaluate(results):
        evaluation_calls.append(results.copy())
        return data["metrics"]

    monkeypatch.setattr(
        anomaly_pipeline,
        "evaluate_anomaly_detection",
        mock_evaluate,
    )

    monkeypatch.setattr(
        anomaly_pipeline.Path,
        "resolve",
        lambda self: tmp_path / "anomaly_pipeline.py",
    )

    monkeypatch.setattr(
        anomaly_pipeline.joblib,
        "dump",
        lambda obj, path: None,
    )

    result = anomaly_pipeline.run_anomaly_detection_pipeline()

    assert len(evaluation_calls) == 1
    assert "synthetic_event" in evaluation_calls[0].columns
    assert result["metrics"] is data["metrics"]
