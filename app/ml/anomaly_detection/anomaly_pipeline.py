from pathlib import Path

import joblib  # type: ignore[import-untyped]

from app.ml.anomaly_detection.anomaly_data_split import (
    split_anomaly_data,
)
from app.ml.anomaly_detection.anomaly_event_labels import (
    create_synthetic_event_labels,
)
from app.ml.anomaly_detection.anomaly_feature_engineering import (
    create_daily_anomaly_features,
    create_training_baselines,
)
from app.ml.anomaly_detection.anomaly_model_evaluation import (
    evaluate_anomaly_detection,
)
from app.ml.anomaly_detection.anomaly_preprocessing import (
    load_historical_readings,
)
from app.ml.anomaly_detection.isolation_forest import (
    predict_isolation_forest_anomalies,
    train_isolation_forest_models,
)


def run_anomaly_detection_pipeline() -> dict[str, object]:
    """Run the complete anomaly detection workflow."""

    # 1. Load historical readings.
    readings = load_historical_readings()

    # 2. Split readings chronologically.
    training_readings, testing_readings = split_anomaly_data(readings)

    # 3. Calculate baselines using training readings only.
    hourly_baselines, seasonal_baselines = create_training_baselines(training_readings)

    # 4. Create seven features for training and testing.
    training_features = create_daily_anomaly_features(
        training_readings,
        hourly_baselines,
        seasonal_baselines,
    )

    testing_features = create_daily_anomaly_features(
        testing_readings,
        hourly_baselines,
        seasonal_baselines,
    )

    # 5. Train one Isolation Forest model per meter.
    models = train_isolation_forest_models(training_features)

    # 6. Predict training and testing anomalies.
    training_results = predict_isolation_forest_anomalies(
        training_features,
        models,
    )

    testing_results = predict_isolation_forest_anomalies(
        testing_features,
        models,
    )

    # 7. Reconstruct synthetic event labels for evaluation.
    daily_labels = create_synthetic_event_labels(readings)

    testing_results = testing_results.merge(
        daily_labels,
        on=["meter_id", "date"],
        how="left",
        validate="one_to_one",
    )

    if testing_results["synthetic_event"].isna().any():
        raise ValueError("Some testing records have no synthetic event labels.")

    # 8. Evaluate anomaly detection performance.
    metrics = evaluate_anomaly_detection(testing_results)

    # 9. Save trained models and training baselines.
    model_directory = Path(__file__).resolve().parents[1] / "models"
    model_directory.mkdir(parents=True, exist_ok=True)

    model_path = model_directory / "anomaly_isolation_forest.joblib"
    baseline_path = model_directory / "anomaly_baselines.joblib"

    # Save all five meter-specific models.
    joblib.dump(models, model_path)

    # Save hourly and seasonal training baselines.
    joblib.dump(
        {
            "hourly_baselines": hourly_baselines,
            "seasonal_baselines": seasonal_baselines,
        },
        baseline_path,
    )

    print("\nAnomaly detection pipeline completed successfully.")
    print("Saved model file:", model_path)
    print("Saved baseline file:", baseline_path)

    return {
        "models": models,
        "hourly_baselines": hourly_baselines,
        "seasonal_baselines": seasonal_baselines,
        "training_results": training_results,
        "testing_results": testing_results,
        "metrics": metrics,
    }


if __name__ == "__main__":
    run_anomaly_detection_pipeline()
