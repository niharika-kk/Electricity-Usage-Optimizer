import pandas as pd


def split_data(
    data: pd.DataFrame,
    train_ratio: float = 0.7,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Split feature-engineered data chronologically by target month."""

    if data.empty:
        raise ValueError("Feature-engineered dataset is empty.")

    if not 0 < train_ratio < 1:
        raise ValueError("Train ratio must be between 0 and 1.")

    feature_columns = [
        "meter_id",
        "current_month_consumption",
        "lag_1",
        "lag_2",
        "lag_3",
        "target_month",
        "lag_12",
        "has_lag_12",
        "month_sin",
        "month_cos",
    ]

    target_column = "target_next_month"

    required_columns = feature_columns + [
        target_column,
        "month_start",
    ]

    missing_columns = set(required_columns) - set(data.columns)

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    dataset = data.copy()

    dataset["month_start"] = pd.to_datetime(dataset["month_start"])

    dataset = dataset.sort_values(["month_start", "meter_id"]).reset_index(drop=True)

    # The target belongs to the month after the feature month.
    dataset["target_month_date"] = dataset["month_start"] + pd.DateOffset(months=1)

    months = sorted(dataset["target_month_date"].unique())

    train_months_count = int(len(months) * train_ratio)

    if train_months_count == 0 or train_months_count >= len(months):
        raise ValueError("Insufficient months for train-test splitting.")

    split_month = months[train_months_count]

    train_data = dataset[dataset["target_month_date"] < split_month].copy()

    test_data = dataset[dataset["target_month_date"] >= split_month].copy()

    x_train = train_data[feature_columns]
    x_test = test_data[feature_columns]

    y_train = train_data[target_column]
    y_test = test_data[target_column]

    if train_data.empty or test_data.empty:
        raise ValueError("Training or testing dataset is empty.")

    if train_data["target_month_date"].max() >= test_data["target_month_date"].min():
        raise ValueError("Training and testing target periods overlap.")

    print(f"Training records: {len(x_train)}")
    print(f"Testing records: {len(x_test)}")

    print(f"Last training target month: {train_data['target_month_date'].max()}")

    print(f"First testing target month: {test_data['target_month_date'].min()}")

    return x_train, x_test, y_train, y_test
