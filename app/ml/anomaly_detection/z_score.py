import math

import pandas as pd

from app.ml.preprocessing import preprocess_data


def detect_anomalies_z_score(
    data: pd.DataFrame,
    threshold: float = 3.0,
) -> pd.DataFrame:
    """Detect unusual daily electricity consumption using Z-score."""

    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not math.isfinite(threshold)
        or threshold <= 0
    ):
        raise ValueError("Threshold must be a positive finite number.")

    required_columns = {
        "meter_id",
        "date",
        "daily_consumption_kwh",
    }

    missing_columns = required_columns - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(sorted(missing_columns))}"
        )

    processed_data = preprocess_data(data)

    processed_data["daily_consumption_kwh"] = pd.to_numeric(
        processed_data["daily_consumption_kwh"],
        errors="raise",
    )

    grouped_consumption = processed_data.groupby("meter_id")["daily_consumption_kwh"]

    processed_data["consumption_mean_kwh"] = grouped_consumption.transform("mean")

    processed_data["consumption_std_kwh"] = grouped_consumption.transform(
        lambda values: values.std(ddof=0)
    )

    standard_deviation = processed_data["consumption_std_kwh"].replace(
        0,
        float("nan"),
    )

    processed_data["z_score"] = (
        (
            processed_data["daily_consumption_kwh"]
            - processed_data["consumption_mean_kwh"]
        )
        / standard_deviation
    ).fillna(0.0)

    processed_data["is_anomaly"] = processed_data["z_score"].abs() > threshold

    processed_data["anomaly_type"] = "normal"

    processed_data.loc[
        processed_data["z_score"] > threshold,
        "anomaly_type",
    ] = "high"

    processed_data.loc[
        processed_data["z_score"] < -threshold,
        "anomaly_type",
    ] = "low"

    print("Z-score anomaly detection completed successfully.")
    print(f"Total records analysed: {len(processed_data)}")
    print(f"Potential anomalies: {processed_data['is_anomaly'].sum()}")

    return processed_data
