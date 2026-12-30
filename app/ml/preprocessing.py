import pandas as pd


def validate_data(data: pd.DataFrame) -> pd.DataFrame:
    """Validate the processed daily consumption dataset."""

    if data.empty:
        raise ValueError("Processed dataset is empty.")

    if data.isnull().any().any():
        raise ValueError("Dataset contains missing values.")
    if data.duplicated(subset=["meter_id", "date"]).any():
        raise ValueError("Duplicate meter/data records found.")
    if (data["daily_consumption_kwh"] < 0).any():
        raise ValueError("Negative daily consumption values found.")
    print("Data validation completed successfully.")

    return data


def preprocess_data(data: pd.DataFrame) -> pd.DataFrame:
    """Prepare the daily consumption dataset for machine learning."""

    validated_data = validate_data(data)

    processed_data = validated_data.copy()

    processed_data["date"] = pd.to_datetime(processed_data["date"])

    processed_data = processed_data.sort_values(by=["meter_id", "date"]).reset_index(
        drop=True
    )

    print("Data preprocessing completed successfully.")
    print(f"Processed records: {len(processed_data)}")

    return processed_data


def aggregate_monthly_data(data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily consumption into complete monthly records."""

    monthly_data = data.copy()

    monthly_data["date"] = pd.to_datetime(monthly_data["date"])

    monthly_data["month_start"] = (
        monthly_data["date"].dt.to_period("M").dt.to_timestamp()
    )

    monthly_data = (
        monthly_data.groupby(["meter_id", "month_start"])
        .agg(
            monthly_consumption_kwh=("daily_consumption_kwh", "sum"),
            days_recorded=("date", "count"),
        )
        .reset_index()
    )

    monthly_data["expected_days"] = monthly_data["month_start"].dt.days_in_month

    monthly_data = monthly_data[
        monthly_data["days_recorded"] == monthly_data["expected_days"]
    ].copy()

    monthly_data = monthly_data.drop(columns=["days_recorded", "expected_days"])

    monthly_data["monthly_consumption_kwh"] = monthly_data[
        "monthly_consumption_kwh"
    ].round(3)

    monthly_data = monthly_data.sort_values(["meter_id", "month_start"]).reset_index(
        drop=True
    )

    print(f"Complete monthly records: {len(monthly_data)}")

    return monthly_data


def create_features(data: pd.DataFrame) -> pd.DataFrame:
    """Create lag features and next-month prediction target."""

    featured_data = data.copy()

    featured_data = featured_data.sort_values(["meter_id", "month_start"])

    grouped = featured_data.groupby("meter_id")["monthly_consumption_kwh"]

    featured_data["lag_1"] = grouped.shift(0)
    featured_data["lag_2"] = grouped.shift(1)
    featured_data["lag_3"] = grouped.shift(2)

    featured_data["target_next_month"] = grouped.shift(-1)

    featured_data = featured_data.dropna().reset_index(drop=True)

    print(f"Records after feature creation: {len(featured_data)}")

    return featured_data
