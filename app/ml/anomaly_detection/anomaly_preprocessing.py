import numpy as np
import pandas as pd

from app.database import SessionLocal
from app.models import MeterReading

REQUIRED_COLUMNS = [
    "meter_id",
    "reading_timestamp",
    "energy_kwh",
    "avg_voltage",
    "avg_current",
    "frequency_hz",
]


def load_historical_readings() -> pd.DataFrame:
    """Load historical meter readings from PostgreSQL."""

    db = SessionLocal()

    try:
        readings = (
            db.query(
                MeterReading.meter_id,
                MeterReading.reading_timestamp,
                MeterReading.energy_kwh,
                MeterReading.avg_voltage,
                MeterReading.avg_current,
                MeterReading.frequency_hz,
            )
            .filter(MeterReading.reading_source == "historical")
            .order_by(
                MeterReading.meter_id,
                MeterReading.reading_timestamp,
            )
            .all()
        )

        data = pd.DataFrame(readings, columns=REQUIRED_COLUMNS)

    finally:
        db.close()

    if data.empty:
        raise ValueError("No historical readings found.")

    return preprocess_anomaly_data(data)


def preprocess_anomaly_data(data: pd.DataFrame) -> pd.DataFrame:
    """Validate and preprocess historical meter readings."""

    if data.empty:
        raise ValueError("Input dataset cannot be empty.")

    missing_columns = set(REQUIRED_COLUMNS) - set(data.columns)

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    processed_data = data[REQUIRED_COLUMNS].copy()

    processed_data["reading_timestamp"] = pd.to_datetime(
        processed_data["reading_timestamp"],
        format="mixed",
        errors="raise",
    )

    numeric_columns = [
        "energy_kwh",
        "avg_voltage",
        "avg_current",
        "frequency_hz",
    ]

    for column in numeric_columns:
        processed_data[column] = pd.to_numeric(
            processed_data[column],
            errors="raise",
        )

    if processed_data.isnull().any().any():
        raise ValueError("Input data contains missing values.")

    if not np.isfinite(processed_data[numeric_columns].to_numpy(dtype=float)).all():
        raise ValueError("Numeric readings must contain finite values.")

    if processed_data.duplicated(subset=["meter_id", "reading_timestamp"]).any():
        raise ValueError("Duplicate meter readings found.")

    processed_data["date"] = processed_data["reading_timestamp"].dt.normalize()
    processed_data["month"] = processed_data["reading_timestamp"].dt.month
    processed_data["hour"] = processed_data["reading_timestamp"].dt.hour

    processed_data = processed_data.sort_values(
        ["meter_id", "reading_timestamp"]
    ).reset_index(drop=True)

    print("Anomaly preprocessing completed successfully.")
    print("Historical readings:", len(processed_data))
    print("Meters:", processed_data["meter_id"].nunique())

    return processed_data
