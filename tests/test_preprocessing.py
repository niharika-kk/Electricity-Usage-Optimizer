import pandas as pd
import pytest

from app.ml.preprocessing import (
    aggregate_monthly_data,
    create_features,
    preprocess_data,
    validate_data,
)


@pytest.fixture
def valid_daily_data():
    return pd.DataFrame(
        {
            "meter_id": [1, 1, 2],
            "date": ["2025-01-02", "2025-01-01", "2025-01-01"],
            "daily_consumption_kwh": [10.0, 12.0, 15.0],
        }
    )


def test_validate_data_success(valid_daily_data):
    result = validate_data(valid_daily_data)

    pd.testing.assert_frame_equal(result, valid_daily_data)


def test_validate_data_empty():
    data = pd.DataFrame(columns=["meter_id", "date", "daily_consumption_kwh"])

    with pytest.raises(ValueError, match="Processed dataset is empty"):
        validate_data(data)


def test_validate_data_missing_values(valid_daily_data):
    valid_daily_data.loc[0, "daily_consumption_kwh"] = None

    with pytest.raises(ValueError, match="missing values"):
        validate_data(valid_daily_data)


def test_validate_data_duplicate_records(valid_daily_data):
    duplicate = pd.concat(
        [valid_daily_data, valid_daily_data.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate"):
        validate_data(duplicate)


def test_validate_data_negative_consumption(valid_daily_data):
    valid_daily_data.loc[0, "daily_consumption_kwh"] = -5.0

    with pytest.raises(ValueError, match="Negative"):
        validate_data(valid_daily_data)


def test_preprocess_data_converts_and_sorts_dates(valid_daily_data):
    result = preprocess_data(valid_daily_data)

    assert pd.api.types.is_datetime64_any_dtype(result["date"])

    expected = valid_daily_data.copy()
    expected["date"] = pd.to_datetime(expected["date"])
    expected = expected.sort_values(["meter_id", "date"]).reset_index(drop=True)

    pd.testing.assert_frame_equal(result, expected)


def test_preprocess_data_rejects_invalid_data(valid_daily_data):
    valid_daily_data.loc[0, "daily_consumption_kwh"] = -1.0

    with pytest.raises(ValueError, match="Negative"):
        preprocess_data(valid_daily_data)


def test_aggregate_monthly_data_keeps_complete_month():
    dates = pd.date_range("2025-01-01", "2025-01-31")

    data = pd.DataFrame(
        {
            "meter_id": 1,
            "date": dates,
            "daily_consumption_kwh": [1.12345] * 31,
        }
    )

    result = aggregate_monthly_data(data)

    assert len(result) == 1
    assert result.loc[0, "meter_id"] == 1
    assert result.loc[0, "month_start"] == pd.Timestamp("2025-01-01")
    assert result.loc[0, "monthly_consumption_kwh"] == 34.827
    assert "days_recorded" not in result.columns
    assert "expected_days" not in result.columns


def test_aggregate_monthly_data_excludes_incomplete_month():
    dates = pd.date_range("2025-01-01", "2025-01-30")

    data = pd.DataFrame(
        {
            "meter_id": 1,
            "date": dates,
            "daily_consumption_kwh": [2.0] * 30,
        }
    )

    result = aggregate_monthly_data(data)

    assert result.empty


def test_aggregate_monthly_data_handles_multiple_meters():
    dates = pd.date_range("2025-01-01", "2025-01-31")

    data = pd.DataFrame(
        {
            "meter_id": [1] * 31 + [2] * 31,
            "date": list(dates) + list(dates),
            "daily_consumption_kwh": [1.0] * 31 + [2.0] * 31,
        }
    )

    result = aggregate_monthly_data(data)

    assert len(result) == 2
    assert result["meter_id"].tolist() == [1, 2]
    assert result["monthly_consumption_kwh"].tolist() == [31.0, 62.0]


def test_create_features_generates_lags_and_target():
    data = pd.DataFrame(
        {
            "meter_id": [1, 1, 1, 1, 1],
            "month_start": pd.date_range("2025-01-01", periods=5, freq="MS"),
            "monthly_consumption_kwh": [100.0, 120.0, 140.0, 160.0, 180.0],
        }
    )

    result = create_features(data)

    assert len(result) == 2
    assert result["lag_1"].tolist() == [140.0, 160.0]
    assert result["lag_2"].tolist() == [120.0, 140.0]
    assert result["lag_3"].tolist() == [100.0, 120.0]
    assert result["target_next_month"].tolist() == [160.0, 180.0]


def test_create_features_handles_multiple_meters():
    data = pd.DataFrame(
        {
            "meter_id": [1] * 5 + [2] * 5,
            "month_start": list(pd.date_range("2025-01-01", periods=5, freq="MS")) * 2,
            "monthly_consumption_kwh": [
                10.0,
                20.0,
                30.0,
                40.0,
                50.0,
                100.0,
                200.0,
                300.0,
                400.0,
                500.0,
            ],
        }
    )

    result = create_features(data)

    assert len(result) == 4
    assert result.groupby("meter_id").size().to_dict() == {1: 2, 2: 2}

    assert result.loc[result["meter_id"] == 1, "target_next_month"].tolist() == [
        40.0,
        50.0,
    ]

    assert result.loc[result["meter_id"] == 2, "target_next_month"].tolist() == [
        400.0,
        500.0,
    ]


def test_create_features_sorts_data_before_generating_features():
    data = pd.DataFrame(
        {
            "meter_id": [1, 1, 1, 1, 1],
            "month_start": pd.to_datetime(
                [
                    "2025-05-01",
                    "2025-02-01",
                    "2025-01-01",
                    "2025-04-01",
                    "2025-03-01",
                ]
            ),
            "monthly_consumption_kwh": [50.0, 20.0, 10.0, 40.0, 30.0],
        }
    )

    result = create_features(data)

    assert result["month_start"].tolist() == [
        pd.Timestamp("2025-03-01"),
        pd.Timestamp("2025-04-01"),
    ]
    assert result["target_next_month"].tolist() == [40.0, 50.0]
