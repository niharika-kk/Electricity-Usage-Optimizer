import pandas as pd
import pytest

from app.ml.forecasting.feature_engineering import create_features


def sample_data():
    records = []

    for meter_id in [1, 3]:
        for month in range(1, 6):
            records.append(
                {
                    "meter_id": meter_id,
                    "month_start": f"2026-{month:02d}-01",
                    "monthly_consumption_kwh": (100 * meter_id + month * 10),
                }
            )

    return pd.DataFrame(records)


def test_create_features_success():
    data = sample_data()

    result = create_features(data)

    assert len(result) == 2
    assert "current_month_consumption" in result.columns
    assert "lag_1" in result.columns
    assert "lag_2" in result.columns
    assert "lag_3" in result.columns
    assert "target_next_month" in result.columns
    assert result["target_next_month"].notna().all()


def test_create_features_sorts_months():
    data = sample_data().sample(frac=1, random_state=42)
    result = create_features(data)

    assert result["meter_id"].tolist() == [1, 3]
    assert result["month_start"].dt.month.tolist() == [4, 4]


def test_creste_features_calcultes_correct_lags():
    data = sample_data()
    result = create_features(data)
    meter_one = result[result["meter_id"] == 1].iloc[0]

    assert meter_one["current_month_consumption"] == 140
    assert meter_one["lag_1"] == 130
    assert meter_one["lag_2"] == 120
    assert meter_one["lag_3"] == 110
    assert meter_one["target_next_month"] == 150


def test_create_features_keep_meters_seperate():
    data = sample_data()

    result = create_features(data)
    meter_one = result[result["meter_id"] == 1].iloc[0]
    meter_three = result[result["meter_id"] == 3].iloc[0]

    assert meter_one["lag_1"] == 130
    assert meter_three["lag_3"] == 310


def test_create_feature_missing_columns():
    data = pd.DataFrame(
        {
            "meter_id": [1],
            "month_start": ["2026-01-01"],
        }
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        create_features(data)


def test_create_feature_empty_data():
    data = pd.DataFrame(
        columns=[
            "meter_id",
            "month_start",
            "monthly_consumption_kwh",
        ]
    )

    with pytest.raises(ValueError, match="Monthly dataset is empty"):
        create_features(data)


def test_create_features_duplicate_months():
    data = sample_data()
    data = pd.concat([data, data.iloc[[0]]], ignore_index=True)

    with pytest.raises(ValueError, match="Duplicate monthly records"):
        create_features(data)


def test_create_features_missing_month():
    data = sample_data()
    data = data[~((data["meter_id"] == 1) & (data["month_start"] == "2026-03-01"))]

    with pytest.raises(ValueError, match="Missing monthly records"):
        create_features(data)


def test_create_features_does_not_modify_input():
    data = sample_data()
    original = data.copy(deep=True)

    create_features(data)

    pd.testing.assert_frame_equal(data, original)
