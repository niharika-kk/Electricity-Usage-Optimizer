from typing import cast

import pandas as pd
from sklearn.ensemble import IsolationForest

ANOMALY_FEATURES = [
    "daily_ratio",
    "max_interval_ratio",
    "std_interval_ratio",
    "p95_interval_ratio",
    "high_interval_count",
    "total_excess_kwh",
    "max_excess_kwh",
]


def train_isolation_forest_models(
    training_data: pd.DataFrame,
) -> dict[int, IsolationForest]:
    """Train one Isolation Forest model for each meter."""

    if training_data.empty:
        raise ValueError("Training data cannot be empty.")

    required_columns = {"meter_id", *ANOMALY_FEATURES}

    if not required_columns.issubset(training_data.columns):
        raise ValueError("Training data is missing required columns.")

    if training_data[ANOMALY_FEATURES].isnull().any().any():
        raise ValueError("Training features contain missing values.")

    data = training_data.copy()
    data["meter_id"] = data["meter_id"].astype(int)

    models: dict[int, IsolationForest] = {}

    for meter_id, meter_data in data.groupby("meter_id"):
        meter_id = cast(int, meter_id)

        if len(meter_data) < 2:
            raise ValueError(f"Meter {meter_id} needs at least 2 training records.")

        model = IsolationForest(
            n_estimators=200,
            contamination="auto",
            random_state=42,
        )

        model.fit(meter_data[ANOMALY_FEATURES])

        models[meter_id] = model

    print("Seven-feature Isolation Forest training completed.")
    print("Models trained:", len(models))

    return models


def predict_isolation_forest_anomalies(
    data: pd.DataFrame,
    models: dict[int, IsolationForest],
) -> pd.DataFrame:
    """Predict anomalies using previously trained meter models."""

    if data.empty:
        raise ValueError("Input data cannot be empty.")

    required_columns = {"meter_id", "date", *ANOMALY_FEATURES}

    if not required_columns.issubset(data.columns):
        raise ValueError("Input data is missing required columns.")

    if data[ANOMALY_FEATURES].isnull().any().any():
        raise ValueError("Input features contain missing values.")

    data = data.copy()
    data["meter_id"] = data["meter_id"].astype(int)

    results = []

    for meter_id, meter_data in data.groupby("meter_id"):
        meter_id = cast(int, meter_id)

        if meter_id not in models:
            raise ValueError(f"No trained model found for meter {meter_id}.")

        model = models[meter_id]

        predictions = model.predict(meter_data[ANOMALY_FEATURES])

        result = meter_data.copy()
        result["prediction"] = predictions
        result["is_anomaly"] = predictions == -1
        result["anomaly_score"] = model.decision_function(meter_data[ANOMALY_FEATURES])

        results.append(result)

    final_results = pd.concat(results, ignore_index=True)

    print("Anomaly prediction completed.")
    print("Records analysed:", len(final_results))
    print("Detected anomalies:", final_results["is_anomaly"].sum())

    return final_results
