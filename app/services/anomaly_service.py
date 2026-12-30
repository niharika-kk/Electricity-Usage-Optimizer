from datetime import date, datetime, time, timedelta

import pandas as pd
from sklearn.ensemble import IsolationForest
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.ml.anomaly_detection.anomaly_feature_engineering import (
    create_daily_anomaly_features,
)
from app.ml.anomaly_detection.isolation_forest import ANOMALY_FEATURES
from app.models.live_meter_reading import LiveMeterReading


class AnomalyService:
    """Service for daily and live electricity consumption anomaly detection."""

    @staticmethod
    def predict_for_day(
        db: Session,
        meter_id: int,
        target_date: date,
        models: dict[int, IsolationForest],
        baselines: dict[str, pd.DataFrame],
    ) -> dict[str, int | float | bool | str]:
        """Fetch readings, generate features, and predict daily anomalies."""

        if meter_id not in models:
            raise ValueError(f"No anomaly model found for meter {meter_id}.")

        start_datetime = datetime.combine(target_date, time.min)
        end_datetime = start_datetime + timedelta(days=1)

        readings = (
            db.query(LiveMeterReading)
            .filter(
                LiveMeterReading.meter_id == meter_id,
                LiveMeterReading.reading_timestamp >= start_datetime,
                LiveMeterReading.reading_timestamp < end_datetime,
            )
            .order_by(LiveMeterReading.reading_timestamp)
            .all()
        )

        if len(readings) != 96:
            raise ValueError(
                f"Expected 96 readings for meter {meter_id} "
                f"on {target_date}, but found {len(readings)}."
            )

        data = pd.DataFrame(
            {
                "meter_id": [reading.meter_id for reading in readings],
                "timestamp": [reading.reading_timestamp for reading in readings],
                "energy_kwh": [float(reading.energy_kwh) for reading in readings],
            }
        )

        data["timestamp"] = pd.to_datetime(data["timestamp"])
        data["date"] = data["timestamp"].dt.normalize()
        data["month"] = data["timestamp"].dt.month
        data["hour"] = data["timestamp"].dt.hour

        daily_features = create_daily_anomaly_features(
            data,
            baselines["hourly_baselines"],
            baselines["seasonal_baselines"],
        )

        if (
            len(daily_features) != 1
            or daily_features.iloc[0]["meter_id"] != meter_id
            or daily_features.iloc[0]["date"].date() != target_date
        ):
            raise ValueError("Could not generate features for the requested day.")

        feature_data = daily_features[ANOMALY_FEATURES]

        if (
            not feature_data.map(
                lambda value: (
                    pd.notna(value)
                    and pd.notna(float(value))
                    and abs(float(value)) != float("inf")
                )
            )
            .all()
            .all()
        ):
            raise ValueError("Generated features contain invalid values.")

        model = models[meter_id]
        prediction = int(model.predict(feature_data)[0])
        anomaly_score = float(model.decision_function(feature_data)[0])

        return {
            "meter_id": meter_id,
            "date": target_date.isoformat(),
            "prediction": prediction,
            "is_anomaly": prediction == -1,
            "anomaly_score": anomaly_score,
            "status": ("Anomaly detected" if prediction == -1 else "Normal"),
        }

    @staticmethod
    def predict_for_live_readings(
        db: Session,
        baselines: dict[str, pd.DataFrame],
    ) -> list[dict[str, int | float | bool | str]]:
        """Detect unusually high consumption in the latest live interval."""

        hourly_baselines = baselines["hourly_baselines"]

        latest_timestamps = (
            db.query(
                LiveMeterReading.meter_id,
                func.max(LiveMeterReading.reading_timestamp).label("latest_timestamp"),
            )
            .group_by(LiveMeterReading.meter_id)
            .subquery()
        )

        readings = (
            db.query(LiveMeterReading)
            .join(
                latest_timestamps,
                and_(
                    LiveMeterReading.meter_id == latest_timestamps.c.meter_id,
                    LiveMeterReading.reading_timestamp
                    == latest_timestamps.c.latest_timestamp,
                ),
            )
            .order_by(LiveMeterReading.meter_id)
            .all()
        )

        results: list[dict[str, int | float | bool | str]] = []

        for reading in readings:
            timestamp = reading.reading_timestamp
            month = timestamp.month
            hour = timestamp.hour

            baseline = hourly_baselines.loc[
                (hourly_baselines["meter_id"] == reading.meter_id)
                & (hourly_baselines["month"] == month)
                & (hourly_baselines["hour"] == hour),
                "hourly_baseline_kwh",
            ]

            if baseline.empty:
                continue

            baseline_kwh = float(baseline.iloc[0])
            actual_kwh = float(reading.energy_kwh)
            excess_kwh = actual_kwh - baseline_kwh

            results.append(
                {
                    "meter_id": reading.meter_id,
                    "reading_timestamp": timestamp.isoformat(),
                    "actual_consumption_kwh": actual_kwh,
                    "expected_consumption_kwh": baseline_kwh,
                    "excess_kwh": excess_kwh,
                    "is_anomaly": excess_kwh >= 0.08,
                    "status": (
                        "High consumption detected" if excess_kwh >= 0.08 else "Normal"
                    ),
                }
            )

        return results
