import pandas as pd


def split_anomaly_data(
    data: pd.DataFrame,
    test_start_date: str = "2026-01-01",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split interval readings chronologically into training and testing data."""

    required_columns = {
        "meter_id",
        "reading_timestamp",
        "date",
        "month",
        "hour",
        "energy_kwh",
    }

    if not required_columns.issubset(data.columns):
        raise ValueError("Input data is missing required columns.")

    if data.empty:
        raise ValueError("Input data cannot be empty.")

    processed_data = data.copy()

    processed_data["reading_timestamp"] = pd.to_datetime(
        processed_data["reading_timestamp"],
        format="mixed",
        errors="raise",
    )

    cutoff_date = pd.Timestamp(test_start_date)

    training_data = processed_data[
        processed_data["reading_timestamp"] < cutoff_date
    ].copy()

    testing_data = processed_data[
        processed_data["reading_timestamp"] >= cutoff_date
    ].copy()

    if training_data.empty or testing_data.empty:
        raise ValueError("Training or testing dataset is empty.")

    if training_data["reading_timestamp"].max() >= (
        testing_data["reading_timestamp"].min()
    ):
        raise ValueError("Chronological data split is invalid.")

    print("Anomaly data split completed.")
    print("Training readings:", len(training_data))
    print("Testing readings:", len(testing_data))

    return training_data, testing_data
