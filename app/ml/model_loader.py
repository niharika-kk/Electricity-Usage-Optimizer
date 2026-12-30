from functools import lru_cache
from pathlib import Path

import joblib  # type: ignore[import-untyped]
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestRegressor

MODEL_PATH = Path(__file__).resolve().parent / "models" / "random_forest_model.joblib"

ANOMALY_MODEL_PATH = (
    Path(__file__).resolve().parent / "models" / "anomaly_isolation_forest.joblib"
)

ANOMALY_BASELINE_PATH = (
    Path(__file__).resolve().parent / "models" / "anomaly_baselines.joblib"
)


@lru_cache(maxsize=1)
def load_model() -> RandomForestRegressor:
    """Load the saved Random Forest forecasting model."""

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Trained model not found at: {MODEL_PATH}")

    model = joblib.load(MODEL_PATH)

    if not isinstance(model, RandomForestRegressor):
        raise TypeError("Saved model is not a Random Forest model.")

    print("Random Forest model loaded successfully.")

    return model


@lru_cache(maxsize=1)
def load_anomaly_models() -> dict[int, IsolationForest]:
    """Load the five saved meter-specific anomaly models."""

    if not ANOMALY_MODEL_PATH.is_file():
        raise FileNotFoundError(f"Anomaly models not found at: {ANOMALY_MODEL_PATH}")

    models = joblib.load(ANOMALY_MODEL_PATH)

    if not isinstance(models, dict) or not models:
        raise TypeError("Saved anomaly models must be a non-empty dictionary.")

    for meter_id, model in models.items():
        if not isinstance(meter_id, int):
            raise TypeError("Anomaly model keys must be integer meter IDs.")

        if not isinstance(model, IsolationForest):
            raise TypeError(f"Invalid Isolation Forest model for meter {meter_id}.")

    print("Isolation Forest anomaly models loaded successfully.")
    print("Models loaded:", len(models))

    return models


@lru_cache(maxsize=1)
def load_anomaly_baselines() -> dict[str, pd.DataFrame]:
    """Load the saved hourly and seasonal anomaly baselines."""

    if not ANOMALY_BASELINE_PATH.is_file():
        raise FileNotFoundError(
            f"Anomaly baselines not found at: {ANOMALY_BASELINE_PATH}"
        )

    baselines = joblib.load(ANOMALY_BASELINE_PATH)

    if not isinstance(baselines, dict):
        raise TypeError("Saved anomaly baselines must be a dictionary.")

    required_keys = {
        "hourly_baselines",
        "seasonal_baselines",
    }

    if not required_keys.issubset(baselines):
        raise ValueError("Saved anomaly baselines are missing required keys.")

    for key in required_keys:
        if not isinstance(baselines[key], pd.DataFrame):
            raise TypeError(f"Anomaly baseline '{key}' must be a pandas DataFrame.")

    print("Anomaly detection baselines loaded successfully.")

    return baselines
