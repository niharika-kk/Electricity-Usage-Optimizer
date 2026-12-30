import numpy as np
import pandas as pd
import pytest

from app.ml.forecasting.data_split import split_data


def sample_data():
    records = []

    for meter_id in [1, 3]:
        for month in range(1, 11):
            target_month = month % 12 + 1

            records.append(
                {
                    "meter_id": meter_id,
                    "month_start": f"2026-{month:02d}-01",
                    "current_month_consumption": 100 + month,
                    "lag_1": 90 + month,
                    "lag_2": 80 + month,
                    "lag_3": 70 + month,
                    "target_month": target_month,
                    "month_sin": np.sin(2 * np.pi * target_month / 12),
                    "month_cos": np.cos(2 * np.pi * target_month / 12),
                    "lag_12": 95 + month,
                    "has_lag_12": 1,
                    "target_next_month": 110 + month,
                }
            )

    return pd.DataFrame(records)


def test_split_data_success():
    data = sample_data()

    x_train, x_test, y_train, y_test = split_data(data)

    assert not x_train.empty
    assert not x_test.empty
    assert not y_train.empty
    assert not y_test.empty

    assert len(x_train) == len(y_train)
    assert len(x_test) == len(y_test)


def test_split_data_uses_correct_feature_columns():
    data = sample_data()

    x_train, x_test, _, _ = split_data(data)

    expected_columns = [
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

    assert x_train.columns.tolist() == expected_columns
    assert x_test.columns.tolist() == expected_columns


def test_split_data_uses_custom_train_ratio():
    data = sample_data()

    x_train, x_test, _, _ = split_data(data, train_ratio=0.5)

    assert len(x_train) == 10
    assert len(x_test) == 10


def test_split_data_is_chronological():
    data = sample_data()

    x_train, x_test, _, _ = split_data(data)

    assert x_train["target_month"].max() < x_test["target_month"].min()


def test_split_data_empty_dataset():
    data = sample_data().iloc[0:0]

    with pytest.raises(ValueError, match="Feature-engineered dataset is empty"):
        split_data(data)


@pytest.mark.parametrize("train_ratio", [0, 1, -0.5, 1.5])
def test_split_data_invalid_train_ratio(train_ratio):
    data = sample_data()

    with pytest.raises(ValueError, match="Train ratio must be between 0 and 1"):
        split_data(data, train_ratio=train_ratio)


def test_split_data_missing_columns():
    data = sample_data().drop(columns=["lag_1"])

    with pytest.raises(ValueError, match="Missing columns"):
        split_data(data)


def test_split_data_insufficient_months():
    data = sample_data()
    data = data[data["month_start"] == "2026-01-01"]

    with pytest.raises(
        ValueError,
        match="Insufficient months for train-test splitting",
    ):
        split_data(data)


def test_split_data_does_not_modify_input():
    data = sample_data()
    original = data.copy(deep=True)

    split_data(data)

    pd.testing.assert_frame_equal(data, original)
