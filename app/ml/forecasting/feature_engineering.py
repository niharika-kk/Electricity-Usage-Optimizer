import numpy as np
import pandas as pd


def create_features(data: pd.DataFrame) -> pd.DataFrame:
    """Create historical consumption features and next-month target."""

    required_columns = {
        "meter_id",
        "month_start",
        "monthly_consumption_kwh",
    }

    missing_columns = required_columns - set(data.columns)

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    if data.empty:
        raise ValueError("Monthly dataset is empty.")

    featured_data = data.copy()

    featured_data["month_start"] = pd.to_datetime(featured_data["month_start"])

    featured_data = featured_data.sort_values(["meter_id", "month_start"]).reset_index(
        drop=True
    )

    if featured_data.duplicated(subset=["meter_id", "month_start"]).any():
        raise ValueError("Duplicate monthly records found.")

    # Check that each meter has consecutive monthly records.
    for meter_id, meter_data in featured_data.groupby("meter_id"):
        month_numbers = (
            meter_data["month_start"].dt.year * 12 + meter_data["month_start"].dt.month
        )

        if not month_numbers.diff().dropna().eq(1).all():
            raise ValueError(f"Missing monthly records for meter {meter_id}.")

    # Create consumption history features.
    grouped = featured_data.groupby("meter_id")["monthly_consumption_kwh"]

    featured_data["current_month_consumption"] = grouped.shift(0)
    featured_data["lag_1"] = grouped.shift(1)
    featured_data["lag_2"] = grouped.shift(2)
    featured_data["lag_3"] = grouped.shift(3)

    # Calendar month of the prediction target.
    featured_data["target_month"] = (
        featured_data["month_start"] + pd.DateOffset(months=1)
    ).dt.month

    # Encode the target month as cyclical seasonal features.
    featured_data["month_sin"] = np.sin(2 * np.pi * featured_data["target_month"] / 12)

    featured_data["month_cos"] = np.cos(2 * np.pi * featured_data["target_month"] / 12)
    # Previous-year consumption for the target month.
    featured_data["lag_12"] = grouped.shift(11)

    # 1 = actual previous-year consumption available.
    # 0 = previous-year consumption is missing and must be imputed.
    featured_data["has_lag_12"] = featured_data["lag_12"].notna().astype(int)

    # Impute missing lag_12 using only historical data available
    # before the prediction month.
    for index, row in featured_data.iterrows():
        if pd.notna(row["lag_12"]):
            continue

        meter_history = featured_data[
            (featured_data["meter_id"] == row["meter_id"])
            & (featured_data["month_start"] < row["month_start"])
        ]

        # Find earlier consumption from the same calendar month
        # as the month being predicted.
        same_month_history = meter_history[
            meter_history["month_start"].dt.month == row["target_month"]
        ]

        if not same_month_history.empty:
            featured_data.loc[index, "lag_12"] = same_month_history[
                "monthly_consumption_kwh"
            ].mean()

        # Fallback 1: previous month's consumption.
        elif pd.notna(row["lag_1"]):
            featured_data.loc[index, "lag_12"] = row["lag_1"]

        # Fallback 2: current month's consumption.
        else:
            featured_data.loc[index, "lag_12"] = row["current_month_consumption"]

    # Next month's consumption is the prediction target.
    featured_data["target_next_month"] = grouped.shift(-1)

    # Drop rows only when required recent history or the target
    # is unavailable, not because lag_12 was missing.
    featured_data = featured_data.dropna(
        subset=[
            "current_month_consumption",
            "lag_1",
            "lag_2",
            "lag_3",
            "target_next_month",
        ]
    ).reset_index(drop=True)

    print(f"Records after feature engineering: {len(featured_data)}")

    return featured_data
