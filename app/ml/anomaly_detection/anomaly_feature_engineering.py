import pandas as pd


def create_training_baselines(
    training_readings: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate hourly and seasonal baselines using training data only."""

    required_columns = {
        "meter_id",
        "date",
        "month",
        "hour",
        "energy_kwh",
    }

    if not required_columns.issubset(training_readings.columns):
        raise ValueError("Training data is missing required columns.")

    if training_readings.empty:
        raise ValueError("Training data cannot be empty.")

    hourly_baselines = (
        training_readings.groupby(["meter_id", "month", "hour"])["energy_kwh"]
        .median()
        .reset_index()
        .rename(columns={"energy_kwh": "hourly_baseline_kwh"})
    )

    daily_totals = (
        training_readings.groupby(["meter_id", "date"])
        .agg(
            daily_total_kwh=("energy_kwh", "sum"),
            reading_count=("energy_kwh", "count"),
        )
        .reset_index()
    )

    daily_totals = daily_totals[daily_totals["reading_count"] == 96].copy()

    daily_totals["month"] = pd.to_datetime(daily_totals["date"]).dt.month

    seasonal_baselines = (
        daily_totals.groupby(["meter_id", "month"])["daily_total_kwh"]
        .median()
        .reset_index()
        .rename(columns={"daily_total_kwh": "seasonal_baseline_kwh"})
    )

    if hourly_baselines.empty or seasonal_baselines.empty:
        raise ValueError("Unable to calculate training baselines.")

    return hourly_baselines, seasonal_baselines


def create_daily_anomaly_features(
    readings: pd.DataFrame,
    hourly_baselines: pd.DataFrame,
    seasonal_baselines: pd.DataFrame,
) -> pd.DataFrame:
    """Create seven daily anomaly detection features."""

    required_columns = {
        "meter_id",
        "date",
        "month",
        "hour",
        "energy_kwh",
    }

    if not required_columns.issubset(readings.columns):
        raise ValueError("Input readings are missing required columns.")

    if readings.empty:
        raise ValueError("Input readings cannot be empty.")

    data = readings.copy()

    data = data.merge(
        hourly_baselines,
        on=["meter_id", "month", "hour"],
        how="left",
        validate="many_to_one",
    )

    if data["hourly_baseline_kwh"].isna().any():
        raise ValueError("Missing hourly training baselines.")

    data["excess_kwh"] = data["energy_kwh"] - data["hourly_baseline_kwh"]

    data["is_high_interval"] = data["excess_kwh"] >= 0.08

    interval_features = (
        data.groupby(["meter_id", "date"])
        .agg(
            high_interval_count=("is_high_interval", "sum"),
            total_excess_kwh=("excess_kwh", "sum"),
            max_excess_kwh=("excess_kwh", "max"),
        )
        .reset_index()
    )

    daily_features = (
        data.groupby(["meter_id", "date"])
        .agg(
            daily_total_kwh=("energy_kwh", "sum"),
            max_interval_kwh=("energy_kwh", "max"),
            mean_interval_kwh=("energy_kwh", "mean"),
            std_interval_kwh=("energy_kwh", "std"),
            p95_interval_kwh=(
                "energy_kwh",
                lambda values: values.quantile(0.95),
            ),
            reading_count=("energy_kwh", "count"),
        )
        .reset_index()
    )

    # Keep only complete days containing 96 readings.
    daily_features = daily_features[daily_features["reading_count"] == 96].copy()

    daily_features = daily_features.merge(
        interval_features,
        on=["meter_id", "date"],
        how="left",
        validate="one_to_one",
    )

    daily_features["month"] = pd.to_datetime(daily_features["date"]).dt.month

    daily_features = daily_features.merge(
        seasonal_baselines,
        on=["meter_id", "month"],
        how="left",
        validate="many_to_one",
    )

    if daily_features["seasonal_baseline_kwh"].isna().any():
        raise ValueError("Missing seasonal training baselines.")

    daily_features["daily_ratio"] = (
        daily_features["daily_total_kwh"] / daily_features["seasonal_baseline_kwh"]
    )

    daily_features["max_interval_ratio"] = (
        daily_features["max_interval_kwh"] / daily_features["mean_interval_kwh"]
    )

    daily_features["std_interval_ratio"] = (
        daily_features["std_interval_kwh"] / daily_features["mean_interval_kwh"]
    )

    daily_features["p95_interval_ratio"] = (
        daily_features["p95_interval_kwh"] / daily_features["mean_interval_kwh"]
    )

    final_features = [
        "daily_ratio",
        "max_interval_ratio",
        "std_interval_ratio",
        "p95_interval_ratio",
        "high_interval_count",
        "total_excess_kwh",
        "max_excess_kwh",
    ]

    result = daily_features[["meter_id", "date"] + final_features].copy()

    if result.empty:
        raise ValueError("No complete daily feature records available.")

    if result[final_features].isnull().any().any():
        raise ValueError("Anomaly features contain missing values.")

    print("Seven-feature engineering completed.")
    print("Daily records:", len(result))
    print("Features created:", len(final_features))

    return result
